# Проверенные конфигурации NanoPi Zero2

Результаты относятся к указанным образам и дисплею
`2.8" TFT 240xRGBx320 V1.1`. Они задают границы применимости руководств.
Незавершённые проверки перечислены в [разработке](../../development/README.md).

## FriendlyElec Ubuntu — физическая проверка 2026-08-01

| Параметр | Конфигурация |
| --- | --- |
| SBC | FriendlyElec NanoPi Zero2 / RK3528 |
| ОС | Ubuntu 24.04.3 LTS, `ubuntu-noble-core-arm64`, arm64 |
| Ядро | `6.1.141`, FriendlyElec build `#27` |
| Python | 3.12.3; libgpiod 2.2.1 в venv |
| Накопитель | eMMC 233 GiB; раздел `resource` определялся по PARTLABEL |
| Kernel source | `221af17f44d3b513b53b694d5b41614e53c5ab1b` |
| Дисплей | SPI1 CS0, `/dev/spidev1.0`, 1 MHz; RESET FPC23, DC FPC25 |
| Тач | SPI1 CS1, `ads7846`, `ADS7846 Touchscreen`, в этом прогоне `/dev/input/event2` |
| IRQ | FPC4 / GPIO4_A4, active low |

### Результат дисплея и DTB

| Этап | Статус |
|---|---|
| Инвентаризация голой Ubuntu 24.04.3 | Выполнена по SSH |
| SPI1 в исходном DTB имеет `disabled` | Проверено на работающей плате |
| GPIO4 соответствует `/dev/gpiochip4` | Проверено на работающей плате |
| Vendor patch применяется к kernel tree | Проверено через `git apply` |
| Python-скрипт с `--bus 1 --reset 0` | Проверено на дисплее |
| Нативная сборка DTB и `resource.img` на NanoPi | Выполнена |
| Загрузка изменённого `resource.img` | Выполнена, `/dev/spidev1.0` создан |
| Вывод тестовой таблицы и кириллицы | Выполнен на 1 MHz |
| Проверка SSH и `dmesg` после вывода | Выполнена, ошибок нет |
| Сборка полного eFlasher Ubuntu image | Не выполнена |

### Результат совместной работы с XPT2046

- Дисплей на CS0 работает при активном `ads7846` на CS1.
- Ядро выдаёт X `0..3550`, Y `350..3650`, pressure `0..2000`, BTN_TOUCH press/release.
- Точные нажатия на пять экранных мишеней дали максимум линейной ошибки `2.1 px`.
- IRQ-счётчик не изменился за пять секунд без касаний (`delta=0`).
- После контрольной перезагрузки дисплей и input-устройство поднялись вместе.

Device Tree и коэффициенты конкретного экземпляра:
[справочник дисплея и тача](../display-and-touch.md). Пяти-точечный прогон
не заменяет длительную нагрузку и расширенную калибровку.

### Хеши образов этого прогона

| Артефакт | SHA-256 |
| --- | --- |
| Заводской раздел resource | `553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297` |
| Display-only resource.img, запись и readback | `0fa020c4b3d754efd39ad543dbf43a6a1c5cd9eb719408c65faf03caae021df1` |
| Совместный resource.img display+touch | `4c34f6602fa120ad5599e6502348b62cd3a444bc832cf37a13590fc6f86543c4` |

Эти значения идентифицируют конкретный проверенный образ, а не все релизы
FriendlyElec. Оригинальные образы и raw JSON измерений в репозитории
не сохранены; результаты представлены описанием прогона.

## FPC14 header button on FriendlyElec Ubuntu · 2026-12-13

Follow [qualification issue #2](https://github.com/pOmelchenko/nanopi_zero2/issues/2)
for the counted repeat with touch input and latency measurements.

NanoPi Zero2, Ubuntu 24.04.3 arm64, kernel `6.1.141 #27`, 233 GiB eMMC.
The [button build](../../guides/ubuntu-gpio-button.md) used
[board tools at 46e8d2b](https://github.com/pOmelchenko/nanopi_zero2/tree/46e8d2be7de0fb450b07d9b818c3a7d3a40f16af)
and FriendlyElec kernel `221af17f44d3b513b53b694d5b41614e53c5ab1b`.

| Artifact | SHA-256 |
| --- | --- |
| Original 16 MiB `resource` on the board and backup on the workstation | `4c34f6602fa120ad5599e6502348b62cd3a444bc832cf37a13590fc6f86543c4` |
| `resource.button.img` | `6e6e9f205501d6aed2f60615bd530041b0d778775fb14d019df622b376ef73e4` |
| `rk3528-nanopi-rev01.dtb` with the button | `af01f4b303e450d3e355974642998c6531f1a8a793279234331b6e1ace7902db` |

The native build matched the installed `spi1-touch` DTB byte for byte.
Unpacking both images and comparing the 40 files showed only the board
DTB changed. The new nodes select GPIO1 line 12, pull-up, active low,
`KEY_PROG1` (148) and a 20 ms debounce interval. Rebuilding from the
button image produced identical bytes. An existing output was rejected.

The same build also matched the archived factory and display-only
backups listed above. Those two variants were build-tested only.

Only the `spi1-touch` variant was written to eMMC. Direct readback
matched the new image before reboot. The partition still matched after
boot. Linux registered `NanoPi Zero2 header button` at `event2` and
`ADS7846 Touchscreen` at `event3`. The latter previously used `event2`.
Select input devices by name. The display node `/dev/spidev1.0` was present.
Touch coordinates were outside the scope of the button run.

With the switch disconnected, pinctrl reported pull-up on GPIO1_B4 and
debugfs showed an active-low IRQ input at high level. The live Device Tree
specified 20 ms. The evdev capability bits included `KEY_PROG1` and excluded
`EV_REP`. The key was released and the input stream and IRQ counter stayed
idle for 10 seconds. A separate 30-second run of `button_counter.py`
selected the button by name and reported no presses or releases.

### Physical button and ILI9341 counter

After shutdown and power removal, the operator connected a normally open
switch between FPC14 and FPC16. The board booted with the same partition
digest. The [color counter](../../guides/ubuntu-gpio-button.md#color-counter-demo)
ran as a transient `nanopi-button-demo` service using the display environment
with Pillow 10.2.0 and libgpiod 2.2.1. The three deployed scripts matched
the [tool hashes](../../../tools/SHA256SUMS) for this change.

The first 28 cycles in the service journal contained 28 alternating
`KEY_PROG1` press/release pairs, zero repeat events and one completed
display update per press. The first 27 holds lasted 97–181 ms. The 28th
lasted 3.255 s and incremented the counter once. The operator confirmed
that both the number and color changed. The service had no restarts and
the kernel reported no SPI transfer errors.

The following excerpt records the first 28 down-to-up intervals from
`journalctl -b -u nanopi-button-demo -o cat`, in milliseconds rounded to
the nearest millisecond. Frame completion counts ran from 1 through 28.

```text
  1–10   181 133  98 137 123 156 165 136 125 149
 11–20   129 129 139 105 100 131 124 145 115 113
 21–28   121  97 151 144 122 124 137 3255
```

The raw button IRQ count rose from 1170 to 1216 between the snapshots
after cycles 27 and 28. Only one down/up pair reached evdev in that
interval. Raw interrupts can include contact chatter. These samples do
not isolate individual electrical edges. The intervals measure how long
the button was held. They do not measure latency. The operator confirmed
the long hold. No independent count of the first 27 presses was recorded.
The touchscreen was registered throughout this run. No touches were
recorded as part of this sample.

## Resource recovery from microSD

On 2026-12-13 the [recovery test](https://github.com/pOmelchenko/nanopi_zero2/issues/5)
used an isolated NanoPi Zero2 with the same Ubuntu 24.04.3 arm64 base,
FriendlyElec kernel `6.1.141 #27` and 233 GiB eMMC as the FPC14 test.
The [ILI9341 and XPT2046](../display-and-touch.md) shared SPI1. The
SS-5GLC switch connected FPC14 to FPC16. The [board package](https://github.com/pOmelchenko/nanopi_zero2/tree/578f471a5631d0d78da043128377c51986d25fcc)
pins kernel source `221af17f44d3b513b53b694d5b41614e53c5ab1b`.
The [microSD procedure](../../guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd)
used [FriendlyElec sd-fuse_rk3528](https://github.com/friendlyarm/sd-fuse_rk3528/tree/b35de9f870e0a0702ea33369154c9ec12494bcd1).

| Partition | SHA-256 |
| --- | --- |
| Factory `resource` | `553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297` |
| Working display, touch and button `resource` | `6e6e9f205501d6aed2f60615bd530041b0d778775fb14d019df622b376ef73e4` |
| eMMC `kernel` | `349fbd72d020d72bdef925f8b03e76b4614f4c8bf35290d42461796b73df48a5` |

The [backup check](https://github.com/pOmelchenko/nanopi_zero2/issues/5#issuecomment-7669606424)
verified all 40 entries. Only `rk3528-nanopi-rev01.dtb` differed.
The [recovery card](https://github.com/pOmelchenko/nanopi_zero2/issues/5#issuecomment-7669966736)
booted from its own rootfs on `/dev/mmcblk0p8` with Ethernet SSH and no eMMC
mounts. The SD and eMMC each had a `resource` label. The matched eMMC target
was `/dev/mmcblk2p4` at sector 40960.

The factory write passed direct readback of all 16,777,216 bytes. With the
card removed, SSH returned on eMMC and both factory and kernel digests
matched. SPI1 was disabled. Only `adc-keys` and `adc2-keys` remained.

A second SD boot confirmed the factory bytes before the return write.
Direct readback then matched the working image byte for byte. The kernel
partition and SD resource retained their recorded digests on both passes.
After card removal, Ethernet SSH returned on eMMC. The running system
reported `storagemedia=emmc`, `root=/dev/mmcblk2p8`, SPI1 enabled,
`/dev/spidev1.0`, `ADS7846 Touchscreen` and `NanoPi Zero2 header button`.
The working image and kernel hashes matched again.

The operator confirmed the blue `TOUCH CENTER` prompt and green `TOUCH OK`
after a single tap. The event stream contained one press and release.
Pressure returned to zero. The next 10.202 s produced no extra event or
IRQ increment. At 1 MHz the [button demo](../../guides/ubuntu-gpio-button.md#color-counter-demo)
displayed 1, 2 and 3. The two short presses and hold lasted 0.499, 0.569
and 3.701 s. The operator saw 3 on yellow. The service stayed active with
zero restarts. The [test report](https://github.com/pOmelchenko/nanopi_zero2/issues/5#issuecomment-7670657781)
includes the checksums of the touch record and button event excerpt.

The SD root was read-only with empty userdata. First-use, logind, time sync,
rfkill and log saving failed on that system. Allow for slow SSH login and
use the workstation clock for evidence. The first shutdown reported a
logind timeout. The second used the systemd poweroff target directly.
This exercise covered two known images on one healthy board. A corrupt
bootloader, damaged partition table and full OS recovery remain untested.

## Ubuntu installer on microSD

On 2026-12-13 [#4](https://github.com/pOmelchenko/nanopi_zero2/issues/4)
tested the [packaged installer](https://github.com/pOmelchenko/nanopi_zero2/blob/a6ce3d5006ba9d6e6b8aee2b6ae21f383a9f3217/tools/target/enable_spi1.sh)
on the [recovery fixture](#resource-recovery-from-microsd). Both modes used
Ubuntu 24.04.3 arm64, kernel `6.1.141 #27` and the same ILI9341/XPT2046
[SPI1 harness](../display-and-touch.md). The card retained its rescue marker
and SSH configuration. Each mode started with the same factory resource,
a fresh writable OS layer and a clean checkout of the pinned kernel from
cached Git objects. The installer ran apt and its native build each time.

The [preflight](https://github.com/pOmelchenko/nanopi_zero2/issues/4#issuecomment-7670838243)
tested the ambiguous case with both resources write-protected. The installer
refused two targets and left both hashes unchanged. For the actual writes,
the fixture booted from the card with its own userdata. The unused eMMC
controller was temporarily detached after verifying the physical devices
and checking for mounts, swap and active holders. The card was the sole
visible target. Keep the [recovery procedure](../../guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd)
available before installing.

| Run | Partition SHA-256 | Result after repeat and reboot |
| --- | --- | --- |
| [Display only](https://github.com/pOmelchenko/nanopi_zero2/issues/4#issuecomment-7671007602) | `0fa020c4b3d754efd39ad543dbf43a6a1c5cd9eb719408c65faf03caae021df1` | SPI1 CS0 and `/dev/spidev1.0`, no CS1 touch node or autoload file |
| [Display and touch](https://github.com/pOmelchenko/nanopi_zero2/issues/4#issuecomment-7671426232) | `4c34f6602fa120ad5599e6502348b62cd3a444bc832cf37a13590fc6f86543c4` | CS0 display, one `ADS7846 Touchscreen` on CS1 and one `ads7846` autoload entry |

Both backups matched the factory digest above. Direct readback matched
each generated image, and all 39 other payloads were unchanged. Each
[mode](../../guides/ubuntu-spi.md#choose-the-installation-mode-before-writing)
used `bash enable_spi1.sh --install --work-dir "$PWD"` in its own work
directory, adding `--touch` for the second mode. After a separate reboot,
the same command returned without another run or backup. The resource and autoload contents
were unchanged. A second reboot confirmed the same devices by name. Neither
installer mode adds the FPC14 button. A separate attempt to add `--touch`
to the display-only image stopped at the factory DTB comparison.

The operator verified a full display-only pattern at 500 kHz. At 1 MHz,
two transfers showed green and purple areas in the lower checkerboard.
One diagnostic with a separate address window for each row removed the
large patches. See the [transfer comparison](#ili9341-transfer-comparison)
for the repeat counts and operating limit.

After the touch repeat, `test_xpt2046.py --bus 1 --reset 0 --speed 500000`
completed five press/release pairs. The operator saw the green success
screen. Maximum absolute residuals on the five fitted points were 4.536 px
on X and 4.393 px on Y. A 10.201 s idle check recorded zero extra IRQs and
input events. The test excluded the initial remote Git fetch, the combined
`--reboot` flag and installer writes to eMMC.

## ILI9341 transfer comparison

On 2026-12-13 [#13](https://github.com/pOmelchenko/nanopi_zero2/issues/13)
compared the same 240 × 320 pattern on the NanoPi Zero2 with the
[shared harness](../display-and-touch.md) unchanged. **Use 500 kHz for
initial visual checks on this setup.** It passed on both boot configurations.
The full-frame path at 1 MHz failed twice on the display-only boot.
The [bench report](https://github.com/pOmelchenko/nanopi_zero2/issues/13#issuecomment-7671940465)
includes the frame order, timings and evidence checksums.

Both systems ran FriendlyElec Ubuntu 24.04.3 arm64, kernel `6.1.141 #27`.
The [display-only microSD run](https://github.com/pOmelchenko/nanopi_zero2/issues/4#issuecomment-7671007602)
kept the XPT2046 wired with no CS1 node. The [eMMC button build](#physical-button-and-ili9341-counter)
had the display on CS0, `ads7846` on CS1 and the FPC14 button. Both used
the same [display script](https://github.com/pOmelchenko/nanopi_zero2/blob/f439e7041b5d676813b49979fa108348a7dcce22/tools/target/test_ili9341.py)
and generated the same 153,600 RGB565 bytes before SPI transmission.
Their SHA-256 was `96e9a3742c94fd149b359d1fdbe039f0b2416824314e3b801cac459c18372e93`.

### Visual results

Counts show passes / failures for the lower checkerboard and diagonals.
A pass required aligned cells, no broad green or purple patches and no
blue sections in the orange diagonals. The photos also showed fine lines.
Two pre-reboot shots had glare over the upper bars. The counts cover the
reported defect, without certifying every pixel.

| Requested speed and address window | Display only, microSD | Display and touch, eMMC | Same eMMC after reboot |
| --- | --- | --- | --- |
| 1 MHz, full frame | 0 / 2 | 2 / 0 | 1 / 0 |
| 500 kHz, full frame | 1 / 0 | 2 / 0 | 1 / 0 |
| 1 MHz, one window per row | 1 / 0 | 2 / 0 | 1 / 0 |

The microSD column reuses four held frames from #4. The white screen
reported around a reboot had no confirmed inspection interval and is
excluded. On eMMC the operator advanced each held frame with the button.
The [row diagnostic](../../guides/troubleshooting.md#compare-ili9341-address-windows)
kept the same 320 writes of 480 bytes each. It sent new column, page and
memory-write commands for each row. Each visual run started with panel
initialization. CS1 had no traffic during any of the nine eMMC draws.

### SPI and touch observations

Separate eMMC traces before reboot recorded CS0 selection, DC writes
and SPI transfer start and stop events. Each transfer had its own CS
assertion and release. DC was low for commands and high for data.
All address arguments and the first 64 bytes of every pixel row matched
the expected data in all three traces. These additional frames were
excluded from the visual counts.

| Mode | Transfers | TX bytes including commands | Median 480-byte transfer | Median time between row starts |
| --- | ---: | ---: | ---: | ---: |
| 1 MHz, full frame | 325 | 153,611 | 3.881 ms | 5.051 ms |
| 500 kHz, full frame | 325 | 153,611 | 7.722 ms | 8.889 ms |
| 1 MHz, row windows | 1,920 | 157,120 | 3.894 ms | 5.669 ms |

After reboot, the 500 kHz full frame took 2.842 s. Three 160 × 88
updates at (40, 208) took 524.32–530.13 ms each. A stylus contact on the
target produced one press and release with coordinates and pressure.
The green `TOUCH OK` panel appeared, then the original checkerboard and
diagonals returned. The following 10.014 s had zero input events and
zero additional touch IRQs. Neither SPI device reported errors or timeouts.

These timings come from the host. There was no signal capture at the
panel. A one-byte offset inside a constant RGB565 run would turn the two
grays `31a6` and `94b2` into `a631` and `b294`, and orange `fd20` into blue
`20fd`. This is consistent with the colors, but does not establish a lost
byte. Row windows change both addressing and timing. Boot medium and
device tree also differed. The tests establish a working setting on this
harness. The electrical cause and maximum reliable speed remain unknown.

## Armbian on microSD

On 2026-12-13 the NanoPi Zero2 (RK3528) ran the
[display and touch procedure](../../guides/armbian-spi.md) for
[#6](https://github.com/pOmelchenko/nanopi_zero2/issues/6).
The board PCB revision and separate touch chip revision were not recorded.
The `2.8" TFT 240xRGBx320 V1.1` panel used the unchanged
[shared SPI1 harness](../display-and-touch.md). ILI9341 CS0 was on FPC21,
XPT2046 CS1 on FPC22 and IRQ on FPC4. Display SDO stayed disconnected.

### Tested inputs

The [NanoPi Zero2 Community rolling build](https://armbian.com/boards/nanopi-zero2)
was [Debian 13 Trixie Minimal, 26.11.0-trunk.137](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz)
from 2026-11-20. The running image reported build commit `1ce67c259`
and kernel `6.18.64-current-rockchip64`. Both overlay sources and the
two Python tests are pinned at
[`027f3bb`](https://github.com/pOmelchenko/nanopi_zero2/tree/027f3bbf3b288f5d1d654ee3022a640ce00866ee/tools/target)
with [source hashes](../../../tools/SHA256SUMS). The test used
`dtc` 1.7.2, python3-libgpiod 2.2.1, python3-spidev 3.6 and Pillow 11.1.0.

| Artifact | SHA-256 |
| --- | --- |
| Signed release archive (.img.xz) | `928d70d6b4286900a67b7384c47ab7340353a9c8e9bdd699dd5586af82b5cbcd` |
| Unmodified .img | `0264cd6f61f983c4511fb7ff5653f8100e55949c0fc089149015e49fa03b724e` |
| Kernel Image | `870b44c523ae58c50f9ec58b06842c6a323e95794bb4c0f1339366bc1ebb5604` |
| rk3528-nanopi-zero2.dtb | `b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573` |
| rk3528-spidev.dtbo | `179555e3fa1ec7a69018ed3a9b06715e805a33892541187bc5310f0dffbb3913` |
| rk3528-spidev-touch.dtbo | `cbf834dc7ab143b9f04e1be9f41ef2d5783cc9acc46d42ff5937f36f89383478` |
| ads7846.ko | `24db4001615428b3205196882c16ddfda81ca183f0b2561ed14a32104562524b` |

The archive matched the published digest and detached signature.
The bench copy included first-boot SSH provisioning, a card marker and
the CS0 overlay before the first boot. All 2,596,274,176 staged bytes
matched on readback. The board used the card for both root and boot
across three boots. The eMMC partitions stayed unmounted under Armbian.
Both overlays compiled on the board and applied independently to the
stock DTB with `fdtoverlay`.

### Physical checks

1. **Display alone.** Only `spi0.0` bound to `spidev`. At 500 kHz the
   operator confirmed seven bars, readable text, orange diagonals and an
   aligned gray checkerboard. CS0 recorded 153,698 TX bytes including
   initialization and zero RX bytes.
2. **Display and touch.** Replacing the overlay and rebooting brought up
   `ads7846` automatically on `spi0.1` with active-low `pendown` on
   GPIO4_A4. Five stylus contacts produced five `BTN_TOUCH` press/release
   pairs and the operator saw the green `EVDEV TOUCH OK` screen. The
   advertised X, Y and pressure ranges were 0–3550, 350–3650 and 0–2000.
   Active pressure across the five contacts was 881–1539 and returned
   to zero each time. Maximum fit residuals on those same five points
   were 3.61 px on X and 1.22 px on Y.
3. **Repeat after reboot.** The same drivers bound again. A passive evdev
   reader used monotonic timestamps while CS0 repeatedly updated a 160 × 32
   region at (40, 232) at 500 kHz. One 4.067 s hold produced one press,
   331 held reports and one release. Twenty complete updates fell inside
   the contact interval, taking 188.84–193.96 ms each. The operator saw
   the marker move during contact and a green `TOUCH OK` checkmark after
   release. Pressure ranged from 867 to 1552 and returned to zero.

Both shared-bus runs had zero SPI errors and timeouts on both devices.
The Linux IRQ changed from 56 to 63. Its count increased by 5,339 for
the five taps and 10,385 for the hold. Each 10.2 s idle window after
release had zero new interrupts and zero input events. The reason for
the high active interrupt count remains open.

| Local evidence | SHA-256 |
| --- | --- |
| Five targets | `fc5662e37862cd3066ebb0667f6f120232d66926012d8f32e63c3cc6c695ed1a` |
| Passive evdev and IRQ log | `26e0e3add7bad1d9f645a9263a7895df1daeec89c95032efc7acab8a1c83ac30` |
| Post-reboot contact and display timings | `5feb46a0d558b6ed75c3901be010b83d75fde9bccd9643f8fa2b3f42ddc41667` |

Reversing the overlay token reproduced the saved display-only
configuration byte for byte in a comparison. The last boot retained
the combined overlay. See [rollback](../../guides/armbian-spi.md#roll-back).
This run leaves independent calibration accuracy, sustained throughput
and later rolling images unverified. The FPC14 check below used an
additional overlay in a separate boot.

## FPC14 on Armbian microSD

On 2026-12-13 the [same Armbian card and V1.1 panel](#armbian-on-microsd)
booted with the separate [FPC14 overlay](../../../tools/target/overlays/rk3528-fpc14-button.dts)
beside `rk3528-spidev-touch`. The SS-5GLC switch remained between FPC14
and FPC16. The [counter procedure](../../guides/armbian-spi.md#add-the-fpc14-button)
uses Linux bus 0 and 500 kHz.

The overlay compiled identically on the workstation and the board.
`fdtoverlay` applied it to three copies of the pinned DTB. Only the
combination with display and touch booted in this check. The base and
CS0-only combinations were offline checks.

| Artifact | SHA-256 |
| --- | --- |
| rk3528-fpc14-button.dtbo | `4c11b7ea8e82a489d075dd92a3ede698476b6c5b1aa2f99648fc2f0a60d4d445` |
| Combined DTB from fdtoverlay with display, touch and button | `adc63c618356c2bfdb4de6b0adeb582fd75b2513ca92e6ffd727dd9ba813f86d` |
| button_display.py | `22766cffd55160a12e8b5fadfa029597c870a5c5730d2481802d87e1683625f5` |

The running tree selected GPIO1_B4 with a pull-up, active-low input,
code 148 and a 20 ms debounce interval. Linux registered
`NanoPi Zero2 header button` as `event0` with repeat disabled.
`ADS7846 Touchscreen` moved from `event2` to `event3`. Both readers
found their devices by name. The initial counter frame completed with
153,698 TX bytes and no SPI errors. No key interrupts or events were
observed during the first three idle minutes.

The operator confirmed five physical presses followed by a sixth while
holding the stylus on the screen. The manual demo logged six
`KEY_PROG1` presses, six releases, no repeats and a completed display
update for every count from 1 to 6. The fourth press lasted 5.048 s.
The operator confirmed the change from mint 5 to coral 6.

The first touch observer had timed out before the initial five presses.
A new passive reader recorded the sixth press and release on the same
monotonic clock as one 7.663 s stylus contact. The full 4.016 s button
hold occurred during that contact. Touch pressure returned to zero.
There were no extra key or touch events and no new touch interrupts
during the next 10.024 s. Neither SPI device reported errors or timeouts.

Across the six presses, the time from the evdev key-down timestamp to
the journal entry after both display writes was 1.266–1.286 s (median
1.270 s). This includes rendering, transfers and logging. The panel's
optical response time was not measured. The demo processes events synchronously.
The third release occurred during a draw and reached the log about
516 ms after its event.

| Local evidence for [#17](https://github.com/pOmelchenko/nanopi_zero2/issues/17) | SHA-256 |
| --- | --- |
| Six key cycles and display completion times | `01defb92d0b96a736690732e99a8940a52939bcf1e2fd453f65350123eb2ac07` |
| Sixth key cycle, stylus contact and idle window | `5ea8b4ee7e4dce36666dcfb52d8ea406ade70b4fb432145cff6cb93718df9763` |

This result covers a manually started demo on the specified microSD
image. No startup service was enabled.

## Armbian on eMMC

On 2026-12-13 [#19](https://github.com/pOmelchenko/nanopi_zero2/issues/19)
used the [eMMC procedure](../../guides/armbian-emmc.md) on the same
NanoPi Zero2, V1.1 panel and SS-5GLC switch as [the microSD run](#fpc14-on-armbian-microsd).
The [source image and DTB](#tested-inputs) were Armbian Community
`26.11.0-trunk.137`, Debian 13 Trixie Minimal, kernel
`6.18.64-current-rockchip64`. The two active overlays and manual demo
matched [board revision 5e7f656](https://github.com/pOmelchenko/nanopi_zero2/tree/5e7f656ac3ac46d2c1cb0a4ebcfd0f9a0e6744b7/tools).
The PCB revision was not recorded.

### Backup and installation checks

The 31.3 GB card provided root and boot. The 250 GB eMMC held the
[Ubuntu layout](../boot.md). The card and workstation held separate
copies of the recovery set with matching SHA-256 manifests. The checks
covered both GPT headers and table CRCs, all nine extents, the 2,380 MiB
prefix through partition 8, the final 40 sectors and both hardware boot
areas. A fresh read of partitions 1–8 matched the saved digests.

The original `userdata` needed journal replay and free counter repairs.
Only a device-mapper snapshot received those changes. Its origin was
read-only and its copy-on-write storage was on the card. The repaired
snapshot passed read-only `e2fsck`. Partclone saved allocated blocks
and `partclone.chkimg` verified the stream. Free space was excluded.
Full Ubuntu restoration remains untested.

The `emmc` scenario inherited GPT from the card. It created a single
ext4 partition starting at 16 MiB. The following SHA-256 values identify
the installer components and additional boot files on this build.

| Artifact | SHA-256 |
| --- | --- |
| armbian-install | `e43a9f416b8f66b37a260074474e5bb627565ab2d9863f60a068858b097ea746` |
| armbian-config/config.functions.sh | `a51e1d5042fffcc85ab29230fbf4911e286aa77aabdcef25d0dcc3862169e78a` |
| armbian-config/config.system.sh | `37687a0c71fe254cc5155f2ab4b1416a04067acbda5d551dabf4a155eeb191ae` |
| u-boot/platform_install.sh | `973db8bb19ccf0320da4b5c1b1b4bdc99390c0e0b35a3b3caa08312ccf16b0d1` |
| idbloader.img | `71f9407dc18a5a9f6afca54bc1d4bd5237deb78ba7a7bf92c4380bbd3c1c0a27` |
| u-boot.itb | `0641ee200ea68740fc2d96978d896401d23868ef7c3dc3556785418e874925f7` |
| boot.scr | `55177699a93e70ba341d3b2756458c8a954c86cf700d0311265fc23a405b09b3` |
| uInitrd | `ccd3fa42bd72e24685d1e14ec30c612bf5ab627f05d7a4c9a12a6387eadb8770` |

Both loaders matched byte for byte at 32 KiB and 8 MiB respectively.
The two hardware boot regions stayed unchanged. GPT verification and
read-only `e2fsck` passed. The new root UUID differed from both card UUIDs.
The active boot file and fstab selected eMMC. We corrected the root UUID
in the three saved boot variants on eMMC and repeated verification.
The original card retained its own settings. The installed root excluded
the backup, card marker and temporary test directory. Both overlays
applied offline to the installed DTB.

### Cold boot and manual counter

After shutdown and removal of the card, Ethernet SSH connected with
the expected host key. Linux saw no SD device. The kernel root argument,
`/` and `/boot` matched the eMMC filesystem. It reported 215 GiB available.
The boot files, overlays and demo hashes matched again. The failed unit
list was empty. The counter was inactive until manually started.

Linux bound `spidev` on `spi0.0` and `ads7846` on `spi0.1`. Discovery by
name found `ADS7846 Touchscreen` and `NanoPi Zero2 header button`.
GPIO1_B4 retained the pull-up, active-low input and 20 ms debounce.
At 500 kHz the operator saw mint 0 change to coral 1. One 3.560 s
`KEY_PROG1` down/up pair produced one update, 70,102 additional TX
bytes and no repeats. The touch controller exchanged data. Both SPI
devices reported zero errors and timeouts.

The input observer expired before the action. Only the
[microSD test](#fpc14-on-armbian-microsd) timed a button hold inside a
touch. In a separate 12 s window on eMMC, both inputs were released at
both ends, with no input events, interrupt increments or SPI transfers.
This check does not measure storage throughput or qualify a recorder.

## Unattended display on Armbian

On 2026-12-13 [#10](https://github.com/pOmelchenko/nanopi_zero2/issues/10)
used the [eMMC installation](#armbian-on-emmc) without a card. The same
NanoPi Zero2, 2.8-inch V1.1 ILI9341/XPT2046 panel, SS-5GLC switch and
[harness](../hardware.md) ran Armbian Community Debian 13 Minimal
`26.11.0-trunk.137`, kernel `6.18.64-current-rockchip64`, systemd
`257.13-1~deb13u1`, python3-libgpiod `2.2.1-2+deb13u1` and python3-spidev
`3.6-1+b6`. The board PCB revision was not recorded. Both overlays
remained active. SSH used Wi-Fi.

The [tested files and SHA-256 manifest](https://github.com/pOmelchenko/nanopi_zero2/tree/983e6a8224ddc9a411be20df91a927740f52ad11/tools)
identify the exact service, renderer and input probe. See the
[commands and privilege model](../../guides/armbian-display-service.md).

### Boot and access checks

- The initial read-only GPIO allowance failed at libgpiod chip open.
  The tested unit allows `rw` on `/dev/gpiochip4` and `/dev/spidev0.0`.
  Both stayed `root:root 0600`. The setup path checked the controller
  identities and requested only offsets 22 and 0.
- `systemd-analyze verify` passed. A manual start preceded the reboot.
  We replaced the table with `BOOT TEST`, enabled the unit and rebooted.
  The boot ID changed. The service started at 19.562 s, before the SSH
  daemon at 20.254 s. It reached ready at 24.552 s with zero retries.
  The operator confirmed the full table, seven color bars, orange
  diagonals and aligned gray grid without an interactive start.
- Before and after reboot, the rendering process had a dynamic nonzero
  UID and GID, no supplementary groups, zero inherited, permitted,
  effective and ambient capabilities and `NoNewPrivs=1`. Its only hardware
  handles were SPI CS0 and one GPIO line request. Offset 4 stayed with
  `pendown`. Direct read-only and read/write opens of both display nodes
  and both input nodes failed with `EACCES` for `nobody` and for the
  display UID with cleared groups, 16 denials per boot.

### Optional input observer

The display held a static frame. A separate transient reader ran as a
different dynamic UID with an empty capability bounding set. It received
only the read-only descriptors for `NanoPi Zero2 header button` and
`ADS7846 Touchscreen`. Both nodes stayed `root:input 0660`. The observer
reported the following `KEY_PROG1` and `BTN_TOUCH` down/up pairs.

| Trial | Button | Touch | Observations |
| --- | ---: | ---: | --- |
| Separate press and tap | 1 | 2 | The operator reported one physical tap. The two reported contacts were about 6 ms apart in the journal. |
| First hold attempt | 1 | 1 | The operator reported stylus lift. The button released before touch began. |
| Repeated hold | 1 | 1 | The entire 1.462 s button press fell inside a 5.403 s touch. The operator confirmed one continuous hold. |

Durations use monotonic journal timestamps. Each run ended with ten
seconds without another monitored key transition. No SPI errors or
timeouts were reported. Pair counts describe the evdev stream. A raw
pair is insufficient to identify a unique user action. This run covers
input access with the table visible. It does not measure continuous
redraw performance or qualify application controls.

### Removal and independent reboot

After disabling and stopping the unit, offsets 0 and 22 had no consumer
but retained output direction. We removed the verified unit and three
Python files, reloaded systemd and rebooted. Both offsets returned to
input. Both units were absent, the runtime directory was gone and the
manual demo stayed inactive. Device owners and modes matched the baseline.
Checksums of the boot environment, account and group files, sudoers,
local udev rules and manual demo files matched their pre-test values.
All eight direct opens as `nobody` still failed. There were no failed units.

## Earlier Armbian display check

The earlier undated Armbian 26.8 rolling run used Debian 13 Trixie,
Linux `6.18.41-current-rockchip64` and python3-libgpiod 2.2.1. It
confirmed the ILI9341 pattern and UTF-8 output on `/dev/spidev0.0`
with `overlay_prefix=rk35xx`. See the
[current Armbian guide](../../guides/armbian-spi.md) for the separate 26.11 test.

## Сборочные варианты без аппаратного результата

| Часть | Статус |
|---|---|
| Распиновка и ILI9341 | Проверены на Armbian и официальной Ubuntu 24.04 |
| Vendor DTS и kernel config | Подтверждены исходниками FriendlyElec |
| Patch к `rk3528-nanopi-rev01.dts` | Проверен через `git apply` |
| `sd-fuse_rk3528` для Debian | Соответствует официальному маршруту |
| Совместимость Debian 13 с libgpiod 2.2.1 | Подтверждена пакетами Debian |
| Загрузка изменённого официального Debian | Не выполнена |
| Вывод картинки на официальном Debian | Не выполнен |

The full Ubuntu eFlasher image has yet to be built. The
[development list](../../development/README.md) tracks alternative images.
The partition recovery result above covers
only the specified Ubuntu fixture.

## Артефакты и источники

- [Контрольные суммы инструментов](../../../tools/SHA256SUMS).
- [Исходники FriendlyElec и патчи](../../../tools/dependencies/friendlyelec-kernel/README.md).
- [Официальные источники](../../vendor/README.md).
