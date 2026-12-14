# Нативная сборка resource.img на NanoPi Zero2

В примерах SSH и SCP откройте Bash на компьютере и задайте адрес платы командой `read -r -p "Адрес платы: " BOARD`. Сверьте пользователя и отпечаток SSH при первом входе.

Подготовка DTB на официальной Ubuntu 24.04.3 с ядром `6.1.141 #27`.
Сборку на плате, запись, обратное чтение и запуск дисплея проверили 01.08.2026.
Хеши и результаты приведены в [журнале испытаний](../reference/validation/README.md). Пути `tools/` отсчитываются
от корня репозитория. Сборку и запись выполняйте на NanoPi. Сверьте [проводку](../reference/hardware.md).

Ниже описан ручной эквивалент [`enable_spi1.sh`](../../tools/target/enable_spi1.sh) для ядра `6.1.141 #27`.
Меняется только DTB внутри раздела `resource`. Ядро и модули остаются заводскими.
Понадобится UART или загрузочная карта восстановления.

С рабочей станции скопируйте патч.

```bash
scp tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch \
  "pi@${BOARD:?Укажите адрес платы}":/home/pi/

# Вместо предыдущего файла для уже подключённого тачскрина:
# scp tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1-touch.patch \
#   "pi@${BOARD:?Укажите адрес платы}":/home/pi/
```

На NanoPi установите инструменты и получите исходники ядра производителя.

```bash
sudo -i
apt-get update
apt-get install -y \
  bc bison build-essential device-tree-compiler flex git \
  libelf-dev libssl-dev rsync u-boot-tools

BUILD=/root/nanopi-spi-build
KERNEL="$BUILD/kernel-rk3528"
mkdir -p "$BUILD"

git clone --depth 1 --branch nanopi6-v6.1.y \
  https://github.com/friendlyarm/kernel-rockchip.git "$KERNEL"
test "$(git -C "$KERNEL" rev-parse HEAD)" = \
  221af17f44d3b513b53b694d5b41614e53c5ab1b

cp /home/pi/official-friendlyelec-spi1.patch "$BUILD/"
# Для варианта с тачскрином скопировать сюда общий патч с именем
# official-friendlyelec-spi1-touch.patch.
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
test "$(lsblk -n -o PARTLABEL "$TARGET")" = resource

test ! -e "$BUILD/resource.img.original"
dd if="$TARGET" of="$BUILD/resource.img.original" \
  bs=1M status=progress conv=fsync
sha256sum "$BUILD/resource.img.original"

cd "$KERNEL"
make ARCH=arm64 nanopi6_linux_defconfig
make -j4 ARCH=arm64 rockchip/rk3528-nanopi-rev01.dtb
make -j4 ARCH=arm64 scripts

ORIGINAL="$BUILD/resource-original-unpacked"
test ! -e "$ORIGINAL"
scripts/resource_tool --unpack \
  --image="$BUILD/resource.img.original" "$ORIGINAL"

cmp arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dtb \
  "$ORIGINAL/rk3528-nanopi-rev01.dtb"
```

`cmp` обязан завершиться с кодом `0`. На проверенной плате SHA-256 заводского
раздела был
`553d5b6b97512e00c2ab9d671ba30ae07324d3b1c1b52ea0b82ef3e961561297`.
Этот хеш относится только к проверенному образу.

Примените патч, соберите новый DTB и перепакуйте все файлы раздела.

```bash
# Только дисплей. Для подключённого тачскрина выбрать вместо него
# official-friendlyelec-spi1-touch.patch. Эти патчи взаимоисключающие.
PATCH="$BUILD/official-friendlyelec-spi1.patch"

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

Выполните запись только после всех проверок. Затем прочтите раздел и сравните с образом.

```bash
dd if="$BUILD/resource.img.spi" of="$TARGET" \
  bs=1M status=progress conv=fsync
sync
dd if="$TARGET" of="$BUILD/resource.img.readback" \
  bs=1M status=none
cmp "$BUILD/resource.img.spi" "$BUILD/resource.img.readback"
sha256sum "$BUILD/resource.img.spi" "$BUILD/resource.img.readback"
reboot
```

На проверенной сборке оба хеша после записи были
`0fa020c4b3d754efd39ad543dbf43a6a1c5cd9eb719408c65faf03caae021df1`.

## После перезагрузки

Перейдите к [проверке SPI и окружения Python](ubuntu-spi.md#проверить-spi-после-загрузки). При сбое используйте [восстановление](troubleshooting.md#восстановление-friendlyelec-ubuntu).
