# FriendlyElec Debian 13: сборочный маршрут SPI1

Цель опыта — подготовить собственный установщик, в котором SPI1 включена до первой загрузки. На уже установленной штатной Debian для этого достаточно [изменить описание устройств](../guides/peripherals/friendlyelec.md).

**Стадия разработки.** Для зафиксированных исходников проверены DTS, применимость
патча и скрипты сборки. Собственный полный установщик Debian на плате ещё не проверяли.
Для [№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) использовали
[штатный установщик Debian](../guides/installation/friendlyelec-debian.md).
Сборка собственного установщика — самостоятельный эксперимент.

Пути `tools/` указаны от корня репозитория. Сверьте [схему загрузки](../reference/boot.md),
[проводку](../reference/display-and-touch.md#wiring) и [версии исходников](../../tools/dependencies/friendlyelec-kernel/README.md).
Для проверенной проводки используйте [500 кГц](../reference/validation/README.md#ili9341-transfer-comparison).

## Официальный Debian 13

Перед началом сверьтесь с [матрицей ОС](../reference/os-matrix.md).

### 1. Получить исходники и комплект образа

Собирайте образ в Linux x86_64 или ARM64. FriendlyElec рекомендует Ubuntu
20.04 или новее.

```bash
git clone --depth 1 --branch kernel-6.1.y \
  https://github.com/friendlyarm/sd-fuse_rk3528.git
cd sd-fuse_rk3528

wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/debian-trixie-core-arm64-images.tgz
tar xvzf debian-trixie-core-arm64-images.tgz

git clone --depth 1 --branch nanopi6-v6.1.y \
  https://github.com/friendlyarm/kernel-rockchip.git \
  kernel-rk3528
```

Если вершины веток отличаются от зафиксированных коммитов, повторно проверьте
узлы SPI в DTS и применимость патча.

<a name="2-применить-общий-vendor-patch"></a>

### 2. Применить патч к DTS производителя

```bash
read -r -p 'Абсолютный путь к локальному репозиторию nanopi_zero2: ' NANOPI_SPI_REPO
test -f "${NANOPI_SPI_REPO:?}/tools/SHA256SUMS" || exit 1
(cd "$NANOPI_SPI_REPO" && sha256sum -c tools/SHA256SUMS) || exit 1

git -C kernel-rk3528 apply --check \
  "$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch"

git -C kernel-rk3528 apply \
  "$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch"

git -C kernel-rk3528 diff --check
git -C kernel-rk3528 diff -- \
  arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
```

<a name="3-собрать-kernel-resourceimg-и-rootfs"></a>

### 3. Собрать ядро, resource.img и корневую файловую систему

```bash
BUILD_THIRD_PARTY_DRIVER=0 \
KERNEL_SRC="$PWD/kernel-rk3528" \
./build-kernel.sh debian-trixie-core-arm64
```

Скрипт обновляет `kernel.img`, `resource.img` и модули ядра в `debian-trixie-core-arm64`.

<a name="4-собрать-установщик-очищенной-emmc"></a>

### 4. Собрать установщик eFlasher для eMMC

```bash
wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/emmc-flasher-images.tgz
tar xvzf emmc-flasher-images.tgz

./mk-emmc-image.sh debian-trixie-core-arm64 autostart=yes
```

Ожидаемый образ:

```text
out/rk3528-eflasher-debian-trixie-core-6.1-arm64-YYYYMMDD.img
```

**При загрузке с такой карты `autostart=yes` автоматически запустит перезапись
eMMC.** До установки сохраните данные и подготовьте способ восстановления.
Запишите образ на microSD для установки через eFlasher. Полный комплект
сохраняет согласованность ядра, DTB и модулей.

### 5. Проверить систему

```bash
cat /etc/os-release
uname -a

od -An -tc /proc/device-tree/spi@ff9d0000/status
ls -l /sys/class/spi_master/
ls -l /dev/spidev*
```

Ожидаются `okay` и `/dev/spidev1.0`. Фактическое имя всегда имеет приоритет:
номер до точки передаётся тесту через `--bus`, после точки — через `--device`.

<a name="6-скопировать-тест-установить-runtime-и-вывести-текст"></a>

### 6. Скопировать тест, установить зависимости и вывести текст

Используйте [общую процедуру копирования](../guides/peripherals/tools.md) и [список пакетов Debian 13](../guides/peripherals/friendlyelec.md#debian). Перед установкой сверьте версии и наличие зависимостей в собственной сборке. Проверьте `sudo gpiodetect` и `sudo gpioinfo -c gpiochip4 0 4 22` для libgpiod v2. **Не используйте линии 19–21 GPIO4.**

Если CS0 и GPIO соответствуют [схеме](../reference/display-and-touch.md#wiring), выполните [проверку таблицы и текста](../guides/peripherals/display.md#test) на 500 кГц. Для этого опыта SPI уже включена при сборке. Не записывайте поверх неё раздел `resource` из штатного комплекта.

## Критерии проверки

Соберите полный образ, сохраните его хеш, загрузите на NanoPi и проверьте
фактический SPI-путь и GPIO, тестовую таблицу и UTF-8, доступ по SSH,
перезагрузку и восстановление. Тачскрин требует отдельной проверки.
Запишите результаты в [справочнике проверок](../reference/validation/README.md).

## Источники

- [Справочник FriendlyElec по NanoPi Zero2](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2)
- [Ядро FriendlyElec 6.1](https://github.com/friendlyarm/kernel-rockchip/tree/nanopi6-v6.1.y)
- [FriendlyElec sd-fuse RK3528](https://github.com/friendlyarm/sd-fuse_rk3528/tree/kernel-6.1.y)
- [Debian 13 python3-libgpiod](https://packages.debian.org/trixie/python/python3-libgpiod)
