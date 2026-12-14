# Armbian Ubuntu 26.04 on NanoPi Zero2 · 2026-12-14

[Issue #7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) · [OS matrix](../os-matrix.md) · [Installation](../../development/clean-images/armbian-ubuntu.md)

## Stock image

The board was a NanoPi Zero2 (RK3528, 2 GiB RAM) with the same 2.8-inch V1.1
ILI9341 panel, XPT2046 controller and SS-5GLC switch as in [#28](README.md#clean-armbian-debian).
The PCB revision remains unconfirmed. The test used the [board wiring](../hardware.md)
and [procedure and tools at fb5aa38](https://github.com/pOmelchenko/nanopi_zero2/tree/fb5aa38ce5c9ca16c5463375a9398329e92ffbf2).
All 16 entries in `tools/SHA256SUMS` passed on the host.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| [Community 26.11.0-trunk.137, Resolute Minimal, current 6.18.64](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz) | 372862608 | `85ded87b0e541657481cadf1a05b9bf4ca7e01c605e700f1bfb1581e8bdd71cc` |
| Decompressed image | 2592079872 | `18b9b1428a7f6f9eb176ab34e2bc6883ec96acbb571c6545c5763c11788c66f1` |

The downloaded archive matched the [published digest](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.sha).
`gpgv` verified the [detached signature](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.asc)
against the previously trusted key `DF00FAF1C577104B50BF1D0093D6889F9F0E78D5`.
The two catalog links may change. Both image GPTs and partition array CRCs passed.

The operator authorized reuse of the 31268536320-byte card. A temporary
Python 3 writer used the standard `lzma` module and `os.pwrite` on the
previous Debian eMMC system with the archive in RAM. It checked the
media type, controllers, sizes, hashed card identifiers and mounts, opened
the native SD device exclusively, cleared the obsolete backup GPT at the
physical end, and wrote the stock image from byte zero. After `fsync` and
`BLKFLSBUF`, every block in the image range matched a fresh decompression.
The readback SHA-256 also matched. No SSH keys, network settings or overlays
were injected before boot. This measurement covers the native slot only.

## First login and transfer

The operator completed the native wizard, configured Wi-Fi and added an SSH
public key manually. The user had sudo access and `en_US.UTF-8`. Exactly one
locale was enabled in `/etc/locale.gen`. NTP synchronized. The active zone was
`Europe/Moscow` (MSK, UTC+03) even though the legacy `/etc/timezone` file
still contained `Etc/UTC`. No local repair was needed for the observed clock.
The operator's exact wizard responses were not recorded.

Before installation we checked both devices' controllers, types, sizes
and mounts again. No eMMC partitions were mounted. The SD bootloader matched
`idbloader.img` at 32 KiB and `u-boot.itb` at 8 MiB.
`armbian-install --api detect` identified the unused 250139901952-byte MMC.
The installer came from `armbian-bsp-cli-nanopi-zero2-current`
`26.11.0-trunk.137`. Its SHA-256 on both systems was
`e43a9f416b8f66b37a260074474e5bb627565ab2d9863f60a068858b097ea746`.
`armbian-config` was `26.8.0-trunk.426.1120.024927`.

The installer, its two configuration libraries, the loader script, both
loader files and the stock exclusions matched the reviewed [Debian transfer](README.md#backup-and-installation-checks).
Ubuntu `boot.scr` and `uInitrd` differ from Debian.

| Ubuntu boot file | SHA-256 |
| --- | --- |
| `Image` | `870b44c523ae58c50f9ec58b06842c6a323e95794bb4c0f1339366bc1ebb5604` |
| `boot.scr` | `3c7a49b53224ffdfcf10090e93ba3d2f9d8f01512191a261d58ca83cc3488c4a` |
| `uInitrd` | `9d1f584382740189ad2da029506fec6a1d8c72b4c5aad4d5b52a66762c1a561c` |

The dry run added `/var/tmp/*` to a temporary copy of the exclusions.
Account, network and SSH files were included. No raw image or recovery
payload was selected.

The owner authorized replacing Debian. The host retained the partition map,
the signed Debian installer and the [earlier factory Ubuntu recovery set](README.md#backup-and-installation-checks).
Its manifest, partition checksums, GPTs and compressed userdata stream
passed offline checks. The configured Debian system was not backed up.
The Ubuntu microSD remained available for rescue. No full restore was tried.

The `plan` API printed `msdos`. The real `emmc` path inherited the SD's GPT
through `install_source_table_type`, confirmed by the installation log
and readback. The installer ran
with `--boot emmc --fs ext4 --yes` and exited with status 0. One ext4 partition
started at 16 MiB. Both U-Boot components matched the source files. The
read-only `e2fsck -fn` completed all five passes. The root UUID differed
from both SD partitions and the old eMMC root. The new `fstab` and
`armbianEnv.txt` referenced it without an SD mount for `/boot`.
Kernel, initrd, boot script, DTB, user files, SSH and Netplan files
matched the card. Both Netplan YAML files had mode 0600.
Neither hardware boot partition changed.

## Standalone boot

The operator removed the card with power disconnected. Both SSH paths
worked with the same host key before and after the transfer.

| Observation | Stock microSD | First cold start from eMMC |
| --- | --- | --- |
| Root | SD partition 2, ext4 expanded from 2037383168 to 30400315392 bytes | MMC partition 1, ext4, 250122076160 bytes |
| Boot files | SD partition 1, 512 MiB ext4 | Same MMC partition as root, SD absent |
| Controller | `ffc30000.mmc` | `ffbf0000.mmc` |
| OS | Ubuntu 26.04, Armbian `26.11.0-trunk.137`, build `1ce67c259` | Same release |
| Kernel | `6.18.64-current-rockchip64` | Same kernel |
| SPI and inputs | No SPI devices, only two ADC key inputs | Same |
| Temperature | TSADC disabled, no thermal zone | Same |
| Swap | `zram0` 1009320 KiB, swappiness 100 | Same defaults |

Both systems used `rockchip/rk3528-nanopi-zero2.dtb` with SHA-256
`b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573`.
The four overlays compiled identically with DTC on the host and the board.
Offline composition confirmed the SPI1 mapping, both chip selects, touch
IRQ and pen sense, button polarity and debounce, and the thermal channel.

## Ubuntu packages and SPI

The stock image included DTC `1.7.2-2ubuntu1` and the GPIO command-line tools.
Python could not import `gpiod`. APT installed `python3-libgpiod`,
`python3-pil`, `python3-spidev`, `fonts-dejavu-core`, `spi-tools`,
`evtest` and 23 dependencies, with zero upgrades or removals. The system interpreter was `/usr/bin/python3` 3.14.4.
Ubuntu package `python3-libgpiod` `2.2.1-3build1` provided
`/usr/lib/python3/dist-packages/gpiod/__init__.py`. It reported
`gpiod.__version__ == "2.2.0"` and exposed `request_lines`.
No virtual environment or pip override was used.

The physical SPI1 controller at `ff9d0000.spi` appeared as Linux bus 0.
GPIO4 was `ffb20000.gpio`, with offsets 0, 4 and 22 free before setup.
GPIO1 offset 12 was free. The first restart exposed only `/dev/spidev0.0`.
After boot, `armbian-hardware-optimization` removed blank lines and rewrote
`usbstoragequirks` last. The order changed while all previously configured
values remained identical.

The operator confirmed the seven bars, label, orange diagonals and grey
grid and the complete `Привет!` message at 500 kHz. A timer in the first
local wrapper stopped the sequence after the table. Running the sequence again
with a Python timer on the board produced both frames.
The CS0 error and timeout counters stayed at zero.

## Touch

Replacing the display-only overlay with `rk3528-spidev-touch` left CS0
available and bound `ads7846` on CS1. GPIO4 line 4 was the active-low
pen input. A second reader opened the named evdev device without grabbing
it. It counted `BTN_TOUCH` transitions independently of accepted targets.

| Test | Physical taps reported | Accepted targets | Observed down/up pairs |
| --- | ---: | ---: | ---: |
| Five targets | 5 | 5 | 5 |
| Nine targets in order | 9 | 9 | 9 |
| Nine in reverse order | 9 | 9 | 10 |

The operator saw `EVDEV TOUCH OK`. The fitted five-point maxima were
3.37 px in X and 3.03 px in Y. With the coefficients from pass A held
fixed, the radial RMS / maximum errors were 2.72 / 3.69 px on A and
2.47 / 4.46 px on B. Observed X was 120–3300 within 0–3550, Y was
362–3632 within 350–3650. No new SPI errors or timeouts appeared.

The extra pair occurred near the upper-left target at the end of B.
One release preceded the final target-ready log line by 1.01 s. A second began
9.03 s after the preceding release. The application accepted the latter.
There is insufficient evidence to identify a physical cause. No new
events were seen in the last 10 s of observation.

After adding the button, a targeted repeat at (18, 18) produced one
down/up pair for the single stylus tap reported. The raw sample was
(281, 365). The additional pair seen in B did not recur in this check.

## Button

The named GPIO keys input reported active-low GPIO1_B4, code 148 and
20 ms debounce. The operator reported four presses without touching the
panel and four while holding a finger on it. From the counter's ready
message at 179.883 s of uptime, the independent reader counted eight
complete pairs. The application displayed every integer from 1 through 8.
The operator confirmed the final yellow 8.

| Counter range | First three press durations (s) | Hold (s) | Touch |
| --- | --- | ---: | --- |
| 1–4 | 1.35, 1.52, 1.48 | 2.96 | None |
| 5–8 | 1.38, 1.29, 1.46 | 4.47 | All four inside one 16.64 s contact |

The continuous observer recorded nine button pairs across the entire
session. One extra pair at 174.636–176.558 s ended before the counter
was ready. It did not count toward the eight presses above. The operator
did not separately confirm this early pair. The final 10 s were quiet.
Neither chip select reported errors or timeouts.

## Shared SPI and temperature

The final overlay enabled TSADC channel 0 for `soc-thermal`. Comparing
the sorted merged trees showed only the TSADC status change against
the configuration with display, touch and button. An independent reader
sampled the zone and SPI counters once per second and logged both inputs.

At 500 kHz a temporary Python harness called `show_region` on a 160 × 32
pixel rectangle at (40, 232). It moved a bar and showed elapsed time and
both counters. In 300.167 s it completed 1,620 updates, averaging 5.40
partial updates/s. This rate applies only to the rectangle.

The operator saw the bar move and the counters reach T1 and B1. The
reader recorded one 5.291 s contact containing one 1.086 s press and
release. During those intervals 27 and 5 complete region transfers
respectively fit between the observed edges. There were no other pairs
in the 340 s observation, which covered at least 10 s on either side of
the test. Both chip selects stayed at zero errors and timeouts.

The nearest readings before and after the animation were 45.555 and
45.000 °C. During the animation the range was 44.375–47.777 °C.

## Rollback and restarts

After stopping the test clients we checked the working configuration
and each installed overlay against the saved files. We restored the
original eMMC `armbianEnv.txt` and removed only the files installed for
the trial and the empty overlay directory. The added APT packages stayed
installed. Following a reboot the boot file matched the original byte for
byte. SPI1 and TSADC were disabled again. The only two input devices were
the original ADC keys. The SPI and thermal devices were absent, the four
GPIO lines were free and SSH worked over Ethernet and Wi-Fi.

We checked the combined tree offline again, installed the three overlays
for shared SPI, FPC14 and TSADC, and rebooted. The boot configuration
matched the one used for the five-minute test. The commands in the
[Ubuntu guide](../../guides/armbian-ubuntu.md) found one input of each
expected name and confirmed the drivers and temperature.

We ran the [short check](../../development/clean-images/checks.md#short-check)
with the stylus and finger steps separated. After the fifth target the
operator set down the stylus. With the counter at zero, the operator held
a finger anywhere on the panel, pressed and released the switch and then
lifted the finger. A temporary script added `Привет!` before displaying
the full test pattern. The counters and temperature below come from the
independent reader. X and Y are the largest fitted errors on five targets.

| Boot | Stylus + finger pairs | Button pairs | Final contact / press (s) | X / Y (px) | SoC range (°C) |
| --- | --- | --- | --- | --- | --- |
| Reboot after reapplying overlays | 5 + 1 | 1 | 5.299 / 1.563 | 1.36 / 1.89 | 44.375–48.333 |
| Cold start after power removal | 5 + 1 | 1 | 5.714 / 1.486 | 2.81 / 1.64 | 43.750–46.111 |

The operator confirmed the five targets, the change to 1, the complete
Cyrillic message and the intact table after each boot. Each press and
release fell inside the sixth contact. Both runs had at least 10 s of
quiet before and after the actions. Both SPI devices transferred data
with zero errors or timeouts.

Both boots used the same eMMC root and boot settings with no card.
Ethernet and Wi-Fi SSH reached the same installation on each boot.
The input names were unique. The configuration and overlay files still
matched after power removal. We stopped the temporary tests and left
the three overlays enabled, the counter manual and zram at its defaults.

## Scope

This is the first clean Ubuntu run for [the four-OS plan](https://github.com/pOmelchenko/nanopi_zero2/issues/26).
The installation and both restarts were tested on this fixture. The
[updated guide](../../guides/armbian-ubuntu.md) still needs an independent
replay starting from stock media under #7. The rollback tested the
peripheral configuration only. It did not restore the former OS.
[Direct USB-C installation](https://github.com/pOmelchenko/nanopi_zero2/issues/31)
and unattended display startup were outside the run.
