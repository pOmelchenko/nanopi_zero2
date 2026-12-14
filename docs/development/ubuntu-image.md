# Полный eFlasher-образ FriendlyElec Ubuntu

Здесь описана сборка собственного установщика Ubuntu с изменённым деревом устройств. Для установки готовой системы используйте [штатный eFlasher](../guides/installation/friendlyelec-ubuntu.md). Если нужно только подключить дисплей к работающей системе, начните с [модуля и его контактов](../reference/display-and-touch.md) и выберите [способ настройки по версии ядра](../reference/boot.md).

**Стадия разработки.** Для `ubuntu-noble-core-arm64` описан порядок сборки.
Полный комплект ещё не собирали и не устанавливали на плату.
Испытания отслеживает [№8](https://github.com/pOmelchenko/nanopi_zero2/issues/8).
На заводской Ubuntu проверена [сборка resource.img на плате](../guides/resource-image.md).
Версии исходников и патчи указаны в [описании зависимости](../../tools/dependencies/friendlyelec-kernel/README.md).
Пути `tools/` отсчитываются от корня репозитория.

## Собрать полный образ

Ядро, `resource.img`, модули и корневая файловая система образуют единый комплект.
Сравните этот способ с другими вариантами в [матрице ОС](../reference/os-matrix.md).

Собирайте образ в Linux x86_64 или ARM64. FriendlyElec рекомендует Ubuntu
20.04 или новее.

<a name="1-получить-официальный-комплект-и-kernel"></a>

### 1. Получить официальный комплект и ядро

```bash
git clone --depth 1 --branch kernel-6.1.y \
  https://github.com/friendlyarm/sd-fuse_rk3528.git
cd sd-fuse_rk3528

wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/ubuntu-noble-core-arm64-images.tgz
tar xvzf ubuntu-noble-core-arm64-images.tgz

git clone --depth 1 --branch nanopi6-v6.1.y \
  https://github.com/friendlyarm/kernel-rockchip.git \
  kernel-rk3528
```

При проверке 01.08.2026 использовали следующие версии исходников.

```text
friendlyarm/kernel-rockchip
221af17f44d3b513b53b694d5b41614e53c5ab1b

friendlyarm/sd-fuse_rk3528
b35de9f870e0a0702ea33369154c9ec12494bcd1
```

Если HEAD веток изменился, повторите `git apply --check` и проверьте
SPI-разделы DTS.

### 2. Применить изменение DTS

```bash
read -r -p 'Абсолютный путь к локальному репозиторию nanopi_zero2: ' NANOPI_SPI_REPO
test -f "${NANOPI_SPI_REPO:?}/tools/SHA256SUMS" || exit 1
(cd "$NANOPI_SPI_REPO" && sha256sum -c tools/SHA256SUMS) || exit 1
PATCH="$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch"
# Для подключённого XPT2046 используйте общий патч вместо варианта только для дисплея:
# PATCH="$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1-touch.patch"

git -C kernel-rk3528 apply --check \
  "$PATCH"

git -C kernel-rk3528 apply \
  "$PATCH"

git -C kernel-rk3528 diff --check
git -C kernel-rk3528 diff -- \
  arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
```

Патч меняет только `rk3528-nanopi-rev01.dts`. В ядре производителя уже заданы
`CONFIG_SPI_ROCKCHIP=y` и `CONFIG_SPI_SPIDEV=y`. Менять настройки драйверов
для spidev не потребуется. Для варианта с тачскрином доступны
`CONFIG_TOUCHSCREEN_ADS7846=m` и установленный `ads7846.ko`.
В готовой корневой файловой системе добавьте `ads7846` в `/etc/modules-load.d/`.

<a name="3-собрать-kernel-и-resourceimg"></a>

### 3. Собрать ядро и resource.img

```bash
BUILD_THIRD_PARTY_DRIVER=0 \
KERNEL_SRC="$PWD/kernel-rk3528" \
./build-kernel.sh ubuntu-noble-core-arm64
```

Скрипт обновляет в `ubuntu-noble-core-arm64`:

```text
kernel.img
resource.img
rootfs.img с соответствующими модулями ядра
```

### 4. Собрать установщик eMMC

```bash
wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/emmc-flasher-images.tgz
tar xvzf emmc-flasher-images.tgz

./mk-emmc-image.sh ubuntu-noble-core-arm64 autostart=yes
```

Ожидаемый результат:

```text
out/rk3528-eflasher-ubuntu-noble-core-6.1-arm64-YYYYMMDD.img
```

**При загрузке с такой карты `autostart=yes` автоматически запустит перезапись
eMMC.** Сохраните данные и подготовьте способ восстановления. Запишите образ
на microSD и установите систему на eMMC по инструкции FriendlyElec.

## Обновление только resource.img на тестовой плате

Если нужна только периферия на уже установленной ОС, сначала проверьте `uname -a`. Используйте раздел от этой установки. Не записывайте файл из самостоятельно собранного комплекта поверх штатной системы.

- Для ядра `6.1.141 #61` выпуска 20260914 [сохраните исходные 16 МиБ](../guides/peripherals/friendlyelec.md#backup), соберите вариант из этой копии и [сверьте исходное состояние и результат](../guides/peripherals/friendlyelec.md#apply).
- Для прежней Ubuntu с ядром `6.1.141 #27` используйте [сборку на плате](../guides/resource-image.md). Состав раздела у этих версий различается.

При расхождении после записи оставьте питание включённым и остановитесь до выяснения причины.

## Проверка готового решения

Для [№8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) нужны собственный полный комплект, установка на подготовленном стенде, проверка загрузки с eMMC, SSH, вывода на дисплей, перезапуска и возврата к исходной конфигурации. Зафиксируйте версии, размеры, хеши и [результаты испытаний](../reference/validation/README.md). Опыт со штатным eFlasher и замена одного раздела подтверждают только свои сценарии.
