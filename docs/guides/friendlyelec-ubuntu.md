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
   card out for the remaining checks. Locate the board again and
   complete first login on the independently installed Ubuntu.
4. Save the [stock baseline](../development/clean-images/README.md#baseline).
   Identify both root and writable data on eMMC. Check Ethernet SSH,
   the actual kernel and the device tree. Look for an unexpected SD
   device or a second `resource` label. Stop if the boot source is
   ambiguous.
5. Before installing packages or changing hardware support, shut down
   Ubuntu cleanly. After the board stops, disconnect power, wait ten
   seconds and reconnect with the slot empty. Reconfirm the boot
   source, a new boot ID, SSH and the stock devices. Record this
   cold start separately from the automatic reboot on card removal.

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
