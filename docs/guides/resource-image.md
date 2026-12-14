# Нативная сборка resource.img на NanoPi Zero2

Здесь показано, как вручную изменить описание SPI1 в загрузочном образе прежней Ubuntu с ядром `6.1.141 #27`. Если нужна готовая процедура для этого ядра, воспользуйтесь [установщиком SPI](ubuntu-spi.md). Для выпуска 20260914 с ядром `#61` используйте [инструкцию для 45 файлов](peripherals/friendlyelec.md#backup).

Для SSH и SCP [найдите адрес своей платы](installation/access.md#address) в текущей сети. В этом примере используется штатный пользователь `pi`. В Bash на компьютере сохраните переменную `BOARD`. Если вы выбрали отдельный файл известных узлов, работайте в том же окне с массивом `opts`. При обычном входе используйте `opts=()`. После перезагрузки проверьте адрес заново.

```bash
read -r -p 'Текущий IPv4 NanoPi: ' BOARD
```

Подготовка DTB на официальной Ubuntu 24.04.3 с ядром `6.1.141 #27`.
Сборку на плате, запись, обратное чтение и запуск дисплея проверили 01.08.2026.
Хеши и результаты приведены в [журнале испытаний](../reference/validation/README.md). Пути `tools/` отсчитываются
от корня репозитория. Сборку и запись выполняйте на NanoPi. Сверьте [проводку](../reference/display-and-touch.md#wiring).

Ниже описан ручной эквивалент [`enable_spi1.sh`](../../tools/target/enable_spi1.sh) для ядра `6.1.141 #27`.
Меняется только DTB внутри раздела `resource`. Ядро и модули остаются заводскими.
Подготовьте загрузочную карту восстановления и сохраните её вне платы. UART пригодится для диагностики.
После `sudo -i` работайте в одной оболочке Bash. При любой ошибке остановитесь. Если оболочка завершилась, не вставляйте следующий блок.

С рабочей станции скопируйте патч.

```bash
scp "${opts[@]}" tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch \
  "pi@${BOARD:?Укажите адрес платы}":/home/pi/

# Вместо предыдущего файла для уже подключённого тачскрина:
# scp "${opts[@]}" tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1-touch.patch \
#   "pi@${BOARD:?Укажите адрес платы}":/home/pi/
```

На NanoPi установите инструменты и получите исходники ядра производителя.

```bash
sudo -i
```

В открывшейся оболочке root проверьте, что загружена eMMC без microSD.

```bash
set -euo pipefail
test "$(uname -r)" = 6.1.141
[[ "$(uname -v)" == '#27 '* ]]
grep -qw 'storagemedia=emmc' /proc/cmdline
grep -qw 'root=/dev/mmcblk2p8' /proc/cmdline
test ! -b /dev/mmcblk0
test "$(cat /sys/block/mmcblk2/device/type)" = MMC
apt-get update
apt-get install -y \
  bc bison build-essential device-tree-compiler flex git \
  libelf-dev libssl-dev rsync u-boot-tools

BUILD=/root/nanopi-spi-build
KERNEL="$BUILD/kernel-rk3528"
mkdir -m 700 "$BUILD"

git init -q "$KERNEL"
git -C "$KERNEL" fetch --depth 1 https://github.com/friendlyarm/kernel-rockchip.git \
  221af17f44d3b513b53b694d5b41614e53c5ab1b
git -C "$KERNEL" checkout --detach FETCH_HEAD
test "$(git -C "$KERNEL" rev-parse HEAD)" = \
  221af17f44d3b513b53b694d5b41614e53c5ab1b

# Оставьте одну строку выбора патча для загруженного файла.
name_patch=official-friendlyelec-spi1.patch
# name_patch=official-friendlyelec-spi1-touch.patch
PATCH="$BUILD/$name_patch"
cp "/home/pi/$name_patch" "$PATCH"
```

Если коммит не совпал, остановитесь, сопоставьте исходники с образом
и заново проверьте патч. До внесения изменений собранный DTB должен побайтно
совпасть с заводским. Это исключает замену посторонних узлов дерева устройств.

Найдите раздел по метке, сохраните его и распакуйте.

```bash
mapfile -t TARGETS < <(lsblk -rpn -o PATH,PARTLABEL | \
  awk '$2 == "resource" { print $1 }')
test "${#TARGETS[@]}" -eq 1
TARGET=${TARGETS[0]}
check_target() {
  test "$TARGET" = /dev/mmcblk2p4
  test -b "$TARGET"
  test ! -b /dev/mmcblk0
  test "$(lsblk -dnro PKNAME "$TARGET")" = mmcblk2
  test "$(lsblk -dnro PARTLABEL "$TARGET")" = resource
  test "$(blockdev --getsize64 "$TARGET")" = 16777216
  mounts=$(lsblk -dnro MOUNTPOINTS "$TARGET")
  test -z "$mounts"
  holders=$(ls -A /sys/block/mmcblk2/mmcblk2p4/holders)
  test -z "$holders"
  if grep -Fq "$TARGET" /proc/swaps; then exit 1; fi
}
check_target

test ! -e "$BUILD/resource.img.original"
dd if="$TARGET" of="$BUILD/resource.img.original" \
  bs=1M status=progress conv=fsync
cmp "$TARGET" "$BUILD/resource.img.original"
echo "553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297  $BUILD/resource.img.original" | sha256sum -c -

cd "$KERNEL"
make ARCH=arm64 nanopi6_linux_defconfig
make -j4 ARCH=arm64 rockchip/rk3528-nanopi-rev01.dtb
make -j4 ARCH=arm64 scripts

ORIGINAL="$BUILD/resource-original-unpacked"
test ! -e "$ORIGINAL"
scripts/resource_tool --unpack \
  --image="$BUILD/resource.img.original" "$ORIGINAL"
test "$(find "$ORIGINAL" -type f | wc -l)" -eq 40

cmp arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dtb \
  "$ORIGINAL/rk3528-nanopi-rev01.dtb"
```

`cmp` обязан завершиться с кодом `0`. На проверенной плате SHA-256 заводского
раздела был
`553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297`.
Этот хеш относится только к проверенному образу.

Примените патч, соберите новый DTB и перепакуйте все файлы раздела.

```bash
git apply --check "$PATCH"
git apply "$PATCH"
git diff --check
make -j4 ARCH=arm64 rockchip/rk3528-nanopi-rev01.dtb

cp arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dtb \
  "$ORIGINAL/rk3528-nanopi-rev01.dtb"

(cd "$ORIGINAL" && \
  "$KERNEL/scripts/resource_tool" --dtbname --pack \
    --image="$BUILD/resource.img.spi" *)

RESOURCE_SIZE=$(blockdev --getsize64 "$TARGET")
test "$(stat -c %s "$BUILD/resource.img.spi")" -le "$RESOURCE_SIZE"
truncate -s "$RESOURCE_SIZE" "$BUILD/resource.img.spi"
```

Флаг `--dtbname` обязателен: без него `resource_tool` переименует первый DTB в
`rk-kernel.dtb`. Перед записью повторно распакуйте результат и проверьте, что
все заводские файлы, кроме целевого DTB, сохранились:

```bash
NEW="$BUILD/resource-new-unpacked"
scripts/resource_tool --unpack --image="$BUILD/resource.img.spi" "$NEW"
test "$(find "$NEW" -type f | wc -l)" -eq 40

for file in "$ORIGINAL"/*; do
  name=${file##*/}
  test "$name" = rk3528-nanopi-rev01.dtb && continue
  cmp "$file" "$NEW/$name"
done

cmp arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dtb \
  "$NEW/rk3528-nanopi-rev01.dtb"
test "$(fdtget "$NEW/rk3528-nanopi-rev01.dtb" \
  /spi@ff9d0000 status)" = okay
test "$(fdtget "$NEW/rk3528-nanopi-rev01.dtb" \
  /spi@ff9d0000/spidev@0 compatible)" = rohm,dh2228fv
```

Сохраните копию `resource.img.original` вне платы и там сверьте хеш. Для прежней Ubuntu ожидается 40 файлов. Если в каталоге распаковки другой состав, остановитесь. Только после всех проверок выполните запись в той же оболочке root. Оставьте питание включённым до успешной проверки всех 16 МиБ.

```bash
(
  set -euo pipefail
  check_target
  test "$(stat -c %s "$BUILD/resource.img.spi")" = 16777216
  cmp "$BUILD/resource.img.original" "$TARGET"
  dd if="$BUILD/resource.img.spi" of="$TARGET" \
    bs=1M status=progress conv=fsync
  sync
  dd if="$TARGET" of="$BUILD/resource.img.readback" \
    bs=1M iflag=direct,fullblock status=none
  cmp "$BUILD/resource.img.spi" "$BUILD/resource.img.readback"
  sha256sum "$BUILD/resource.img.spi" "$BUILD/resource.img.readback"
)
```

При совпадении образа и обратной копии выполните `reboot` отдельно. При ошибке не перезапускайте плату. На проверенной сборке **только с дисплеем** оба хеша после записи были
`0fa020c4b3d754efd39ad543dbf43a6a1c5cd9eb719408c65faf03caae021df1`.

## После перезагрузки

Перейдите к [проверке SPI и окружения Python](ubuntu-spi.md#проверить-spi-после-загрузки). При сбое используйте [восстановление](troubleshooting.md#восстановление-friendlyelec-ubuntu).
