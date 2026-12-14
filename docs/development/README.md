# Разработка и квалификация NanoPi Zero2

Начните с [методики чистой установки](clean-images/README.md) и
[матрицы ОС](../reference/os-matrix.md). [План №26](https://github.com/pOmelchenko/nanopi_zero2/issues/26)
объединяет [Armbian Debian](clean-images/armbian-debian.md),
[FriendlyElec Ubuntu](clean-images/friendlyelec-ubuntu.md),
[FriendlyElec Debian](clean-images/friendlyelec-debian.md) и
[Armbian Ubuntu](clean-images/armbian-ubuntu.md).
Для всех четырёх ОС проверяем рабочую microSD, установку на eMMC через
[armbian-install](clean-images/card.md#migrate) или [штатный eFlasher](clean-images/eflasher.md),
затем работу без карты. [Прямую установку по USB-C](clean-images/usb.md)
проверяем независимо в [№31](https://github.com/pOmelchenko/nanopi_zero2/issues/31).

## Результаты прежних испытаний

- [Восстановление с microSD](../reference/validation/README.md#resource-recovery-from-microsd) ([№5](https://github.com/pOmelchenko/nanopi_zero2/issues/5)) проверено только для раздела `resource` на eMMC в Ubuntu.
- [Установка SPI в Ubuntu](../reference/validation/README.md#ubuntu-installer-on-microsd) ([№4](https://github.com/pOmelchenko/nanopi_zero2/issues/4)) проверена на чистых системах на microSD и при повторном запуске.
- [Сравнение режимов дисплея](../reference/validation/README.md#ili9341-transfer-comparison) ([№13](https://github.com/pOmelchenko/nanopi_zero2/issues/13)) объясняет выбор 500 кГц и ограничения опытов на 1 МГц.
- [Armbian на microSD](../reference/validation/README.md#armbian-on-microsd) ([№6](https://github.com/pOmelchenko/nanopi_zero2/issues/6)) охватывает Debian 13, два варианта наложения на дерево устройств и работу тачскрина при обновлении экрана после перезагрузки.
- [Перенос на eMMC](../reference/validation/README.md#armbian-on-emmc) ([№19](https://github.com/pOmelchenko/nanopi_zero2/issues/19)) проверен холодным стартом без карты. Полное восстановление Ubuntu ещё не проверяли.

## Сборочные варианты

- [Полный eFlasher-образ Ubuntu](ubuntu-image.md): сборка полного комплекта и его аппаратная установка не выполнены.
- The [custom Debian build](friendlyelec-debian.md) has source checks only.
  The [stock Debian 13 run](../reference/validation/friendlyelec-debian-2026-12-14.md#first-standalone-boot)
  verified the vendor installation, display, inputs and peripheral rollback.

## Незавершённые проверки

| Направление | Что проверить |
| --- | --- |
| XPT2046 в FriendlyElec Ubuntu | [Проверки по девяти точкам и за пять минут](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) выявили разделение касаний и два выхода за диапазон Y. Учтите это при распознавании жестов |
| Armbian | Измерить нагрузку от прерываний при длительной работе. Повторить калибровку и длительные тесты на выбранной сборке. Оценки точности и времени из Ubuntu относятся только к ней |
| FriendlyElec Debian | [Replay the guide including a stock eMMC cold start](../guides/friendlyelec-debian.md#install-the-emmc-system) · [Early tap overrun](../reference/validation/friendlyelec-debian-2026-12-14.md#early-taps-during-a-display-transfer) |
| Armbian Ubuntu | [Resolute Minimal · GPIO v2](../reference/validation/armbian-ubuntu-2026-12-14.md#ubuntu-packages-and-spi) · [#7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) |

## Как оформлять результат

Для каждой процедуры запишите модель платы и периферии, образ ОС, версии ядра
и SDK, коммит исходников, команды, хеши, результат, границы проверки и способ
восстановления. Укажите по отдельности подготовку команд, сборку и запуск на плате.

После проверки на плате оформите руководство в `docs/guides/`, запишите результат
в `docs/reference/validation/` и обновите матрицу ОС. Храните образы, резервные
копии и журналы вне Git. В документации оставьте описание и контрольные суммы.

<a name="qualification-issues"></a>

## Задачи по проверке платы

- Дисплей и ввод в Ubuntu · [№3](https://github.com/pOmelchenko/nanopi_zero2/issues/3) · [№4](https://github.com/pOmelchenko/nanopi_zero2/issues/4) · [№5](https://github.com/pOmelchenko/nanopi_zero2/issues/5) · [№13](https://github.com/pOmelchenko/nanopi_zero2/issues/13)
- Кнопка на разъёме · [Ubuntu №2](https://github.com/pOmelchenko/nanopi_zero2/issues/2) · [Armbian на microSD №17](https://github.com/pOmelchenko/nanopi_zero2/issues/17) · [Результаты Armbian](../reference/validation/README.md#fpc14-on-armbian-microsd)
- Чистые установки · [Методика №32](https://github.com/pOmelchenko/nanopi_zero2/issues/32) · [Armbian Debian №28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) · [Armbian Ubuntu №7](https://github.com/pOmelchenko/nanopi_zero2/issues/7)
- Продолжение серии · [FriendlyElec Debian №9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) · [FriendlyElec Ubuntu №29](https://github.com/pOmelchenko/nanopi_zero2/issues/29)
- Предыдущая методика · [№27](https://github.com/pOmelchenko/nanopi_zero2/issues/27) · Первая карта Armbian · [№6](https://github.com/pOmelchenko/nanopi_zero2/issues/6) · Собственный eFlasher · [№8](https://github.com/pOmelchenko/nanopi_zero2/issues/8)
- Автозапуск · [№10](https://github.com/pOmelchenko/nanopi_zero2/issues/10) · [Служба Armbian](../guides/armbian-display-service.md) · [Результаты и ограничения на eMMC](../reference/validation/README.md#unattended-display-on-armbian)

В задачах указаны условия проверки и принятые решения. Результат испытания
относится только к описанной конфигурации.
