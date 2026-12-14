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

We used the [board tools and procedure at 2d3105b](https://github.com/pOmelchenko/nanopi_zero2/tree/2d3105bcd0c2039fa2d7a1b5b79d4dfda77b50c6).
The operator handled passwords locally. Host scripts used SSH and
interactive sudo for the board operations. The card writer used Python
3 on the previous Debian eMMC system. The eFlasher log identified a
GUI build dated 2026-10-14.

## Stock inputs

Both archives belong to the 20260914 release. We fetched the two
checksum lists separately from the official share. The
[mirror](https://appgobox.com/software/friendlyelec-nanopi-neo3-plus-nanopi-r28s-nanopi-zero2-official)
served the archive data over HTTPS. The table gives the published
digests for the compressed files. We checked the official SHA-256
lists. We did not verify a separate digital signature.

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
comparison wrote only host files. We used the original working card image and
[checked the installed partition separately](#original-emmc-resource).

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

The operator changed the SD password before shutdown.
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

## Original eMMC resource

The operator changed the account password with `passwd`. Before
powering off the first boot, we verified the eMMC controller,
identity, p4 label, start sector and length. We saved all 16,777,216
bytes of the unmounted partition to a private file off the board.
Its SHA-256 was
`3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64`.
It matched the working SD resource byte for byte, including padding.

The independent resource reader verified 45 entries and the embedded
hashes. The installed `rk3528-nanopi-rev01.dtb` had SHA-256
`26710bd01468a335202e4d5029ae0d3c41eb320ca766f2c9d9d60d9a06e18749`
and matched the base built from pinned sources. We compared the
display plus touch variant and the variant adding the FPC14 switch
with this eMMC backup. All 44 other files were unchanged. These
comparisons took place on the host.

## Cold boot before peripheral setup

The board accepted poweroff. The operator disconnected power and
started it again without a card. The boot ID changed. Ethernet SSH
worked with the same account and key, and the password change
persisted. We confirmed the same eMMC, p8 and p9, Ubuntu release,
kernel, disabled SPI1, GPIO devices, two ADC input devices and no
active swap. The stock thermal zone read 41.556 °C. The service
manager listed no failed units.

We used a NanoPi Zero2 with 2 GiB of RAM. PCB revision unconfirmed.
The operator confirmed the same [wiring](../hardware.md) and
[peripheral assembly as the Debian run](friendlyelec-debian-2026-12-14.md).
The tests use the 2.8 inch V1.1 portrait display, ILI9341 on CS0,
XPT2046 on CS1 and the SS-5GLC switch on FPC14 and FPC16.

## Runtime on eMMC

The image enabled `noble-proposed` among its package sources.
We restricted this installation to the signed Noble, Noble updates
and Noble security pockets on Ubuntu Ports, using a temporary
source list and package indexes. The installed source list stayed
unchanged. APT installed 12 packages and upgraded six dependencies.
It removed none. We used the existing DejaVu font.

| Package | Tested version |
| --- | --- |
| Python | 3.12.3 |
| python3-venv | 3.12.3-0ubuntu2.1 |
| python3-pil | 10.2.0-1ubuntu1.5 |
| python3-spidev | 3.6-1build3 |
| fonts-dejavu-core | 2.37-8 |
| gpiod | 2.2.1 in `/opt/ili9341`, with system site packages |

The board timed out during the PyPI TLS handshake. We fetched the
[CPython 3.12 wheel for Linux aarch64](https://pypi.org/project/gpiod/2.2.1/#files)
on the host, verified SHA-256
`71700d4d2eb7d3b573a01ea7a05a676538fa19d2cf1eab9e4f1f56feceda2754`
on both systems and installed it offline. The v2 GPIO API, spidev,
Pillow and Cyrillic font check passed. GPIO4 lines 0, 4 and 22 and
GPIO1 line 12 were free.

## Display and touch on eMMC

For this wiring the first change enabled SPI1 with **both** chip
selects. We checked the original eMMC bytes against the saved image,
wrote the combined display and touch resource, flushed it, invalidated
the cache and compared the full partition with the intended file.
The 16 MiB image had SHA-256
`0b3b85adc7c8636dd2782036cd82b4deb12708d5395c66fcd4e783fcf689c836`.
We added `ads7846` to `/etc/modules-load.d/nanopi-xpt2046.conf`
before rebooting. We did not test automatic driver binding without
that file on this release.

The new boot had `spidev` on SPI1 CS0 and `ads7846` on CS1. The
input name was `ADS7846 Touchscreen`. The header switch was absent
at this stage. At 500 kHz the operator saw the seven bars, orange
diagonals, even grey grid and `ILI9341 OK`, then confirmed that
`Привет!` was legible. Each image stayed up until the operator
pressed Enter.

The stock five-target test accepted five stylus contacts on the
first attempt and displayed the green confirmation. An independent
evdev reader observed exactly five presses and five releases.
There were no other contacts in the quiet intervals. Neither SPI
device reported errors or timeouts. The maximum absolute errors of
the fit to these same five samples were 1.25 px horizontally and
2.52 px vertically.

| Target in pixels | Last event X, Y | Pressure |
| --- | --- | ---: |
| 25, 25 | 352, 484 | 1310 |
| 214, 25 | 3222, 429 | 1022 |
| 120, 160 | 1791, 1953 | 1259 |
| 25, 294 | 316, 3432 | 1314 |
| 214, 294 | 3218, 3449 | 1184 |

## Independent touch check

We used the [two-pass grid](../../development/clean-images/checks.md)
in portrait orientation. Pass A used X = 18, 120, 221 and Y = 18,
160, 301 in row order. Pass B reversed the same sequence. As in the
[five-target test](#display-and-touch-on-emmc), we used the last
X and Y values of each contact. The fitted coefficients came from
A for **both** rows of the table. Nothing was installed as system
calibration.

| Pass | Physical taps | Press / release | Radial RMS | Largest radial error |
| --- | ---: | --- | ---: | ---: |
| A, fit | 9 | 9 / 9 | 1.81 px | 2.94 px |
| B, independent | 9 | 9 / 9 | 1.54 px | 2.48 px |

For this grid a separate reader was ready before each yellow target
appeared. Only the changing badge and target regions were redrawn
between points. The operator needed no extra taps. This differs
from the full-frame grid in [the Debian run](friendlyelec-debian-2026-12-14.md#independent-grid).
The comparison cannot isolate an operating system effect.

The independent evdev log covered X 152–3331, Y 342–3582 and
pressure 0–1469. The declared Y range began at 350. One sampling
interval during the first top-left contact included a minimum of
342. The coordinate used for that contact was 378. All 18 saved
coordinates were in range. The interval extrema do not give a count of
outlying samples. Both SPI error and timeout counters stayed at zero.

### Display traffic for the grid

The test used the repository's `show_region` and `capture_touch`
functions from a local harness. It left the stock five-target command
unchanged. At 500 kHz the transfer time depends on how many pixels
change. The following counts are for RGB565 pixel data only.

| Operation per target | Bytes |
| --- | ---: |
| Two full 240 × 320 frames for a new target and its acknowledgement | 307,200 |
| One 150 × 31 badge and three writes of the target rectangle, clipped at the edges | 20,916–24,906 |

Across the nine positions the full-frame method required 13.85
times as many pixel bytes on average. For the entire 18-target run we calculated
706,452 pixel bytes including one initial background and one final
frame. The CS0 byte counter increased by 707,353 including commands
and setup. The operator found the grid more responsive. Within each
pass the intervals between pen downs ranged from 1.467 to 2.007 s.
These intervals include operator motion and waiting for the next
target. They do not measure sensor latency.

## Button on eMMC

We saved a second 16 MiB checkpoint from the working SPI setup,
compared it with `spi1-touch.img` and applied the combined switch
image. Its SHA-256 after full readback was
`32ff31a7dc00873c2920ce14d85a75aa3b9282b43174ba3a7a5107adfe2a540d`.
The next boot retained both SPI drivers. The touchscreen moved from
event2 to event3 and `NanoPi Zero2 header button` appeared as
event2. The tests selected both inputs by name.

| Group | Physical presses | KEY_PROG1 press / release | Hold durations in seconds |
| --- | ---: | --- | --- |
| With no contact | 4 | 4 / 4 | 1.482, 1.480, 1.486, 5.176 |
| During one finger contact | 4 | 4 / 4 | 1.497, 1.480, 1.498, 4.318 |

The finger contact lasted 13.572 seconds. All four presses and
releases in the second group fell inside it. The measured durations
differed from the suggested button timing. No key repeat was observed.
The demo displayed each value from 1 through 8 once. The operator
confirmed a yellow 8. Both SPI devices reported zero errors and
timeouts.

## Shared SPI and temperature

The board sent 1,539 updates of a 160 × 32 pixel area in 300.033 s
at 500 kHz, averaging 5.13 updates per second. The operator saw
continuous bar movement and counters T1 and B1. The independent
reader observed one 4.981 s finger contact and one 1.146 s button
press inside it. Twenty-four region transfers began and ended
inside the contact. We used the evdev timestamps for durations and
the reader's monotonic clock to compare the contact with region
transfers. No further contacts or presses were observed.

| Observation | Result |
| --- | ---: |
| Region transfer median | 192.92 ms |
| Nearest-rank p95 | 193.36 ms |
| Longest region transfer | 200.19 ms |
| SoC temperature during updates, 300 samples | 40.306–42.111 °C |
| CS0 messages / bytes | 57,346 / 15,940,238 |
| CS1 messages / bytes | 594 / 35,640 |
| New errors or timeouts | 0 on both devices |

The transfer times cover the call to `show_region` and exclude
drawing the next image. SPI counter deltas cover the whole observation,
including setup, final state and quiet intervals. The temperature
range covers the timed loop only. This test measures partial refresh
with one period of concurrent input. It establishes neither full-screen
frame rate nor input performance under sustained gestures.

## Peripheral rollback and restoration

The bootloader uses one board DTB for SPI1 and the header switch.
The checked files were the original Noble eMMC partition, the
intermediate display and touch image, and the final combined image.
We opened the eMMC resource partition exclusively and compared
the installed bytes with the correct starting file before each
transition. Each write used 1 MiB blocks, `fsync`, block cache
invalidation and a byte comparison of the entire 16 MiB partition.

| Change | Full readback | Boot without SD and Ethernet SSH |
| --- | --- | --- |
| Original → display and touch | Match | Both SPI drivers, touchscreen only |
| Display and touch → add switch | Match | Both SPI drivers and both input names |
| Combined → original and remove the test module setting | Match | SPI1 disabled, only the two ADC inputs, no loaded ads7846 |
| Original → combined and restore the module setting | Match | Both SPI drivers and both input names |

Each restart changed the boot ID. Both rollback boots showed
42.111 °C when checked over SSH. We changed neither the thermal
configuration nor the swap policy. This rollback retained the
installed packages, password and public key. We did not restore
a complete operating system or boot a rescue card in this step.
We did not separately revert just the button to the intermediate
checkpoint.

## Short checks after reboot and cold start

After restoring the combined image we ran the short test twice.
The first run followed the software restart. For the second run the
operator shut the board down, removed power and started it again
with the slot empty. We verified seven distinct eMMC boots in all,
from the first automatic start through the final cold start.

| Observation | After restoring the combined image | After removing power |
| --- | ---: | ---: |
| SoC temperature at SSH check | 42.111 °C | 42.667 °C |
| Stylus contacts / releases | 5 / 5 | 5 / 5 |
| Finger contacts / releases | 1 / 1 | 1 / 1 |
| Finger contact duration | 3.853 s | 4.176 s |
| KEY_PROG1 presses / releases / repeats | 1 / 1 / 0 | 1 / 1 / 0 |
| Press duration | 1.539 s | 1.475 s |
| Quiet time observed after release | 33.73 s | 30.17 s |
| New errors or timeouts on either SPI device | 0 | 0 |

In each run the press and release fell inside the sixth contact.
The operator confirmed the counter at 1, legible `Привет!` and an
intact `ILI9341 OK` pattern. The event logs agreed with the physical
counts. Both SPI drivers and input devices returned without manual
module loading. The demo still requires an explicit start.

The final system ran Linux `6.1.141 #61` from eMMC without microSD.
Ethernet obtained a DHCP lease and SSH worked. Both wireless
interfaces were down. The system had no failed units or active
swap. The timezone was `Etc/UTC`, the system locale was unset and
NTP reported synchronization on a later check. After removing the
temporary package lists and uploads, the root filesystem reported
216 GiB available.

## Scope and next verification

This completes the first hardware run for the
[Ubuntu guide](../../guides/friendlyelec-ubuntu.md). The run used
local helper scripts. Independent reproduction of the published
guide from stock media remains open in
[#29](https://github.com/pOmelchenko/nanopi_zero2/issues/29).
The replay should include both cold starts, the resource comparisons
and a check of the [low Y observation](#independent-touch-check).
Wi-Fi access, a complete OS restore and
[direct USB installation](https://github.com/pOmelchenko/nanopi_zero2/issues/31)
were outside this run.
