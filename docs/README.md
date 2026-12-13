# Документация NanoPi Zero2

## Руководства

| Задача | Инструкция | Граница проверки |
| --- | --- | --- |
| Включить SPI1, запустить ILI9341 и XPT2046 | [FriendlyElec Ubuntu](guides/ubuntu-spi.md) | Совместная работа на Ubuntu 24.04.3 / kernel `6.1.141 #27` |
| Choose an Ubuntu installer mode | [Installation modes](guides/ubuntu-spi.md#choose-the-installation-mode-before-writing) | [Clean and repeat tests](reference/validation/README.md#ubuntu-installer-on-microsd) on microSD with 500 kHz display checks |
| Check ILI9341 color and alignment | [Start at 500 kHz](guides/ubuntu-spi.md#check-the-full-pattern-at-500-khz) | [Full frames and row windows](reference/validation/README.md#ili9341-transfer-comparison) on the same SPI1 harness |
| Count FPC14 button presses on the ILI9341 | [Ubuntu button guide](guides/ubuntu-gpio-button.md) | 28 physical press/release pairs including a 3.255 s hold on the display and touch build |
| Подготовить DTB и resource.img вручную на плате | [Нативная сборка](guides/resource-image.md) | Сборка, запись/readback и загрузка проверены для указанного заводского образа |
| Check SPI1 and the button on Armbian microSD | [Armbian SPI](guides/armbian-spi.md) · [Button demo](guides/armbian-spi.md#add-the-fpc14-button) | Display, touch and the manual button counter on Debian 13 Minimal `26.11.0-trunk.137` |
| Move that system to eMMC | [Armbian eMMC guide](guides/armbian-emmc.md) | [Loader readback and independent boot](reference/validation/README.md#armbian-on-emmc) with the card removed |
| Start the display without a login | [Armbian display service](guides/armbian-display-service.md) | [Boot, read-only input check and rollback](reference/validation/README.md#unattended-display-on-armbian) on the same eMMC installation |
| Diagnose GPIO, SPI, display or boot failures | [Troubleshooting and recovery](guides/troubleshooting.md) | [Factory and working resource recovery](reference/validation/README.md#resource-recovery-from-microsd) verified through microSD on Ubuntu 24.04.3 |

## Справочник

- [Аппаратные интерфейсы, 30-pin FPC и проводка](reference/hardware.md).
- [ОС, resource.img и различия загрузочных схем](reference/boot.md).
- [ILI9341, XPT2046, Device Tree и калибровка](reference/display-and-touch.md).
- [Установщик, диагностические скрипты и контроль целостности](reference/tools.md).
- [Конфигурации, результаты и границы аппаратной проверки](reference/validation/README.md).

## Официальные источники

[Каталог FriendlyElec](vendor/README.md) содержит ссылки на wiki и схему;
оригиналы локально не сохранены. [Версии исходников и патчи](../tools/dependencies/friendlyelec-kernel/README.md)
находятся рядом с материалами программной зависимости.

## Разработка

See [development](development/README.md) for alternative OS images and
remaining hardware qualification.
