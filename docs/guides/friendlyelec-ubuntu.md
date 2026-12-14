# FriendlyElec Ubuntu 24.04 Core on NanoPi Zero2

[Issue #29](https://github.com/pOmelchenko/nanopi_zero2/issues/29) · [Test record](../reference/validation/friendlyelec-ubuntu-2026-12-14.md) · [OS matrix](../reference/os-matrix.md)

## Choose the right card

The [qualification procedure](../development/clean-images/README.md)
starts with a bootable system on microSD. Installation on eMMC uses
a second image with its own Ubuntu payload. The installer does not
copy the first system's accounts, SSH keys, network or peripherals.
When installing without testing the SD release, start with the
[installation checks](../development/clean-images/README.md#write-gate).

| Goal | Contents of the microSD slot at power-on |
| --- | --- |
| Test Ubuntu on the card | `rk3528-sd-ubuntu-noble-core-6.1-arm64-20260914.img.gz` written as a raw disk image |
| Replace the system on eMMC | `rk3528-eflasher-ubuntu-noble-core-6.1-arm64-20260914.img.gz` written as a raw disk image |
| Use the installed OS | Empty |

**A card with eFlasher can erase eMMC automatically at startup.**
Label it, keep it away from the boot slot and never use it for an
ordinary restart. If reusing a previous installer card, rewrite it
in a separate reader or in the running board after verifying its
current boot source. Do not boot from the old installer.

## Boot the working SD

1. Download the [stock SD image and matching checksum list](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#stock-inputs).
   Compare the compressed SHA-256, check the decompressed byte count
   and digest and [verify the full write](../development/clean-images/card.md#readback).
   Keep the image unmodified through first boot.
2. Connect Ethernet to the router. Boot the verified working card.
   Locate the board in the router's DHCP table and check the host key
   against a trusted source. Use an isolated, trusted network for the
   first login. A key distributed in a stock image may be shared across
   boards. See [FriendlyElec's login instructions](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2).
3. Change the default password interactively. If using SSH keys, install
   only the public key for the intended account. Keep the session open
   until another session succeeds. Leave Wi-Fi, packages and the device
   tree unchanged for this baseline.
4. Save the [baseline](../development/clean-images/README.md#baseline)
   and [check the backing partitions](../development/clean-images/eflasher.md).
   On an OverlayFS root, match the boot arguments and active ext4
   instances to the card controller. Save the results off the card.
   Verify the eMMC is idle before ending this stage.
5. Shut down the working SD system before removing its boot medium.
   Wait for shutdown, disconnect power and remove the card. With one
   card and no external writer, start the previous eMMC system first.
   Check its boot source and insert the card only after startup.

### Reuse one microSD safely

On this run the board itself was the card writer. Each system must
run from a different device than the one about to be written.

| Running system | Card in slot | Next action |
| --- | --- | --- |
| Previous eMMC OS | Previous installer inserted after boot | Write and verify the working Noble SD, then reboot |
| Noble SD | Working SD, now the boot device | Save results, shut down, disconnect power and remove the card |
| Previous eMMC OS again | Empty at startup | Verify the eMMC boot, then insert the working SD |
| Previous eMMC OS | Working SD, now unused | Write and verify eFlasher, then stop before rebooting |
| eFlasher after an approved restart | Installer card | Keep power and card in place until completion is confirmed |

The return to the previous eMMC system provides a running card writer.
The account and password at this point belong to the previous OS.
For a separate USB reader, leave the board off while changing the
card image on the host.

Check free space on the machine that will write the card. The
[20260914 archives](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#stock-inputs)
together take 1.68 GiB. Extracting both to disk would require another
21.0 GiB. A writer that streams gzip can keep the compressed files
on the host and verify the full decompressed bytes on the card.
On the board, check `df -h /tmp /var/tmp` before staging a copy. Our
installer archive fit in `/var/tmp` on eMMC. The memory-backed
`/tmp` had less than the required 1,058,364,638 bytes free. Retain the
recovery files off the board.

On this release, run the following checks before each change of medium.
They also work on the minimal Ubuntu SD without `sfdisk`.

```bash
tr ' ' '\n' </proc/cmdline | grep -E '^(storagemedia|root)='
findmnt -no SOURCE,FSTYPE,OPTIONS -T /
ls -1 /sys/fs/ext4
lsblk -bo NAME,TYPE,SIZE,PARTLABEL,MOUNTPOINTS
for device in /sys/block/mmcblk[0-9]; do
    test -r "$device/device/type" || continue
    readlink -f "$device"
    cat "$device/device/type"
done
cat /proc/swaps
```

The [SD boot](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#stock-sd-boot)
selected SD p8 and used p9 for writable data. When back on eMMC,
look for `storagemedia=emmc` and the two active ext4 filesystems on
the MMC controller. Before writing the SD, check its type, controller,
capacity and identity. Stop if it holds any active filesystem, swap
or dependent block device. Both media can have a `resource` partition.

## Install Ubuntu on eMMC

Do not start this step while the only copy of required data or the
only recovery method depends on the media being replaced. Confirm the
[write checks](../development/clean-images/README.md#write-gate)
and get approval for the specific eMMC. With one card, keep the SD
archive, checksums and backups on a separate machine with a reader.

1. Write the [separate eFlasher image](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#installer-image-on-the-host)
   to the approved card. Verify every written byte against the raw
   stream. Check the installer selection before booting. On the
   20260914 release the single selected system should be
   `ubuntu-noble-core-arm64`. Stop on any unexpected selection.
2. Follow the [vendor installer procedure](../development/clean-images/eflasher.md).
   The SYS LED can flash slowly both before and after the write.
   Confirm the full slow, fast, slow sequence or verify the installer
   state and successful write log before ejecting the card. Do not
   interrupt a write. A disappearing SSH connection does not establish
   that the installation finished.
3. For the verified `autoRebootWhenSDBeEjected=true` setting, remove
   the card only after completion and allow automatic reboot. Keep the
   slot empty. Follow [the standalone checks](#confirm-a-standalone-ubuntu-boot)
   for the first login, the [stock baseline](../development/clean-images/README.md#baseline)
   and one cold start before changing the hardware configuration.

### Verify the installer selection

The Debian and Ubuntu installer environments can look identical.
Check the **card's exFAT volume** after the full raw comparison.
The [two releases](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#preparing-the-installer-card)
differed only in this partition. On the host, use a read-only view
of the verified installer volume. If the running kernel still shows
the old partition map, do not trust a stale partition number. Read
the new GPT directly or inspect the verified card in a separate
reader with the board powered down.

| Check on the 20260914 card | Expected value |
| --- | --- |
| `eflasher.conf` | `autoStart=ubuntu-noble-core-arm64`, `autoExit=false`, `autoRebootWhenSDBeEjected=true` |
| `ubuntu-noble-core-arm64/info.conf` | `require-board=rk3528`, `os-id=ubuntu-noble-core-arm64`, `version=20260914` |
| `ubuntu-noble-core-arm64/parameter.txt` | GPT, rootfs from sector `0x46000`, size `0x460000` sectors, growing userdata from `0x4a6000` |

Stop if the card selects a different OS, the release is unexpected
or the target is unclear. With this configuration, the **next boot**
from the card starts installation. Keep the current system running
until ready to replace it. If postponing installation, safely eject
the idle installer from the running system before shutting down.

### Check the installer before ejecting the card

During the approved installation, use the [remote status checks](friendlyelec-debian.md#check-eflasher-remotely)
if the LED sequence is unclear. Confirm this board, eMMC capacity and
the **Ubuntu** selection. Keep the card and power connected until
the write completes. Follow the [vendor's ejection procedure](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2#Flash_Official_OS_to_eMMC)
only after successful completion. The new system starts on ejection.
Leave the installer out of the slot.

## Confirm a standalone Ubuntu boot

Keep the installer out of the slot. Find the new DHCP lease and
verify the SSH server key again. A key shared with the working SD
does not identify the physical board. Confirm the model and the
eMMC controller yourself. Sign in, change the factory password
with `passwd` and authorize your own public key. Verify a second
session before disconnecting. Use the existing Ethernet connection
through the first power cycle.

Run the [storage checks](#reuse-one-microsd-safely) again and save
the following observations from a normal SSH session.

```bash
uname -rv
cat /etc/os-release
tr -d '\0' </proc/device-tree/model
echo
cat /proc/sys/kernel/random/boot_id
lsblk -bo NAME,TYPE,SIZE,PARTLABEL,MOUNTPOINTS
ls -1 /sys/fs/ext4
findmnt -no FSTYPE,OPTIONS -T /
tr -d '\0' </proc/device-tree/spi@ff9d0000/status
echo
ls -1 /sys/bus/spi/devices/
ls -l /dev/gpiochip*
grep -H . /sys/class/input/event*/device/name
grep -H . /sys/class/thermal/thermal_zone*/{type,temp}
cat /proc/swaps
```

For the [tested image](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#first-standalone-boot),
look for `storagemedia=emmc`, root on p8 and active ext4 on p8
and p9 of the same MMC. The SD device should be absent. The writable
layer can appear as `upperdir=/data/root` even when `/data` is hidden
from the login session. Record the boot ID privately, shut down with
`sudo poweroff` and wait for the board to stop. Disconnect power
for ten seconds. Restore power with the slot empty. Check for a new
boot ID, the same storage layout and working SSH. Do this before
changing packages or boot resources.

## Save the original resource

Before changing SPI1, identify the single partition labelled
`resource` on the confirmed eMMC. The 20260914 installation used
p4 starting at sector 40,960 with 32,768 sectors of 512 bytes.
Check those values, the controller, device type and available
space. Stop on any mismatch. The path below is specific to the
[tested layout](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#original-emmc-resource).

In the board's SSH session, after confirming the eMMC boot and
absence of microSD, save a private copy.

```bash
(
    set -eu
    umask 077
    p=/dev/mmcblk2p4
    test ! -b /dev/mmcblk0
    grep -qw 'storagemedia=emmc' /proc/cmdline
    grep -qw 'root=/dev/mmcblk2p8' /proc/cmdline
    test "$(cat /sys/block/mmcblk2/device/type)" = MMC
    readlink -f /sys/block/mmcblk2 | grep -q /ffbf0000.mmc/
    test "$(lsblk -nrpo NAME,PARTLABEL | awk '$2=="resource" {print $1}')" = "$p"
    test "$(cat /sys/block/mmcblk2/mmcblk2p4/start)" = 40960
    test "$(sudo blockdev --getsize64 "$p")" = 16777216
    test -z "$(lsblk -dnro MOUNTPOINT "$p")"
    dir=$(mktemp -d)
    sudo dd if="$p" bs=1M count=16 iflag=fullblock status=none >"$dir/stock.img"
    test "$(stat -c %s "$dir/stock.img")" = 16777216
    sudo cmp "$p" "$dir/stock.img"
    sha256sum "$dir/stock.img"
)
```

Copy the reported file to a separate host with `scp` and compare
its length and SHA-256 there. On a Mac use `shasum -a 256`.
Keep the verified original off the board and preserve the bootable
SD archive for [recovery](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd).
The old factory resource contains only 40 entries. The tested
release has 45, even though its Zero2 DTB matches the earlier one.

## Install the Python runtime

This release supplies Python 3.12. We used the
[Ubuntu virtual environment](ubuntu-spi.md#установить-runtime)
and a prebuilt arm64 wheel. The [measured package versions](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#runtime-on-emmc)
refer to the test date. Check available disk space and the proposed
package changes on your system. For this run we used the regular
Noble archives without enabling proposed updates. The following
example keeps the package source selection local to these commands.

```bash
sudo bash -eu <<'APT'
tmp=$(mktemp -d /var/tmp/zero2-apt.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
chmod 0755 "$tmp"
mkdir -p "$tmp/lists/partial"
for suite in noble noble-updates noble-security; do
    echo "deb [arch=arm64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://ports.ubuntu.com/ubuntu-ports $suite main universe"
done >"$tmp/noble.list"
opts=(-o "Dir::Etc::sourcelist=$tmp/noble.list"
      -o Dir::Etc::sourceparts=-
      -o "Dir::State::lists=$tmp/lists"
      -o Dir::Cache::pkgcache= -o Dir::Cache::srcpkgcache=
      -o Acquire::Languages=none -o APT::Update::Error-Mode=any)
apt-get "${opts[@]}" update
apt-get "${opts[@]}" install --no-install-recommends --no-remove \
    python3-venv python3-pil python3-spidev fonts-dejavu-core </dev/tty
APT
```

For offline GPIO installation, download the
[Linux aarch64 CPython 3.12 wheel](https://pypi.org/project/gpiod/2.2.1/#files)
to the host. Compare its SHA-256 with the package index. Transfer
it to a private directory on the board. In that directory on a
fresh installation, run the following in Bash.

```bash
(
    set -eu
    wheel=gpiod-2.2.1-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl
    test "$(dpkg --print-architecture)" = arm64
    python3 -c 'import sys; assert sys.version_info[:2] == (3, 12)'
    echo "71700d4d2eb7d3b573a01ea7a05a676538fa19d2cf1eab9e4f1f56feceda2754  $wheel" | sha256sum -c
    test ! -e /opt/ili9341
    sudo python3 -m venv --system-site-packages /opt/ili9341
    sudo /opt/ili9341/bin/python -m pip --isolated install \
        --no-index --no-deps --no-cache-dir "./$wheel"
    /opt/ili9341/bin/python -c \
        'from gpiod.line import Direction, Value; import spidev, gpiod, PIL; print(gpiod.__version__)'
)
```

If the environment already exists, inspect it before reusing it.
This wheel path avoids compiling the GPIO bindings on the board.

## Enable the attached hardware

The two Armbian runs used separate overlay files. On this
FriendlyElec boot path the bootloader takes the Zero2 device tree
from the shared `resource` partition. To add a switch, preserve
the SPI settings in the same DTB and repack the partition. Save
a verified checkpoint after SPI so the switch can be undone alone.
See the [maintenance comparison](../reference/os-matrix.md).

### Stage 1. Display and touch together

1. Check the [wiring](../reference/hardware.md), use stable power
   and keep the installer card out. Confirm recovery access and
   approval for this specific 16 MiB partition. Check the GPIO
   bank labels and that lines 0, 4 and 22 in GPIO4 and line 12
   in GPIO1 are free before assigning them.
2. Follow the [offline build](friendlyelec-debian.md#compare-the-device-tree-offline)
   with `STOCK` pointing to this Ubuntu backup. The tested Ubuntu
   and Debian releases share this specific 45-entry resource.
   Verify the base DTB against the pinned source before using
   any changes. Verify the other 44 files in every repack.
   Stop if these conditions differ. For a build on the board see
   the [native Ubuntu method](ubuntu-spi.md#choose-the-installation-mode-before-writing).
   Select `--touch` from the start for this wiring.
3. For the offline route, use `spi1-touch.img` first. Compare
   its full hash with the [recorded result](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#display-and-touch-on-emmc).
   Confirm that the installed partition still equals the stock
   file. Recheck that it has no mounts, swap or holders. Use the
   [partition write and readback procedure](resource-image.md)
   with these verified inputs. Its example uses an older factory
   image and hash. Substitute the newly verified `spi1-touch.img`
   for the example image and stop before its reboot command.
   Keep the existing kernel. Flush the write and block cache, then
   compare **all 16 MiB**. Stop on any mismatch.
4. Check for the supplied `ads7846.ko` and any existing module
   policy. On a clean system with no conflicting file, follow the
   [module loading steps](friendlyelec-debian.md#keep-the-driver-available-after-reboot)
   to load `ads7846` at boot. Reboot and confirm a new boot ID,
   the expected eMMC and the device names below.

```bash
readlink -f /sys/bus/spi/devices/spi1.0/driver
readlink -f /sys/bus/spi/devices/spi1.1/driver
ls -l /dev/spidev1.0
grep -H . /sys/class/input/event*/device/name
systemctl is-active systemd-modules-load.service
```

Look for `spidev` on CS0, `ads7846` on CS1 and one
`ADS7846 Touchscreen`. At this stage the header switch should be
absent. In a trusted copy of [tools/target](../../tools/target),
use `BUS=1` and `PY=/opt/ili9341/bin/python` for the
[display and touch tests](../development/clean-images/checks.md).
The regular account needed interactive sudo for the display. Start
one program at a time in the trusted tools directory. Run each
display line separately and press Ctrl+C after inspecting the image.

```bash
PY=/opt/ili9341/bin/python
BUS=1
sudo "$PY" -B test_ili9341.py --bus "$BUS" --device 0 --speed 500000 --hold
sudo "$PY" -B test_ili9341.py --bus "$BUS" --device 0 --speed 500000 --hold --text 'Привет!'
```

Check the seven bars, orange diagonals and even grey grid, then the
Cyrillic text. Release the display before starting the touch test.
In the same shell, use a new directory for the coordinates.

```bash
run=$(mktemp -d) || exit 1
sudo "$PY" -B test_xpt2046.py --bus "$BUS" --device 0 --speed 500000 \
    --timeout 120 --output "$run/five.json"
```

Tap and release each yellow target once with the stylus. Confirm
`EVDEV TOUCH OK` and five event pairs before the optional two-pass
grid. Save the full SPI-enabled partition and match it with
`spi1-touch.img` before proceeding.

#### Reproduce the partial grid updates

The [independent grid measurement](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#display-traffic-for-the-grid)
used a local harness with the existing display and evdev APIs.
The stock command still redraws complete frames. To reproduce the
measured update sequence on the same display, keep SPI at 500 kHz.

1. Initialize the panel once and send a blank 240 × 320 background.
   Run the independent event reader throughout. Use the same coordinates
   and A/B fit as the [grid procedure](../development/clean-images/checks.md).
2. Before each target use `show_region` to update a 150 × 31 badge at
   (45, 72). Clip a 51 × 51 patch centred at the target to the display.
3. Clear stale events on the capture descriptor. Start `capture_touch`
   on a worker and wait until it is listening before sending the
   yellow patch. Keep the independent reader on a separate descriptor.
4. After the release, save the last coordinates, turn the patch
   green for 350 ms, then erase only the patch. Pause one extra
   second before reversing the order. The first target of B is at
   the same position as the last one of A.
5. Send the final full frame after all 18 samples. Compare the
   physical contacts, independent event pairs and saved samples.
   Report any readings outside the advertised axis ranges.

### Stage 2. Add the header switch

Use the [normally open switch wiring](ubuntu-gpio-button.md#connect-the-switch).
On this assembly FPC14 connects GPIO1_B4 to ground on FPC16 when
pressed. Make wiring changes only with the power disconnected.

1. Check that the SPI-enabled resource still matches the saved
   intermediate image and that GPIO1 line 12 is free. Preserve both
   chip selects. The [offline build](friendlyelec-debian.md#compare-the-device-tree-offline)
   appends the button fragment to the display and touch DTS to make
   `all.img`. Confirm that all 44 other files match and compare the
   [expected hash](../reference/validation/friendlyelec-ubuntu-2026-12-14.md#button-on-emmc).
2. Repeat the same eMMC identification, recovery checks, authorized
   partition write and full readback. The source is now the working
   SPI checkpoint. The destination file is `all.img`. Preserve the
   touchscreen module setting and reboot only after a successful
   comparison.
3. Recheck both SPI drivers and the two input names. Event numbers
   can change during this step. The header switch emits
   `KEY_PROG1` (148). Run the [manual counter](ubuntu-gpio-button.md#color-counter-demo)
   on SPI1 at 500 kHz using the same interpreter as the display.
   The demo stays manual.

```bash
grep -H . /sys/class/input/event*/device/name
sudo /opt/ili9341/bin/python -B button_display.py --bus 1 --speed 500000
```

Check three presses and one hold, then repeat with a finger on
the screen. Use an independent event reader to compare the eight
presses and releases with the counter. Assess simultaneous traffic
for five minutes using the [shared protocol](../development/clean-images/checks.md).
Log the size and frequency of display updates, the contacts, errors
and timeouts on both devices, and temperature. On this release
`soc-thermal` was present from the first SD boot without changes.

### Restore the hardware configuration

Keep the original file, the SPI checkpoint and the final image on
a separate host. The following actions have different scopes.

| Desired state | Resource image | Touchscreen module setting |
| --- | --- | --- |
| Display and touch without the switch | Verified SPI checkpoint | Keep the load setting |
| Original hardware configuration | Backup taken before any peripheral changes | Restore the previous module policy |
| Display, touch and switch | Verified combined image | Restore the tested load setting |

For every transition verify the active source bytes first, then
recheck the target partition, write the selected image, flush and
compare all 16 MiB. If the readback fails, stop before rebooting.
Use the known-good copy and the [ordinary SD recovery procedure](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd)
if needed. Leave eFlasher out. For the original configuration,
remove only the module setting created by this procedure. Preserve
any pre-existing configuration. Check SSH and the expected SPI and
input devices after each reboot. Returning the boot configuration
keeps installed packages, accounts and user data.

### Repeat the short checks

After a normal reboot and again after a power cycle without the card,
verify the eMMC boot, SSH, thermal zone, SPI drivers and both input
names. Use the same five stylus targets. Set the stylus aside, start
the counter at zero, hold a finger anywhere on the panel and press
and release the switch once. Lift the finger. Confirm one count,
six contact pairs and one switch pair entirely inside the final
contact. Leave a quiet interval and inspect the Cyrillic text and
the full test pattern. The power cycle needs a clean shutdown and
ten seconds with power removed.
