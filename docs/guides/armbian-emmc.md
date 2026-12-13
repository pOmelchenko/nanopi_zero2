# Boot the NanoPi Zero2 from eMMC

This procedure covers [one RK3528 board and one image](../reference/validation/README.md#armbian-on-emmc).
Start with the [tested Armbian microSD](armbian-spi.md) running Debian 13
Minimal `26.11.0-trunk.137` with Ethernet, SSH, the combined SPI overlay
and the [FPC14 counter](armbian-spi.md#add-the-fpc14-button).

**Installation replaces the entire eMMC partition table and all Ubuntu
partitions.** Stop if you need to preserve the installed OS or cannot
recover it. If the board already boots Armbian from internal storage,
skip to [Check the cardless boot](#check-the-cardless-boot).

## Identify both media

Run as root from the working card. Keep power stable and save the
results privately. Device numbering changes between kernels.

```bash
grep -E '^(BOARD|VERSION)=' /etc/armbian-release
uname -r
findmnt -no SOURCE -T /
findmnt -no SOURCE -T /boot
lsblk -b -o NAME,TYPE,SIZE,PTTYPE,PARTLABEL,FSTYPE,MOUNTPOINTS
swapon --show
for d in /sys/block/mmcblk[0-9]; do
  readlink -f "$d"
  cat "$d/device/type"
  sha256sum "$d/device/cid"
done
grep -E '^(rootdev|rootfstype|fdtfile|user_overlays)=' /boot/armbianEnv.txt
```

On the tested Armbian kernel, the SD controller was `ffc30000.mmc`.
The card supplied both root and a separate boot filesystem. The
`ffbf0000.mmc` controller exposed the 250 GB MMC with the original
[nine Ubuntu partitions](../reference/boot.md). Match the device type,
controller, capacity and saved identity for each medium. Stop on any
ambiguity, active target mount, swap, loop mapping or other holder.
Keep the hardware `boot0` and `boot1` regions read-only throughout.

## Prepare recovery before writing

1. Reboot from the card and confirm independent Ethernet SSH access.
   Record the card's root UUID, boot UUID, overlay list and boot files.
   Confirm the loader files match the working card at the offsets below.
2. Save the original partition map, **both** GPTs, bootloader area,
   partitions 1–8 and the contents of `userdata`. Retain the exact
   offsets and lengths for this eMMC. A copy of `resource` alone cannot
   recover a replaced partition table. See the [backup checks](../reference/validation/README.md#armbian-on-emmc).
3. Keep verified copies on the workstation and recovery card. Check the
   manifests, original partition hashes and compressed streams. Resolve
   filesystem inconsistencies on an isolated snapshot before accepting a
   filesystem copy. Stop on a failed check. Detach all temporary mappings.
4. On this build the installer excludes `/ddbr/*`. Keep the recovery copy
   under that path. Extend the installed exclusions for card-only files.
   Adapt the three extra patterns below to your card. Keep the demo files,
   SSH access and network configuration. Retain the same shell for installation.

```bash
work=$(mktemp -d /run/nanopi-migration.XXXXXXXX)
INSTALL_EXCLUDE="$work/exclude"
cp /usr/lib/armbian-install/exclude.txt "$INSTALL_EXCLUDE"
printf '\n/root/qualification6/\n/etc/nanopi-qualification\n/root/nanopi-button-demo/*.plus-button.dtb\n' >>"$INSTALL_EXCLUDE"
grep -Fx '/ddbr/*' "$INSTALL_EXCLUDE"
mkdir "$work/empty"
rsync -axn --out-format='%n' --exclude-from="$INSTALL_EXCLUDE" / "$work/empty/" >"$work/files"
grep -E '^(ddbr/|root/nanopi-button-demo/|etc/nanopi-qualification|root/qualification6/)' "$work/files"
```

Stop on an error, a missing exclusion or any listed recovery file.
An empty `ddbr/` directory is expected. Review the dry run privately.
The installer copies the separate boot filesystem in another step.

## Install from the card

Stop other writers and any running display client. Check the
[installer and loader hashes](../reference/validation/README.md#armbian-on-emmc).
The standalone `plan` command on this version printed `msdos`. The
`emmc` installation path read the source GPT via
`install_source_table_type`. Its layout reserved 16 MiB for the loader
and allocated the remaining space to one ext4 root containing `/boot`.
Recheck the layout logic if the build, source table or geometry differs.

The following is the **destructive invocation** used after independent
verification. Supply the verified whole eMMC user device as `$EMMC` and
the extended exclusion list as `$INSTALL_EXCLUDE`. Never use a partition,
the card, a hardware boot region or a device number copied from a log.

```text
export INSTALL_EXCLUDE
/usr/bin/armbian-install install --target "$EMMC" --boot emmc --fs ext4 --yes
```

Run in a session that survives SSH loss. Wait for successful completion,
sync and confirm all target mounts have gone away. If interrupted, inspect
the installer log and actual layout from the card before any further write.

## Verify before shutdown

Use the same verified `EMMC` and identify its new, unmounted ext4 partition
as `ROOT_PART`. Run each check in Bash and stop on failure. The byte offsets
below apply to the pinned loader pair on this board.

```bash
(
  set -eu
  : "${EMMC:?identify the eMMC}" "${ROOT_PART:?identify the new root}"
  test "$(lsblk -dnro PKNAME "$ROOT_PART")" = "${EMMC##*/}"
  test -z "$(lsblk -nrpo MOUNTPOINTS "$EMMC")"
  loader=/usr/lib/linux-u-boot-current-nanopi-zero2
  sfdisk --verify "$EMMC"
  parted -s "$EMMC" unit MiB print
  cmp -n "$(stat -c %s "$loader/idbloader.img")" "$EMMC" "$loader/idbloader.img" 32768 0
  cmp -n "$(stat -c %s "$loader/u-boot.itb")" "$EMMC" "$loader/u-boot.itb" 8388608 0
  e2fsck -fn "$ROOT_PART"
  blkid "$ROOT_PART"
)
```

Require GPT, one partition starting at 16 MiB and a UUID distinct from
both card filesystems. Mount the partition read-only with `ro,noload`.
Check that `/etc/fstab` and `/boot/armbianEnv.txt` inside it select the
new root UUID. There must be no separate card dependency for `/boot`.
Check the kernel, initrd, boot script, DTB, both overlays, demo files,
SSH keys and service enablement against the source. Verify the recovery
set and card-only marker are absent.

Check saved boot configurations too. On this installation the three
fallback copies still referenced the card. After verifying the target,
we changed only their `rootdev` on eMMC, compared the other lines with
the originals, unmounted and repeated the read-only checks. Leave the
card files unchanged. Confirm the target is unmounted, sync and power
off. Disconnect power before removing the card.

## Check the cardless boot

Power up with Ethernet connected and the card removed. Reconnect using
the expected SSH host key. Repeat the media checks above. Match the root
UUID in the kernel command line to the installed filesystem. Both mount
queries must resolve to that same eMMC partition.

```bash
findmnt -no SOURCE,FSTYPE -T /
findmnt -no SOURCE,FSTYPE -T /boot
grep -o 'root=[^ ]*' /proc/cmdline
systemctl is-active ssh systemd-networkd
systemctl --failed
readlink -f /sys/bus/spi/devices/spi0.{0,1}/driver
grep -H . /sys/class/input/event*/device/name
grep . /sys/bus/spi/devices/spi0.*/statistics/{errors,timedout}
```

Expect `spidev` on CS0, `ads7846` on CS1, `ADS7846 Touchscreen` and
`NanoPi Zero2 header button`. Use the [manual launch command](armbian-spi.md#add-the-fpc14-button)
with `--bus 0 --speed 500000`. Press once during a stylus contact.
Check the change from mint 0 to coral 1, the key down/up pair and the
SPI counters. For timing evidence, start both input readers before the
action and confirm both recorded it. Check for extra events after release.

## If boot fails

Disconnect power, insert the verified card, power up and verify the source
of both mounts again. Inspect the eMMC read-only. Check the loader offsets,
root UUID and boot files before attempting repairs. For an Ubuntu rollback
use the original disk's verified layout and data set, including both GPTs
and `userdata`. Verify the restored extents, partition hashes and filesystem
before a cardless boot. **Full rollback has not been tested.** The earlier
[resource recovery](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd)
requires the original Ubuntu layout.
