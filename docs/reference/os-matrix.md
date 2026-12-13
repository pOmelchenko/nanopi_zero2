# NanoPi Zero2 — четыре исходных образа

На NanoPi Zero2 с панелью 2,8″ V1.1 и кнопкой
SS-5GLC проверили две настроенные системы. На 14 декабря 2026 года для всех четырёх предстоит
подтвердить полный путь от неизменённого дистрибутива по инструкции.
Первой проверяем **Armbian Debian на отдельной microSD**.

[Методика и бланк испытания](../development/clean-images/README.md) ·
[Журнал](validation/README.md) · [План №26](https://github.com/pOmelchenko/nanopi_zero2/issues/26) ·
[Первая редакция №22](https://github.com/pOmelchenko/nanopi_zero2/issues/22)

## Что устанавливать

| | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| ОС | 24.04 Noble Core | 13 Trixie Core | 26.04 Resolute Minimal | 13 Trixie Minimal |
| Образ для прогона | USB, выбрать выпуск | USB, выбрать выпуск | Community `26.11.0-trunk.137`, кандидат | Community `26.11.0-trunk.137`, [SHA-256](validation/README.md#tested-inputs) |
| Ядро | `6.1.141 #27` на заводской 24.04.3 | Ветка `6.1.y`, запуск не проверен | `current 6.18.64` по каталогу | `6.18.64-current-rockchip64` |
| Инструкция | [USB → Ubuntu](../development/clean-images/friendlyelec-ubuntu.md) | [USB → Debian](../development/clean-images/friendlyelec-debian.md) | [Карта → Ubuntu](../development/clean-images/armbian-ubuntu.md) | [Карта → Debian](../development/clean-images/armbian-debian.md) |
| Проверка с нуля, все открыты | [№29](https://github.com/pOmelchenko/nanopi_zero2/issues/29) | [№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) | [№7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) | [№28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) |

**Проверено** — есть результат на плате для указанного варианта.
**Описано** — известен способ, опыт на стенде ещё нужен. **Нет данных** —
результат отсутствует. Прочерк — способ вне выбранного маршрута.
В строках с ограничениями указано, какую часть проверили.

## Установка и доступ

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Первый запуск неизменённого образа | Нет данных, была заводская ОС | Нет данных | Нет данных | [До старта добавили SSH, метку и CS0](validation/README.md#tested-inputs) |
| Рабочая ОС с microSD | [Карта восстановления](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Описано | [Проверено на подготовленной карте](validation/README.md#armbian-on-microsd) |
| [Прямая запись eMMC по USB-C](../development/clean-images/usb.md) | Описано | Описано | Применимость не установлена | Применимость не установлена |
| Установка на eMMC через eFlasher | [Описана сборка](../development/ubuntu-image.md), [проверка №8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) открыта | [Описана сборка](../development/friendlyelec-debian.md), установка не проверена | — | — |
| Перенос через `armbian-install` | — | — | Нет данных | [Проверено](../guides/armbian-emmc.md) |
| Холодный старт с eMMC без microSD | [Заводская ОС](validation/README.md#resource-recovery-from-microsd) | Нет данных | Нет данных | [Проверено](validation/README.md#armbian-on-emmc) |
| Доступ по SSH | [Ethernet](validation/README.md#resource-recovery-from-microsd) | Нет данных | Нет данных | [Ethernet](validation/README.md#armbian-on-emmc), [Wi-Fi](validation/README.md#unattended-display-on-armbian) |

Карта с рабочей ОС и карта с установщиком eFlasher выполняют разные задачи.
При `autostart=yes` eFlasher может начать перезапись eMMC сразу после загрузки.
До смены ОС сверяйте носитель и резервные копии по [инструкции](../guides/armbian-emmc.md#prepare-recovery-before-writing).
[Откат раздела `resource`](validation/README.md#resource-recovery-from-microsd)
относится к исходной разметке FriendlyElec. Полную замену системы он не отменяет.

## Что работает после подготовки

Результаты ниже относятся к прежним установкам. Сверяйте версию ядра,
дерево устройств и [проводку](hardware.md). Применяйте доработку только
после проверки исходного состояния.

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Включение SPI1 | [DTB в resource.img](../guides/resource-image.md) | [Проверена применимость патча SPI](../development/friendlyelec-debian.md) | Нет данных | [Пользовательское наложение](../guides/armbian-spi.md) |
| ILI9341 на CS0, 500 кГц | [Проверено, spidev1.0](../guides/ubuntu-spi.md#check-the-full-pattern-at-500-khz) | Нет данных | Нет данных | [Проверено, spidev0.0](validation/README.md#physical-checks) |
| XPT2046 на CS1, `ads7846` | [Проверено](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Нет данных | [Пять точек](validation/README.md#physical-checks) |
| Кнопка FPC14 и счётчик | [Проверено на eMMC](../guides/ubuntu-gpio-button.md) | Нет данных | Нет данных | [microSD](validation/README.md#fpc14-on-armbian-microsd) и [eMMC](validation/README.md#armbian-on-emmc) |
| Обновление при касании | [Пять минут](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) | Нет данных | Нет данных | [Короткая проверка](validation/README.md#physical-checks) |
| Температура SoC после перезагрузки | Нет данных | Нет данных | Нет данных | [TSADC на eMMC, 703 из 703 измерений](validation/README.md#armbian-soc-temperature) |
| Дополнительно — таблица при загрузке без входа | Нет данных | Нет данных | Нет данных | [Проверено на eMMC](validation/README.md#unattended-display-on-armbian), служба удалена |

На этой проводке [при 1 МГц возникали искажения](validation/README.md#ili9341-transfer-comparison).
Одно касание иногда давало несколько пар событий в
[Ubuntu](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) и [Armbian](validation/README.md#optional-input-observer).
Испытание на [Armbian 26.8](validation/README.md#earlier-armbian-display-check)
охватывало только дисплей. Результаты для других ревизий нужно подтверждать отдельно.
