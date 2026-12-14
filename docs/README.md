# Документация NanoPi Zero2

[Сравнить четыре варианта ОС](reference/os-matrix.md) по результатам загрузки,
установки на eMMC и проверки периферии.
[Основной сценарий](development/clean-images/README.md) ведёт от рабочей
microSD через [перенос Armbian](development/clean-images/card.md#migrate)
или [установку FriendlyElec](development/clean-images/eflasher.md)
к [тестам на eMMC](development/clean-images/checks.md) и [отчёту](development/clean-images/README.md#record).
[Запись с ПК по USB-C](development/clean-images/usb.md) проверяем отдельно.

## Руководства

| Задача | Инструкция | Граница проверки |
| --- | --- | --- |
| Install Noble Core via eFlasher | [FriendlyElec Ubuntu 24.04](guides/friendlyelec-ubuntu.md) | [20260914 SD, eMMC and peripherals · Linux 6.1.141 #61](reference/validation/friendlyelec-ubuntu-2026-12-14.md) |
| Включить SPI1, запустить ILI9341 и XPT2046 | [FriendlyElec Ubuntu](guides/ubuntu-spi.md) | Совместная работа на Ubuntu 24.04.3 с ядром `6.1.141 #27` |
| Выбрать режим установки SPI в Ubuntu | [Режимы установки](guides/ubuntu-spi.md#choose-the-installation-mode-before-writing) | [Первая и повторная установка](reference/validation/README.md#ubuntu-installer-on-microsd) на microSD с проверкой дисплея на 500 кГц |
| Проверить цвета и выравнивание на ILI9341 | [Начальная проверка на 500 кГц](guides/ubuntu-spi.md#check-the-full-pattern-at-500-khz) | [Передача целого кадра и отдельных строк](reference/validation/README.md#ili9341-transfer-comparison) при одной схеме подключения SPI1 |
| Считать нажатия кнопки FPC14 и выводить их на ILI9341 | [Кнопка в Ubuntu](guides/ubuntu-gpio-button.md) | 28 нажатий и отпусканий, в том числе удержание 3,255 с на сборке с дисплеем и тачскрином |
| Подготовить DTB и `resource.img` вручную | [Сборка на плате](guides/resource-image.md) | Сборка, запись, обратное чтение и загрузка для указанного заводского образа |
| Проверить SPI1 и кнопку в Armbian с microSD | [SPI в Armbian](guides/armbian-spi.md) · [Счётчик](guides/armbian-spi.md#add-the-fpc14-button) | Дисплей, тачскрин и ручной запуск счётчика на Debian 13 Minimal `26.11.0-trunk.137` |
| Перенести чистую Armbian Debian 13 | [Установка до настройки SPI](guides/armbian-emmc.md#clean-transfer) | [Первый прогон №28](reference/validation/README.md#clean-armbian-debian), вход по Ethernet и Wi-Fi на обоих носителях |
| Перенести настроенную Armbian на eMMC | [Установка Armbian](guides/armbian-emmc.md) | [Проверка загрузчика после записи и запуск без карты](reference/validation/README.md#armbian-on-emmc) |
| Запустить дисплей без входа пользователя | [Служба дисплея в Armbian](guides/armbian-display-service.md) | [Загрузка, чтение событий ввода и удаление службы](reference/validation/README.md#unattended-display-on-armbian) на той же системе на eMMC |
| Читать температуру RK3528 | [Датчик в Armbian](guides/armbian-temperature.md) | [Загрузка с eMMC и измерения под нагрузкой](reference/validation/README.md#armbian-soc-temperature) |
| Найти причину сбоя GPIO, SPI, дисплея или загрузки | [Диагностика и восстановление](guides/troubleshooting.md) | [Восстановление заводского и рабочего раздела `resource`](reference/validation/README.md#resource-recovery-from-microsd) с microSD в Ubuntu 24.04.3 |

## Справочник

- [Аппаратные интерфейсы, разъём FPC на 30 контактов и проводка](reference/hardware.md).
- [ОС, resource.img и различия загрузочных схем](reference/boot.md).
- [ILI9341, XPT2046, дерево устройств и калибровка](reference/display-and-touch.md).
- [Установщик, диагностические скрипты и контроль целостности](reference/tools.md).
- [Конфигурации, результаты и границы аппаратной проверки](reference/validation/README.md).

## Официальные источники

[Каталог FriendlyElec и Armbian](vendor/README.md) содержит ссылки на wiki и схему;
оригиналы локально не сохранены. [Версии исходников и патчи](../tools/dependencies/friendlyelec-kernel/README.md)
находятся рядом с материалами программной зависимости.

## Разработка

В [разделе разработки](development/README.md) перечислены другие варианты ОС и незавершённые проверки на плате.
