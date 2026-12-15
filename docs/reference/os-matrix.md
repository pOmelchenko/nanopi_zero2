<a name="nanopi-zero2--установка-четырёх-ос-с-microsd-на-emmc"></a>

# NanoPi Zero2 — установка четырёх ОС на eMMC

Выберите столбец нужной ОС и способ установки.

- **С microSD** начните со строки «Установка с нуля». Для Armbian нужен один образ. Для FriendlyElec используйте SD для обычной работы и eFlasher для установки. При включении с eFlasher плата может сразу стереть eMMC.
- **С Mac без карты** проверьте строку «Исходная ОС для USB-C» и откройте инструкцию в строке «Прямая запись по USB-C». Нужны отдельный USB–UART и резервная копия данных. Если исходная разметка другая или eMMC пустая, выберите установку с карты.

Проверки дисплея, тачскрина, кнопки и температуры относятся к установкам с карты. Для USB-C проверяли штатную систему до настройки устройств.

<a name="что-устанавливать"></a>
<a name="основной-сценарий-и-прежние-результаты"></a>
<a name="что-работает-после-подготовки"></a>

| Этап | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Выпуск | 24.04.3 Noble Core | 13.3 Trixie Core | 26.04 Resolute Minimal | 13.7 Trixie Minimal |
| Ядро | `6.1.141 #61` | `6.1.141 #61` | `6.18.64-current-rockchip64` | `6.18.64-current-rockchip64` |
| Образ для microSD | [SD](https://drive.google.com/file/d/1wMSi8QOEdIQ4oNlXIIByJIyamhOBXbqt/view) · [eFlasher](https://drive.google.com/file/d/1edCvQYx9ANmG6q84IzfYbA6SeS8BUzOl/view) | [SD](https://drive.google.com/file/d/1WZ3Zk1ZP0WoBN9JdQZK1wLY5gt48GuAx/view) · [eFlasher](https://drive.google.com/file/d/1YZyAXjS5vgyBtdHyoj4RkwAvdYhFFFRf/view) | [SD](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz) | [SD](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz) |
| Установка с нуля | [Начать](../guides/installation/friendlyelec-ubuntu.md) | [Начать](../guides/installation/friendlyelec-debian.md) | [Начать](../guides/installation/armbian-ubuntu.md) | [Начать](../guides/installation/armbian-debian.md) |
| Первый вход с карты | [Настроить](../guides/installation/friendlyelec-ubuntu.md#login) | [Настроить](../guides/installation/friendlyelec-debian.md#login) | [Настроить](../guides/installation/armbian-ubuntu.md#login) | [Настроить](../guides/installation/armbian-debian.md#login) |
| Запись eMMC | [eFlasher](../guides/installation/friendlyelec-ubuntu.md#emmc) | [eFlasher](../guides/installation/friendlyelec-debian.md#emmc) | [armbian-install](../guides/installation/armbian-ubuntu.md#emmc) | [armbian-install](../guides/installation/armbian-debian.md#emmc) |
| Запуск без карты | [Проверить SSH](../guides/installation/friendlyelec-ubuntu.md#ready) | [Проверить SSH](../guides/installation/friendlyelec-debian.md#ready) | [Проверить SSH](../guides/installation/armbian-ubuntu.md#ready) | [Проверить SSH](../guides/installation/armbian-debian.md#ready) |
| Дисплей ILI9341 | [✓ spidev1.0](../guides/installation/friendlyelec-ubuntu.md#display) | [✓ spidev1.0](../guides/installation/friendlyelec-debian.md#display) | [✓ spidev0.0](../guides/installation/armbian-ubuntu.md#display) | [✓ spidev0.0](../guides/installation/armbian-debian.md#display) |
| Тачскрин XPT2046 | [✓ Подключить](../guides/installation/friendlyelec-ubuntu.md#touch) | [✓ Подключить](../guides/installation/friendlyelec-debian.md#touch) | [✓ Подключить](../guides/installation/armbian-ubuntu.md#touch) | [✓ Подключить](../guides/installation/armbian-debian.md#touch) |
| Кнопка FPC14 | [✓ Подключить](../guides/installation/friendlyelec-ubuntu.md#button) | [✓ Подключить](../guides/installation/friendlyelec-debian.md#button) | [✓ Подключить](../guides/installation/armbian-ubuntu.md#button) | [✓ Подключить](../guides/installation/armbian-debian.md#button) |
| Температура | [Штатно](../guides/peripherals/temperature.md#friendlyelec) | [Штатно](../guides/peripherals/temperature.md#friendlyelec) | [Включить TSADC](../guides/peripherals/temperature.md#armbian) | [Включить TSADC](../guides/peripherals/temperature.md#armbian) |
| Испытания с microSD | [Отчёт](validation/friendlyelec-ubuntu-2026-12-14.md) | [Отчёт](validation/friendlyelec-debian-2026-12-14.md) | [Отчёт](validation/armbian-ubuntu-2026-12-14.md) | [Отчёт](validation/README.md#clean-armbian-debian) |
| Исходная ОС для USB-C | Та же Ubuntu 20260914 | FriendlyElec Ubuntu 20260914 | FriendlyElec Debian 20260914 или та же Armbian Ubuntu после USB | Armbian Ubuntu после USB |
| Прямая запись по USB-C | [✓ Инструкция](../guides/installation/usb/friendlyelec-ubuntu.md) | [✓ Инструкция](../guides/installation/usb/friendlyelec-debian.md) | [✓ Инструкция](../guides/installation/usb/armbian-ubuntu.md) | [✓ Инструкция](../guides/installation/usb/armbian-debian.md) |
| Проверка USB-C | [Отчёт](validation/usb/friendlyelec-ubuntu-2026-12-15.md) | [Отчёт](validation/usb/friendlyelec-debian-2026-12-15.md) | [Отчёт](validation/usb/armbian-ubuntu-2026-12-15.md) | [Отчёт](validation/usb/armbian-debian-2026-12-15.md) |

✓ означает, что проверка пройдена на указанном стенде. Это не гарантирует, что проверена каждая комбинация устройств. Например, на FriendlyElec Ubuntu дисплей испытывали вместе с тачскрином. Номер шины Linux зависит от сборки. Сверьте его на своей плате.

<a name="changing-peripherals-after-installation"></a>

## Как меняется конфигурация устройств

В **Armbian Community 26.11.0-trunk.137** [наложения](../guides/peripherals/armbian.md#enable) позволяют отдельно включить кнопку, датчик температуры и один из двух вариантов SPI. В **FriendlyElec 20260914** описание устройств (DTB) общее. Для изменения SPI или кнопки нужно [сохранить и заменить раздел `resource`](../guides/peripherals/friendlyelec.md) объёмом 16 МиБ. Датчик температуры уже включён.

<a name="отдельный-сценарий--прямая-запись-emmc-по-usb-c"></a>

## Что подтверждено на плате

**С microSD.** На одной NanoPi Zero2 [установили все четыре системы](validation/README.md) с чистых образов. После настройки периферии на каждой проверили холодный старт с eMMC без карты. В Debian от FriendlyElec до настройки наблюдали только автоматический перезапуск.

<a name="usb"></a>

### Прямая запись на eMMC по USB-C

**4 из 4 ОС** прошли [проверку с Mac](validation/README.md#usb) 15 декабря 2026 года. На одной NanoPi Zero2 с eMMC на 250 139 901 952 байта проверили запись, обратное чтение, холодный старт без карты и вход через UART. Для FriendlyElec Ubuntu сохранили исходную GPT и заменили восемь образов. Для FriendlyElec Debian записали также GPT и загрузчик. Для обеих Armbian прочитали и сравнили весь записанный образ.

[Выберите инструкцию по исходной системе](../development/clean-images/usb.md). Образы FriendlyElec для USB отличаются от SD и eFlasher. Для Armbian использовали те же образы, что для карт, и загрузчик RK3528 в ОЗУ. На всех четырёх системах загрузчик выводил данные на скорости 1 500 000 бод. Для входа в Armbian после `Starting kernel` на Mac переключали скорость на 9 600 бод.

Результаты относятся к указанным переходам. Запись на пустую eMMC и независимый повтор по опубликованным инструкциям не проверяли.

[Диагностика](../guides/troubleshooting.md) · [Справочник](../README.md) · [Методика испытаний](../development/clean-images/README.md)
