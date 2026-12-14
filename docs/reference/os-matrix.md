# NanoPi Zero2 — установка четырёх ОС с microSD на eMMC

**Цель для каждой ОС** — получить на eMMC рабочую систему, которая
загружается без карты и обслуживает дисплей, тачскрин и кнопку.
14 декабря 2026 года проверили [чистый старт Armbian Debian, перенос
и автономную загрузку eMMC](validation/README.md#clean-armbian-debian).
Для этого выпуска ещё нужен независимый повтор по обновлённому руководству.
Для трёх остальных ОС предстоит пройти основной сценарий.

[Методика и бланк испытания](../development/clean-images/README.md) ·
[Журнал](validation/README.md) · [План №26](https://github.com/pOmelchenko/nanopi_zero2/issues/26) ·
[Первая редакция №22](https://github.com/pOmelchenko/nanopi_zero2/issues/22)

## Что устанавливать

| | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| ОС | 24.04 Noble Core | 13 Trixie Core | 26.04 Resolute Minimal | 13 Trixie Minimal |
| Образ для прогона | Noble Core, выбрать SD и eFlasher | Trixie Core, выбрать SD и eFlasher | Community `26.11.0-trunk.137`, кандидат | Community `26.11.0-trunk.137`, [SHA-256](validation/README.md#tested-inputs) |
| Ядро | `6.1.141 #27` на заводской 24.04.3 | Ветка `6.1.y`, запуск не проверен | `current 6.18.64` по каталогу | `6.18.64-current-rockchip64` |
| Инструкция | [eFlasher → Ubuntu](../development/clean-images/friendlyelec-ubuntu.md) | [eFlasher → Debian](../development/clean-images/friendlyelec-debian.md) | [armbian-install → Ubuntu](../development/clean-images/armbian-ubuntu.md) | [armbian-install → Debian](../development/clean-images/armbian-debian.md) |
| Проверка с нуля | [№29](https://github.com/pOmelchenko/nanopi_zero2/issues/29) | [№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) | [№7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) | [№28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) |

**Проверено** — есть результат на плате для указанного варианта.
**Описано** — известен способ, опыт на стенде ещё нужен. **Нет данных** —
результат отсутствует. Прочерк — способ вне выбранного маршрута.
В строках с ограничениями указано, какую часть проверили.

## Основной сценарий и прежние результаты

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Чистый старт с рабочей microSD | Нет данных, была заводская ОС | Нет данных | Нет данных | [Загрузка и SSH, исправлена локаль](validation/README.md#clean-armbian-debian) |
| Прежние опыты с microSD | [Карта восстановления](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Нет данных | [Проверено на подготовленной карте](validation/README.md#armbian-on-microsd) |
| [Штатный eFlasher с microSD](../development/clean-images/eflasher.md) | Описано | Описано | — | — |
| [Перенос через `armbian-install`](../development/clean-images/card.md#migrate) | — | — | Описано | [Проверено до настройки периферии](validation/README.md#clean-armbian-debian) |
| Холодный старт с eMMC без microSD | [Заводская ОС](validation/README.md#resource-recovery-from-microsd) | Нет данных | Нет данных | [Проверено](validation/README.md#clean-emmc-devices) |
| Доступ по SSH | [Ethernet](validation/README.md#resource-recovery-from-microsd) | Нет данных | Нет данных | [Ethernet и Wi-Fi с карты и eMMC](validation/README.md#clean-emmc-devices) |

В Armbian переносится работающая система. Для FriendlyElec нужны два
файла — образ рабочей SD и штатный установщик eFlasher. **Карта eFlasher
может перезаписать eMMC при включении.** Сначала пройдите
[проверку перед заменой](../development/clean-images/README.md#write-gate).
Самостоятельная сборка [Ubuntu №8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) и
[Debian](../development/friendlyelec-debian.md) учитывается отдельно.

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
| Включение SPI1 | [DTB в resource.img](../guides/resource-image.md) | [Проверена применимость патча SPI](../development/friendlyelec-debian.md) | Нет данных | [Пользовательское наложение](../guides/armbian-spi.md) |
| ILI9341 на CS0, 500 кГц | [Проверено, spidev1.0](../guides/ubuntu-spi.md#check-the-full-pattern-at-500-khz) | Нет данных | Нет данных | [Таблица и текст на eMMC](validation/README.md#clean-emmc-devices) |
| XPT2046 на CS1, `ads7846` | [Проверено](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Нет данных | [Пять точек на eMMC](validation/README.md#clean-emmc-devices) |
| Кнопка FPC14 и счётчик | [Проверено на eMMC](../guides/ubuntu-gpio-button.md) | Нет данных | Нет данных | [microSD](validation/README.md#fpc14-on-armbian-microsd) и [8 из 8 на eMMC](validation/README.md#clean-emmc-devices) |
| Обновление при касании | [Пять минут](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) | Нет данных | Нет данных | [5 минут частичных обновлений на eMMC](validation/README.md#clean-mixed) |
| Температура SoC после перезагрузки | Нет данных | Нет данных | Нет данных | [TSADC, оба запуска](validation/README.md#clean-restarts), [прежние 703 измерения](validation/README.md#armbian-soc-temperature) |
| Повтор после перезагрузки и снятия питания | Нет данных о полном наборе | Нет данных | Нет данных | [Пять точек, палец и кнопка, таблица, температура](validation/README.md#clean-restarts) |
| Дополнительно — таблица при загрузке без входа | Нет данных | Нет данных | Нет данных | [Проверено на eMMC](validation/README.md#unattended-display-on-armbian), служба удалена |

На этой проводке [при 1 МГц возникали искажения](validation/README.md#ili9341-transfer-comparison).
Одно касание иногда давало несколько пар событий в
[Ubuntu](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) и [Armbian](validation/README.md#optional-input-observer).
Испытание на [Armbian 26.8](validation/README.md#earlier-armbian-display-check)
охватывало только дисплей. Результаты для других ревизий нужно подтверждать отдельно.
