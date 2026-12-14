<a name="nanopi-zero2-header-button-on-friendlyelec-ubuntu"></a>

# Кнопка на разъёме NanoPi Zero2 в FriendlyElec Ubuntu

При ядре `6.1.141 #61` используйте [общий вариант с кнопкой для выпуска 20260914](peripherals/friendlyelec.md#apply) и [проверку FPC14](peripherals/button.md). Инструкция ниже относится к ядру `#27`.

Кнопка передаёт в Linux события `KEY_PROG1` (148). Действие при нажатии
выбирает приложение. [Фрагмент дерева устройств](../../tools/dependencies/friendlyelec-kernel/nanopi-zero2-gpio-button.dtsi) подходит к заводскому DTS,
варианту с ILI9341 и варианту с ILI9341 и XPT2046. Все три собрали на плате.
Для последнего проверили [чтение записанного раздела eMMC, загрузку и физическую кнопку](../reference/validation/README.md#fpc14-header-button-on-friendlyelec-ubuntu--2026-12-13)
на Ubuntu 24.04.3 arm64 с ядром `6.1.141 #27`. Если кнопка и экран уже настроены,
перейдите к [цветному счётчику](#color-counter-demo).

<a name="connect-the-switch"></a>

## Подключение кнопки

Выключите плату и отключите питание. Используйте нормально разомкнутую кнопку
без фиксации. У кнопки с четырьмя выводами выберите пару, которая замыкается
только при нажатии.

| Вывод кнопки | 30-контактный разъём FPC |
| --- | --- |
| Сигнал | **14** · GPIO1_B4, банк 1, линия 12 |
| Земля | **16** · GND |

При отпущенной кнопке внутренняя подтяжка удерживает на входе 3,3 В.
При нажатии вход замыкается на землю. Контакты питания оставьте свободными.
**Не используйте FPC24** — он управляет питанием GPU через PWM0. См. [распиновку](../reference/hardware.md).

Драйвер `gpio-keys` использует `GPIO_ACTIVE_LOW`. Группа выводов задаёт
`<1 RK_PB4 RK_FUNC_GPIO &pcfg_pull_up>`. Интервал подавления дребезга равен 20 мс.
Если контроллер отклоняет запрос, драйвер переходит на программное подавление.
Импульс короче интервала может пропасть полностью. Для настройки измените
`debounce-interval` в DTSI и пересоберите образ из исходной копии.

<a name="build-from-the-installed-image"></a>

## Сборка из установленного образа

Выполняйте команды в Bash из корня репозитория на NanoPi. Они рассчитаны
на проверенную [разметку eMMC](../reference/boot.md). Сначала сверьте загрузочный носитель,
родительское устройство и метку раздела. Держите под рукой карту восстановления.
Копия сохранит текущие настройки дисплея и тачскрина.

```bash
sudo apt update
sudo apt install build-essential device-tree-compiler git patch python3 evtest
lsblk -o PATH,SIZE,PARTLABEL,MOUNTPOINTS
sha256sum -c tools/SHA256SUMS
run=$(mktemp -d "$HOME/nanopi-button.XXXXXXXX")
resource=$(lsblk -lnpo PATH,PARTLABEL /dev/mmcblk2 | awk '$2 == "resource" {print $1}')
(
    set -eu
    test -d "${run:?}"
    test -b "$resource"
    sudo cat "$resource" > "$run/resource.before-button.img"
    test "$(stat -c %s "$run/resource.before-button.img")" = "$(sudo blockdev --getsize64 "$resource")"
    sha256sum "$run/resource.before-button.img"
)
```

Скопируйте `resource.before-button.img` на отдельную рабочую станцию и там
проверьте SHA-256. На плате оставьте ту же оболочку открытой. Если у вас уже есть
[исходники ядра](resource-image.md), укажите их абсолютный путь в `kernel` и пропустите загрузку.
В ином случае получите зафиксированный коммит.

```bash
kernel="$run/kernel-rockchip"
git init -q "$kernel"
git -C "$kernel" fetch --depth=1 https://github.com/friendlyarm/kernel-rockchip.git \
  221af17f44d3b513b53b694d5b41614e53c5ab1b
```

Соберите новый образ из проверенной копии.

```bash
tools/target/build_gpio_button.sh "$kernel" \
  "$run/resource.before-button.img" "$run/resource.button.img"
```

Скрипт читает зафиксированные объекты Git и при наличии выбирает `dtc`
производителя. Он побайтно сравнивает собранный DTB с установленным и проверяет
все записи после переупаковки. При расхождении сначала изучите местный DTB.
Если скрипт сообщает, что кнопка уже есть, пропустите установку.

<a name="install-on-emmc"></a>

## Установка на eMMC

**Команды перезапишут раздел `resource` и перезагрузят плату.** Сначала
проверьте резервную копию вне платы. Запускайте вложенную оболочку отдельной
командой, чтобы Bash остановился при любой ошибке проверки. Если обратное
чтение не прошло, оставьте питание включённым и до перезагрузки восстановите
проверенную копию.

```bash
(
    set -euo pipefail
    test "$(uname -r)" = 6.1.141
    [[ "$(uname -v)" == '#27 '* ]]
    grep -qw 'storagemedia=emmc' /proc/cmdline
    grep -qw 'root=/dev/mmcblk2p8' /proc/cmdline
    test ! -b /dev/mmcblk0
    test "$(cat /sys/block/mmcblk2/device/type)" = MMC
    test -b "$resource"
    test "$resource" = /dev/mmcblk2p4
    holders=$(ls -A /sys/block/mmcblk2/mmcblk2p4/holders)
    test -z "$holders"
    if grep -Fq "$resource" /proc/swaps; then exit 1; fi
    test "$(lsblk -dn -o PKNAME "$resource")" = mmcblk2
    test "$(lsblk -dn -o PARTLABEL "$resource")" = resource
    mounts=$(lsblk -dn -o MOUNTPOINTS "$resource")
    test -z "$mounts"
    size=$(sudo blockdev --getsize64 "$resource")
    test "$size" = 16777216
    test "$size" = "$(stat -c %s "$run/resource.button.img")"
    sudo cmp "$run/resource.before-button.img" "$resource"
    sudo dd if="$run/resource.button.img" of="$resource" bs=1M conv=fsync status=progress
    sudo dd if="$resource" bs=1M iflag=direct status=none | cmp "$run/resource.button.img" -
    sudo reboot
)
```

<a name="check-the-button"></a>

## Проверка кнопки

После загрузки вернитесь в корень репозитория. Ищите устройства по имени,
поскольку после добавления кнопки номер события тачскрина может измениться.
При отпущенной кнопке запустите [счётчик на Python](../../tools/target/button_counter.py). Ему достаточно стандартной
библиотеки Python 3.

```bash
grep -H . /sys/class/input/event*/device/name
sudo python3 tools/target/button_counter.py
```

В покое событий быть не должно. Четыре раза нажмите и отпустите кнопку,
затем удерживайте минимум две секунды и отпустите. Ожидаются пять срабатываний
и пять отпусканий. Первые строки вывода приведены ниже.

```text
Нажатий: 1
Кнопка отпущена
Нажатий: 2
Кнопка отпущена
```

Остановите счётчик сочетанием Ctrl+C. Он игнорирует автоповтор. Для проверки
дубликатов и повторов запустите `sudo evtest`, выберите **NanoPi Zero2 header button**
и повторите последовательность. Каждый цикл должен дать ровно следующую пару
событий без `value 2` во время удержания. `EV_SYN` завершает каждый пакет ввода.

```text
EV_KEY  KEY_PROG1  value 1
EV_KEY  KEY_PROG1  value 0
```

Линию занимает драйвер. Читайте события evdev, не запрашивая GPIO.
Для своего действия обработайте `value == 1` в `count_presses`.

<a name="color-counter-demo"></a>

## Цветной счётчик

Проверьте [подключение ILI9341](../reference/hardware.md) и [окружение дисплея в Ubuntu](ubuntu-spi.md#установить-runtime).
В исходном опыте использовали SPI1 CS0 на 1 МГц, RESET на FPC23
и DC на FPC25. Для первого запуска укажите 500 кГц, как при [проверке таблицы](ubuntu-spi.md#check-the-full-pattern-at-500-khz). Остановите другие программы вывода. Держите `button_display.py`,
`button_counter.py` и `test_ili9341.py` в одном каталоге.

Запускайте из корня репозитория платы. Для выхода нажмите Ctrl+C.

```bash
sudo /opt/ili9341/bin/python tools/target/button_display.py --bus 1 --speed 500000
```

Сначала на мятном фоне отображается ноль. Каждое нажатие увеличивает счётчик
и меняет цвет по кругу — коралловый, синий, жёлтый, фиолетовый и мятный.
Удержание и отпускание не меняют число. Обновляются только панель числа и палитра.
При нескольких нажатиях в одном пакете ввода выводится общий итоговый кадр.
В журнал записываются метка времени evdev в микросекундах, значение клавиши
и счётчик. При потере событий программа завершается. Перезапуск обнуляет счётчик.

Для продолжения работы после разрыва SSH запустите временную службу.
Она остановится при перезагрузке.

```bash
sudo systemd-run --collect --unit=nanopi-button-demo \
  /opt/ili9341/bin/python -Bu "$PWD/tools/target/button_display.py" --bus 1 --speed 500000
sudo journalctl -b -u nanopi-button-demo -n 12 -o cat
```

Перед запуском другой программы вывода остановите службу командой
`sudo systemctl stop nanopi-button-demo`.

<a name="troubleshooting-and-recovery"></a>

## Диагностика и восстановление

Если устройство ввода отсутствует, проверьте загруженный DTB и сообщения драйвера.

```bash
tr -d '\0' < /proc/device-tree/gpio-keys-header/label
sudo dmesg | grep -Ei 'gpio.keys|header button|pinctrl'
```

Если плата не загружается, используйте [восстановление с microSD](troubleshooting.md#восстановление-friendlyelec-ubuntu). Найдите
нужную eMMC по загрузочной разметке. Восстановите в раздел `resource` образ
`resource.before-button.img`, сохранённый **до добавления кнопки**.
До следующего запуска с eMMC сравните раздел с копией.

<a name="sources"></a>

## Источники

- [Зафиксированный DTS платы FriendlyElec](https://github.com/friendlyarm/kernel-rockchip/blob/221af17f44d3b513b53b694d5b41614e53c5ab1b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts)
- [Подавление дребезга в gpio_keys](https://github.com/friendlyarm/kernel-rockchip/blob/221af17f44d3b513b53b694d5b41614e53c5ab1b/drivers/input/keyboard/gpio_keys.c)
- [Схема NanoPi Zero2, лист 16](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=16)
