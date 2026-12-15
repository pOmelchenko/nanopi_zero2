# Документация NanoPi Zero2

[Обзор платы](../README.md) · [Разъёмы и распиновка](reference/hardware.md) · [Загрузка и разделы](reference/boot.md)

<a name="руководства"></a>

## Первый запуск

**Без microSD с Mac.** Для [прямой записи по USB-C](development/clean-images/usb.md) сверьте исходную ОС на eMMC, выберите подходящую инструкцию и приготовьте отдельный USB–UART. [Результаты четырёх установок](reference/validation/README.md#usb).

**С картой microSD.**

1. Выберите **[систему и образ в матрице ОС](reference/os-matrix.md)**. В строке «Установка с нуля» откройте инструкцию для своей сборки. В ней указаны имена файлов и контрольные суммы для выбранного выпуска.
2. [Запишите рабочую microSD](guides/installation/card.md), загрузите с неё плату и [найдите её в сети](guides/installation/access.md#address). Если хотите работать с карты, на этом можно закончить.
3. Для запуска без карты перенесите настроенную [Armbian](guides/installation/armbian.md) или установите чистую [FriendlyElec через eFlasher](guides/installation/eflasher.md). В последнем случае заново настройте доступ уже на eMMC.

Если плата не появилась в сети или перестала загружаться, начните с [диагностики по симптомам](guides/troubleshooting.md).

## Если ОС уже установлена

Выберите задачу. Перед изменением конфигурации сравните свою версию ядра с [проверенными сборками](reference/os-matrix.md).

- **Узнать температуру процессора** — [прочитать встроенный датчик](guides/peripherals/temperature.md).
- **Обработать нажатие кнопки** — [подключить её к FPC14 и увидеть события в терминале](guides/peripherals/button.md). Для цветного счётчика понадобится дисплей.
- **Вывести изображение** — [познакомиться с модулем 2,8″ и его контактами](reference/display-and-touch.md), затем [показать таблицу и текст по SPI](guides/peripherals/display.md).
- **Принимать касания** — [добавить сенсорный ввод XPT2046](guides/peripherals/touchscreen.md) к работающему дисплею.
- **Показывать таблицу при включении** — [настроить службу дисплея в Armbian](guides/armbian-display-service.md).

## Справочник

- [GPIO и функции контактов FPC](reference/hardware.md#fpc) · [Отладочный UART](reference/hardware.md#uart)
- [Назначение программ и их параметры](reference/tools.md) · [Как перенести файлы на плату](guides/peripherals/tools.md)
- [Испытания по сборкам ОС и устройствам](reference/validation/README.md) — условия, измерения и ограничения каждого опыта.

## Другие конфигурации

Сверьте выпуск и ядро перед использованием этих инструкций. У разных выпусков FriendlyElec могут отличаться даже файлы внутри одного раздела.

- FriendlyElec Ubuntu с ядром `6.1.141 #27` — [ручная сборка resource](guides/resource-image.md), [установщик SPI](guides/ubuntu-spi.md), [кнопка](guides/ubuntu-gpio-button.md).
- Armbian Debian — [работа с картой и SPI](guides/armbian-spi.md), [перенос системы с уже настроенными устройствами](guides/armbian-emmc.md#identify-both-media).

## Официальные источники

[Сайты производителей и схема платы](vendor/README.md) · [Версии исходников и патчи ядра](../tools/dependencies/friendlyelec-kernel/README.md)

## Разработка

[Работы в процессе и сборка образов](development/README.md) · [Как повторить испытания и оформить результат](development/clean-images/README.md)
