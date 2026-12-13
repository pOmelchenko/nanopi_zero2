# Armbian Debian 13 Minimal с чистой microSD

[№28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) · [Маршруты](README.md) · [Матрица](../../reference/os-matrix.md)

**Первый прогон — только на отдельной microSD.** Установленную eMMC
сохраняем. В [прежнем опыте](../../reference/validation/README.md#tested-inputs)
перед загрузкой изменили SSH, метку и наложение дисплея. При
[переносе на eMMC](../../reference/validation/README.md#armbian-on-emmc)
копировали уже настроенную ОС. Оба результата полезны для сравнения.

## 1. Проверить и записать образ

Возьмите [Armbian Community 26.11.0-trunk.137, Trixie Minimal, current 6.18.64](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz).
Сверьте подпись по доверенному ключу Armbian. В Bash на компьютере с
`xz` и `shasum` проверьте архив и содержимое. Команды читают файл без записи.

```bash
set -euo pipefail
img=Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz
echo "928d70d6b4286900a67b7384c47ab7340353a9c8e9bdd699dd5586af82b5cbcd  $img" | shasum -a 256 -c -
raw=$(xz -dc "$img" | shasum -a 256)
test "${raw%% *}" = 0264cd6f61f983c4511fb7ff5653f8100e55949c0fc089149015e49fa03b724e
```

Следуйте [инструкции записи карты и первого входа](card.md).
До загрузки должны совпасть все **2 596 274 176 байт** по SHA-256.
После первого запуска файловая система может измениться.

## 2. Проверить носитель и исходную конфигурацию

Снимите [исходные показатели](README.md#baseline). Убедитесь, что корень
и файлы загрузки принадлежат SD, а разделы eMMC не используются.
Идентифицируйте карту заново после каждой загрузки. Если запустилась
прежняя ОС или носитель неясен, остановитесь. Не запускайте `armbian-install`.

```sh
grep -E '^(BOARD|VERSION|BUILD_REPOSITORY_COMMIT)=' /etc/armbian-release
grep -E '^(overlay_prefix|fdtfile|user_overlays)=' /boot/armbianEnv.txt
sha256sum /boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
```

Ожидаем `6.18.64-current-rockchip64` и DTB
`b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573`.
При отличии сначала объясните расхождение. Не устанавливайте наложения
вслепую. Зафиксируйте, доступны ли SPI и `soc-thermal` до изменений.

## 3. Довести систему до рабочего состояния

1. Изучите [подготовку платы](../../guides/armbian-spi.md#prepare-the-board).
   Сохраните исходные файлы загрузки вне карты. Установите недостающие
   зависимости. Проверьте банк GPIO и Python API v2. Если мастер отключил
   вход root по SSH, копируйте файлы от обычного пользователя и выполняйте
   административные действия локально через `sudo`.
2. Если нет SPI, проверьте и подключите [CS0](../../guides/armbian-spi.md#check-the-display-alone).
   Запишите фактический номер шины. Проверьте таблицу. Затем
   [замените наложение на совместное](../../guides/armbian-spi.md#enable-touch).
   Два наложения SPI одновременно ставить нельзя. Если CS0 есть штатно,
   проверьте возможность добавить только недостающий CS1 без дублирования узлов.
3. Проверьте CS0, CS1 и события XPT2046. Подключите [кнопку](../../guides/armbian-spi.md#add-the-fpc14-button)
   только если её ещё нет. Сохраняйте единственную строку `user_overlays`.
   После каждой перезагрузки сверяйте имена устройств.
4. Если `soc-thermal` уже работает, оставьте его настройки. Иначе пройдите
   [проверку TSADC на карте](#sd-temperature). Команды для eMMC
   из [прежнего опыта](../../guides/armbian-temperature.md) на карте не выполняйте.
5. Выполните [общие проверки](checks.md). На прежнем стенде использовались
   `BUS=0` и `PY=/usr/bin/python3`. Проверьте их перед запуском. Для отката
   используйте [сохранённую конфигурацию](../../guides/armbian-spi.md#roll-back)
   только на карте. После холодного старта с карты и повторного прогона
   выключите плату, извлеките карту и убедитесь, что рабочая eMMC загружается.
   Укажите в [протоколе](README.md#record), что именно воспроизвели.

<a name="sd-temperature"></a>

## Проверка TSADC только для этой карты

План для указанного выше ядра и DTB. После [проверки носителя](card.md)
прочитайте `/boot/armbianEnv.txt`. Продолжайте только при двух наложениях
из шага 3 и отсутствии других изменений дерева. Сохраните копию файла
вне карты и проверьте доступ к файловой системе карты через Linux.
Выполните в отдельном Bash от root из корня пакета NanoPi на плате.
Блок работает с копиями в `/run`.

```bash
set -euo pipefail
base=/boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
src=tools/target/overlays/rk3528-tsadc.dts
node=/soc/tsadc@ffad0000
test "$(uname -r)" = 6.18.64-current-rockchip64
echo "b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573  $base" | sha256sum -c -
grep -Fx 'CONFIG_ROCKCHIP_THERMAL=y' "/boot/config-$(uname -r)"
test "$(tr -d '\0' < "/proc/device-tree$node/status")" = disabled
test "$(fdtget -ts "$base" "$node" status)" = disabled
test "$(grep '^user_overlays=' /boot/armbianEnv.txt)" = 'user_overlays=rk3528-spidev-touch rk3528-fpc14-button'
grep -F "  $src" tools/SHA256SUMS | sha256sum -c -
tmp=$(mktemp -d /run/sd-tsadc.XXXXXXXX)
dtc -@ -I dts -O dtb -o "$tmp/rk3528-tsadc.dtbo" "$src"
old=(/boot/overlay-user/rk3528-spidev-touch.dtbo /boot/overlay-user/rk3528-fpc14-button.dtbo)
fdtoverlay -i "$base" -o "$tmp/expected.dtb" "${old[@]}"
fdtoverlay -i "$base" -o "$tmp/result.dtb" "${old[@]}" "$tmp/rk3528-tsadc.dtbo"
fdtput -ts "$tmp/expected.dtb" "$node" status okay
for tree in expected result; do
    dtc -q -q -s -I dtb -O dts "$tmp/$tree.dtb" -o "$tmp/$tree.dts"
done
cmp "$tmp/expected.dts" "$tmp/result.dts"
test "$(fdtget -tx "$tmp/result.dtb" /thermal-zones/soc-thermal thermal-sensors)" = "$(fdtget -tx "$tmp/result.dtb" "$node" phandle) 0"
```

После успешного сравнения и повторной проверки SD скопируйте
`$tmp/rk3528-tsadc.dtbo` в `/boot/overlay-user/` на карте без замены
существующих файлов. Сверьте копию командой `cmp`. Добавьте только
`rk3528-tsadc` в конец единственной строки `user_overlays=`. Проверьте
разницу с копией, синхронизируйте запись и перезагрузите плату с карты.
Проверьте `okay` для TSADC, `enabled` и числовое значение в тысячных долях
градуса для `soc-thermal`. Убедитесь, что сохранились SPI и оба устройства ввода.

Для отмены удалите только добавленное слово. При сбое старта исправьте файл
на карте в ридере под Linux. После перезагрузки проверьте возврат `disabled`
и повторите проверку ввода. Если исходное дерево отличается, сохраните
расхождение и оставьте этап открытым.
