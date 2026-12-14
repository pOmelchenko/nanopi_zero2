<a name="armbian-on-microsd-with-ili9341-and-xpt2046"></a>

# Дисплей ILI9341 и тачскрин XPT2046 в Armbian с microSD

Здесь NanoPi работает с карты Armbian Debian 13. Настройки останутся на microSD. Сначала познакомьтесь с [модулем и его подключением](../reference/display-and-touch.md). Проверку можно завершить после вывода изображения, сенсор и кнопка подключаются по желанию.

Если собираетесь работать с eMMC, выберите [Armbian Debian 13](installation/armbian-debian.md) или [Armbian Ubuntu 26.04](installation/armbian-ubuntu.md), а затем при необходимости [включите устройства на eMMC](peripherals/armbian.md).

Используйте [проверенный образ Debian 13 Minimal и контрольные суммы](../reference/validation/README.md#armbian-on-microsd) из [№6](https://github.com/pOmelchenko/nanopi_zero2/issues/6).
Инструкция относится к NanoPi Zero2, Armbian Community `26.11.0-trunk.137`
и ядру `6.18.64-current-rockchip64`. Образ непрерывной сборки меняется.
После обновления заново проверьте DTB, привязку драйверов и работу на плате.
В ранней проверке дисплея на 26.8 отличались ядро и префикс наложений.

Подготовьте способ восстановления. Запишите проверенный [образ Armbian](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz)
на запасную microSD, завершите первый запуск по Ethernet и убедитесь, что
`/` и `/boot` находятся на этой карте. В [FriendlyElec Ubuntu](ubuntu-spi.md) другая схема
загрузки. Оставьте её раздел `resource` без изменений. После проверки карты
переходите к [переносу на eMMC](armbian-emmc.md), только если готовы заменить всю установленную систему.

При отключённом питании соедините провода по [таблице модуля](../reference/display-and-touch.md#wiring). Для проверки одного дисплея достаточно столбца ILI9341. До включения тачскрина подключите и столбец XPT2046. Оставьте SDO дисплея свободным.
**Не занимайте FPC24 и линии 19, 20 и 21 GPIO4. Их запрос может остановить плату.**

<a name="prepare-the-board"></a>

## Подготовка платы

Перед выбором выводов проверьте запущенную систему от root на плате.

```bash
uname -r
grep -E '^(BOARD|VERSION|BUILD_REPOSITORY_COMMIT)=' /etc/armbian-release
findmnt -no SOURCE /
findmnt -no SOURCE /boot
lsblk -o NAME,TYPE,SIZE,FSTYPE,PARTLABEL,MOUNTPOINTS
grep -E '^(overlay_prefix|fdtfile|user_overlays)=' /boot/armbianEnv.txt
sha256sum /boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
```

Эта сборка использует `overlay_prefix=rockchip-rk3528` и
`fdtfile=rockchip/rk3528-nanopi-zero2.dtb`. Сохраните оба параметра.
В Armbian карта определялась как `mmcblk1`. После смены ОС определяйте её заново.

```bash
apt-get update
apt-get install --no-install-recommends device-tree-compiler gpiod \
  python3 python3-libgpiod python3-pil python3-spidev fonts-dejavu-core spi-tools
gpiodetect
readlink -f /sys/bus/gpio/devices/gpiochip4
gpioinfo -c gpiochip4 0 4 22
```

Убедитесь, что `gpiochip4` соответствует банку `gpio4` по адресу `ffb20000.gpio`
и линии 0 и 22 свободны. Скрипту дисплея нужен API libgpiod v2. Для Armbian
на базе Ubuntu 24.04 с libgpiod 1.x можно подготовить виртуальное окружение
с `gpiod==2.2.1`. На плате этот вариант пока не проверяли. В проверенной Armbian Ubuntu 26.04 используется системный Python с libgpiod v2. Для неё пропустите блок ниже.

<details>
<summary>Дополнительная настройка Python для Ubuntu 24.04</summary>

```bash
apt-get install -y python3-dev python3-pip python3-venv
python3 -m venv --system-site-packages /opt/ili9341
/opt/ili9341/bin/pip install 'gpiod==2.2.1'
/opt/ili9341/bin/python -c 'from gpiod.line import Direction, Value'
```

В этом окружении запускайте тесты дисплея и тачскрина через `/opt/ili9341/bin/python`.

</details>

На компьютере откройте Bash в корне репозитория NanoPi. [Найдите адрес своей платы](installation/access.md#address) и проверьте ключ сервера. Для этого опыта на карте уже был настроен доступ root по SSH. Если входите обычным пользователем с sudo, воспользуйтесь [копированием в домашний каталог](peripherals/tools.md) и скорректируйте пути вместо `/root/`.

```bash
read -r -p 'Текущий IPv4 NanoPi: ' BOARD
ssh "${opts[@]}" "root@${BOARD:?Проверьте адрес NanoPi}" 'mkdir -p /root/qualification6'
scp "${opts[@]}" tools/target/overlays/rk3528-spidev*.dts \
  tools/target/test_ili9341.py tools/target/test_xpt2046.py \
  "root@${BOARD:?Проверьте адрес NanoPi}":/root/qualification6/
```

<a name="check-the-display-alone"></a>

## Проверка дисплея без тачскрина

Соберите на плате оба варианта наложения на дерево устройств и проверьте каждый
на исходном DTB. Сначала установите только вариант для дисплея.
Держите оба файла Python вместе.

```bash
cd /root/qualification6
dtb=/boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
for n in rk3528-spidev rk3528-spidev-touch; do
  dtc -@ -I dts -O dtb -o "$n.dtbo" "$n.dts" || exit 1
  fdtoverlay -i "$dtb" -o "$n.test.dtb" "$n.dtbo" || exit 1
done
sha256sum *.dtbo
install -d -m 0755 /boot/overlay-user
install -m 0644 rk3528-spidev.dtbo /boot/overlay-user/
cp -an /boot/armbianEnv.txt /boot/armbianEnv.txt.before-spi
```

В `/boot/armbianEnv.txt` нового образа добавьте одну строку.

```ini
user_overlays=rk3528-spidev
```

Если ключ уже есть, сохраните посторонние имена в этой строке. Выберите
**одно** из двух наложений SPI, поскольку оба занимают CS0.
Перезагрузите плату и выполните команды от root.

```bash
cd /root/qualification6
ls /sys/bus/spi/devices/
readlink -f /sys/bus/spi/devices/spi0.0/driver
spi-config -d /dev/spidev0.0 -q
python3 test_ili9341.py --bus 0 --device 0 --speed 500000 --hold
```

Аппаратная шина SPI1 в Linux получила имя `spi0`. Должно быть только
устройство `spi0.0` с драйвером `spidev`. Верхний предел 10 МГц в наложении
не задаёт частоту проверки 500 кГц. Используйте только передачу без `--read-id`.
Проверьте семь цветных полос, надпись `ILI9341 OK`, оранжевые диагонали
и ровную серую шахматную сетку. Остановите тест сочетанием Ctrl+C.
Для проверки UTF-8 со шрифтом DejaVu можно выполнить
`python3 test_ili9341.py --bus 0 --speed 500000 --text 'Привет!'`.

<a name="enable-touch"></a>

## Включение тачскрина

Продолжайте, только если видна вся таблица. Сохраните рабочую конфигурацию
**после первого запуска** на той же карте.

```bash
cd /root/qualification6
cp -an /boot/armbianEnv.txt /boot/armbianEnv.txt.display-only
cmp /boot/armbianEnv.txt /boot/armbianEnv.txt.display-only
install -m 0644 rk3528-spidev-touch.dtbo /boot/overlay-user/
```

Если сравнение выявило отличия, отдельно сохраните текущий рабочий файл.
В `user_overlays` замените целое имя `rk3528-spidev` на `rk3528-spidev-touch`.
На стенде получилась строка `user_overlays=rk3528-spidev-touch`.
Перезагрузите плату и проверьте оба драйвера.

```bash
for d in /sys/bus/spi/devices/spi0.*; do
  echo "$d"
  readlink -f "$d/driver"
done
gpioinfo -c gpiochip4 4
grep ads7846 /proc/interrupts
grep -H 'ADS7846 Touchscreen' /sys/class/input/event*/device/name
cd /root/qualification6
python3 test_xpt2046.py --bus 0 --device 0 --speed 500000 \
  --timeout 420 --output guided.json
```

Ожидаются `spidev` на CS0, `ads7846` на CS1 и потребитель `pendown` с активным
низким уровнем на GPIO4_A4. Только для CS0 появляется узел spidev. Скрипт
тачскрина находит устройство evdev по имени. По умолчанию он использует шину
дисплея 1, поэтому здесь явно передайте `--bus 0`.

Коснитесь стилусом каждой жёлтой мишени один раз и поднимите его. Дайте
несколько секунд на зелёное подтверждение и появление следующей мишени.
Проверьте надпись `EVDEV TOUCH OK`, пять отсчётов в `guided.json` и рост
счётчика `ads7846`. Ошибки подгонки относятся только к этим точкам.

<a name="repeat-with-display-traffic"></a>

## Повторная проверка при обновлении дисплея

Перезагрузите плату с тем же совместным наложением. Каждый раз заново
проверяйте драйверы и ищите устройство ввода по имени. На этой плате номер IRQ
менялся между загрузками. Считайте касания по событиям ввода. За одно касание
счётчик IRQ может увеличиться много раз.

В короткой визуальной проверке ниже обновляется та же область 160 × 32, что
и в [испытании с измерениями](../reference/validation/README.md#armbian-on-microsd). Дождитесь движения метки, удерживайте стилус
на центральном кресте несколько секунд и поднимите его. Движение должно
продолжаться, мишень должна стать зелёной. Сравните число IRQ до и после
касания и за десять секунд покоя. Проверьте оба счётчика ошибок SPI.

```bash
cd /root/qualification6
grep ads7846 /proc/interrupts
python3 - <<'PY'
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
from PIL import Image, ImageDraw
import test_xpt2046 as touch

lcd = touch.load_display_module()
target = (120, 160)
font = lcd.load_font(18)
with closing(lcd.ILI9341("/dev/gpiochip4", 22, 0, 0, 0, 500000, 0)) as panel:
    panel.initialize()
    panel.show(touch.make_target(2, target, font))
    fd = os.open(touch.find_event_device(), os.O_RDONLY | os.O_NONBLOCK)
    try:
        with ThreadPoolExecutor(1) as worker:
            sample = worker.submit(touch.capture_touch, fd, 60)
            step = 0
            while not sample.done():
                bar = Image.new("RGB", (160, 32), "#2b5175")
                x = abs(step % 36 - 18) * 8
                ImageDraw.Draw(bar).rectangle((x, 0, x + 15, 31), fill="yellow")
                panel.show_region(bar, 40, 232)
                step += 1
            print(sample.result())
        panel.show(touch.make_target(2, target, font, success=True))
    finally:
        os.close(fd)
PY
grep ads7846 /proc/interrupts
sleep 10
grep ads7846 /proc/interrupts
grep . /sys/bus/spi/devices/spi0.*/statistics/{errors,timedout}
```

<a name="add-the-fpc14-button"></a>

## Подключение кнопки FPC14

Подключите [кнопку по схеме](peripherals/button.md#wiring) между FPC14 (GPIO1_B4)
и FPC16 (земля). Перед изменением проводки отключите питание. [Наложение кнопки](../../tools/target/overlays/rk3528-fpc14-button.dts)
добавляет вход с подтяжкой вверх, активным низким уровнем и подавлением
дребезга 20 мс. Узлы SPI сохраняются. В [испытании №17](../reference/validation/README.md#fpc14-on-armbian-microsd) использовали наложение
для дисплея и тачскрина из предыдущего раздела.

Из репозитория NanoPi на рабочей станции скопируйте файлы на плату,
выбранную [при подготовке](#prepare-the-board).

```bash
read -r -p 'Текущий IPv4 NanoPi: ' BOARD
ssh "${opts[@]}" "root@${BOARD:?Проверьте адрес NanoPi}" 'mkdir -p /root/nanopi-button-demo'
scp "${opts[@]}" tools/target/overlays/rk3528-fpc14-button.dts \
  tools/target/button_counter.py tools/target/button_display.py \
  tools/target/test_ili9341.py "root@${BOARD:?Проверьте адрес NanoPi}":/root/nanopi-button-demo/
```

На плате от root проверьте, что `/` и `/boot` расположены на нужной карте,
линия 12 банка GPIO 1 свободна и совместное дерево собирается. При ошибке
остановитесь. Сохраните загрузочный файл для отката.

```bash
cd /root/nanopi-button-demo
findmnt -no SOURCE /
findmnt -no SOURCE /boot
gpioinfo -c gpiochip1 12
dtc -@ -I dts -O dtb -o rk3528-fpc14-button.dtbo rk3528-fpc14-button.dts
fdtoverlay -i /boot/dtb/rockchip/rk3528-nanopi-zero2.dtb \
  -o combined.test.dtb /boot/overlay-user/rk3528-spidev-touch.dtbo rk3528-fpc14-button.dtbo
fdtget -t u combined.test.dtb /gpio-keys-header/button-user linux,code
cp -an /boot/armbianEnv.txt /boot/armbianEnv.txt.before-fpc14
cmp /boot/armbianEnv.txt /boot/armbianEnv.txt.before-fpc14
install -m 0644 rk3528-fpc14-button.dtbo /boot/overlay-user/
```

Ожидается код клавиши 148. В `/boot/armbianEnv.txt` добавьте `rk3528-fpc14-button`
один раз в существующую строку `user_overlays`. Сохраните остальные записи.
На стенде использовалась следующая настройка.

```ini
user_overlays=rk3528-spidev-touch rk3528-fpc14-button
```

Перезагрузите плату. Найдите по имени `NanoPi Zero2 header button`
и `ADS7846 Touchscreen`. Номера событий могут измениться. Оставьте GPIO1_B4
под управлением драйвера. Перед запуском счётчика остановите другие программы
вывода на дисплей.

```bash
cd /root/nanopi-button-demo
grep -H . /sys/class/input/event*/device/name
gpioinfo -c gpiochip1 12
systemd-run --collect --unit=nanopi-button-demo --working-directory="$PWD" \
  /usr/bin/python3 -Bu "$PWD/button_display.py" --bus 0 --speed 500000
journalctl -b -u nanopi-button-demo -o cat -f
```

Дождитесь мятного нуля. Пять раз нажмите и отпустите кнопку, каждый раз дожидаясь
обновления экрана. Должна появиться мятная цифра 5. Удерживая стилус на экране,
нажмите кнопку минимум на три секунды, отпустите её и поднимите стилус.
Проверьте коралловую цифру 6, одну пару событий `KEY_PROG1` на каждое нажатие
и отсутствие новых срабатываний за десять секунд покоя.

Временная служба переживает разрыв SSH и завершает работу при перезагрузке.
После загрузки запускайте её вручную той же командой `systemd-run`.
Ctrl+C закрывает просмотр журнала. Чтобы освободить дисплей, выполните
`systemctl stop nanopi-button-demo`.

Для отключения кнопки удалите из списка наложений только `rk3528-fpc14-button`
и перезагрузите плату. Сравните файл с сохранённой копией. Сохраните наложение
SPI и последующие изменения других параметров загрузки.

<a name="roll-back"></a>

## Возврат к предыдущей конфигурации

Чтобы оставить только дисплей, замените целое имя `rk3528-spidev-touch`
на `rk3528-spidev`. Сравните результат с сохранённой конфигурацией дисплея
с учётом последующих изменений. Для отключения SPI удалите только выбранное
наложение SPI. Пустой ключ удалите. Сохраните текущее корневое устройство,
DTB и остальные параметры загрузки. Перезагрузитесь и проверьте устройства SPI.
Если карта не загружается, отредактируйте её загрузочную файловую систему
в другой системе Linux. При наличии рабочей системы на eMMC отключите питание,
извлеките карту и включите плату. Проверки проводки и UART описаны
в [руководстве по диагностике](troubleshooting.md).
