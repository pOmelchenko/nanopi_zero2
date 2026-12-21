# Armbian на eMMC — наложения для SPI, кнопки и температуры

[Debian 13](../installation/armbian-debian.md) · [Ubuntu 26.04](../installation/armbian-ubuntu.md) · [Контакты FPC](../../reference/hardware.md#fpc)

> This procedure uses `user_overlays=`. On a board already configured through
> [the Armbian overlay menu](../../reference/validation/armbian-config-overlays-2026-12-15.md),
> check `overlays=` first. Loading the same overlay through both lists can
> apply it twice.

<a name="debian"></a>
<a name="ubuntu"></a>

## Подготовка обеих систем

Наложение — файл `.dtbo`, который загрузчик применяет к базовому дереву устройств. Сборка файлов сама по себе оборудование не включает. Сначала [выберите нужные имена](#enable), затем подготовьте файлы и укажите выбранные имена в `/boot/armbianEnv.txt`.

Инструкция проверена для Armbian Community `26.11.0-trunk.137`, ядро `6.18.64-current-rockchip64`. Для работы с карты есть [отдельное описание](../armbian-spi.md). [Проверьте eMMC](../installation/armbian.md#media), оставьте загрузочную SD вне платы. [Скопируйте инструменты](tools.md), если они ещё не на плате.

С компьютера сохраните исходный файл загрузки **этой eMMC** вне платы. В том же Bash используйте `host` и `opts` из предыдущего шага. Если пользователь не может читать файл, сделайте копию с sudo на плате в закрытом каталоге и перенесите её отдельно.

```bash
backup=$(mktemp -d "$HOME/zero2-boot.XXXXXXXX") &&
  scp "${opts[@]}" "$host:/boot/armbianEnv.txt" "$backup/" &&
  shasum -a 256 "$backup/armbianEnv.txt"
```

На плате откройте Bash с правами root через `cd "$HOME/zero2" && sudo bash`. Сверьте `pwd`, `sha256sum /boot/armbianEnv.txt` и `findmnt -T /boot/armbianEnv.txt`. Сумма должна совпасть с внешней копией. Проверяйте список пакетов до подтверждения. При смене ядра или DTB остановитесь и проверьте совместимость заново.

```bash
uname -r
grep -E '^(overlay_prefix|fdtfile|overlays|user_overlays)=' /boot/armbianEnv.txt
deps=(device-tree-compiler gpiod python3 python3-libgpiod python3-pil python3-spidev fonts-dejavu-core spi-tools evtest)
apt-get update && apt-get -s --no-install-recommends install "${deps[@]}"
```

На обеих системах подходит системный Python с API libgpiod v2. На Ubuntu пакет `2.2.1-3build1` сообщает версию модуля `2.2.0`. Установка через pip не требуется.

```bash
apt-get --no-install-recommends --no-upgrade --no-remove install "${deps[@]}"
python3 - <<'PY'
import sys, gpiod, PIL, spidev
print(sys.executable, sys.version.split()[0], gpiod.__file__, gpiod.__version__)
if not hasattr(gpiod, "request_lines"):
    raise SystemExit("Нужен API GPIO v2")
PY
```

```bash
gpiodetect
readlink -f /sys/bus/gpio/devices/gpiochip4
readlink -f /sys/bus/gpio/devices/gpiochip1
gpioinfo -c gpiochip4 0 4 22
gpioinfo -c gpiochip1 12
```

До настройки нужны GPIO4 по адресу `ffb20000.gpio`, GPIO1 по `ffaf0000.gpio` и свободные указанные линии. Убедитесь, что `overlay_prefix=rockchip-rk3528`, `fdtfile=rockchip/rk3528-nanopi-zero2.dtb`. При уже настроенном вводе сначала проверьте владельца каждой линии. Не запрашивайте GPIO4 19–21 и не используйте FPC24.

<a name="build"></a>

## Сборка без изменений загрузки

В том же каталоге на плате от root проверьте DTB и совместимость наложений. Используйте отдельную оболочку Bash и пустой каталог для сборки. При первой сборке рядом с `tools` не должно быть ранее созданных DTB и DTBO.

```bash
set -euo pipefail
sha256sum -c tools/SHA256SUMS
base=/boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
echo "b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573  $base" | sha256sum -c -
fdtget "$base" /__symbols__ spi1
fdtget "$base" /soc/spi@ff9d0000 status
grep -qx 'CONFIG_ROCKCHIP_THERMAL=y' "/boot/config-$(uname -r)"
for name in rk3528-spidev rk3528-spidev-touch rk3528-fpc14-button rk3528-tsadc; do
    dtc -@ -I dts -O dtb -o "$name.dtbo" "tools/target/overlays/$name.dts"
done
fdtoverlay -i "$base" -o display.dtb rk3528-spidev.dtbo
fdtoverlay -i "$base" -o touch.dtb rk3528-spidev-touch.dtbo
fdtoverlay -i "$base" -o button.dtb rk3528-spidev-touch.dtbo rk3528-fpc14-button.dtbo
fdtoverlay -i "$base" -o combined.dtb rk3528-spidev-touch.dtbo rk3528-fpc14-button.dtbo rk3528-tsadc.dtbo
fdtget combined.dtb /soc/spi@ff9d0000/touchscreen@1 compatible
fdtget -t u combined.dtb /gpio-keys-header/button-user linux,code
fdtget combined.dtb /soc/tsadc@ffad0000 status
test "$(fdtget -tx combined.dtb /thermal-zones/soc-thermal thermal-sensors)" = \
     "$(fdtget -tx combined.dtb /soc/tsadc@ffad0000 phandle) 0"
```

Ожидаются `/soc/spi@ff9d0000`, `disabled`, `ti,tsc2046`, код 148 и `okay`. При сбое сборки, расхождении хеша, путей или владельцев линий остановитесь. Для температуры сверьте [канал TSADC](../armbian-temperature.md). Эти команды проверяют файлы до установки.

<a name="enable"></a>

## Как включить нужные устройства

Кнопку (`rk3528-fpc14-button`) и датчик (`rk3528-tsadc`) можно выбрать независимо от SPI. Проверка [кнопки в терминале](button.md#test) и [чтение температуры](temperature.md) не требуют экрана. В таблице приведена последовательность для испытанного комплекта. Отдельный запуск каждой возможной комбинации на плате не проверяли.

Для своего набора сохраните прежние совместимые наложения и добавьте только нужные имена. Например, если на чистой системе хотите включить только кнопку, строка будет `user_overlays=rk3528-fpc14-button`. Выбирайте совместный вариант SPI только после подключения тачскрина, включая T_IRQ.

| Устройства | Значение `user_overlays` | После перезагрузки |
| --- | --- | --- |
| Дисплей | `rk3528-spidev` | Только `spi0.0`, драйвер `spidev` |
| Дисплей и тачскрин | `rk3528-spidev-touch` | Сохранился CS0, на `spi0.1` появился `ads7846` |
| Ещё и кнопка | `rk3528-spidev-touch rk3528-fpc14-button` | Один вход `NanoPi Zero2 header button` |
| Ещё и температура | `rk3528-spidev-touch rk3528-fpc14-button rk3528-tsadc` | Зона `soc-thermal` в тысячных долях градуса |

1. Перейдите в каталог сборки от root. После перезагрузки снова выполните `cd "$HOME/zero2" && sudo bash` из учётной записи, которой копировали файлы.
2. Создайте `install -d -m 0755 /boot/overlay-user`. Для каждого **нового** имени из строки скопируйте одноимённый файл. Например, на первом этапе выполните `install -m 0644 rk3528-spidev.dtbo /boot/overlay-user/`. Если файл уже есть, сначала сравните его через `cmp`. Не перезаписывайте чужие файлы.
3. Откройте `/boot/armbianEnv.txt` в редакторе с правами root. Оставьте ровно одну строку `user_overlays=` со списком выбранных имён через пробел без расширений. Например, при включении тачскрина **замените** `rk3528-spidev` на `rk3528-spidev-touch`. Оба определяют CS0 и вместе несовместимы. Сохраните UUID корня, префикс, DTB и остальные параметры.
4. Сверьте `grep -n '^user_overlays=' /boot/armbianEnv.txt`. Выполните `sync`, затем `systemctl reboot`. Дождитесь SSH и подтвердите загрузку с eMMC. Armbian может убрать пустые строки и переставить `usbstoragequirks` в конец. Сравните значения параметров.
5. Сверьте `ls -l /sys/bus/spi/devices/` и `grep -H . /sys/class/input/event*/device/name`. Проверьте [экран](display.md#test), [тачскрин](touchscreen.md#test), [кнопку](button.md#test) или [температуру](temperature.md) перед следующим изменением.

Для полного набора после каждого запуска проверьте драйверы и уникальность имён. Счётчики ошибок сравнивайте в пределах одной загрузки.

```bash
(
    set -eu
    for cs in 0 1; do
        spi=/sys/bus/spi/devices/spi0.$cs
        driver=$(basename "$(readlink -f "$spi/driver")")
        echo "$spi $driver"
        case "$cs/$driver" in 0/spidev|1/ads7846) ;; *) exit 1 ;; esac
        grep -H . "$spi"/statistics/{errors,timedout}
    done
    for label in 'ADS7846 Touchscreen' 'NanoPi Zero2 header button'; do
        test "$(grep -Flx "$label" /sys/class/input/event*/device/name | wc -l)" -eq 1
    done
    zone=$(grep -Flx soc-thermal /sys/class/thermal/thermal_zone*/type)
    test "$(cat "${zone%/type}/mode")" = enabled
    awk '{printf "soc-thermal %.3f °C\n", $1/1000}' "${zone%/type}/temp"
)
```

<a name="undo"></a>

## Откат

Остановите клиентов экрана и ввода. Сверьте UUID корня с резервной копией. Если менялись только указанные параметры, верните сохранённый `armbianEnv.txt` этой eMMC. Если есть другие изменения, уберите только добавленные имена. Не копируйте файл с карты. Удалять можно только собственные DTBO после сверки их сумм. Установленные пакеты сами по себе не активируют узлы.

После `sync` и перезагрузки без карты проверьте SSH, корень, SPI, ввод и термозоны. Если загрузки нет, [восстановите файл с рабочей SD](../armbian-emmc.md#if-boot-fails). На Ubuntu проверяли возврат к исходным настройкам и повторную загрузку со всеми тремя наложениями. На Debian проверяли сохранённые конфигурации без загрузки после отката.
