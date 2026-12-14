# NanoPi Zero2 — установка четырёх ОС с microSD на eMMC

**Цель для каждой ОС** — получить на eMMC рабочую систему, которая
загружается без карты и обслуживает дисплей, тачскрин и кнопку.

2026-12-14 · 4/4 first runs · microSD → eMMC · [Armbian Debian](validation/README.md#clean-armbian-debian) · [Armbian Ubuntu](validation/armbian-ubuntu-2026-12-14.md#standalone-boot) · [FriendlyElec Debian](validation/friendlyelec-debian-2026-12-14.md#short-checks-after-reboot-and-cold-start) · [FriendlyElec Ubuntu](validation/friendlyelec-ubuntu-2026-12-14.md#short-checks-after-reboot-and-cold-start)

The count covers first hardware runs through the configured cold start.
Independent guide replay remains open for all four releases. For
FriendlyElec Debian the [first eMMC boot](validation/friendlyelec-debian-2026-12-14.md#first-standalone-boot)
was automatic after card removal. A separate cold boot before peripheral
setup remains to be checked.

[Методика и бланк испытания](../development/clean-images/README.md) ·
[Журнал](validation/README.md) · [План №26](https://github.com/pOmelchenko/nanopi_zero2/issues/26) ·
[Первая редакция №22](https://github.com/pOmelchenko/nanopi_zero2/issues/22)

## Что устанавливать

| | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| ОС | 24.04 Noble Core | 13 Trixie Core | 26.04 Resolute Minimal | 13 Trixie Minimal |
| Образ для прогона | 20260914 · [SD + eFlasher, SHA-256](validation/friendlyelec-ubuntu-2026-12-14.md#stock-inputs) | 20260914 · [SD + eFlasher, SHA-256](validation/friendlyelec-debian-2026-12-14.md#inputs) | Community `26.11.0-trunk.137`, [SHA-256](validation/armbian-ubuntu-2026-12-14.md#stock-image) | Community `26.11.0-trunk.137`, [SHA-256](validation/README.md#tested-inputs) |
| Ядро | [`6.1.141 #61` · SD + eMMC](validation/friendlyelec-ubuntu-2026-12-14.md#first-standalone-boot) · factory #27 | [`6.1.141 #61` · SD + eMMC](validation/friendlyelec-debian-2026-12-14.md#first-standalone-boot) | `6.18.64-current-rockchip64` | `6.18.64-current-rockchip64` |
| Инструкция | [SD → eFlasher → Ubuntu](../guides/friendlyelec-ubuntu.md) | [SD → eFlasher → Debian](../guides/friendlyelec-debian.md) | [Armbian Ubuntu](../guides/armbian-ubuntu.md) | [armbian-install → Debian](../development/clean-images/armbian-debian.md) |
| Проверка с нуля | [№29](https://github.com/pOmelchenko/nanopi_zero2/issues/29) | [№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) | [№7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) | [№28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) |

**Проверено** — есть результат на плате для указанного варианта.
**Описано** — известен способ, опыт на стенде ещё нужен. **Нет данных** —
результат отсутствует. Прочерк — способ вне выбранного маршрута.
В строках с ограничениями указано, какую часть проверили.

## Основной сценарий и прежние результаты

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Чистый старт с рабочей microSD | [Ubuntu 24.04.3 LTS](validation/friendlyelec-ubuntu-2026-12-14.md#stock-sd-boot) | [Trixie Core 13.3](validation/friendlyelec-debian-2026-12-14.md#stock-sd-boot) | [Resolute Minimal](validation/armbian-ubuntu-2026-12-14.md#first-login-and-transfer) | [Загрузка и SSH, исправлена локаль](validation/README.md#clean-armbian-debian) |
| Прежние опыты с microSD | [Карта восстановления](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Нет данных | [Проверено на подготовленной карте](validation/README.md#armbian-on-microsd) |
| [Штатный eFlasher с microSD](../development/clean-images/eflasher.md) | [Installed · 9/9 images verified](validation/friendlyelec-ubuntu-2026-12-14.md#installation-and-readback) | [Installed · 9/9 images verified](validation/friendlyelec-debian-2026-12-14.md#installation-and-readback) | — | — |
| [Перенос через `armbian-install`](../development/clean-images/card.md#migrate) | — | — | [GPT, ext4, UUID](validation/armbian-ubuntu-2026-12-14.md#first-login-and-transfer) | [Проверено до настройки периферии](validation/README.md#clean-armbian-debian) |
| Холодный старт с eMMC без microSD | [Stock](validation/friendlyelec-ubuntu-2026-12-14.md#cold-boot-before-peripheral-setup) · [Configured](validation/friendlyelec-ubuntu-2026-12-14.md#short-checks-after-reboot-and-cold-start) | [Configured system verified](validation/friendlyelec-debian-2026-12-14.md#short-checks-after-reboot-and-cold-start) · [stock cold start open](validation/friendlyelec-debian-2026-12-14.md#first-standalone-boot) | [eMMC](validation/armbian-ubuntu-2026-12-14.md#standalone-boot) | [Проверено](validation/README.md#clean-emmc-devices) |
| Доступ по SSH | [Ethernet · SD + eMMC](validation/friendlyelec-ubuntu-2026-12-14.md#first-standalone-boot) | [Ethernet · SD + eMMC](validation/friendlyelec-debian-2026-12-14.md#first-standalone-boot) | [Ethernet + Wi-Fi · SD, eMMC](validation/armbian-ubuntu-2026-12-14.md#standalone-boot) | [Ethernet и Wi-Fi с карты и eMMC](validation/README.md#clean-emmc-devices) |

В Armbian переносится работающая система. Для FriendlyElec нужны два
файла — образ рабочей SD и штатный установщик eFlasher. **Карта eFlasher
может перезаписать eMMC при включении.** Сначала пройдите
[проверку перед заменой](../development/clean-images/README.md#write-gate).
Самостоятельная сборка [Ubuntu №8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) и
[Debian](../development/friendlyelec-debian.md) учитывается отдельно.

The [test account and device permissions](validation/friendlyelec-debian-2026-12-14.md#ssh-account-and-device-access)
also affected operator steps. The Armbian runs used root SSH sessions.
On both FriendlyElec releases the operator used `pi` over SSH and
entered a sudo password for commands that draw on the display.

## Changing peripherals after installation

For repeated wiring experiments on this Zero2, both tested Armbian builds
were easier to change. We could replace the display overlay with the
display-and-touch overlay while keeping the button and temperature
settings separate. The FriendlyElec procedure changes the board's device
tree inside a shared boot partition. Both FriendlyElec releases exposed
the SoC temperature on first boot.

| Operation | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Change SPI or add the switch | [Combined DTB and two stages](validation/friendlyelec-ubuntu-2026-12-14.md#button-on-emmc) | [One DTB for SPI and the switch](validation/friendlyelec-debian-2026-12-14.md#first-boot-with-both-chip-selects-and-the-switch) | [Select overlay files](../guides/armbian-ubuntu.md) | [Select overlay files](validation/README.md#clean-emmc-devices) |
| What to save | [Original and SPI resource checkpoints](validation/friendlyelec-ubuntu-2026-12-14.md#original-emmc-resource) · module policy | [Original 16 MiB `resource`](validation/friendlyelec-debian-2026-12-14.md#maintenance) | `armbianEnv.txt` and any affected overlays | `armbianEnv.txt` and any affected overlays |
| Rollback evidence | [Stock and combined · readback, reboot and SSH](validation/friendlyelec-ubuntu-2026-12-14.md#peripheral-rollback-and-restoration) | [Stock and working `resource` · readback, reboot and SSH](validation/friendlyelec-debian-2026-12-14.md#configuration-rollback-and-restart) | [Restored files, rebooted and checked SSH](validation/armbian-ubuntu-2026-12-14.md#rollback-and-restarts) | [Checked saved configurations](validation/README.md#clean-restarts), no rollback boot |

These observations apply to the stated releases and boot procedures.
The [stock eMMC installation](validation/friendlyelec-ubuntu-2026-12-14.md#installation-and-readback)
used the 20260914 Noble release. Peripheral results from the earlier
factory installation remain separate in [#29](https://github.com/pOmelchenko/nanopi_zero2/issues/29).

## Отдельный сценарий — прямая запись eMMC по USB-C

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| [Установка с ПК без карты](../development/clean-images/usb.md) | Описано | Описано | Применимость не установлена | Применимость не установлена |

[№31](https://github.com/pOmelchenko/nanopi_zero2/issues/31) охватывает обнаружение, запись, проверку и автономный
старт. Результат по USB-C не засчитывается за установку с microSD и наоборот.

## Что работает после подготовки

Результаты ниже относятся к установкам с панелью 2,8″ V1.1 и кнопкой SS-5GLC.
Сверяйте версию ядра, дерево устройств и [проводку](hardware.md). Применяйте доработку только
после проверки исходного состояния.

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Включение SPI1 | [Combined CS0 + CS1 in resource](validation/friendlyelec-ubuntu-2026-12-14.md#display-and-touch-on-emmc) | [CS0 + CS1 · eMMC](validation/friendlyelec-debian-2026-12-14.md#first-boot-with-both-chip-selects-and-the-switch) | [`rk3528-spidev-touch`](validation/armbian-ubuntu-2026-12-14.md#ubuntu-packages-and-spi) | [Пользовательское наложение](../guides/armbian-spi.md) |
| ILI9341 на CS0, 500 кГц | [Pattern and UTF-8 on spidev1.0](validation/friendlyelec-ubuntu-2026-12-14.md#display-and-touch-on-emmc) | [`spidev1.0` · pattern and UTF-8](validation/friendlyelec-debian-2026-12-14.md#display-on-emmc) | [`spidev0.0`, UTF-8](validation/armbian-ubuntu-2026-12-14.md#ubuntu-packages-and-spi) | [Таблица и текст на eMMC](validation/README.md#clean-emmc-devices) |
| XPT2046 на CS1, `ads7846` | [5/5](validation/friendlyelec-ubuntu-2026-12-14.md#display-and-touch-on-emmc) · [9 + 9, one interval below Y minimum](validation/friendlyelec-ubuntu-2026-12-14.md#independent-touch-check) | [5/5](validation/friendlyelec-debian-2026-12-14.md#five-touch-targets) · [9 + 9, 21 contacts](validation/friendlyelec-debian-2026-12-14.md#independent-grid) · [early tap overrun](validation/friendlyelec-debian-2026-12-14.md#early-taps-during-a-display-transfer) | [5/5 · 9 + 9 (19 BTN_TOUCH)](validation/armbian-ubuntu-2026-12-14.md#touch) | [Пять точек на eMMC](validation/README.md#clean-emmc-devices) |
| Кнопка FPC14 и счётчик | [8/8 · KEY_PROG1 · 4 during touch](validation/friendlyelec-ubuntu-2026-12-14.md#button-on-emmc) | [8/8 · KEY_PROG1 · 4 during touch](validation/friendlyelec-debian-2026-12-14.md#button) | [8/8 · KEY_PROG1](validation/armbian-ubuntu-2026-12-14.md#button) | [microSD](validation/README.md#fpc14-on-armbian-microsd) и [8 из 8 на eMMC](validation/README.md#clean-emmc-devices) |
| Обновление при касании | [300 s · 1,539 updates · T1 B1](validation/friendlyelec-ubuntu-2026-12-14.md#shared-spi-and-temperature) | [300 s · 1,539 region updates · T1 B1](validation/friendlyelec-debian-2026-12-14.md#shared-spi-and-temperature) | [300 s · 160 × 32](validation/armbian-ubuntu-2026-12-14.md#shared-spi-and-temperature) | [5 минут частичных обновлений на eMMC](validation/README.md#clean-mixed) |
| Температура SoC после перезагрузки | [Stock 41.556 °C](validation/friendlyelec-ubuntu-2026-12-14.md#cold-boot-before-peripheral-setup) · [42.111 °C after reboot, 42.667 °C after cold start](validation/friendlyelec-ubuntu-2026-12-14.md#short-checks-after-reboot-and-cold-start) | [42.667 °C after reboot · 42.111 °C after cold start](validation/friendlyelec-debian-2026-12-14.md#short-checks-after-reboot-and-cold-start) | [TSADC · reboot + cold boot](validation/armbian-ubuntu-2026-12-14.md#rollback-and-restarts) | [TSADC, оба запуска](validation/README.md#clean-restarts), [прежние 703 измерения](validation/README.md#armbian-soc-temperature) |
| Повтор после перезагрузки и снятия питания | [5 + 1 · KEY_PROG1 · UTF-8 · ILI9341 OK](validation/friendlyelec-ubuntu-2026-12-14.md#short-checks-after-reboot-and-cold-start) | [5 + 1 · KEY_PROG1 · UTF-8 · ILI9341 OK](validation/friendlyelec-debian-2026-12-14.md#short-checks-after-reboot-and-cold-start) | [5 + 1 · KEY_PROG1 · UTF-8 · ILI9341 OK](validation/armbian-ubuntu-2026-12-14.md#rollback-and-restarts) | [Пять точек, палец и кнопка, таблица, температура](validation/README.md#clean-restarts) |
| Дополнительно — таблица при загрузке без входа | Нет данных | Нет данных | Нет данных | [Проверено на eMMC](validation/README.md#unattended-display-on-armbian), служба удалена |

На этой проводке [при 1 МГц возникали искажения](validation/README.md#ili9341-transfer-comparison).
Одно касание иногда давало несколько пар событий в
[Ubuntu](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) и [Armbian](validation/README.md#optional-input-observer).
Испытание на [Armbian 26.8](validation/README.md#earlier-armbian-display-check)
охватывало только дисплей. Результаты для других ревизий нужно подтверждать отдельно.
