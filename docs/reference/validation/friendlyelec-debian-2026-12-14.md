# FriendlyElec Debian 13 Core on NanoPi Zero2 · 2026-12-14

[Issue #9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) · [Procedure](../../guides/friendlyelec-debian.md) · [OS matrix](../os-matrix.md)

## Scope

We checked the stock SD release, installed the separate eFlasher
payload and used the standalone eMMC system for the panel, touch,
switch, simultaneous SPI traffic and temperature checks. We restored
the original boot resources and returned to the working configuration.
Both restarts reached SSH. The touchscreen driver loaded automatically
after restoration.

The [early tap experiment](#early-taps-during-a-display-transfer)
reproduced a missed press in the original guided test. The concurrent
reader was part of the test harness. The repository test program is
unchanged.

The [short checks](#short-checks-after-reboot-and-cold-start) passed
after restoring the working configuration and again after removing
and reconnecting power. The first standalone start after card ejection
was automatic. A separate cold boot on the untouched eMMC system and
an independent replay of the guide remain open. We used Ethernet for
SSH on Debian. Wi-Fi and direct USB installation were outside this run.

## Inputs

We used the [Zero2 catalog](https://download.friendlyelec.com/NanoPiZero2)
and the [FriendlyElec boot instructions](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2).
The official file share supplied a separate checksum list for each
directory. Google Drive reported a download limit for the large files.
The [mirror](https://appgobox.com/software/friendlyelec-nanopi-neo3-plus-nanopi-r28s-nanopi-zero2-official)
served the archives. The expected digests came from FriendlyElec.

| Official file | Published SHA-256 |
| --- | --- |
| [rk3528-sd-debian-trixie-core-6.1-arm64-20260914.img.gz](https://drive.google.com/file/d/1WZ3Zk1ZP0WoBN9JdQZK1wLY5gt48GuAx/view) · [SD manifest](https://drive.google.com/file/d/1v3v4z5VrcJGo19oBeqD77MBn9NsIbqMV/view) | `b3d96a547b2cd4de037bf6cbb601bc9b394403836736042423d6cd74b6a21de5` |
| [rk3528-eflasher-debian-trixie-core-6.1-arm64-20260914.img.gz](https://drive.google.com/file/d/1YZyAXjS5vgyBtdHyoj4RkwAvdYhFFFRf/view) · [eFlasher manifest](https://drive.google.com/file/d/16kkW6iyBFHTXbySU4F62BiPdDgG9HP39/view) | `ea4ea82fad8ed4ad36de44273b7ac0dc4f0e6afd8412a6e89b35f478172541bf` |

## Fixture and preparation

- NanoPi Zero2, RK3528, 2 GiB RAM. PCB revision unconfirmed.
- [Wiring](../hardware.md) for the 2.8-inch V1.1 ILI9341 panel,
  XPT2046 and SS-5GLC switch on FPC14 and FPC16.
- [Starting revision](https://github.com/pOmelchenko/nanopi_zero2/tree/c8dfcfaa79a3d6c7c7b5830bfe4855431b6d8ad4) of the board tools and procedure.
- The board booted [Armbian Ubuntu](armbian-ubuntu-2026-12-14.md) from
  250139901952-byte eMMC on `ffbf0000.mmc`. Both root and the boot
  configuration resolved to its first partition. Ethernet and Wi-Fi were up.
- The 31268536320-byte SD on `ffc30000.mmc` had two idle partitions.
  The operator approved its reuse. We checked type, controller, hashed
  card identifiers, capacity, partition tables, mounts and swap before
  preparing the SD write. The partition maps were saved on the host.

## Recovery materials

We rechecked the [earlier factory Ubuntu backup](README.md#backup-and-installation-checks)
on the host, including the archive manifest, loader area, first eight
partitions, both GPTs, boot areas and compressed userdata stream.
The stock Armbian Ubuntu archive matched the digest from #7.
These files do not reproduce the configured Armbian installation.

## Working SD image

The 641424334-byte archive matched the SD manifest. The decompressed
image measured 7799999488 bytes with SHA-256
`fdf3ef68954d198022620db13b2c1526107bbb0cb84ea696447d208efe35ad42`.
We checked gzip integrity, the primary and secondary GPT headers and
partition arrays including CRCs, non-overlapping extents and the ext4
signatures. The nine entries included `resource` at 20 MiB, `rootfs`
at 140 MiB and `userdata` last. These offsets describe the file only.

The host supplied the archive to a private RAM directory on the running
Armbian system. The board checked the archive and decompressed hashes and
GPT again. A temporary Python 3 writer checked card identity and idle
state, opened the native SD exclusively, cleared the obsolete end-of-card
GPT and wrote from offset zero. No first-boot settings were injected.

The writer used 4 MiB blocks, `fsync` and a block buffer flush,
then read the full image back and compared each block with a second
decompression. All 7799999488 bytes matched the SD digest. The write
took 376.57 s and the comparison 142.93 s. With a read-only loop over
the rootfs extent, `debugfs` showed Debian 13 Trixie, modules for
6.1.141 and the `pi` account. We also recorded the public Ed25519
host key fingerprint privately for comparison after boot.

## Stock SD boot

After reboot, SSH as `pi` with an operator key worked over Ethernet.
The router provided DHCP and the link negotiated 1000 Mbit/s full duplex.
Wi-Fi was disconnected. The Ed25519 host key seen on this first boot
matched the one shipped in the SD filesystem. This key alone cannot
identify a unique board. We kept credentials and fingerprints private.

| Check | Observation before peripheral setup |
| --- | --- |
| OS | Debian 13.3 Trixie, Linux `6.1.141 #61`, 2026-09-14 |
| Board | FriendlyElec NanoPi Zero2, `friendlyelec,nanopi-zero2`, `rockchip,rk3528a` |
| Boot | Both storage arguments said `sd`. The kernel selected `/dev/mmcblk0p8` on `ffc30000.mmc`. |
| Root | OverlayFS with lower `/root`, upper `/data/root` and work `/data/work`. The only active ext4 instances in sysfs were SD p8 and p9. |
| Partitions | SD p4 `resource` 16 MiB, p8 `rootfs` 1728 MiB, p9 `userdata` grew to 29309779456 bytes. The earlier eMMC system was on `mmcblk2` and unmounted. |
| SPI and input | Alias `spi1` pointed at disabled `/spi@ff9d0000`. No SPI devices. The spidev driver was registered and `ads7846.ko` present. Only `adc-keys` and `adc2-keys` supplied input events. |
| GPIO | Five chips. GPIO1 at `ffaf0000`, GPIO4 at `ffb20000`. |
| Monitoring | `soc-thermal` read 43778 m°C. No active swap, swappiness 60. |
| Userspace | Python 3.13.5, dtc and evtest installed. Missing gpiod, its Python binding, Pillow, Python spidev, DejaVu Core and spi-tools. No packages installed during the SD check. |

The merged root did not expose a `/data` directory. Looking at `df /data`
or `findmnt /` alone would have missed the storage devices.

The kernel journal showed `data=/dev/mmcblk0p9` and ext4 mounts
for both p8 and p9. We exported the observations to the host before
shutdown. After the operator removed the SD and powered up the board,
the original Armbian SSH key worked again. Both `/` and
`/boot/armbianEnv.txt` resolved to eMMC p1, and the slot was empty.

## Installer inspection

The 955151248-byte archive matched the eFlasher manifest. Gzip and
both GPTs passed the same checks. The decompressed image measured
14744999936 bytes with SHA-256
`51c8b17e4c0b8983379e45bdd35c11a5c37ba66ece9ed5bfc7a8a42cd4fbca88`.
The first GPT entry holds an exFAT volume with `eflasher.conf` and
one OS directory. We checked the following values in the archive.

```ini
autoStart=debian-trixie-core-arm64
autoExit=false
autoRebootWhenSDBeEjected=true
```

The 12 files in the OS directory included `info.conf` for Debian 13
Core, RK3528, version `20260914`. Its `parameter.txt` describes a
separate system with growing `userdata`. Expanding the sparse
`rootfs.img` with zero-filled gaps gave 1811939328 bytes and SHA-256
`19f00dd8d665e4e13b7e8548c3b66699b6871c88d9e561b1056a456f5a8d22bc`,
the same as the clean SD rootfs. The initial userdata extents differ.
The U-Boot, misc, dtbo, resource, kernel and boot files matched the
corresponding SD partitions after zero padding to partition size.
These comparisons cover distribution files only. Installation uses the
embedded copy, so credentials added to the working SD stay on that SD.

## Installer card verification

With Armbian Ubuntu running from eMMC, the operator inserted the same
working SD. Its identity, capacity, idle state and stock resource digest
were verified again. The operator approved overwriting the SD with the
installer. The board checked the archive in RAM, the full decompressed
digest and both GPTs before opening the card for exclusive writes.

The same writer completed the image in 719.07 s. After flushing the
device, it read and compared all 14744999936 bytes in 267.44 s. The
readback digest matched the [installer image](#installer-inspection).
We opened the card read-only and checked the three installer settings
again, all 12 payload names and sizes, plus the hashes of `info.conf`,
`parameter.txt` and `resource.img`. The selection was Debian 13 Core
for RK3528, version 20260914. We removed the temporary staging files
from RAM. The board was still running Armbian from eMMC at this point.

## Installation and readback

The operator authorized replacing the disposable Armbian Ubuntu system.
Before reboot we checked both controller paths, capacities, device identities,
the running root and the eFlasher selection again. The on-board eFlasher
booted from SD p9 and mounted its exFAT partition on `/mnt/sdcard`.
It reported build 2026-10-14. The embedded Debian release was 20260914.

We used [eFlasher SSH](https://wiki.friendlyelec.com/wiki/index.php/EFlasher#Remote_Login_to_eFlasher)
on Ethernet and checked both storage identities before trusting the
status. The operator was away from the board. We have no visual record
of the LED transitions. The installer log confirmed a successful discard
of the 250139901952-byte eMMC, creation of a nine-entry GPT and completion
of all nine file writes. Its last line was `all done.`. The card monitor
reported `waiting_user` with an empty error string. SYS used the timer
trigger with 1000 ms on and 1000 ms off at the time of inspection.

With eMMC unmounted, `sfdisk --verify` reported no errors. Both GPT
header and entry CRCs passed, and both partition tables agreed. We
checked the starts and sizes against `parameter.txt`. A read-only
inspection of p8 with `debugfs` identified Debian 13.3 Trixie.

All nine readback SHA-256 digests matched the files in the installer.
For sparse files we compared the expanded image with zero-filled gaps.
The loader starts at sector 64. Each remaining comparison starts at
the beginning of its named partition.

| Image | Bytes compared | SHA-256 |
| --- | ---: | --- |
| `idbloader` | 309248 | `1b85c9fc51728c3673aa2473f79b0db9d43ea157940f8636a5c4dbd0ebaf3553` |
| `uboot` | 4194304 | `5e3c62cfca964715e9d21bfe2b36bbc63ee4a650bdac7e1615faa237d97aa0f6` |
| `misc` | 49152 | `2aae7dc846aaf25f1cadf55f1666862046c6db9d65d84bdc07fa039dac405606` |
| `dtbo` | 880 | `5f89c8259fd24b9e9e7885d29bbe95fe7c464bd6fe67d0d2780984344d960343` |
| `resource` | 10523648 | `c24f49d0a75c4b936e58a960443f63499b3df290d32415200d269e23b9b0762e` |
| `kernel` | 36132884 | `be7bc0b28ceef4f884061931b20be2a7b8f76018b966abcecb383b0b6bef6e27` |
| `boot` | 8379340 | `0364dc5b66a036eb9284320e9c39e8327a47fed4489efaafc2aa4535ca5ccc55` |
| `rootfs` | 1811939328 | `19f00dd8d665e4e13b7e8548c3b66699b6871c88d9e561b1056a456f5a8d22bc` |
| `userdata` | 209715200 | `2c25bd0f37c202e36c9b05abfa722b775f5365a53d9a716cfa19c212ae105991` |

The entire 16 MiB `resource` matched the [stock digest](#offline-dtb-comparison).
The installer had no image for `recovery` and skipped p7. Its 32 MiB
read as zeros. The `userdata` partition covers 248181145088 bytes.
Only its initial 200 MiB image was compared. This readback precedes the
first standalone boot, when filesystem contents can change.

## First standalone boot

After the operator removed the card with power connected, the installer
stopped responding and the installed system came up on Ethernet. We
confirmed SSH using the operator's key for `pi`. The DHCP address
changed. The Ed25519 **host** key matched the stock key from the working
SD despite the independent installation. We treated it as shared.
This was the automatic reboot on ejection. A power-disconnected cold
start is a separate check.

- Debian 13.3 Trixie on Linux `6.1.141 #61`, NanoPi Zero2, same model
  and compatible strings as on SD. No failed systemd units.
- No SD device. The sole MMC on `ffbf0000.mmc` matched the expected
  eMMC. Both storage arguments read `emmc`. The kernel selected
  `/dev/mmcblk2p8` and the journal identified `/dev/mmcblk2p9` as
  the data device. Both were active ext4 filesystems. The merged root
  reported 229 GiB with OverlayFS upper and work directories on the
  data filesystem.
- Ethernet negotiated 1000 Mbit/s full duplex. NetworkManager was active.
  Wi-Fi was disconnected at baseline.
- SPI1 was disabled. The kernel had spidev, `ads7846.ko` and gpio-keys.
  The only inputs were `adc-keys` and `adc2-keys`. GPIO1 and GPIO4
  matched the controller addresses on the working SD. Python and the
  missing package set matched the SD baseline.
- The built-in Rockchip thermal driver exposed `soc-thermal` at
  40931 m°C. Swap was inactive and swappiness was 60.
- Both boots logged zero-sized reserved memory regions for `drm-logo`
  and `drm-cubic-lut` before any peripheral changes.

## Display software and memory pressure

The operator used the [display package commands](../../guides/friendlyelec-debian.md#prepare-the-display-software)
with the configured Aliyun mirror. Updating the indexes took about
15 minutes and produced repeated delayed-item warnings for the
backports source index. The subsequent install fetched 4945 kB in
9 min 28 s. The transaction requested 25 new packages and no upgrades
or removals.

The SSH observer stalled near the end of the download. ICMP still
replied and TCP connections to SSH opened, but the server did not send
a banner within 95 seconds. At 16:18:25 UTC the kernel logged a global
out-of-memory event and killed `apt-get`. Its anonymous resident memory
was 1759048 KiB. The board reported 1968 MiB RAM and no active swap.
A separate diagnostic download of signed Debian indexes occupied 57 MiB
of tmpfs during this period. That attempt ran as an unprivileged user
and stopped at the dpkg frontend lock without installing packages. We
removed its temporary files and kept the configured sources and swap
settings unchanged.

The stock filesystem and running OS both had APT 3.0.3. The warnings
and memory pressure are consistent with
[Debian bug #1152704](https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=1152704).
We did not trace allocations or isolate the effect of the additional
tmpfs usage. The Debian changelog for 3.0.4 records a fix for the warning
accumulation. The configured repositories offered that version.
An upgrade simulation selected only `apt`, `libapt-pkg7.0` and
`apt-utils`. We did not perform the upgrade.

SSH recovered without a board reboot. All 25 package archives were in
the system cache. After the operator repeated the installation, all 25
packages reported `install ok installed`. The dpkg audit was clean and
the dependency check passed.

| Component | Installed version |
| --- | --- |
| gpiod and python3-libgpiod | `2.2.1-2+deb13u1` |
| python3-pil | `11.1.0-5+deb13u4` |
| python3-spidev | `3.6-1+b6` |
| fonts-dejavu-core | `2.37-8` |

The system Python binding reported `2.2.0` and exposed `request_lines`.
Using the board tool's rendering functions in memory, we checked the
seven bar colors and distinct glyph masks for all seven characters in
`Привет!` in two 240 × 320 frames. SPI1 was disabled during this
offline check. See the [subsequent panel test](#display-on-emmc).

## Display on eMMC

The SPI1 CS0 image came from the [installed partition copy](#maintenance).
Before writing we checked the board, eMMC controller and identity, boot
source, absence of an SD card, partition bounds and all 16 MiB of the
original contents. GPIO4 lines 0 and 22 were free. The write targeted
only the unmounted `resource` partition. We flushed the write, discarded
the block cache and compared the full partition with `spi1.img` before
rebooting.

A changed boot ID and SSH over Ethernet confirmed the restart. The
root and data filesystems remained on eMMC. The running SPI1 controller
reported `okay`, CS0 used `spidev` at `/dev/spidev1.0` and CS1 was absent.
There were still only two ADC input devices. We compared the partition
again after boot.

The operator saw the ILI9341 test pattern at 500 kHz. The timed text
frame was too brief for the operator to confirm. A separate run held the
same 240 × 320 UTF-8 frame until the operator confirmed that `Привет!`
was readable. It needed no additional reboot or partition write.
After both runs the CS0 counters showed 1,382 messages, 614,618 bytes,
zero errors and zero timeouts. The stock `soc-thermal` sensor read
44.333 °C at that point.

## First boot with both chip selects and the switch

The display-only configuration left GPIO4 lines 0, 4 and 22 and GPIO1
line 12 free once the test exited. We changed from `spi1.img` to
`all.img` in one write using the same controller, partition and
[readback checks](#display-on-emmc). The CS0 + CS1 image without the
switch was built and compared offline only. The next boot reached SSH
on Ethernet, with the SD slot empty. We compared the entire partition
with `all.img` again. The new `NanoPi Zero2 header button` input and
its interrupt appeared alongside the two stock ADC inputs.

The first five-target test stopped before drawing any targets. The
kernel registered `spi1.1` with `ti,tsc2046` at
`/spi@ff9d0000/touchscreen@1`. There was no driver link, no
`ADS7846 Touchscreen` input and no loaded `ads7846` module.
The expected suppliers were present. The module loader service had
succeeded and udev was active.

| Check on kernel 6.1.141 #61 | Observed value |
| --- | --- |
| SPI uevent and modalias | `spi:tsc2046` |
| `modprobe -R spi:tsc2046` | No matching module, exit 1 |
| Matching device tree alias in `ads7846.ko` | `of:N*T*Cti,tsc2046` |
| SPI alias in that module | `spi:ads7846` |
| `modprobe -n -v ads7846` | Resolved the installed touchscreen module |
| Module SHA-256 | `fbd32e17706a813bf0824333a994842883b804dc2c5854990e13775af0d22064` |

This reproduces the alias mismatch documented for
[FriendlyElec Ubuntu](../../guides/ubuntu-spi.md). Our initial Debian
procedure omitted explicit module loading. There was no existing
`nanopi-xpt2046.conf`. The [driver check](../../guides/friendlyelec-debian.md#check-the-touch-driver)
separates a missing module load from a missing CS1 device.

## Five touch targets

The operator loaded the installed `ads7846` module by name on the
same boot. The kernel logged missing SPI device IDs including
`ti,tsc2046`, then bound the driver to `spi1.1` and registered one
`ADS7846 Touchscreen`. We checked that the input's device path led
to CS1. No additional flash or reboot was necessary.

We ran the board's five-target test with the display on bus 1, CS0
at 500 kHz. A separate evdev reader watched both inputs without an
exclusive grab. The operator reported five stylus contacts and the
green `EVDEV TOUCH OK` screen. The event log showed five alternating
press and release pairs, no repeats and no button events. No events
occurred in the 20.27 s before the first press or the 15.69 s after
the last release. All five X and Y samples were within the reported
ranges.

| Measurement | Result |
| --- | --- |
| Contact duration | 0.303–0.612 s |
| X and Y maximum absolute residuals | 3.59 px and 2.16 px |
| Radial RMS and maximum on the same five samples | 2.78 px and 4.19 px |
| CS0 and CS1 message deltas | 3,616 and 358 |
| New SPI errors and timeouts | 0 on both devices |
| SoC temperature over 66.01 s | 40.931–42.667 °C |

The five points were also the fitting data. This result measures
the fit on those targets only. No system calibration was installed.
After the five pairs were verified, we read back the new one-line
[autoload file](../../guides/friendlyelec-debian.md#keep-the-driver-available-after-reboot)
containing `ads7846`. The [restart check](#configuration-rollback-and-restart) later confirmed automatic loading.

### SSH account and device access

The Armbian test sessions used a root SSH key. This Debian session
used the operator's key for `pi` and interactive `sudo`. This was a
choice of login and permissions in these runs. It is independent of
the difference between Armbian overlays and the FriendlyElec boot
partition.

After enabling both inputs we checked the actual device nodes and
permissions. The `input` group gave `pi` access to the touch and
switch events. Both `/dev/spidev1.0` and `/dev/gpiochip4` were
`root:root` with mode `0600`. Even a touch test needs display access
to draw its targets. We ran it with interactive sudo and left device
permissions intact. The GPIO device covers all 32 lines of bank 4.

## Independent grid

The panel stayed in portrait orientation. Each pass had nine stylus
targets at X = 18, 120 and 221 and Y = 18, 160 and 301. The guide's
[two-pass method](../../guides/friendlyelec-debian.md#measure-touch-accuracy)
uses the last reported coordinate pair per accepted tap. We kept both
linear coefficients from A for each axis when evaluating B.

| Pass | Targets saved | Independent BTN_TOUCH pairs | Radial RMS | Largest radial error |
| --- | ---: | ---: | ---: | ---: |
| A, row order | 9 | 9 | 1.71 px | 2.58 px |
| B, reverse order | 9 | 12 | 1.83 px | 2.85 px |

The largest residual on A was at (120, 18) and on B at (120, 301).
Observed coordinates across both passes stayed within the reported
limits. X spanned 136–3328 and Y spanned 378–3618. The observer saw no
button events, no input during the first and last ten seconds and no
new SPI errors or timeouts over 185.01 s. The temperature ranged from
40.306 to 42.111 °C.

The operator reported tapping again when some targets failed to advance.
The independent reader saw 21 press/release pairs for 18 accepted
samples. The additional contacts were near B5 (120, 160), B8 (120, 18)
and B9 (18, 18). The time from the first release to the next press
was about 9.43, 7.83 and 4.80 s respectively. The operator did not
separately count each retry. These pairs do not establish contact bounce.

In the [tested script](https://github.com/pOmelchenko/nanopi_zero2/blob/c8dfcfaa79a3d6c7c7b5830bfe4855431b6d8ad4/tools/target/test_xpt2046.py#L182-L191),
the call to `capture_touch` follows a synchronous full-screen transfer.
The cross can be visible before the transfer ends. The grid log did
not record queue overruns on that file descriptor. Timing on its own
cannot distinguish delayed handling from lost events.

## Early taps during a display transfer

The operator suspected that targets accepted input only after the
screen finished updating. We repeated the three affected positions
in the same order without another boot or any device configuration
change. The operator reported one stylus tap per yellow cross and saw
`3 / 3`. Each tap was read through independent evdev file descriptors.
The test displayed the same full frames at 500 kHz.

- One reader started before `display.show()` and stayed active on a
  worker thread during the transfer. Its sample advanced the test.
- The other started consuming the queue immediately after the call
  returned, as in the original script. Both descriptors were already
  open and drained before each frame. Both used the same
  `capture_touch` parser. We logged the input records including
  `EV_SYN` on each read. If the concurrent reader had finished and
  the delayed reader had no more input for 0.5 s, the harness marked
  a missing sample instead of requesting another tap.
- A third reader counted both touch and switch events throughout.

| Target | Full-frame transfer | First press read relative to frame end | Concurrent / delayed input records | Concurrent / delayed result |
| --- | ---: | ---: | ---: | --- |
| Center (120, 160) | 2.851 s | +6.047 s | 184 / 184 | Same sample |
| Top center (120, 18) | 2.852 s | +0.001 s | 145 / 145 | Same sample |
| Top left (18, 18) | 2.872 s | −1.347 s | 151 / 25 | Accepted / missing press |

At top left, the concurrent reader saw release 0.891 s before frame
completion. The delayed reader's first record was `SYN_DROPPED`.
Its remaining records included the release but no matching press.
The concurrent reader accepted (217, 413) with no overrun. Across the
run the observer saw three press/release pairs, no switch events and
no new errors or timeouts on either chip select.

This reproduces **loss in the delayed reader's evdev queue** for a
tap that finished during a frame transfer. The hardware input reached
the concurrent reader during the same transfer. The earlier grid run
lacked per-reader overrun traces, so its three retries cannot each be
attributed to this mechanism. For the unmodified script, wait for the
terminal's `TARGET` line before tapping the cross.

## Button

The operator confirmed four physical presses without touching the
panel, four with a finger on the panel and a final yellow eight.
The counter showed all integers from one to eight. An independent
reader saw exactly eight complete `KEY_PROG1` pairs with no repeat
values. The fourth press in each group was a hold.

| Counter range | First three press durations in seconds | Hold in seconds | Contact |
| --- | --- | ---: | --- |
| 1–4 | 1.557, 1.556, 1.630 | 4.137 | None |
| 5–8 | 1.509, 1.500, 1.466 | 4.910 | All four inside one 14.929 s touch |

Both inputs were quiet for at least ten seconds before and after the
series. Neither SPI device added errors or timeouts. The sensor read
40.306–42.667 °C over the 68.01 s observation window.

## Shared SPI and temperature

We updated a moving bar and two counters in a 160 × 32 region on
CS0 at 500 kHz. A separate observer read both evdev inputs and sampled
SPI counters and `soc-thermal` roughly once per second. The operator
reported continuous visible motion during contact and final counters
`T1 B1`. Both the application and the independent reader saw one touch
and one button press. The button press and release fell within the
6.501 s finger contact.

| Measurement | Result |
| --- | --- |
| Partial region updates | 1,539 in 300.167 s, about 5.13 per second |
| Time inside `show_region`, median / p95 / max | 193.00 / 193.70 / 199.56 ms |
| Longest interval between update completions | 202.24 ms |
| Updates fully within contact | 31 |
| Updates fully within the 1.816 s button press | 8 |
| New errors or timeouts | 0 on both SPI devices |
| Temperature range | 40.306–42.111 °C |

The region timings exclude the initial full screen and final status
image. They describe partial updates only. We compared input timestamps
with monotonic transfer intervals using the range of measured offsets
between wall and monotonic time. The offset spread was under 0.04 ms.
We counted a complete transfer only if both endpoints fell inside the
input interval across that entire range. The 325.01 s observer window
included more than ten seconds of quiet input before and after the
action. No repeat events occurred.

This test read both inputs throughout the run. Its successful result
does not remove the [reader overrun during full-frame targets](#early-taps-during-a-display-transfer).

## Configuration rollback and restart

After the shared SPI run we returned the installed Debian system to
the stock peripheral configuration, then restored the working setup.
The card slot stayed empty. This exercised a rollback from a working
system. We did not attempt an SD rescue of an unbootable system,
reverse the eFlasher installation or remove user packages.

For each transition, we checked the full installed image against the
expected source, recorded GPIO and device state, wrote only the 16 MiB
`resource` partition as a raw image and verified all bytes before
restarting. We changed the module loading file separately on the root
filesystem. We saved its original contents and mode and temporarily
renamed it outside the `.conf` suffix. The second transition restored
the original name. We used the [recorded digests](#offline-dtb-comparison)
for both images. Ethernet SSH reached the board after each reboot.
The three boot IDs were distinct. The controller, eMMC identity,
kernel release and p8/p9 filesystems remained the same.

| State | Active SPI1 | Inputs in addition to the two ADC devices | SoC at SSH check |
| --- | --- | --- | ---: |
| Before rollback | CS0 and CS1 | Header button and touchscreen | 43.222 °C |
| Original partition and module file set aside | Disabled | None | 42.667 °C |
| Working partition and file restored | CS0 and CS1 | Header button and touchscreen | 42.667 °C |

On the stock boot we checked that the header node and SPI devices
were absent, the touchscreen module was unloaded and the GPIO lines
were available. We compared the partition again before restoring the
working image. After restoration, `spidev` and `ads7846` were bound.
The boot log recorded the button and touchscreen during startup.
There was one of each input without a manual module load. The IRQ
number changed, so subsequent checks resolved both inputs by name.
The original swap configuration remained empty.

## Short checks after reboot and cold start

We tested the restored setup twice, first after the reboot above and
again after shutdown, power removal and startup with an empty card
slot. The second boot had a new boot ID. Both times, Ethernet SSH
reached the same eMMC system. The complete 16 MiB partition matched
the working image. CS0 used `spidev`, CS1 used `ads7846` and both
named input devices were present before running any test. No manual
driver load was needed.

| Observation | After restoration | After power removal |
| --- | ---: | ---: |
| SoC temperature at SSH check | 42.667 °C | 42.111 °C |
| Temperature range during test | 40.306–42.111 °C | 40.306–42.667 °C |
| Observer duration | 108.010 s | 107.009 s |
| Quiet time before first and after last input | 33.303 / 29.461 s | 17.727 / 34.234 s |
| Stylus contacts followed by finger contacts | 5 + 1 | 5 + 1 |
| Finger contact duration | 5.146 s | 4.576 s |
| Button press duration within finger contact | 1.957 s | 1.543 s |
| Extra presses, repeats or unmatched releases | 0 | 0 |
| New SPI errors or timeouts on either device | 0 | 0 |

For each yellow target, a worker started reading touch events before
the harness drew the frame. This used the repository's target and
capture helpers with the [concurrent read order](#early-taps-during-a-display-transfer).
A separate observer monitored both input streams throughout. It saw
six alternating `BTN_TOUCH` press/release pairs. Both edges of the
single `KEY_PROG1` press fell inside the sixth contact.

The operator confirmed the counter changed from zero to one, the
Cyrillic text `Привет!` was legible and the `ILI9341 OK` pattern was
intact on both runs. Each image stayed on the panel until the operator
acknowledged it in the terminal. The configured system remained on
eMMC with the display demo available for manual use.

## Maintenance

The [OS matrix](../os-matrix.md#changing-peripherals-after-installation)
compares the files and partitions involved in a peripheral change.
On [Armbian Debian](README.md#clean-emmc-devices) and
[Armbian Ubuntu](armbian-ubuntu-2026-12-14.md#rollback-and-restarts)
we could change the SPI overlay independently of the button and thermal
overlays. We saved the boot configuration on both builds. The Ubuntu
run also verified boot and SSH after restoring the original selection.

For this FriendlyElec Debian release the three variants contain the SPI
and switch configuration in one DTB inside `resource`. Even a single
pin change in this procedure involves checking the complete repack and
reading the partition back after writing. Temperature worked at baseline
without a separate TSADC change. These differences concern the work needed
to change peripherals. They do not measure performance or stability.

After standalone boot, we saved all 16777216 bytes of the installed
`resource` partition on the host. The copy was byte-identical to the
working SD release's stock partition. Its SHA-256 also matched the
installer payload padded to partition size. This gives a known rollback
file for this device. It covers only the boot resources. We rebuilt all
three variants from this copy and compared each with its offline build.
All matched. We subsequently checked the [rollback and restored setup](#configuration-rollback-and-restart)
with full readback, reboot and SSH.

## Offline DTB comparison

We tested the [build steps](../../guides/friendlyelec-debian.md#compare-the-device-tree-offline)
on the SD distribution's `resource` and compared it with `resource.img`
from the eFlasher payload. The installer file was 10523648 bytes
(SHA-256 `c24f49d0a75c4b936e58a960443f63499b3df290d32415200d269e23b9b0762e`).
After padding it to 16 MiB, the full stock partition digest matched the
working SD. Of the 45 entries, only `rk3528-nanopi-rev01.dtb` contained
the Zero2 model and compatible string. Its 104451 bytes matched the
unmodified build from the [pinned source](https://github.com/friendlyarm/kernel-rockchip/tree/221af17f44d3b513b53b694d5b41614e53c5ab1b).
This identifies a reproducible DTS input. It does not identify the
exact Git revision of the shipped kernel binary. The file has the SoC
compatible `rockchip,rk3528`. The running SD reported `rockchip,rk3528a`.

Both independent patches passed `git apply --check`. The
[input hashes](../../../tools/SHA256SUMS) cover both patches and the
button include. DTC 1.8.1 emitted the same seven clock and duplicate
address warnings for the base and each variant. The vendor resource tool
compiled on macOS with a format warning in its debug log. We compared
its unpacked files with an independent resource table reader that
checked file extents and embedded hashes. The 44 other files were
byte-identical for each repack. A separate run of the guide commands
produced identical images.

| Variant | DTB SHA-256 | 16 MiB resource SHA-256 |
| --- | --- | --- |
| Stock | `26710bd01468a335202e4d5029ae0d3c41eb320ca766f2c9d9d60d9a06e18749` | `3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64` |
| SPI1 CS0 | `79e93f887e4634bbc624ca36a3f7eac272bb7e81aea9c9dc19a289fe35fe58d7` | `b2d711957129bc438ddd0278d6ec60b5f96af822de652ffc5198be254e3b429c` |
| SPI1 CS0 + CS1 | `234bc308fdbbe209bcd66246131d4ac3249ae432a90afe7ab0d6b4b0940bd22a` | `0b3b85adc7c8636dd2782036cd82b4deb12708d5395c66fcd4e783fcf689c836` |
| Both CS + switch | `af01f4b303e450d3e355974642998c6531f1a8a793279234331b6e1ace7902db` | `32ff31a7dc00873c2920ce14d85a75aa3b9282b43174ba3a7a5107adfe2a540d` |
