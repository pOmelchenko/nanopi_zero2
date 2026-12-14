# FriendlyElec Ubuntu 24.04 Core on NanoPi Zero2 · 2026-12-14

[Issue #29](https://github.com/pOmelchenko/nanopi_zero2/issues/29) · [Guide](../../guides/friendlyelec-ubuntu.md) · [Procedure](../../development/clean-images/friendlyelec-ubuntu.md) · [OS matrix](../os-matrix.md)

## Scope

This record covers the two stock Noble Core images for RK3528 from
the [Zero2 catalog](https://download.friendlyelec.com/NanoPiZero2).
The working SD boots a separate system. The eFlasher card installs its
own payload. The [factory Ubuntu checks](README.md) on 24.04.3 with
Linux `6.1.141 #27` provide a comparison. The custom installer in
[#8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) and the
[direct USB route](../../development/clean-images/usb.md) have separate
acceptance criteria.

## Stock inputs

Both archives belong to the 20260914 release. We fetched the two
checksum lists separately from the official share. The
[mirror](https://appgobox.com/software/friendlyelec-nanopi-neo3-plus-nanopi-r28s-nanopi-zero2-official)
served the archive data over HTTPS. The table gives the published
digests for the compressed files.

| Archive and manifest | Bytes | SHA-256 |
| --- | ---: | --- |
| [rk3528-sd-ubuntu-noble-core-6.1-arm64-20260914.img.gz](https://drive.google.com/file/d/1wMSi8QOEdIQ4oNlXIIByJIyamhOBXbqt/view) · [SD manifest](https://drive.google.com/file/d/1v3v4z5VrcJGo19oBeqD77MBn9NsIbqMV/view) | 744628363 | `04df9e13f6323d85cc9026cec496c0035f5b1d936effda426001626bcc3f483d` |
| [rk3528-eflasher-ubuntu-noble-core-6.1-arm64-20260914.img.gz](https://drive.google.com/file/d/1edCvQYx9ANmG6q84IzfYbA6SeS8BUzOl/view) · [eFlasher manifest](https://drive.google.com/file/d/16kkW6iyBFHTXbySU4F62BiPdDgG9HP39/view) | 1058364638 | `cea2c20e1f30f88950c1bfebed02ab522e79707ae36d1cb1e8e76e34f40d1327` |

## Starting system and recovery materials

The board was running [FriendlyElec Debian 13](friendlyelec-debian-2026-12-14.md)
from 250139901952-byte eMMC on `ffbf0000.mmc`. Ethernet was up and
the SD slot was empty. Both the header button and ADS7846 input
devices were registered. The MMC boot argument selected eMMC, the
root argument selected p8, and ext4 was active on p8 and p9. SSH
used the regular account. Administrative actions required interactive
`sudo`.

Before reusing the only card we rechecked the two Debian archive
digests, the saved original Debian `resource` image and the
[factory Ubuntu recovery set](README.md#backup-and-installation-checks)
on the host. The manifest, loader area, first eight partition hashes,
both GPTs, boot area sizes and compressed userdata stream passed.
A recovery boot would require writing the working SD image again
from a separate host. The factory recovery set does not include the
current Debian settings.

## Working SD image

The 744628363-byte archive matched the SD manifest. We decompressed
it on the host without modifying the image. The stream was 7799999488
bytes with SHA-256
`14d48e31faa4eb115048563e94be3a71cb85f71117f52c4155da9edc690181c2`.
Both GPT headers and entry arrays passed CRC checks, the partition
extents were disjoint and both p8 and p9 had ext4 signatures. The
rootfs in the file began at 140 MiB and measured 2240 MiB.

We compared the boot resources before using any previous build.
For each resource table we checked non-overlapping extents and
embedded hashes and extracted the Zero2 entry `rk3528-nanopi-rev01.dtb`.

| Source | Files | SHA-256 of the entire 16 MiB partition |
| --- | ---: | --- |
| Factory Ubuntu from the [recovery run](README.md#resource-recovery-from-microsd) | 40 | `553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297` |
| Noble SD, 20260914 | 45 | `3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64` |

Both DTBs had SHA-256
`26710bd01468a335202e4d5029ae0d3c41eb320ca766f2c9d9d60d9a06e18749`.
The Noble SD partition also matched the original [Trixie eMMC partition](friendlyelec-debian-2026-12-14.md#offline-dtb-comparison)
byte for byte. Reuse the DTS comparison only after checking the actual
installed partition. Restoring an old factory image would discard
other entries.

We transferred the verified archive to a private directory on the
running Debian system's memory-backed `/tmp` and checked SHA-256 again.
The SD image had no injected keys, network or first-boot settings.

### Offline build comparison

The new table adds five entries and changes three of the 40 original
files. The Zero2 DTB stayed identical. We ran the [offline build and
repack commands](../../guides/friendlyelec-debian.md#compare-the-device-tree-offline)
on the host using the Noble SD copy, the [pinned kernel source](https://github.com/friendlyarm/kernel-rockchip/tree/221af17f44d3b513b53b694d5b41614e53c5ab1b)
and the [checked patch inputs](../../../tools/SHA256SUMS).
The base tree matched the extracted DTB byte for byte. Both patches
applied independently to the original source. The switch variant
extended the combined SPI and touch tree.

| Host build from the SD file | SHA-256 after padding to 16 MiB |
| --- | --- |
| Display only | `b2d711957129bc438ddd0278d6ec60b5f96af822de652ffc5198be254e3b429c` |
| Display and touch | `0b3b85adc7c8636dd2782036cd82b4deb12708d5395c66fcd4e783fcf689c836` |
| Display, touch and switch | `32ff31a7dc00873c2920ce14d85a75aa3b9282b43174ba3a7a5107adfe2a540d` |

Both the vendor unpacker and a separate resource table reader
confirmed that every variant preserved all 44 other files. This
comparison wrote only host files. The working card uses the original
image. Hardware tests require a separate check of the installed
eMMC partition.

## Installer image on the host

The compressed eFlasher file matched its own official manifest.
The 14744999936-byte stream had SHA-256
`e976c33129031d7370d32e10b8ac956d2cf8008a21592e01ddee056e31d67e8d`.
We checked both GPTs, the extent of the exFAT data volume and the
Noble payload directory. The working SD has userdata at p9. On this
installer card the exFAT volume is p1.

The card contained one selected system with 12 payload files.
The release information named `ubuntu-noble-core-arm64`, version
`20260914`. Its `eflasher.conf` contained the following settings.

```ini
autoStart=ubuntu-noble-core-arm64
autoExit=false
autoRebootWhenSDBeEjected=true
```

With sparse holes expanded as zeroes, the payload's 2348810240-byte
rootfs matched the unmodified working SD rootfs. The kernel, boot and
resource files also matched their SD partitions after padding.
The initial 209715200-byte userdata image differed from the SD
userdata partition. This explains why account and network setup
on the running SD does not transfer with this installer. The checks
above concern downloaded files only.

## SD write and readback

After the operator inserted the previous Trixie installer card into
the running eMMC system, we identified the approved 31268536320-byte
SD by controller, device type, capacity, identifier digest and previous
layout. It was on `ffc30000.mmc`, with no mounts, swaps or holders.
The previous installer had its resource partition at p5 and the exFAT
volume at p1.

The operator started a temporary systemd job with interactive sudo.
A Python 3 writer rechecked the board and both media, the compressed
digest, raw digest and both GPTs, then opened the SD exclusively.
It invalidated stale alternate GPT locations, wrote the decompressed
image in 4 MiB blocks, called `fsync`, flushed the block buffer cache
and compared every block against a second decompression.

The write loop took 378.71 s. The readback took 154.18 s.
All 7799999488 bytes matched. We checked the recorded raw digest again
and used a read-only loop device with `debugfs` to identify Ubuntu
24.04.3 LTS and the `pi` login in the newly written rootfs. The loop
device was detached before reboot.

## Stock SD boot

The Ethernet address changed after the automatic restart. The SSH
host key matched the public key read offline from the verified card.
That match identifies the image key, which can be shared by multiple
boards. The router identified the test board. SSH as `pi` accepted
the operator's public key. We did not need to install it a second
time.

| Check before peripheral setup | Observed on this card |
| --- | --- |
| OS and kernel | Ubuntu 24.04.3 LTS, Linux `6.1.141 #61`, 2026-09-14. The earlier factory system used build #27. |
| Model and compatibility | FriendlyElec NanoPi Zero2, `friendlyelec,nanopi-zero2`, `rockchip,rk3528a` |
| Boot source | Both storage arguments selected SD. The root argument selected `mmcblk0p8` on `ffc30000.mmc`. |
| Root and data | OverlayFS with lower `/root`, upper `/data/root` and work `/data/work`. The two active ext4 instances were SD p8 (2348810240 bytes) and p9 (28772908544 bytes after expansion). |
| Boot resources | SD p4 was 16 MiB. The eMMC on `ffbf0000.mmc` also had a partition named `resource` and no mounted partitions. |
| Network and services | Ethernet at 1000 Mbit/s full duplex. Wi-Fi interfaces down. SSH and NetworkManager active. No failed systemd units. |
| SPI and inputs | `spi1` resolved to the disabled `/spi@ff9d0000`. No spidev device. The spidev driver was registered and `ads7846.ko` was present. Inputs were `adc-keys` and `adc2-keys`. |
| GPIO | Five chips. GPIO1 at `ffaf0000` and GPIO4 at `ffb20000`. |
| Monitoring | Rockchip thermal driver present, `soc-thermal` 41.556 °C, no active swap, swappiness 60. |
| Userspace | Python 3.12.3, DejaVu Core present. No gpiod tools or Python binding, Pillow, Python spidev, device-tree-compiler, evtest, spi-tools or sfdisk. |

We left the card's packages and peripheral settings unchanged. The
read-only inspection used the running kernel and sysfs to distinguish
the two MMC devices. Selecting the first partition labelled `resource`
would have been ambiguous with both media inserted.

### SD checks before shutdown

From the running Ubuntu system we matched the SD and eMMC identities,
verified the SD controller and checked p1 through p7 by full length
and SHA-256. U-Boot, dtbo, resource, kernel, boot and recovery still
matched the corresponding partitions of the image. The 4 MiB `misc`
partition, originally all zeroes, now had SHA-256
`2efd8c7a656603857f2d7fdd4b379bd2ac4b257efba71692930c056c21b7c055`.
We checked again after shutdown, before changing the card contents.
The digest was the same. There were 170 nonzero bytes, all in sector
4 of the partition, counting from zero. All bytes had matched the
image before first boot. We did not identify which component wrote
the data.

The minimal installation provided `lsblk` and `blockdev`. We used
those tools in the privileged check without adding the missing
`sfdisk` package.

## Preparing the installer card

After shutdown we started the board with an empty slot. Ethernet
SSH confirmed the previous Debian system, the same 250139901952-byte
MMC and the active p8 and p9 on that device. The operator then inserted
the original 31268536320-byte SD and approved replacing its contents
with the Ubuntu installer. We confirmed the SD identity, controller,
previous layout, access mode and absence of mounts, swaps and holders.

The installer archive was larger than the available space in the
memory-backed `/tmp`. We staged it in a private temporary directory
under `/var/tmp` in Debian. The operator used the Debian account for
interactive sudo. The card job rechecked the compressed and raw
digests, both GPTs, the current boot ID and both physical devices.
It opened the SD exclusively and checked the former Ubuntu SD
partition signatures before writing.

The installer card and the [Debian installer](friendlyelec-debian-2026-12-14.md#installer-inspection)
had the same partition layout. Full partition SHA-256 digests matched
across the two installer images for U-Boot, misc, dtbo, resource,
kernel, boot, recovery and rootfs. Only userdata differed. This check
concerns the **installer environment**. The OS selected for eMMC must
be checked in the exFAT volume, including `eflasher.conf` and the
selected directory's `info.conf`.

The writer streamed the archive onto the card in 708.31 seconds,
flushed the device and invalidated the block cache. It then read
all 14,744,999,936 written bytes in 288.90 seconds and compared each
chunk with a fresh decompression. The card matched byte for byte
with SHA-256
`e976c33129031d7370d32e10b8ac956d2cf8008a21592e01ddee056e31d67e8d`.
The previous backup GPT at the physical end of the card was clear.

We read the exFAT directory directly from the card. The sole
installation choice was `ubuntu-noble-core-arm64` for `rk3528`,
version `20260914`. All 12 file names and sizes matched. The
digests of `info.conf`, `parameter.txt` and `resource.img` also
matched the host inspection. The controls were
`autoStart=ubuntu-noble-core-arm64`, `autoExit=false` and
`autoRebootWhenSDBeEjected=true`.

The card job exited successfully without rebooting. We confirmed the
same Debian boot, no mounts, swap or holders on the SD and removed
the two verified staging files from Debian. **At this checkpoint
only the installer card was ready.** Booting it initiates a separate
destructive installation on eMMC.

## Installation and readback

After the operator approved replacing Debian, we checked the
unchanged boot, SD and eMMC identities, the completed job log and
the installer selection again. The operator authorized the restart
using interactive sudo. The SSH session closed as the board restarted.

The installer ran from SD p9 with the exFAT payload on p1. We
verified the model, both controllers, capacities and device identities
and the selected Noble payload. The log showed a successful discard
of all 250,139,901,952 bytes of the test eMMC, a new GPT and nine
completed writes from `ubuntu-noble-core-arm64`. It ended with
`all done.`. The card monitor reported `waiting_user` with an empty
error message.

Before ejection we read back the unmounted eMMC through the
installer. Both GPT headers and entry arrays passed CRC checks,
agreed and described the expected nine partition extents. We read
each image over its actual length and compared its SHA-256 with the
[host inspection](#installer-image-on-the-host).

| Image | Offset in 512-byte sectors | Bytes compared | Result |
| --- | ---: | ---: | --- |
| idbloader | 64 | 309,248 | Match |
| uboot | 16,384 | 4,194,304 | Match |
| misc | 24,576 | 49,152 | Match |
| dtbo | 32,768 | 880 | Match |
| resource | 40,960 | 10,523,648 | Match |
| kernel | 73,728 | 36,132,884 | Match |
| boot | 155,648 | 8,379,340 | Match |
| rootfs | 286,720 | 2,348,810,240 | Match |
| userdata | 4,874,240 | 209,715,200 | Match |

The loader sits outside the partitions. The installer skipped the
empty `recovery` payload. The last two comparisons covered the
expanded sparse images, including zero-filled holes. The remainder
of the growing userdata partition and the unused space in other
partitions were outside these comparisons.

## First standalone boot

After the operator removed the installer, the board started Ubuntu
24.04.3 LTS on the 250,139,901,952-byte eMMC. The login used Ethernet
SSH as `pi` with a public key. The server key matched the one in the
stock Noble filesystem. We also verified the board model and the
eMMC identity. The SD device was absent.

| Observation | Before installing packages or changing the device tree |
| --- | --- |
| Kernel | Linux `6.1.141 #61`, built 2026-09-14, the same as the working SD |
| Boot | `storagemedia=emmc`, `root=/dev/mmcblk2p8`, controller `ffbf0000.mmc` |
| Root and data | Active ext4 instances on p8 and p9, OverlayFS on `/` with `upperdir=/data/root` |
| Layout | p8 rootfs 2,348,810,240 bytes, p9 userdata 247,644,274,176 bytes, sole `resource` on p4 at sector 40,960 |
| Network | Ethernet 1 Gbit/s full duplex, SSH and NetworkManager active, wireless interfaces down |
| SPI and GPIO | `spi1` at `ff9d0000` disabled, no SPI devices, five root-only GPIO character devices |
| Input | `adc-keys` and `adc2-keys` only. The `ads7846.ko` file was present |
| Temperature | `soc-thermal` under the stock Rockchip driver, 42.667 °C at the first sample |
| Memory | No active swap, swappiness 60 |
| Runtime | Python 3.12.3, DejaVu Core present. Python GPIO, PIL and spidev packages absent |

The factory check used kernel build #27. The two stock Noble boots
here used #61. The visible root was an overlay and `/data` was not
a visible mount point in the login namespace. We used the boot
arguments, controller and active ext4 instances together to identify
the underlying devices.
