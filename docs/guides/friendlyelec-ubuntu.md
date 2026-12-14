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
