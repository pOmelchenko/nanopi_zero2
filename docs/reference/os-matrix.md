# NanoPi Zero2 — установка четырёх ОС с microSD на eMMC

Выберите столбец и откройте **«Начать»**. Если система уже загружается с eMMC, переходите к нужному устройству. [Схема подключения](hardware.md) общая.

<a name="что-устанавливать"></a>
<a name="основной-сценарий-и-прежние-результаты"></a>
<a name="что-работает-после-подготовки"></a>

| Этап | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Выпуск | 24.04.3 Noble Core | 13.3 Trixie Core | 26.04 Resolute Minimal | 13.7 Trixie Minimal |
| Ядро | `6.1.141 #61` | `6.1.141 #61` | `6.18.64-current-rockchip64` | `6.18.64-current-rockchip64` |
| Скачать образ | [SD](https://drive.google.com/file/d/1wMSi8QOEdIQ4oNlXIIByJIyamhOBXbqt/view) · [eFlasher](https://drive.google.com/file/d/1edCvQYx9ANmG6q84IzfYbA6SeS8BUzOl/view) | [SD](https://drive.google.com/file/d/1WZ3Zk1ZP0WoBN9JdQZK1wLY5gt48GuAx/view) · [eFlasher](https://drive.google.com/file/d/1YZyAXjS5vgyBtdHyoj4RkwAvdYhFFFRf/view) | [SD](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz) | [SD](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz) |
| Установка с нуля | [Начать](../guides/installation/friendlyelec-ubuntu.md) | [Начать](../guides/installation/friendlyelec-debian.md) | [Начать](../guides/installation/armbian-ubuntu.md) | [Начать](../guides/installation/armbian-debian.md) |
| Первый вход и сеть | [Настроить](../guides/installation/friendlyelec-ubuntu.md#login) | [Настроить](../guides/installation/friendlyelec-debian.md#login) | [Настроить](../guides/installation/armbian-ubuntu.md#login) | [Настроить](../guides/installation/armbian-debian.md#login) |
| Запись eMMC | [eFlasher](../guides/installation/friendlyelec-ubuntu.md#emmc) | [eFlasher](../guides/installation/friendlyelec-debian.md#emmc) | [armbian-install](../guides/installation/armbian-ubuntu.md#emmc) | [armbian-install](../guides/installation/armbian-debian.md#emmc) |
| Дисплей ILI9341 | [✓ spidev1.0](../guides/installation/friendlyelec-ubuntu.md#display) | [✓ spidev1.0](../guides/installation/friendlyelec-debian.md#display) | [✓ spidev0.0](../guides/installation/armbian-ubuntu.md#display) | [✓ spidev0.0](../guides/installation/armbian-debian.md#display) |
| Тачскрин XPT2046 | [✓ Подключить](../guides/installation/friendlyelec-ubuntu.md#touch) | [✓ Подключить](../guides/installation/friendlyelec-debian.md#touch) | [✓ Подключить](../guides/installation/armbian-ubuntu.md#touch) | [✓ Подключить](../guides/installation/armbian-debian.md#touch) |
| Кнопка FPC14 | [✓ Подключить](../guides/installation/friendlyelec-ubuntu.md#button) | [✓ Подключить](../guides/installation/friendlyelec-debian.md#button) | [✓ Подключить](../guides/installation/armbian-ubuntu.md#button) | [✓ Подключить](../guides/installation/armbian-debian.md#button) |
| Температура | [Штатно](../guides/peripherals/temperature.md#friendlyelec) | [Штатно](../guides/peripherals/temperature.md#friendlyelec) | [Включить TSADC](../guides/peripherals/temperature.md#armbian) | [Включить TSADC](../guides/peripherals/temperature.md#armbian) |
| Прямая запись по USB-C | [Не проверена](../development/clean-images/usb.md) | [Не проверена](../development/clean-images/usb.md) | [Не проверена](../development/clean-images/usb.md) | [Не проверена](../development/clean-images/usb.md) |
| Испытания | [Отчёт](validation/friendlyelec-ubuntu-2026-12-14.md) | [Отчёт](validation/friendlyelec-debian-2026-12-14.md) | [Отчёт](validation/armbian-ubuntu-2026-12-14.md) | [Отчёт](validation/README.md#clean-armbian-debian) |

✓ — устройство проверено на этой сборке после установки на eMMC. Имена шин приведены для испытанной платы. Перед запуском сверьте их на своей системе. Для четырёх ОС проверен запуск с настроенной периферией без карты. Независимый повтор новых инструкций ещё предстоит. В Debian от FriendlyElec первый запуск до настройки был автоматическим, холодный старт проверили после настройки.

<a name="changing-peripherals-after-installation"></a>

**Armbian Community 26.11.0-trunk.137** переносит работающую систему с карты. Для повторных экспериментов удобно менять файлы наложений SPI, кнопки и температуры по отдельности. Сохраните конфигурацию загрузки eMMC.

**FriendlyElec 20260914** использует два образа. Рабочая SD позволяет проверить плату. Установщик eFlasher записывает собственную систему, вход придётся настроить заново. Дисплей, тачскрин и кнопка используют общий DTB. До изменения сохраните раздел `resource` объёмом 16 МиБ. После записи сверьте его целиком.

<a name="отдельный-сценарий--прямая-запись-emmc-по-usb-c"></a>

> **Не включайте плату с eFlasher для обычной загрузки или восстановления.** Карта может сразу перезаписать eMMC.

[Диагностика](../guides/troubleshooting.md) · [Справочник](../README.md) · [Методика испытаний](../development/clean-images/README.md)
