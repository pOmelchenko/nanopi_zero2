# Armbian Ubuntu 26.04 Minimal on NanoPi Zero2

[Board record](../reference/validation/armbian-ubuntu-2026-12-14.md) · [Issue #7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) · [Matrix](../reference/os-matrix.md)

## 1. Boot a clean card

Use the [wiring diagram](../reference/hardware.md) with power disconnected.
Leave FPC24 and GPIO4 offsets 19–21 unused. Connect Ethernet to a DHCP
router before booting.

Use [Resolute Minimal, current 6.18.64, Community 26.11.0-trunk.137](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz).
Confirm the [filename, two digests and size](../reference/validation/armbian-ubuntu-2026-12-14.md#stock-image).
The [catalog](https://armbian.com/boards/nanopi-zero2) can move to a newer
build. Match both the digest and the detached signature to the actual
archive using the [signature and decompression checks](../development/clean-images/card.md).
Leave first-boot files untouched. With either method, compare
exactly 2592079872 bytes after writing. Stop on any mismatch before booting.

- **Native slot, tested in #7.** Start on the previous eMMC system. Save
  `lsblk -b -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS` before and after inserting
  the card. For the new disk, replace `mmcblkN` with its observed name.
  Check `readlink -f /sys/block/mmcblkN` for the SD controller
  (`ffc30000.mmc` here) and `cat /sys/block/mmcblkN/device/type` for `SD`.
  Confirm capacity, mounts and swap. Both `findmnt -T /` and
  `findmnt -T /boot/armbianEnv.txt` must still show eMMC. Only the new,
  idle SD device may be overwritten. With permission to erase that card,
  use a raw image writer with exclusive access. Write from offset zero, flush and invalidate
  cached data, then compare the entire image range against the decompressed
  source. Check for stale partition metadata beyond the image. See the
  [writer and readback record](../reference/validation/armbian-ubuntu-2026-12-14.md#stock-image).
  Reboot with the card in the slot only after successful verification.
- **External reader.** Use the [host procedure](../development/clean-images/card.md#readback)
  if there is no working eMMC system or no suitable writer. The external
  reader path was outside this run.

Verify the device and SSH host key before the
[first login](https://docs.armbian.com/getting-started/first-boot-and-login/).
Set a new root password, create a local sudo user and configure SSH and
Wi-Fi as needed. If the wizard offers a location-based language with a
`null` time zone, decline automatic selection and pick a locale and zone
manually. This precaution comes from the [Debian run](../development/clean-images/armbian-debian.md#first-login-locale).
Do not apply Debian's file repair commands to this image.

Record the [baseline](../development/clean-images/README.md#baseline).
Check `timedatectl`, `readlink -f /etc/localtime`, `locale -a` and
`locale charmap` in a fresh user session. On our board the active time
zone was correct while `/etc/timezone` retained UTC. Verify the actual
local time before making a change. Check Ethernet and Wi-Fi independently.

## 2. Install on eMMC before enabling peripherals

**Installing replaces the whole target system.** Follow the
[write precautions](../development/clean-images/README.md#write-gate).
Keep a verified external backup of anything needed and a known working
boot card. Re-identify both devices by controller, capacity and type.
Check the backing devices of `/` and `/boot/armbianEnv.txt`. They must
both be on SD. The eMMC partitions must be idle and unmounted.

Use the [clean transfer procedure](armbian-emmc.md#clean-transfer) from
the card. The source used separate ext4 root and boot partitions on GPT.
Compare the source bootloader with its installed files. Use the actual
Ubuntu checksums from your verified card for `boot.scr` and `uInitrd`.
Keep the exclusion file under `/run`. Run the dry run and review the
selected files before invoking the [installer](armbian-emmc.md#install-from-the-card)
in `emmc` mode with ext4. The preview may print `msdos`. This build's
installer inherits GPT from the SD in the actual transfer.

[Verify the result](armbian-emmc.md#verify-before-shutdown). Expect one
GPT partition starting at 16 MiB, a new UUID, a matching root in `fstab`
and `armbianEnv.txt`, and boot files on the same filesystem. Check the
bootloader and configuration files by readback. Shut down, disconnect
power, remove the card and start again. On failure, shut down and
[boot the card to inspect eMMC](armbian-emmc.md#if-boot-fails).

## 3. Check the unmodified eMMC installation

Repeat the [baseline](../development/clean-images/README.md#baseline) and
SSH checks. Compare the root UUID to the one read back before shutdown.
Both root and boot files must resolve to the eMMC. Save the original
`/boot/armbianEnv.txt` outside the board before changing it.

From a root Bash shell on the board, inspect the system packages first.

```bash
uname -r
grep -E '^(overlay_prefix|fdtfile|user_overlays)=' /boot/armbianEnv.txt
sha256sum /boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
gpiodetect
gpioinfo -c gpiochip4 0 4 22
gpioinfo -c gpiochip1 12
python3 -V
```

On this build DTC, Python and the GPIO tools were present. Install missing
packages only. Review the simulation before proceeding. Recheck the kernel
and DTB if the proposed transaction changes either.

```bash
deps=(python3-libgpiod python3-pil python3-spidev fonts-dejavu-core spi-tools evtest)
apt-get update
apt-get -s --no-install-recommends install "${deps[@]}"
apt-get --no-install-recommends --no-upgrade --no-remove install "${deps[@]}"
python3 - <<'PY'
import sys, gpiod, PIL, spidev
print(sys.executable, sys.version.split()[0], gpiod.__file__, gpiod.__version__)
if not hasattr(gpiod, "request_lines"):
    raise SystemExit("GPIO v2 bindings required")
PY
```

The stock Ubuntu package provides the v2 API. Keep using the system
interpreter. No Python environment, boot firmware replacement, swap
change or automatic demo startup is needed.

## 4. Bring up one device at a time

These steps apply to the stock configuration in the [record](../reference/validation/armbian-ubuntu-2026-12-14.md#standalone-boot).
Stop if the DTB, controller or pin ownership differs. Boot a known good
card to repair an unbootable configuration. Leave FPC24 disconnected.

Transfer the board tools to the eMMC system. The following host command
uses a new directory. Set `BOARD` to the verified hostname or IP. It
assumes root SSH access and the repository root as the local directory.
With a sudo account, copy to your home directory and use sudo on the board.

```bash
: "${BOARD:?Set BOARD to your verified SSH host}"
ssh "root@$BOARD" 'mkdir -m 700 /root/nanopi7' &&
    scp -r tools "root@$BOARD:/root/nanopi7/"
```

On the board, open Bash as root and run `cd /root/nanopi7`. If the original configuration
already has overlays or the output files exist, inspect them before
following these clean-install steps. Never replace unrelated entries.

```bash
set -euo pipefail
sha256sum -c tools/SHA256SUMS
base=/boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
echo "b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573  $base" | sha256sum -c -
fdtget "$base" /__symbols__ spi1
fdtget "$base" /soc/spi@ff9d0000 status
grep -qx 'CONFIG_ROCKCHIP_THERMAL=y' "/boot/config-$(uname -r)"
for name in rk3528-spidev rk3528-spidev-touch rk3528-fpc14-button rk3528-tsadc; do
    dtc -@ -I dts -O dtb -o "$name.dtbo" "tools/target/overlays/$name.dts"
done
fdtoverlay -i "$base" -o display.dtb rk3528-spidev.dtbo
fdtoverlay -i "$base" -o touch.dtb rk3528-spidev-touch.dtbo
fdtoverlay -i "$base" -o button.dtb rk3528-spidev-touch.dtbo rk3528-fpc14-button.dtbo
fdtoverlay -i "$base" -o combined.dtb rk3528-spidev-touch.dtbo rk3528-fpc14-button.dtbo rk3528-tsadc.dtbo
fdtget combined.dtb /soc/spi@ff9d0000/touchscreen@1 compatible
fdtget combined.dtb /gpio-keys-header/button-user linux,code
fdtget combined.dtb /soc/tsadc@ffad0000 status
```

The expected values are `/soc/spi@ff9d0000`, `disabled`, `ti,tsc2046`,
`148` and `okay`. Confirm that `gpiochip4` belongs to `ffb20000.gpio`
and `gpiochip1` to `ffaf0000.gpio`. Inspect the IRQ, pen sense and
[thermal channel](armbian-temperature.md) before applying changes.

Use `install -d -m 0755 /boot/overlay-user`. At each stage copy the
corresponding compiled files with `install -m 0644 NAME.dtbo /boot/overlay-user/`,
substituting each listed name. Keep a single `user_overlays=` line in
`/boot/armbianEnv.txt`. Replace its value with the complete list for that
stage. Keep the existing root UUID, DTB, overlay prefix and other options.
The display-only and shared SPI overlays both define CS0. Never enable both.
After each edit run `sync`, reboot, verify the boot device again and check
the result before moving on.

| Stage | Value of `user_overlays` | Check after boot |
| --- | --- | --- |
| Display | `rk3528-spidev` | Linux bus 0, only `spi0.0`, bound to `spidev` |
| Touch | `rk3528-spidev-touch` | CS0 remains available, `spi0.1` uses `ads7846`, one `ADS7846 Touchscreen` input |
| Button | `rk3528-spidev-touch rk3528-fpc14-button` | One `NanoPi Zero2 header button`, active low on GPIO1 offset 12, `KEY_PROG1`, 20 ms debounce |
| Temperature | `rk3528-spidev-touch rk3528-fpc14-button rk3528-tsadc` | The enabled `soc-thermal` zone reports temperature in millidegrees Celsius |

Armbian can move `usbstoragequirks` to the end of the file and remove
blank lines at startup. Inspect the diff before changing the next setting.
Compare values as well as file checksums. On this harness use 500 kHz. Return to `/root/nanopi7` after reboot
before running the following checks.

```bash
ls -l /sys/bus/spi/devices/
grep -H . /sys/class/input/event*/device/name
python3 tools/target/test_ili9341.py --bus 0 --speed 500000 --hold
# Stop the first display client with Ctrl+C before starting the next one.
python3 tools/target/test_ili9341.py --bus 0 --speed 500000 --text 'Привет!' --hold
```

After enabling all three overlays, check both drivers, the number of input
devices and the temperature. Repeat this block before and after the mixed
test and after each restart. Save the output on the host. Compare the
error and timeout counters within each boot.

```bash
(
    set -eu
    for cs in 0 1; do
        spi=/sys/bus/spi/devices/spi0.$cs
        driver=$(basename "$(readlink -f "$spi/driver")")
        echo "$spi $driver"
        case "$cs/$driver" in 0/spidev|1/ads7846) ;; *) exit 1 ;; esac
        grep -H . "$spi"/statistics/{errors,timedout}
    done
    for label in 'ADS7846 Touchscreen' 'NanoPi Zero2 header button'; do
        test "$(grep -Flx "$label" /sys/class/input/event*/device/name | wc -l)" -eq 1
    done
    zone=$(grep -Flx soc-thermal /sys/class/thermal/thermal_zone*/type)
    test "$(cat "${zone%/type}/mode")" = enabled
    awk '{printf "soc-thermal %.3f °C\n", $1/1000}' "${zone%/type}/temp"
)
```

Continue with [the input and traffic checks](../development/clean-images/checks.md).
Run the scripts there from `tools/target` with `BUS=0` and `PY=/usr/bin/python3`.
Find both event devices by name after every boot. Leave the counter demo
manual. For the [short check](../development/clean-images/checks.md#short-check)
finish all five targets with the stylus first. When the counter shows zero,
hold a finger anywhere on the panel, press and release the button once,
then lift the finger. Verify one change to 1, UTF-8 output and the table.
Check SPI error and timeout counters and the temperature again.

## 5. Restore the original device configuration and repeat

Keep the bootable card outside the board. Stop all display and input
clients. Compare the active configuration to the off-board backup made
after the first **eMMC** boot. Check that the root UUID is still the
eMMC UUID. Never restore the card's `armbianEnv.txt` onto eMMC.

1. If only the test changes are present, restore the saved eMMC settings.
   If other settings changed, remove only the overlay names added here.
   Preserve any pre-existing entries. Remove a now-empty
   `user_overlays` line only if it was absent originally.
2. Remove only the compiled files installed for this test after confirming
   their digests match your builds. Keep the sources and backups off-board.
   The system packages can remain installed. They do not enable device
   tree nodes by themselves.
3. Run `sync` and reboot with the slot empty. Re-run the baseline commands.
   Compare the boot settings, SPI devices, inputs and thermal zones to the
   first eMMC boot. Check SSH on both networks.
4. To restore the working configuration, validate and install the three
   files for the temperature stage, set that row's single overlay list,
   sync and reboot. Check for duplicate nodes and run the short check.
   Shut down cleanly, disconnect power, start without the SD and run the
   same check once more.

This round trip tests the local hardware settings. An independent replay
of the full installation guide starts from a separate stock image and
is tracked in [#7](https://github.com/pOmelchenko/nanopi_zero2/issues/7).
