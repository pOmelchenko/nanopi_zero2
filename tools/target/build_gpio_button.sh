#!/usr/bin/env bash
# Add the FPC14 button to a backup of the FriendlyELEC resource partition.
set -euo pipefail

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
    echo "Usage: $0 KERNEL_CHECKOUT RESOURCE_BACKUP.img NEW_OUTPUT.img"
}

if [[ ${1:-} == --help || ${1:-} == -h ]]; then usage; exit 0; fi
[[ $# == 3 ]] || { usage >&2; exit 2; }

kernel=$(realpath -- "$1")
[[ -f $2 ]] || die "expected a regular file containing a full resource partition backup"
backup=$(realpath -- "$2")
[[ ! -e $3 && ! -L $3 ]] || die "output already exists: $3"
output_dir=$(realpath -- "$(dirname -- "$3")")
output="$output_dir/$(basename -- "$3")"
assets=$(realpath -- "$(dirname -- "$0")/../dependencies/friendlyelec-kernel")
commit=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["kernel"]["commit"])' \
    "$assets/source.lock.json")

# Stage on the output filesystem for atomic no-overwrite publication with ln.
work=$(mktemp -d -- "$output_dir/.gpio-button.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
board_dir=arch/arm64/boot/dts/rockchip
dtb=rk3528-nanopi-rev01.dtb
dts="$board_dir/${dtb%.dtb}.dts"
git -C "$kernel" archive "$commit" "$board_dir" include/dt-bindings \
    scripts/resource_tool.c | tar -x
cc -O2 scripts/resource_tool.c -o resource_tool
./resource_tool --unpack --image="$backup" original
[[ -f original/$dtb ]] || die "missing $dtb in backup"

# Select a source candidate from the live image. Byte comparison below checks
# the entire DTB, including pinmux, regulators and any unrelated devices.
variant=factory
spi=/spi@ff9d0000
if fdtget "original/$dtb" "$spi/touchscreen@1" compatible >/dev/null 2>&1; then
    variant=spi1-touch
elif fdtget "original/$dtb" "$spi/spidev@0" compatible >/dev/null 2>&1; then
    variant=spi1
fi
if [[ $variant != factory ]]; then
    patch --batch --fuzz=0 -p1 < "$assets/official-friendlyelec-$variant.patch"
fi

# The pinned nanopi6_linux_defconfig enables CONFIG_DTC_SYMBOLS (-@).
# Prefer the vendor compiler if the caller has already built the pinned kernel.
compiler=dtc
if [[ -x $kernel/scripts/dtc/dtc ]]; then compiler="$kernel/scripts/dtc/dtc"; fi
compile_dtb() {
    cc -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp -I include \
        "$dts" -o board.preprocessed
    "$compiler" -q -@ -b 0 -I dts -O dtb -o "$1" board.preprocessed
}
compile_dtb base.dtb
cat "$assets/nanopi-zero2-gpio-button.dtsi" >> "$dts"
compile_dtb button.dtb

if cmp -s "original/$dtb" button.dtb; then
    printf 'Button already present (%s). Copying the verified backup.\n' "$variant"
    cp -- "$backup" result.img
else
    cmp -s "original/$dtb" base.dtb || die \
        "installed DTB differs from the pinned $variant build; no output written"
    printf 'Matched %s DTB. Adding the FPC14 button.\n' "$variant"
    cp button.dtb "original/$dtb"
    # FriendlyELEC resources are flat. Preserve every entry, including any
    # hidden files; diff also detects missing or renamed entries after packing.
    (
        cd original
        shopt -s dotglob
        for entry in *; do [[ -f $entry ]] || die "unsupported resource entry: $entry"; done
        ../resource_tool --dtbname --pack --image="$work/result.img" *
    )
    size=$(stat -c %s "$backup")
    [[ $(stat -c %s result.img) -le $size ]] || die "new image exceeds backup size"
    truncate -s "$size" result.img
    ./resource_tool --unpack --image="$work/result.img" verified
    diff -qr original verified || die "repacked resource contents differ"
fi

ln -T -- result.img "$output"
sha256sum "$output"
