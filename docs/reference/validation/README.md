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

## Armbian — ограниченная физическая проверка

Armbian 26.8 rolling, Debian 13 Trixie, Linux
`6.18.41-current-rockchip64`, пакетный python3-libgpiod 2.2.1.
Подтверждены SPI1 как `/dev/spidev0.0`, тестовая таблица ILI9341 и UTF-8.
Точная дата прогона не зафиксирована в исходном описании. Touch и повторное
сквозное развёртывание на обновлённом rolling-образе не квалифицированы.
Armbian Ubuntu с venv описан как вариант; отдельной актуальной аппаратной
проверки нет. Процедура: [Armbian SPI](../../guides/armbian-spi.md).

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
