#!/usr/bin/env bash

# Python owns argument validation, device access, backups and reboot.
# It sources the native builder below in a separate Bash process.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    exec /usr/bin/python3 -IB "$(dirname -- "$0")/spi1_resource.py" "$@"
fi

readonly KERNEL_REPOSITORY="https://github.com/friendlyarm/kernel-rockchip.git"
readonly KERNEL_COMMIT="221af17f44d3b513b53b694d5b41614e53c5ab1b"
readonly DTB_NAME="rk3528-nanopi-rev01.dtb"
readonly DTB_TARGET="rockchip/${DTB_NAME}"
readonly SPI_NODE="/spi@ff9d0000"

log() {
    printf '\n==> %s\n' "$*"
}

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

restore_kernel_source() {
    if ((patch_applied)) && [[ -n "$kernel_dir" && -n "$patch_file" ]]; then
        if git -C "$kernel_dir" apply -R "$patch_file"; then
            patch_applied=0
        else
            printf 'WARNING: could not reverse the temporary DTS patch in %s\n' \
                "$kernel_dir" >&2
        fi
    fi
}

write_patch() {
    if ((touch_enabled)); then
        cat >"$patch_file" <<'PATCH'
diff --git a/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
index 8fb6803bc..3fea79248 100644
--- a/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
+++ b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
@@ -65,6 +65,52 @@ &mach {
 	model = "NanoPi Zero2";
 };
 
+&spi1 {
+	#address-cells = <1>;
+	#size-cells = <0>;
+	num-cs = <2>;
+
+	pinctrl-names = "default";
+	pinctrl-0 = <&spi1_pins &spi1_csn0 &spi1_csn1>;
+	status = "okay";
+
+	spidev@0 {
+		compatible = "rohm,dh2228fv";
+		reg = <0>;
+		spi-max-frequency = <10000000>;
+	};
+
+	touchscreen@1 {
+		compatible = "ti,tsc2046";
+		reg = <1>;
+		pinctrl-names = "default";
+		pinctrl-0 = <&touch_irq_pin>;
+		interrupt-parent = <&gpio4>;
+		interrupts = <RK_PA4 IRQ_TYPE_EDGE_FALLING>;
+		spi-max-frequency = <1000000>;
+		pendown-gpio = <&gpio4 RK_PA4 GPIO_ACTIVE_LOW>;
+		vcc-supply = <&vcc_3v3_s3>;
+		ti,x-min = /bits/ 16 <250>;
+		ti,x-max = /bits/ 16 <3800>;
+		ti,y-min = /bits/ 16 <350>;
+		ti,y-max = /bits/ 16 <3650>;
+		ti,x-plate-ohms = /bits/ 16 <400>;
+		ti,pressure-max = /bits/ 16 <2000>;
+		ti,debounce-max = /bits/ 16 <10>;
+		ti,debounce-tol = /bits/ 16 <50>;
+		ti,debounce-rep = /bits/ 16 <2>;
+		touchscreen-inverted-x;
+	};
+};
+
+&pinctrl {
+	touchscreen {
+		touch_irq_pin: touch-irq-pin {
+			rockchip,pins = <4 RK_PA4 RK_FUNC_GPIO &pcfg_pull_up>;
+		};
+	};
+};
+
 &gmac1 {
 	/* Use rgmii-rxid mode to disable rx delay inside Soc */
 	phy-mode = "rgmii-rxid";
PATCH
    else
        cat >"$patch_file" <<'PATCH'
diff --git a/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
--- a/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
+++ b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
@@ -66,3 +66,18 @@
 };
-
+
+&spi1 {
+	#address-cells = <1>;
+	#size-cells = <0>;
+
+	pinctrl-names = "default";
+	pinctrl-0 = <&spi1_pins &spi1_csn0>;
+	status = "okay";
+
+	spidev@0 {
+		compatible = "rohm,dh2228fv";
+		reg = <0>;
+		spi-max-frequency = <10000000>;
+	};
+};
+
 &gmac1 {
PATCH
    fi
}

build_image() {
    set -Eeuo pipefail
    umask 022
    readonly run_dir="$1"
    readonly touch_enabled="$2"
    readonly work_dir="$(dirname "$(dirname "$run_dir")")"
    readonly resource_size=16777216
    patch_applied=0
    trap restore_kernel_source EXIT
    kernel_dir="$work_dir/kernel-rk3528"
    patch_file="$run_dir/official-friendlyelec-spi1.patch"
    readonly original_image="$run_dir/resource.img.original"
    if ((touch_enabled)); then
        readonly output_image="$run_dir/resource.img.spi-touch"
    else
        readonly output_image="$run_dir/resource.img.spi"
    fi
    readonly original_dir="$run_dir/resource-original-unpacked"
    readonly verified_dir="$run_dir/resource-new-unpacked"

    log "Installing native build dependencies"
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y --no-remove \
        bc bison build-essential device-tree-compiler flex git \
        libelf-dev libssl-dev rsync u-boot-tools

    log "Preparing the pinned FriendlyElec kernel source"
    if [[ ! -e "$kernel_dir" ]]; then
        git init "$kernel_dir"
        git -C "$kernel_dir" remote add origin "$KERNEL_REPOSITORY"
        git -C "$kernel_dir" fetch --depth 1 origin "$KERNEL_COMMIT"
        git -C "$kernel_dir" checkout --detach FETCH_HEAD
    fi
    [[ -d "$kernel_dir/.git" ]] || die "$kernel_dir exists but is not a Git checkout"
    [[ "$(git -C "$kernel_dir" rev-parse HEAD)" == "$KERNEL_COMMIT" ]] || \
        die "kernel checkout is not at the required commit $KERNEL_COMMIT"
    git -C "$kernel_dir" diff --quiet || die "kernel checkout has unstaged changes"
    git -C "$kernel_dir" diff --cached --quiet || die "kernel checkout has staged changes"

    write_patch

    log "Building the unmodified DTB and Rockchip resource_tool"
    make -C "$kernel_dir" ARCH=arm64 nanopi6_linux_defconfig
    make -C "$kernel_dir" -j"$(nproc)" ARCH=arm64 "$DTB_TARGET"
    make -C "$kernel_dir" -j"$(nproc)" ARCH=arm64 scripts
    readonly resource_tool="$kernel_dir/scripts/resource_tool"
    [[ -x "$resource_tool" ]] || die "resource_tool was not built"

    "$resource_tool" --unpack --image="$original_image" "$original_dir"
    readonly factory_dtb="$original_dir/$DTB_NAME"
    readonly built_dtb="$kernel_dir/arch/arm64/boot/dts/rockchip/$DTB_NAME"
    [[ -f "$factory_dtb" ]] || die "$DTB_NAME is missing from the current resource image"

    log "Verifying that source and factory DTBs are byte-identical"
    cmp "$built_dtb" "$factory_dtb" || \
        die "factory DTB differs from the pinned clean source; refusing to continue"
    sha256sum "$factory_dtb" "$built_dtb"

    if ((touch_enabled)); then
        log "Applying the SPI1 display-and-touch DTS patch"
    else
        log "Applying the SPI1 display-only DTS patch"
    fi
    git -C "$kernel_dir" apply --check "$patch_file"
    git -C "$kernel_dir" apply "$patch_file"
    patch_applied=1
    git -C "$kernel_dir" diff --check
    make -C "$kernel_dir" -j"$(nproc)" ARCH=arm64 "$DTB_TARGET"
    cp "$built_dtb" "$factory_dtb"

    log "Packing and independently verifying the new resource image"
    (
        cd "$original_dir"
        "$resource_tool" --dtbname --pack --image="$output_image" *
    )
    [[ "$(stat -c %s "$output_image")" -le "$resource_size" ]] || \
        die "packed resource image is larger than the partition"
    truncate -s "$resource_size" "$output_image"
    "$resource_tool" --unpack --image="$output_image" "$verified_dir"

    while IFS= read -r -d '' original_file; do
        file_name="${original_file##*/}"
        [[ -f "$verified_dir/$file_name" ]] || die "packed image lost $file_name"
        cmp "$original_file" "$verified_dir/$file_name" || \
            die "packed image changed $file_name unexpectedly"
    done < <(find "$original_dir" -maxdepth 1 -type f -print0)

    [[ "$(fdtget "$verified_dir/$DTB_NAME" "$SPI_NODE" status)" == "okay" ]] || \
        die "SPI1 status is not okay in the packed image"
    [[ "$(fdtget "$verified_dir/$DTB_NAME" "$SPI_NODE/spidev@0" compatible)" == \
        "rohm,dh2228fv" ]] || die "spidev@0 is missing from the packed image"
    [[ "$(fdtget "$verified_dir/$DTB_NAME" "$SPI_NODE/spidev@0" \
        spi-max-frequency)" == "10000000" ]] || die "unexpected SPI maximum frequency"

    if ((touch_enabled)); then
        readonly touch_dtb_node="$SPI_NODE/touchscreen@1"
        [[ "$(fdtget "$verified_dir/$DTB_NAME" "$SPI_NODE" num-cs)" == "2" ]] || \
            die "SPI1 does not expose two chip selects"
        [[ "$(fdtget "$verified_dir/$DTB_NAME" "$touch_dtb_node" compatible)" == \
            "ti,tsc2046" ]] || die "XPT2046 node is missing from the packed image"
        [[ "$(fdtget "$verified_dir/$DTB_NAME" "$touch_dtb_node" reg)" == "1" ]] || \
            die "XPT2046 is not assigned to SPI1 CS1"
        [[ "$(fdtget "$verified_dir/$DTB_NAME" "$touch_dtb_node" \
            spi-max-frequency)" == "1000000" ]] || \
            die "unexpected XPT2046 SPI maximum frequency"
        touch_properties="$(fdtget -p "$verified_dir/$DTB_NAME" "$touch_dtb_node")"
        for property in interrupts pendown-gpio vcc-supply ti,x-min ti,x-max \
            ti,y-min ti,y-max ti,pressure-max touchscreen-inverted-x; do
            grep -qx "$property" <<<"$touch_properties" || \
                die "XPT2046 property $property is missing"
        done
    fi

    sha256sum "$output_image"
    printf '\nVerified image: %s\n' "$output_image"
}
