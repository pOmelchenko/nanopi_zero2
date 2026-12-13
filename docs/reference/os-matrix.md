# NanoPi Zero2 — матрица проверки ОС

На **13 декабря 2026 года** на NanoPi Zero2 (RK3528) с панелью
`2.8" TFT 240xRGBx320 V1.1` проверены две системы. Для работы на заводской
установке подходит FriendlyElec Ubuntu. Для переноса настроенной системы
с microSD на eMMC проверен Armbian на базе Debian 13.
[Журнал испытаний](validation/README.md) содержит измерения и контрольные суммы.

## Установка и загрузка

**Проверено** означает успешный опыт на указанной плате. **Описано** означает,
что есть инструкция или проверены исходники, но результат на плате не подтверждён.
**Не проверено** означает, что испытание явно осталось открытым.
**Нет данных** означает, что в журнале нет соответствующей проверки.
Прочерк означает, что для этой системы выбран другой способ установки.

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| ОС | 24.04.3 LTS Noble Core | 13 Trixie Core | 24.04 как вариант, сборка не выбрана | 13 Trixie Minimal |
| Ядро | `6.1.141 #27` | Ветка `6.1.y`, запуск не проверен | Нет данных | `6.18.64-current-rockchip64` |
| Загрузка ОС с microSD | [Проверено на карте восстановления](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Нет данных | [Проверено](validation/README.md#armbian-on-microsd) |
| Сборка полного образа eFlasher | [Описано](../development/ubuntu-image.md) | [Описано](../development/friendlyelec-debian.md) | — | — |
| Установка на eMMC через eFlasher | Не проверено | Не проверено | — | — |
| Перенос на eMMC через `armbian-install` | — | — | Нет данных | [Проверено](../guides/armbian-emmc.md) |
| Загрузка с eMMC без microSD | [Проверено на заводской системе](validation/README.md#resource-recovery-from-microsd) | Нет данных | Нет данных | [Проверен холодный старт](validation/README.md#armbian-on-emmc) |
| SSH по Ethernet | [Проверено](validation/README.md#resource-recovery-from-microsd) | Нет данных | Нет данных | [Проверено](validation/README.md#armbian-on-emmc) |
| SSH по Wi-Fi | Нет данных | Нет данных | Нет данных | [Использовали при проверке автозапуска](validation/README.md#unattended-display-on-armbian) |
| Подготовка к восстановлению и проверка разделов | [Проверен раздел `resource`](../guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd) | Нет данных | Нет данных | [Проверена резервная копия Ubuntu](validation/README.md#backup-and-installation-checks) |
| Восстановление всей прежней ОС | Не проверено | Нет данных | Нет данных | Возврат на Ubuntu не проверен |

**Установочная карта и рабочая карта выполняют разные задачи.** Образ
[SD-to-eMMC от FriendlyElec](https://github.com/friendlyarm/sd-fuse_rk3528#build-your-own-sd-to-emmc-image)
запускает eFlasher с microSD и записывает ОС на eMMC. В описанных сборках
`autostart=yes` запускает запись автоматически. В проверенном варианте Armbian
сначала загружают рабочую систему с microSD, затем переносят её на eMMC.
**Оба способа перезаписывают eMMC.** До установки сохраните данные и подготовьте
способ восстановления. Одной копии `resource` после смены разметки недостаточно.

## Периферия и автозапуск

| Что проверяли | FriendlyElec Ubuntu | FriendlyElec Debian | Armbian Ubuntu | Armbian Debian |
| --- | --- | --- | --- | --- |
| Дисплей ILI9341, CS0 | [Проверено](../guides/ubuntu-spi.md), `/dev/spidev1.0` | [Описано](../development/friendlyelec-debian.md) | [Описана подготовка Python](../guides/armbian-spi.md#prepare-the-board) | [Проверено](../guides/armbian-spi.md), `/dev/spidev0.0` |
| Тачскрин XPT2046, CS1, драйвер `ads7846` | [Проверено](validation/README.md#ubuntu-installer-on-microsd) | Нет данных | Нет данных | [Проверено](validation/README.md#armbian-on-microsd) |
| Кнопка FPC14 и счётчик на экране | [Проверено на eMMC](../guides/ubuntu-gpio-button.md) | Нет данных | Нет данных | [Проверено на microSD](validation/README.md#fpc14-on-armbian-microsd) и [eMMC](validation/README.md#armbian-on-emmc) |
| Обновление экрана при касании | [Проверено в течение 5 минут](validation/README.md#калибровка-и-длительная-работа-общей-шины) | Нет данных | Нет данных | [Короткая проверка после перезагрузки](validation/README.md#physical-checks) |
| Автозапуск тестовой таблицы без входа пользователя | Нет данных | Нет данных | Нет данных | [Проверено на eMMC](validation/README.md#unattended-display-on-armbian), служба затем удалена |

Для первой проверки используйте **500 кГц**. На Ubuntu при 1 МГц в нижней части
кадра появлялись цветные полосы. [Сравнение режимов](validation/README.md#ili9341-transfer-comparison)
относится к конкретной проводке. В [Ubuntu](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165)
и [Armbian Debian](validation/README.md#optional-input-observer) одно касание
иногда давало несколько пар событий. Проверка ввода не подтверждает точность жестов.

## Образы и следующие проверки

- **FriendlyElec Ubuntu.** Для `ubuntu-noble-core-arm64` проверяли обновление
  [раздела `resource`](../guides/resource-image.md) и [настройку SPI](https://github.com/pOmelchenko/nanopi_zero2/issues/4).
  [Хеши раздела](validation/README.md#хеши-образов-этого-прогона) относятся к конкретным вариантам DTB.
  [Карту восстановления](https://github.com/pOmelchenko/nanopi_zero2/issues/5#issuecomment-7669966736)
  собрали из разделов исходной eMMC. В протоколе есть хеши корневой файловой системы
  и записанных областей карты. Полный eFlasher предстоит собрать, установить и проверить
  с возвратом к исходной системе в [№8](https://github.com/pOmelchenko/nanopi_zero2/issues/8).
- **FriendlyElec Debian.** Для `debian-trixie-core-arm64` проверены
  [исходники и применимость патча](../../tools/dependencies/friendlyelec-kernel/README.md).
  В [№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) нужны загрузка,
  SSH, вывод изображения и текста, повторный запуск и восстановление.
  Тачскрин проверяется отдельно.
- **Armbian Ubuntu.** В [№7](https://github.com/pOmelchenko/nanopi_zero2/issues/7)
  нужно выбрать конкретный выпуск, проверить окружение с libgpiod v2, GPIO,
  SPI и вывод на дисплей после перезагрузки. Результаты Debian сюда не переносятся.
- **Armbian Debian.** Проверен [образ Community `26.11.0-trunk.137` от 20.11.2026 и его SHA-256](validation/README.md#tested-inputs).
  Протоколы разделены по этапам — [экран и тачскрин](https://github.com/pOmelchenko/nanopi_zero2/issues/6),
  [кнопка](https://github.com/pOmelchenko/nanopi_zero2/issues/17),
  [перенос на eMMC](https://github.com/pOmelchenko/nanopi_zero2/issues/19)
  и [автозапуск](https://github.com/pOmelchenko/nanopi_zero2/issues/10).
  На [26.8 с ядром `6.18.41-current-rockchip64`](validation/README.md#earlier-armbian-display-check)
  проверяли только дисплей.

При новом испытании сначала добавьте в [журнал](validation/README.md) дату,
точный образ и его SHA-256, версию ядра, носитель, конфигурацию, результат
и ограничения. Обновите соответствующую ячейку со ссылкой на протокол.
[Незавершённые проверки](../development/README.md) · [Задача о матрице №22](https://github.com/pOmelchenko/nanopi_zero2/issues/22).
