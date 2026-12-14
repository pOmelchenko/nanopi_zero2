# FriendlyElec Debian 13 Core on NanoPi Zero2

[Issue #9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) · [Test record](../reference/validation/friendlyelec-debian-2026-12-14.md) · [OS matrix](../reference/os-matrix.md)

## Choose the image for each boot

For the [four-OS test](../development/clean-images/README.md), verify
the working SD first. For installation alone, the
[eFlasher procedure](../development/clean-images/eflasher.md) starts
from its own installer card. The eMMC receives an independent system.
Plan for two first logins. Set up Wi-Fi and peripherals on eMMC once.

| Card contents | What happens when powered on | What to check |
| --- | --- | --- |
| `rk3528-sd-debian-trixie-core-6.1-arm64-20260914.img.gz` | Debian runs from SD | Boot source, Ethernet, SSH and stock devices |
| `rk3528-eflasher-debian-trixie-core-6.1-arm64-20260914.img.gz` | **The installer can immediately overwrite eMMC** | Approval, recovery, installation progress and completion |
| Empty slot | The installed OS starts from eMMC | First login, storage, network and stock devices, then peripheral setup |

Download both files from the [Zero2 catalog](https://download.friendlyelec.com/NanoPiZero2).
Use the matching `sha256sum.txt` from **each** directory under
`01_Official images`. See the [recorded inputs](../reference/validation/friendlyelec-debian-2026-12-14.md#inputs).
Verify the compressed digest before decompressing. Keep the two archives,
their checksums and all required backups off the board.

## Check the working SD

1. Confirm the [wiring](../reference/hardware.md) with power disconnected.
   Leave FPC24 disconnected. Connect Ethernet to a DHCP router.
2. Identify the disposable SD by type, controller, size and mounts.
   [Write and verify](../development/clean-images/eflasher.md) the **SD**
   image first. Compare exactly the decompressed byte count. Preserve the
   original first-boot state, including SSH, network and device tree.
3. Boot from that card. Check the DHCP lease and SSH host key against
   a trusted source. Use the regular account in the
   [FriendlyElec Debian Core instructions](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2#Work_with_Debian_Core).
   Change the factory password with `passwd`. Install your own public key
   if needed and verify a second session. Keep separate known-hosts files
   for SD and eMMC, even if the router assigns the same address.
4. Save the [baseline](../development/clean-images/README.md#baseline).
   Capture the kernel boot media, partition names and upper layer of the
   root filesystem as described in the [storage checks](../development/clean-images/eflasher.md).
   Confirm which controller supplies the kernel, resource and writable data
   before making changes. Save the evidence off the card.
5. Keep this working card available for recovery if possible. With one
   card, verify that a separate host and reader can recreate it from
   the saved SD image even if the board no longer boots. Keep the
   installer separate from recovery media. Never boot eFlasher for rescue.

## Install the eMMC system

Separate this step from testing the working SD. Proceed only after the
[write checks](../development/clean-images/README.md#write-gate), including
authorization to erase the specific eMMC, backups and independent recovery.
Do not start this step while the only way back depends on the system being
erased.

1. With one card, shut down the working SD system before removing its
   boot medium. Prepare the eFlasher card with a reader or boot the old
   eMMC system first, then insert the unused card into the running board.
   Check the source of `/`, the mount list and the identity of both
   devices again. Save the SD evidence off-board.
2. Write and verify the full **eFlasher** image against its own digest.
   Confirm that `eflasher.conf` selects `debian-trixie-core-arm64`.
   Treat every subsequent power-on with this card as a possible erase.
3. Follow [FriendlyElec's installation steps](../development/clean-images/eflasher.md).
   Wait for the complete sequence on SYS. Slow flashing during startup
   is followed by fast flashing while writing and then slow flashing
   again. If uncertain, use the [remote status check](#check-eflasher-remotely). Never
   interrupt a write or restart with the installer card still inserted.
4. Once completion is confirmed, follow the release's ejection procedure.
   Check the boot source again with the slot empty. Start a fresh login,
   set credentials and check SSH. Record the second baseline before
   installing packages or touching the boot configuration. Keep the
   installer away from the board until it has been rewritten for recovery.

For a qualification run, record two distinct power-disconnected starts
with the slot empty. The automatic restart after ejection proves that
the installed system can start by itself. Before changing peripherals,
shut down the installed OS, wait for the board to stop, disconnect power,
then start it again. Verify the eMMC boot source and collect the
[stock baseline](#identify-the-active-system). Repeat the power cycle
after restoring the working peripherals. The [first run](../reference/validation/friendlyelec-debian-2026-12-14.md#scope)
recorded the automatic start for the stock baseline.

### Check eFlasher remotely

If you miss the fast SYS phase, leave power and SD in place.
For this release, use the [vendor's eFlasher SSH instructions](https://wiki.friendlyelec.com/wiki/index.php/EFlasher#Remote_Login_to_eFlasher)
on an isolated or trusted network. The installer uses a fixed Ethernet
address by default. Check for an address conflict and confirm the board
and both storage devices. The previous operating system's DHCP address
and user account need not work here. A stock SSH host key alone cannot
identify a unique board.

Run these read-only commands in the **installer** session.

```bash
tr -d '\0' </proc/device-tree/model
echo
findmnt -no SOURCE -T /
lsblk -bo NAME,TYPE,SIZE,FSTYPE,PARTLABEL,MOUNTPOINT
tail -n 16 /tmp/eflasher-gui.log
cat /tmp/sd_monitor.json
```

Check the target size, OS name and final result. On the [tested release](../reference/validation/friendlyelec-debian-2026-12-14.md#installation-and-readback)
the log ended with `all done.` and the monitor showed
`waiting_user` with no error. If these indicators disagree or are
missing, keep power connected and check the installer console.
Never start a second flash to obtain status.

Once completion is confirmed, close the installer session. For this
release, eject the card **with power still connected** as described in
[Flash Official OS to eMMC](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2#Flash_Official_OS_to_eMMC).
The installer is configured to reboot on card removal. Keep the card
out for the standalone boot. Reconnecting power with it inserted can
start the installation again.

## Identify the active system

On each boot record the actual names. Run these read-only commands in
Bash. Check the type, size and controller together. Both systems can
have a partition labelled `resource` when a card is inserted.

```bash
cat /etc/os-release
uname -rv
tr ' ' '\n' </proc/cmdline | grep -E '^(storagemedia|androidboot.storagemedia|root)='
findmnt -no SOURCE,FSTYPE,OPTIONS -T /
lsblk -bo NAME,TYPE,SIZE,FSTYPE,PARTLABEL,MOUNTPOINTS
ls /sys/fs/ext4
for d in /sys/block/mmcblk[0-9]; do
    readlink -f "$d"
    cat "$d/device/type"
done
tr -d '\0' </proc/device-tree/model
echo
tr -d '\0' </proc/device-tree/aliases/spi1
echo
tr -d '\0' </proc/device-tree/spi@ff9d0000/status
echo
ls /sys/bus/spi/devices/
grep -H . /sys/class/input/event*/device/name
grep -H . /sys/class/thermal/thermal_zone*/{type,temp}
cat /proc/swaps
```

With this SD image the kernel selected p8 for `rootfs`. The two
active ext4 instances in `/sys/fs/ext4` were p8 and p9 on the SD
controller `ffc30000.mmc`. The merged root used an OverlayFS upper
directory under `/data`, even though that path was hidden after boot.
For eMMC expect the active partitions on the MMC controller
`ffbf0000.mmc`. Resolve the devices again before every write.

### SSH on the test network

Both the SD and the eMMC installations advertised the same preinstalled
Ed25519 host key after boot.
A shared key cannot distinguish boards. Keep first login on a trusted
network. Check the host key on a physical console if available. On a
persistent installation use unique server keys and confirm the new
fingerprints via a trusted channel before updating the host key record.
The user's public login key is independent of the server identity.

## Prepare the display software

On the target, save the baseline first. The stock eMMC already had
`python3`, `evtest`, `device-tree-compiler` and a working temperature
sensor. Use the Debian packages for the missing GPIO, SPI, Pillow and
font support. Run the following in a terminal as the operator.

```bash
sudo apt-get update &&
sudo apt-get install --no-install-recommends --no-remove \
    gpiod python3-libgpiod python3-pil python3-spidev fonts-dejavu-core
```

On the stock APT 3.0.3 build, repeated delayed-item warnings during
slow downloads warrant a memory check. See the [incident and verified retry](../reference/validation/friendlyelec-debian-2026-12-14.md#display-software-and-memory-pressure).
If an installation stops, check whether APT or dpkg is still active
and review the kernel log. Once both processes have exited, run
`sudo dpkg --audit` and check the package state. On this board the
archives were already cached and repeating the install step succeeded.
A successful download alone does not confirm installation.

Check the system interpreter and the physical GPIO banks before
changing the boot configuration.

```bash
/usr/bin/python3 - <<'PY'
from PIL import Image, ImageFont
import gpiod
import spidev
assert hasattr(gpiod, "request_lines")
print(gpiod.__version__)
ImageFont.truetype("DejaVuSans.ttf", 18).getmask("Привет!")
PY
sudo gpiodetect
sudo gpioinfo -c gpiochip4 0 4 22
sudo gpioinfo -c gpiochip1 12
```

For the [recorded wiring](../reference/hardware.md), GPIO4 lines 0,
4 and 22 serve RESET, the touch interrupt and DC respectively. GPIO1
line 12 serves the button. Confirm the bank mapping and that these
lines are free. Installing userspace packages alone leaves SPI1 disabled.

## Compare the device tree offline

These commands build files on the host. See the [build results](../reference/validation/friendlyelec-debian-2026-12-14.md#offline-dtb-comparison)
for their scope. No command in this section writes a device.

Use a clean checkout of [FriendlyElec's kernel source](https://github.com/friendlyarm/kernel-rockchip/tree/221af17f44d3b513b53b694d5b41614e53c5ab1b)
at the exact commit below. Use Bash, Git, a C compiler, patch, DTC 1.8.1,
Python 3 and shasum. Start in the board repository root. Set `KERNEL`
to the absolute path of the kernel checkout. Set `STOCK` to the absolute
path of the verified **file** containing the entire original 16 MiB
resource partition. Keep a second copy off the board. Check its digest
and the entry list before unpacking. For deployment, take this backup
from the actual installed system. Stop on any mismatch.

```bash
set -euo pipefail
export LC_ALL=C
: "${KERNEL:?Set the path to the vendor checkout}"
: "${STOCK:?Set the path to the verified resource partition backup}"
KERNEL=$(cd "$KERNEL" && pwd -P)
assets="$PWD/tools/dependencies/friendlyelec-kernel"
rev=221af17f44d3b513b53b694d5b41614e53c5ab1b
test "$(git -C "$KERNEL" rev-parse HEAD)" = "$rev"
test -z "$(git -C "$KERNEL" status --porcelain)"
shasum -c -a 256 tools/SHA256SUMS
test "$(wc -c <"$STOCK")" -eq 16777216
work=$(mktemp -d)
work=$(cd "$work" && pwd -P)
d=arch/arm64/boot/dts/rockchip
name=rk3528-nanopi-rev01
mkdir -p "$work/$d"
cc -O2 "$KERNEL/scripts/resource_tool.c" -o "$work/resource_tool"
"$work/resource_tool" --unpack --image="$STOCK" "$work/original"
test "$(find "$work/original" -type f | wc -l)" -eq 45

build_tree() {
    cc -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
      -I "$KERNEL/include" -I "$KERNEL/$d" "$work/$d/$name.dts" \
      -o "$work/$1.pp"
    dtc -@ -b 0 -I dts -O dtb -o "$work/$1.dtb" "$work/$1.pp"
    shasum -a 256 "$work/$1.dtb"
}
cp "$KERNEL/$d/$name.dts" "$work/$d/"
build_tree base
cmp "$work/base.dtb" "$work/original/$name.dtb"
for variant in spi1 spi1-touch; do
    change="$assets/official-friendlyelec-$variant.patch"
    git -C "$KERNEL" apply --check "$change"
    cp "$KERNEL/$d/$name.dts" "$work/$d/"
    patch -d "$work" -F 0 -p1 <"$change"
    build_tree "$variant"
done
cat "$assets/nanopi-zero2-gpio-button.dtsi" >>"$work/$d/$name.dts"
build_tree all
printf 'Build directory %s\n' "$work"
```

The first patch enables CS0. The second includes both chip selects
and the touch interrupt. Each starts from the original source. Adding
the switch to the second variant also requires GPIO1_B4 to be free.
Before using the results, check the [pin assignments](../reference/hardware.md).
Keep the same shell and working directory for the following checks.

```bash
for variant in spi1 spi1-touch all; do
    pack="$work/$variant-files"
    image="$work/$variant.img"
    check="$work/$variant-unpacked"
    cp -R "$work/original" "$pack"
    cp "$work/$variant.dtb" "$pack/$name.dtb"
    (cd "$pack" && "$work/resource_tool" --dtbname --pack --image="$image" *)
    python3 - "$image" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
if not 0 < p.stat().st_size <= 16777216:
    raise SystemExit("Invalid image size")
with p.open("r+b") as output:
    output.truncate(16777216)
PY
    "$work/resource_tool" --unpack --image="$image" "$check"
    diff -qr "$pack" "$check"
    diff -qr -x "$name.dtb" "$work/original" "$check"
    cmp "$work/$variant.dtb" "$check/$name.dtb"
    shasum -a 256 "$image"
done
```

For each variant, compare the SHA-256 values with the [recorded outputs](../reference/validation/friendlyelec-debian-2026-12-14.md#offline-dtb-comparison).
The comparison checks the new DTB and all 44 unchanged entries after
unpacking. Keep the original file for [recovery](../guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd).
A successful repack alone does not establish a working boot or peripheral support.

### Check access before starting an interactive test

Check permissions on the running board after enabling the devices.
Use the input names to match them to the current event paths.

```bash
id
ls -l /dev/spidev1.0 /dev/gpiochip4 /dev/input/event*
grep -H . /sys/class/input/event*/device/name
```

With the [tested account](../reference/validation/friendlyelec-debian-2026-12-14.md#ssh-account-and-device-access),
SSH key authentication provided access to evdev. The target and
counter programs also needed permission to draw. Run them in an
interactive terminal with `sudo` as shown below. Leave the password
in that terminal and the device modes unchanged.

## Enable and check the display on eMMC

For this release, the display-only image is `spi1.img`. The ILI9341
uses SPI1 CS0. The bootloader reads the board DTB from `resource`.
Adding a file to an Armbian overlay directory has no effect on this
boot path. The running kernel and modules stay in place.

Before the first change, [identify the active system](#identify-the-active-system)
and verify [recovery readiness](../development/clean-images/README.md#write-gate).
Use stable power. Keep eFlasher out of the slot, including during reboot.
Keep an ordinary working SD image and a way to write it independently.
Stop if you cannot recover the board or the installed tree differs
from the [recorded inputs](../reference/validation/friendlyelec-debian-2026-12-14.md#offline-dtb-comparison).

1. Resolve the eMMC and its `resource` partition again on the board.
   Check the controller, device type and capacity. Confirm that there is
   one such partition, with no mounts, swaps or holders. On this unit it
   was partition 4 starting at sector 40960, length 32768 sectors of 512
   bytes. **Never use the whole eMMC as the output device.**
2. Use the complete partition backup taken from this board. Keep it
   off the board and transfer a copy and the [verified repack](#compare-the-device-tree-offline)
   to a root-owned working directory. Compare the installed bytes with
   the expected starting image and check both file digests. For the
   first change the starting image is stock and the target is `spi1.img`.
3. With authorization for that transition, use the [partition write and
   readback procedure](resource-image.md) with the Debian files and the
   verified partition. Its example Ubuntu image and digest belong to
   another release. On this run a local helper opened the partition
   exclusively, wrote 1 MiB blocks, called `fsync`, flushed the block
   cache and compared all 16 MiB. Keep power connected. On any failure
   stop before reboot, verify the original backup and restore the
   previous contents. Reboot only after the full readback matches.
4. Reconnect over Ethernet. Verify the changed boot ID, active eMMC
   partitions and installed image again. Check the live SPI1 status
   and CS0 driver. CS1 should be absent for the display-only image.

Run these checks on the target from a trusted copy of
[tools/target](../../tools/target). Use one display process at a time.
The `--hold` option lets the operator inspect each image before continuing.

```bash
cat /proc/sys/kernel/random/boot_id
tr -d '\0' </proc/device-tree/spi@ff9d0000/status
echo
readlink -f /sys/bus/spi/devices/spi1.0/driver
test -c /dev/spidev1.0 || exit 1
sudo /usr/bin/python3 -B test_ili9341.py --bus 1 --device 0 --speed 500000 --hold
```

Look for seven color bars, `ILI9341 OK`, orange diagonals and an even
gray checkerboard. Stop with Ctrl+C, then run the second command.

```bash
sudo /usr/bin/python3 -B test_ili9341.py --bus 1 --device 0 --speed 500000 --text 'Привет!' --hold
```

Confirm that all letters and the exclamation mark are readable. Stop
with Ctrl+C to release RESET and DC before testing touch. A missed frame
only requires another display command. See the [panel results](../reference/validation/friendlyelec-debian-2026-12-14.md#display-on-emmc).

## Check the touch driver

After the display test, release the GPIO lines. Check GPIO4 line 4
and GPIO1 line 12 before adding touch and the switch. With both
connected on the [tested wiring](../reference/hardware.md), the next
transition in the [partition procedure](#enable-and-check-the-display-on-emmc)
is from `spi1.img` to `all.img`. This replaces the CS0-only DTB with one
that defines both chip selects and the switch. The two SPI patches
are alternatives. Keep the original backup. Repeat the full readback,
boot and SSH checks.

On the running board, find the devices by name. Do not rely on a
particular event number.

```bash
cs=/sys/bus/spi/devices/spi1.1
test -d "$cs" || exit 1
tr -d '\0' <"$cs/of_node/compatible"
echo
cat "$cs/modalias"
ls -l "$cs/driver" || echo 'CS1 is unbound'
grep -H . /sys/class/input/event*/device/name
/usr/sbin/modinfo -F alias ads7846
/usr/sbin/modprobe -R "$(cat "$cs/modalias")" || echo 'No SPI module alias'
/usr/sbin/modprobe -n -v ads7846
```

If CS1 is missing, verify the live DTB and boot source before proceeding.
If CS1 already has another driver, stop and inspect the binding.
On [the recorded release](../reference/validation/friendlyelec-debian-2026-12-14.md#first-boot-with-both-chip-selects-and-the-switch),
`spi:tsc2046` did not resolve to a module. The installed `ads7846`
driver supports the device tree compatible string `ti,tsc2046`.
For that combination, load it by name in the running system.
No further partition change or reboot is needed for this check.

```bash
sudo /usr/sbin/modprobe ads7846 &&
sudo udevadm settle --timeout=12 &&
test "$(readlink -f /sys/bus/spi/devices/spi1.1/driver)" = /sys/bus/spi/drivers/ads7846 &&
grep -H -x 'ADS7846 Touchscreen' /sys/class/input/event*/device/name
```

Expect exactly one touchscreen input and one `NanoPi Zero2 header button`.
If the driver fails to bind, inspect the kernel log for `ads7846` and
`spi1.1` before changing anything else. Once bound, use the
[five-target test](../development/clean-images/checks.md) on bus 1 at
500 kHz. In the original test, wait for the corresponding `TARGET`
line before each tap. Count physical taps and both edges of `BTN_TOUCH`
independently.

### Keep the driver available after reboot

Use this step only if loading `ads7846` by name fixed the missing input
and the five-target test passed. Check existing configuration first.
The test installation did not have this file. Create a one-line file
without replacing an existing configuration.

```bash
conf=/etc/modules-load.d/nanopi-xpt2046.conf
if test -L "$conf" || test -e "$conf"; then
    echo "Inspect the existing configuration before proceeding."
    ls -l "$conf"
else
    sudo bash -c 'umask 022; set -o noclobber; printf "ads7846\n" >"$1"' bash "$conf"
fi
```

On the next restart, **before any manual module load**, check the
`spi1.1/driver` link, the input names and the kernel log. Repeat the
[short check](../development/clean-images/checks.md#short-check).
A working input immediately after `modprobe` tests the running kernel.
It takes a new boot to verify the persistent configuration.

For [rollback](#restore-the-original-peripheral-settings), set aside only
the file created in this step after confirming it still contains exactly
the line `ads7846`. Preserve any pre-existing configuration. Changing
the file affects future boots. The device tree is stored separately.

## Measure touch accuracy

The five-target check verifies basic input. For an independent estimate,
keep the panel in the same position and follow the
[two-pass grid procedure](../development/clean-images/checks.md).
Set `BUS=1` and `PY=/usr/bin/python3` in the same test shell. Use a
trusted directory containing both display and touch scripts. Stop any
other display process. Start a separate evdev reader before drawing and
let it run until at least ten seconds after the last release.

1. With the original script, wait for both the yellow cross and the
   corresponding `TARGET` line in the terminal. Tap the center once
   with the stylus. A green cross acknowledges the sample. Repeat only
   when the next `TARGET` line appears. At 500 kHz a frame took about
   2.86 s and an [early tap could overflow the waiting reader’s queue](../reference/validation/friendlyelec-debian-2026-12-14.md#early-taps-during-a-display-transfer).
2. Follow the nine targets in row order, then the same nine in reverse.
   Leave the switch alone during both passes. Record actual taps,
   including any retries. Save A and B in separate files.
3. Compute a linear mapping for each axis from A. Apply those same
   coefficients to B. The per-pass error shown on the second green
   screen uses a fresh fit to B. Use the independent B residuals from
   the terminal for the report. Compare the observed coordinate extrema
   with the driver's advertised ranges before deciding how to handle
   edge taps.

This leaves the system calibration unchanged. Keep the final coordinates
from each press separate from any median-based measurements.

## Check the switch with and without contact

Find the one `NanoPi Zero2 header button` entry under
`/sys/class/input/event*/device/name`. Check that it uses GPIO1_B4
and reports `KEY_PROG1`. Record the current event paths for the
switch and the touchscreen. Keep separate readers running without a
grab while the counter owns the display. On this installation the
operator could use `evtest` from two separate terminals. Select each
input by its current name. Start at least ten seconds before touching
the fixture.

Run the counter in a third terminal from the trusted tools directory.
It loads `button_counter.py` and `test_ili9341.py` from that directory.

```bash
sudo /usr/bin/python3 -Bu button_display.py --bus 1 --speed 500000
```

Wait for the ready message and the zero card. Give the panel time to
finish each partial update.

1. Make three short presses about two seconds apart and one hold of
   about three seconds. Confirm a count of four.
2. Hold a finger anywhere on the panel and repeat those four presses.
   Release the last press before lifting the finger. Expect a yellow
   card with an eight. No stylus aiming is needed in this step.
3. Leave both inputs idle for ten seconds. Stop the counter and the
   readers with Ctrl+C. Compare the eight press and release pairs with
   the eight displayed counts. Check that the last four complete pairs
   fall inside the same `BTN_TOUCH` interval.

Use the [shared SPI test](../development/clean-images/checks.md#mixed-partial-updates)
to check continuous updates separately. A single press during that test
does not replace the two four-press series.

## Restore the original peripheral settings

This procedure assumes a working eMMC boot and Ethernet access. It
tests returning the boot configuration to stock on the installed
Debian release. The OS, accounts and installed packages stay on eMMC.
A failed boot instead requires [independent recovery media](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd).
Do not insert an eFlasher card to recover a single partition.

Get approval for the two changes before starting. Stop the display
and input programs and save their results outside the board. Files
in `/run` disappear on reboot. Keep the eMMC backup and the known
working combined image off the device.

1. Recheck the [boot and partition conditions](#enable-and-check-the-display-on-emmc).
   Confirm that the installed partition matches the working `all.img`.
   Confirm that the proposed stock file matches the original 16 MiB
   backup taken from the same board. Record its full digest.
2. Write the stock copy to the verified resource partition. After
   readback matches, move the dedicated module file created in
   [the autoload step](#keep-the-driver-available-after-reboot) aside
   so it has no `.conf` suffix. Check its contents and ensure the
   destination is unused before moving it. Leave other entries intact.
3. Reboot without a card. Verify a new boot ID, Ethernet SSH, the
   eMMC root and data partitions and the full stock partition contents.
   Expect disabled SPI1, no CS0 display device, no CS1 touchscreen and
   no header button. The two stock ADC inputs should remain. If the
   board differs, stop and investigate before writing again.
4. To return to the tested setup, repeat the GPIO, module and partition
   checks, then reverse the transition from stock to `all.img`. Check
   the complete readback before restoring the saved module file to
   its original name and rebooting.
5. On Ethernet, verify a new boot ID and check the presence of both
   input devices, the CS0 and CS1 drivers and the temperature sensor.
   Do this before using `modprobe`. Run the [short check](../development/clean-images/checks.md#short-check)
   with five stylus taps, a separate finger contact with one button
   press, readable text and the full pattern. Repeat it after a clean
   shutdown and a power-disconnected start with no SD card.

## Check both starts

Use the same sequence after restoring the working image and after
disconnecting and reconnecting power. Leave the installer card out.
Check SSH, the boot source and the driver bindings each time. If the
touchscreen is missing, record the failed autoload before intervening.

1. Start independent readers for the switch and touchscreen. Allow
   ten quiet seconds. Use the five-target check with the stylus only.
   With the original script, wait for `TARGET` in the terminal before
   tapping each yellow cross. The [recorded short checks](../reference/validation/friendlyelec-debian-2026-12-14.md#short-checks-after-reboot-and-cold-start)
   used a test harness that started reading before drawing each target.
2. After five accepted contacts, put the stylus aside. Start the
   [counter](#check-the-switch-with-and-without-contact) and wait for
   zero. Hold a finger anywhere on the panel, press and release the
   switch once, then lift the finger. Confirm one on the screen.
3. Leave both inputs alone for ten seconds. Stop the counter before
   drawing the text and pattern. Use the [display commands](#enable-and-check-the-display-on-emmc)
   to hold each image for inspection. Check every letter of `Привет!`,
   the seven bars, the orange diagonals and the gray checkerboard.
4. Save the two input traces for this boot. Expect six complete touch
   pairs and one switch pair entirely inside the sixth touch. Check
   for repeats, lost events and changes in the SPI error and timeout
   counters. Record the SoC temperature and the operator's observations.
