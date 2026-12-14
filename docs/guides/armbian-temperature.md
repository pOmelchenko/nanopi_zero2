# Температура RK3528 в Armbian

Чтобы просто узнать температуру, [прочитайте показания в Linux](peripherals/temperature.md). Ниже разобрана проверка дерева устройств и изменение загрузки на стенде с уже работающими SPI и кнопкой.

На [проверенной системе с eMMC](../reference/validation/README.md#armbian-soc-temperature)
драйвер Rockchip встроен в ядро. Зона `soc-thermal` уже ссылается на канал 0,
но в DTB отключён сам TSADC. [Наложение](../../tools/target/overlays/rk3528-tsadc.dts)
меняет только его `status`. После перезагрузки ядро публикует температуру
кристалла в sysfs. Для чтения отдельная служба не нужна.

## Перед установкой

Команды рассчитаны на NanoPi Zero2 с Armbian Community `26.11.0-trunk.137`,
ядром `6.18.64-current-rockchip64` и двумя активными наложениями
[для дисплея с тачскрином и кнопки](armbian-spi.md#add-the-fpc14-button).
При другом образе или наборе наложений сначала проверьте дерево заново.
Если `soc-thermal` уже работает, пропустите установку.

Подготовьте загрузочную microSD для восстановления и сохраните копию
`/boot/armbianEnv.txt` вне платы. Нужны Bash, `device-tree-compiler` и
стандартные утилиты Debian. Запустите следующий блок в отдельном Bash
от root из корня пакета на плате. До сравнения деревьев запись идёт в `/run`.

```bash
set -euo pipefail
test "$(uname -r)" = 6.18.64-current-rockchip64
test "$(findmnt -no SOURCE -T /boot)" = /dev/mmcblk0p1
test "$(findmnt -no SOURCE -T /)" = /dev/mmcblk0p1
grep -qx 'CONFIG_ROCKCHIP_THERMAL=y' "/boot/config-$(uname -r)"
envfile=/boot/armbianEnv.txt
base=/boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
src=tools/target/overlays/rk3528-tsadc.dts
dest=/boot/overlay-user/rk3528-tsadc.dtbo
node=/soc/tsadc@ffad0000
test -f "$envfile" && test ! -L "$envfile" || exit 1
test "$(grep '^user_overlays=' "$envfile")" = 'user_overlays=rk3528-spidev-touch rk3528-fpc14-button'
if grep -q '^overlays=' "$envfile"; then exit 1; fi
test "$(fdtget -t s "$base" "$node" status)" = disabled
test "$(tr -d '\0' < "/proc/device-tree$node/status")" = disabled
echo "b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573  $base" | sha256sum -c -
grep -F "  $src" tools/SHA256SUMS | sha256sum -c -
tmp=$(mktemp -d /run/nanopi-tsadc.XXXXXXXX)
cp "$envfile" "$tmp/original"
dtc -@ -I dts -O dtb -o "$tmp/tsadc.dtbo" "$src"
old=(/boot/overlay-user/rk3528-spidev-touch.dtbo /boot/overlay-user/rk3528-fpc14-button.dtbo)
fdtoverlay -i "$base" -o "$tmp/expected.dtb" "${old[@]}"
fdtoverlay -i "$base" -o "$tmp/result.dtb" "${old[@]}" "$tmp/tsadc.dtbo"
fdtput -t s "$tmp/expected.dtb" "$node" status okay
for tree in expected result; do
    dtc -q -q -s -I dtb -O dts "$tmp/$tree.dtb" -o "$tmp/$tree.dts"
done
cmp "$tmp/expected.dts" "$tmp/result.dts"
test "$(fdtget -tx "$tmp/result.dtb" /thermal-zones/soc-thermal thermal-sensors)" = "$(fdtget -tx "$tmp/result.dtb" "$node" phandle) 0"
```

## Включение при загрузке

Продолжайте в том же Bash только после успешного сравнения. Блок сохраняет
исходный файл рядом с рабочим, устанавливает DTBO и в последнюю очередь
заменяет файл параметров. При наличии предыдущей копии или DTBO
остановитесь и разберите состояние вручную.

```bash
backup=$envfile.before-tsadc
for path in "$backup" "$dest"; do
    test ! -e "$path"
    test ! -L "$path"
done
cmp "$tmp/original" "$envfile"
cp -p --no-clobber "$envfile" "$backup"
cmp "$tmp/original" "$backup"
cp --no-clobber "$tmp/tsadc.dtbo" "$dest"
cmp "$tmp/tsadc.dtbo" "$dest"
next=$(mktemp /boot/armbianEnv.txt.XXXXXXXX)
cp -p "$backup" "$next"
sed '/^user_overlays=/s/$/ rk3528-tsadc/' "$backup" > "$next"
grep -x 'user_overlays=rk3528-spidev-touch rk3528-fpc14-button rk3528-tsadc' "$next"
sync
cmp "$backup" "$envfile"
mv -T "$next" "$envfile"
sync
```

Перезагрузите плату с eMMC без microSD командой `systemctl reboot`.
После восстановления SSH проверьте зону по имени. Её номер может измениться.

```bash
set -euo pipefail
test "$(tr -d '\0' < /proc/device-tree/soc/tsadc@ffad0000/status)" = okay
found=0
for zone in /sys/class/thermal/thermal_zone*; do
    test -f "$zone/type" || continue
    test "$(cat "$zone/type")" = soc-thermal || continue
    test "$(cat "$zone/mode")" = enabled
    awk '{printf "soc-thermal %.3f °C\n", $1/1000}' "$zone/temp"
    found=1
done
test "$found" = 1
test -c /dev/spidev0.0
grep -Fx 'N: Name="ADS7846 Touchscreen"' /proc/bus/input/devices
grep -Fx 'N: Name="NanoPi Zero2 header button"' /proc/bus/input/devices
```

## Откат

Удалите только слово `rk3528-tsadc` из строки `user_overlays=` в
`/boot/armbianEnv.txt`. Если с момента установки файл больше не меняли,
можно восстановить его целиком. Следующий блок проверяет это условие.

```bash
set -euo pipefail
envfile=/boot/armbianEnv.txt
backup=$envfile.before-tsadc
grep -qx 'user_overlays=rk3528-spidev-touch rk3528-fpc14-button' "$backup"
sed '/^user_overlays=/s/$/ rk3528-tsadc/' "$backup" | cmp - "$envfile"
next=$(mktemp /boot/armbianEnv.txt.XXXXXXXX)
cp -p "$backup" "$next"
mv -T "$next" "$envfile"
sync
```

Если система не загружается, выключите плату, загрузитесь с подготовленной
microSD, определите раздел eMMC по устройству и размеру, смонтируйте его
и исправьте файл в каталоге `boot` этого раздела. Загрузочные файлы самой
карты оставьте без изменений. После синхронизации и размонтирования выключите
плату и загрузитесь без карты. После обычного отката тоже нужна перезагрузка.
Проверьте исходный `disabled` у TSADC, SPI и оба имени устройств ввода.
Без записи в `user_overlays` оставшийся DTBO не подключается. Откат описан
как процедура восстановления. Проверили возврат файла на копии в tmpfs,
загрузку после отката не выполняли.
