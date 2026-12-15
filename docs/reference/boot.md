# ОС и загрузочная схема NanoPi Zero2

При включении платы загрузчик подготавливает ядро и передаёт ему дерево устройств (DTB). Оно описывает контроллеры, их контакты и подключённые устройства. Затем Linux монтирует корневую файловую систему. Поэтому для настройки уже работающей платы важно знать две вещи — откуда она загрузилась и где загрузчик берёт конфигурацию.

Для новой системы выберите [руководство в матрице ОС](os-matrix.md). Для существующей выполните на плате команды чтения.

```bash
cat /etc/os-release
uname -a
findmnt -T /
findmnt -T /boot
lsblk -o NAME,SIZE,FSTYPE,PARTLABEL,MOUNTPOINTS
```

Сопоставьте выпуск и полную строку ядра с описаниями ниже. Если корень имеет тип `overlay`, для определения носителя понадобятся также аргументы ядра и активные разделы ext4.

## Где искать настройки

- **FriendlyElec 20260914, ядро `6.1.141 #61`**. После установки через eFlasher [проверьте источник загрузки](../guides/installation/eflasher.md#storage). В Debian и Ubuntu один раздел `resource` на 16 МиБ содержит 45 файлов. Сохраняйте его целиком перед [подготовкой нового DTB](../guides/peripherals/friendlyelec.md#backup).
- **Прежняя FriendlyElec Ubuntu, ядро `6.1.141 #27`**. При том же размере раздела в нём было 40 файлов. Даже при совпадении DTB [состав образа отличается](validation/friendlyelec-ubuntu-2026-12-14.md#working-sd-image). Используйте только свою копию.
- **Armbian Community 26.11, ядро `6.18.64-current-rockchip64`**. [Определите носитель Armbian](../guides/installation/armbian.md#media). На eMMC с Debian и Ubuntu загрузчик читает `/boot/armbianEnv.txt`. [Наложения SPI, кнопки и датчика температуры](../guides/peripherals/armbian.md#enable) выбираются отдельно.

<a name="общая-архитектура"></a>

## Как FriendlyElec описывает устройства

В официальных образах FriendlyElec используется ядро производителя 6.1.
Загрузчик берёт DTB из `resource.img` и не читает `/boot/armbianEnv.txt`.

Версии исходников на момент проверки 2026-08-01 приведены ниже.

```text
friendlyarm/kernel-rockchip nanopi6-v6.1.y
221af17f44d3b513b53b694d5b41614e53c5ab1b

friendlyarm/sd-fuse_rk3528 kernel-6.1.y
b35de9f870e0a0702ea33369154c9ec12494bcd1
```

В DTS производителя подтверждены следующие параметры.

```text
Узел SPI1: spi@ff9d0000
Начальное состояние: disabled
pinctrl: spi1_pins, spi1_csn0
Выводы: GPIO1_B6 CLK, GPIO1_B7 MOSI, GPIO1_C0 MISO, GPIO1_C1 CS0
Псевдонимы: spi1 = &spi1
```

В конфигурации ядра уже включены следующие параметры.

```text
CONFIG_OF_OVERLAY=y
CONFIG_SPI_ROCKCHIP=y
CONFIG_SPI_SPIDEV=y
```

Поэтому [`official-friendlyelec-spi1.patch`](../../tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch)
меняет только исходное описание платы (DTS). Патч включает SPI1 и добавляет `spidev@0`. Ожидаемый
путь к устройству — `/dev/spidev1.0`.

В этих конфигурациях FriendlyElec для изменения SPI используется `resource`. Оставьте `dtbo` без изменений. Пути верхнего слоя OverlayFS можно увидеть командой `findmnt -no OPTIONS /`.

<a name="цели-сборки"></a>

### Имена сборок FriendlyElec и версии Python GPIO

| Система | Каталог/аргумент `sd-fuse_rk3528` | Python GPIO |
|---|---|---|
| Debian 13 Trixie | `debian-trixie-core-arm64` | пакетный libgpiod 2.2.1 совместим |
| Ubuntu 24.04 Noble | `ubuntu-noble-core-arm64` | пакетный libgpiod 1.6.3 несовместим, нужно виртуальное окружение |

<a name="официальная-ubuntu-применимая-конфигурация"></a>

## Разделы прежней FriendlyElec Ubuntu с ядром #27

```text
Плата: FriendlyElec NanoPi Zero2
ОС: Ubuntu 24.04.3 LTS (Noble Numbat)
Ядро: 6.1.141, сборка FriendlyElec #27
Архитектура: arm64
Python: 3.12.3
Носитель: eMMC
```

В загруженном дереве устройств зафиксированы следующие значения.

```text
model: FriendlyElec NanoPi Zero2
compatible: friendlyelec,nanopi-zero2, rockchip,rk3528a
Узел SPI1: /proc/device-tree/spi@ff9d0000
Состояние SPI1: disabled
Псевдоним SPI1: /spi@ff9d0000
```

До включения SPI1 на плате наблюдалось следующее состояние.

```text
/dev/gpiochip0 ... /dev/gpiochip4 существуют
/dev/gpiochip4: crw------- root root
/dev/spidev* отсутствует
/sys/class/spi_master пуст
```

На испытанной eMMC было девять разделов.

| Раздел | PARTLABEL | Размер | Назначение |
|---|---|---:|---|
| `/dev/mmcblk2p1` | `uboot` | 4 МиБ | U-Boot |
| `/dev/mmcblk2p2` | `misc` | 4 МиБ | служебный раздел |
| `/dev/mmcblk2p3` | `dtbo` | 4 МиБ | служебный образ `dtbo.img` |
| `/dev/mmcblk2p4` | `resource` | 16 МиБ | DTB и загрузочные ресурсы |
| `/dev/mmcblk2p5` | `kernel` | 40 МиБ | образ ядра |
| `/dev/mmcblk2p6` | `boot` | 32 МиБ | служебный загрузочный раздел |
| `/dev/mmcblk2p7` | `recovery` | 32 МиБ | восстановление |
| `/dev/mmcblk2p8` | `rootfs` | 2.2 ГиБ | неизменяемая корневая файловая система |
| `/dev/mmcblk2p9` | `userdata` | остальное | изменяемые данные и верхний слой OverlayFS |

Номера разделов относятся только к обследованной eMMC. Перед любой записью проверьте `PARTLABEL` через `lsblk`. Нумерация может меняться с версией образа и размером накопителя.

У корневой файловой системы два слоя.

```text
overlay on /
lowerdir=/root
upperdir=/data/root
workdir=/data/work
```

Поэтому `/boot` в корневой файловой системе пуст и не управляет загрузкой. Установленные через
APT пакеты и изменённые файлы попадают в доступный для записи верхний слой на `userdata`.

## Различия загрузочных схем

В FriendlyElec и Armbian одна и та же аппаратная шина получает разные номера в Linux. В DTS производителя заданы следующие псевдонимы.

```dts
spi0 = &spi0;
spi1 = &spi1;
```

После включения контроллера в FriendlyElec Ubuntu и Debian ожидается `/dev/spidev1.0`, в проверенной
сборке Armbian — `/dev/spidev0.0`.

## Armbian

При [проверке 26.11 на microSD](validation/README.md#armbian-on-microsd) использовались `overlay_prefix=rockchip-rk3528`,
`fdtfile=rockchip/rk3528-nanopi-zero2.dtb` и одно наложение SPI в `user_overlays`.
В этом ядре SPI1 имеет имя `spi0`. Оба варианта из [руководства](../guides/armbian-spi.md) занимают CS0.
Только `rk3528-spidev-touch` дополнительно включает CS1 и GPIO4_A4.

После [установки той же сборки на eMMC](../guides/armbian-emmc.md) разметка GPT содержит область загрузчика
16 МиБ и один раздел ext4. На карте загрузочный раздел был отдельным.
На eMMC `findmnt -T /boot` и `findmnt -T /` указывают на одну файловую систему.
Разметка FriendlyElec Ubuntu с разделом `resource` после переноса исчезает.

При [прямой записи Armbian по USB-C](validation/README.md#usb) на eMMC остаются два раздела ext4. На обеих испытанных системах `/boot` занимал первый раздел на 512 МиБ, а корень на втором расширялся при первом запуске.

В [раннем испытании 26.8](validation/README.md#earlier-armbian-display-check) использовался тот же `/dev/spidev0.0`, но префикс
наложений отличался.

## Источники

- [Официальные источники](../vendor/README.md).
- [Закреплённые исходники FriendlyElec](../../tools/dependencies/friendlyelec-kernel/source.lock.json).
- [Результаты аппаратной проверки](validation/README.md).
