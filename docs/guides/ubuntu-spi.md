# FriendlyElec Ubuntu 24.04: ILI9341 и XPT2046

Этот установщик SPI предназначен для прежней заводской Ubuntu с ядром `6.1.141 #27`. Проверьте `uname -a`. Для `#61` используйте [настройку устройств в выпуске 20260914](peripherals/friendlyelec.md). Если хотите сначала разобраться в работе контроллеров, откройте [описание модуля](../reference/display-and-touch.md).

Для SSH и SCP [найдите адрес своей платы](installation/access.md#address) в текущей сети. В этом примере используется штатный пользователь `pi`. В Bash на компьютере сохраните переменную `BOARD`. Если вы выбрали отдельный файл известных узлов, работайте в том же окне с массивом `opts`. При обычном входе используйте `opts=()`. После перезагрузки проверьте адрес заново.

```bash
read -r -p 'Текущий IPv4 NanoPi: ' BOARD
```

Для официального `ubuntu-noble-core-arm64` проверены Ubuntu 24.04.3, ядро
`6.1.141 #27`, eMMC и Python 3.12.3. Процедура включает SPI1 в заводской системе
для ILI9341 и при необходимости XPT2046. Совместную работу после перезагрузки
проверили 01.08.2026. Подробности есть в [журнале испытаний](../reference/validation/README.md). В отдельной
[проверке установщика](../reference/validation/README.md#ubuntu-installer-on-microsd) на microSD испытали два режима на чистой системе
(только дисплей и `--touch`), повторные запуски и перезагрузки.

Сверьте [проводку](../reference/display-and-touch.md#wiring) и [GPIO](../reference/hardware.md#gpio), подготовьте UART или карту восстановления.
Пути `tools/` отсчитываются от корня репозитория. Скрипты запускайте в Linux на NanoPi.

Сравните свою конфигурацию со [схемой загрузки](../reference/boot.md). В [справочнике инструментов](../reference/tools.md)
описаны режимы установщика, окружение Python и диагностика.

<a name="автоматическая-установка"></a>

## Автоматическая настройка SPI

<a name="choose-the-installation-mode-before-writing"></a>

### Выбор режима перед записью

Установщик из [#44](https://github.com/pOmelchenko/nanopi_zero2/issues/44) рассчитан на FriendlyElec Ubuntu Noble с ядром `6.1.141 #27`. В [#4](../reference/validation/README.md#ubuntu-installer-on-microsd) на microSD проверяли прежнюю версию. Новые проверки носителя и откат испытаны **только на компьютере с имитацией устройств**.

Обычный запуск и `--check` только читают состояние. Даже при работающем тачскрине `--touch` сам по себе ничего не меняет. Выберите режим по задаче.

- `--build` сохраняет исходный раздел в рабочем каталоге, устанавливает пакеты через APT, получает исходники ядра, собирает и проверяет образ. Раздел `resource` и автозагрузка остаются прежними.
- `--install --media emmc` или `--install --media sd` включает сборку, сохраняет резервную копию и разрешает запись на **носитель работающей ОС**. Выбор носителя обязателен. Запись eMMC из загруженной SD этим способом исключена.
- `--touch` добавляет к дисплею XPT2046 на CS1. Сначала подключите T_IRQ и [остальные линии](../reference/display-and-touch.md#wiring). Выберите этот вариант до первой установки. Чтобы добавить CS1 после установки только дисплея, сначала [верните заводской образ](#rollback) и загрузитесь с него.
- `--reboot` разрешён только с `--install`. Перезагрузка выполняется после изменения и полной сверки. При повторном запуске без изменений плата продолжает работать.

Нужны активные разделы ext4 `rootfs` и `userdata` одной системы. Если видны два раздела `resource`, остановитесь. Для eMMC загрузитесь без карты. Для проверки с рабочей SD потребуется отдельный стенд, где система видит только её `resource`, как в [#4](../reference/validation/README.md#ubuntu-installer-on-microsd). Не используйте eFlasher в качестве рабочей SD.

<a name="run-the-installer"></a>

### Запуск установщика

На компьютере [проверьте суммы и скопируйте инструменты](peripherals/tools.md). Нужны оба файла одной версии, `enable_spi1.sh` и `spi1_resource.py`. Дальше работайте на плате в каталоге со скриптами.

```bash
cd "$HOME/zero2/tools/target"
uname -a
cat /proc/cmdline
lsblk -b -o NAME,TYPE,PKNAME,PARTLABEL,START,SIZE,MOUNTPOINTS
sudo bash enable_spi1.sh --check
```

Сверьте носитель и SHA-256 с [заводским образом #27](../reference/validation/README.md#resource-recovery-from-microsd). Для eMMC ожидается `mmcblk2p4`, для рабочей SD — `mmcblk0p4`. У обоих разделов начало в секторе 40960 и размер 16 777 216 байт. При неизвестной сумме, в том числе для модификации с кнопкой FPC14, скрипт остановится. Сохраните свою версию отдельно.

Перед установкой подготовьте [независимую загрузку и проверенную копию вне платы](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd). Для необязательной пробной сборки с тачскрином запустите следующую команду. Для дисплея без тачскрина уберите `--touch`.

```bash
sudo bash enable_spi1.sh --build --touch
```

Для установки на eMMC выберите **один** вариант. При установке скрипт заново проверит исходный раздел, соберёт образ из зафиксированной версии ядра и сверит его полную сумму с [результатом #4](../reference/validation/README.md#ubuntu-installer-on-microsd). Перед записью он повторно проверит носитель и исходные байты. Не отключайте питание.

**Только дисплей**

```bash
sudo bash enable_spi1.sh --install --media emmc
```

**Дисплей и тачскрин**

```bash
sudo bash enable_spi1.sh --install --media emmc --touch
```

Сохраните путь `backups/spi-…` из строки «Копия». При установке с тачскрином скрипт добавляет строку `ads7846` в `/etc/modules-load.d/nanopi-xpt2046.conf`, сохраняя прежние строки, владельца и права. Если дерево уже включает CS1, повторная установка может исправить только автозагрузку. При запросе дисплея уже настроенный тачскрин сохраняется.

После сообщения «Сверены 16 МиБ resource и автозагрузка» выполните `sudo systemctl reboot` и снова войдите по SSH. При ошибке **не перезагружайте плату**, сохраните вывод и сверьте исходную копию. При неполной записи понадобится [восстановление с независимого носителя](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd).

<a name="rollback"></a>

### Откат установки

Если ОС загрузилась, но `/dev/spidev1.0` не появился, откат по проверенной копии остаётся доступен. Для отката укажите носитель и имя сохранённого каталога `spi-…` без пути. Следующий пример относится к eMMC. Если вы меняли рабочий каталог, повторите тот же `--work-dir`. Сначала сверьте имя и опись с сохранённой копией. Скрипт проверит носитель, опись, исходный образ и текущее состояние. Изменённый вручную файл автозагрузки требует отдельной проверки.

```bash
cd "$HOME/zero2/tools/target"
sudo ls -l /var/lib/nanopi-zero2-spi1/backups/
read -r -p 'Имя копии spi-… ' BACKUP
sudo bash enable_spi1.sh --install --media emmc --rollback "$BACKUP"
```

Скрипт возвращает содержимое раздела и автозагрузку, включая отсутствие файла до установки. Пакеты и каталог сборки сохраняются. После успешной сверки перезагрузитесь, повторите `--check` и сравните SHA-256 с исходной суммой. После возврата заводской конфигурации SPI1 должна быть выключена.

### Проверка установленной конфигурации

После перезагрузки проверьте состояние SPI1 и наличие устройства.

```bash
od -An -tc /proc/device-tree/spi@ff9d0000/status
ls -l /dev/spidev1.0
```

После `--touch` дополнительно проверьте драйвер и устройства ввода.

```bash
lsmod | grep ads7846
grep -A8 -B2 'ADS7846 Touchscreen' /proc/bus/input/devices
ls -l /dev/input/event*
```

Скрипт включает устройство SPI в Linux. Окружение Python и тест дисплея
устанавливаются отдельно по инструкции ниже.

## Проверить SPI после загрузки

```bash
od -An -tc /proc/device-tree/spi@ff9d0000/status
ls -l /sys/class/spi_master/
ls -l /dev/spidev*
```

Ожидается:

```text
okay\0
/dev/spidev1.0
```

Если появилось другое имя, номер между `spidev` и точкой передавать скрипту как
`--bus`, а число после точки — как `--device`.

<a name="установить-runtime"></a>

## Установка зависимостей Python

В Ubuntu 24.04 версия пакета `python3-libgpiod` (1.6.3) несовместима с
`gpiod.request_lines` в тесте. Установите официальный модуль версии 2.2.1
в отдельное виртуальное окружение.

```bash
sudo apt-get update
sudo apt-get install -y \
  fonts-dejavu-core \
  python3-dev \
  python3-pil \
  python3-pip \
  python3-spidev \
  python3-venv \
  spi-tools

sudo python3 -m venv --system-site-packages /opt/ili9341
sudo /opt/ili9341/bin/pip install 'gpiod==2.2.1'

/opt/ili9341/bin/python -c \
  'from gpiod.line import Direction, Value; print("libgpiod v2 API: OK")'
```

Исходный образ уже содержал `fonts-dejavu-core`, но пакет оставлен в команде для
повторяемости после смены версии корневой файловой системы.

Обследованный `/etc/apt/sources.list` включает `noble-proposed`, поэтому версии
пакетов могут отличаться от стабильного Noble. После установки сохраните версии пакетов.

```bash
apt-cache policy python3-pil python3-spidev
/opt/ili9341/bin/pip freeze
```

## Скопировать и запустить тест

Скопируйте тест с рабочей станции.

```bash
scp "${opts[@]}" tools/target/test_ili9341.py \
  "pi@${BOARD:?Укажите адрес платы}":/home/pi/
```

<a name="check-the-full-pattern-at-500-khz"></a>

### Проверка полной таблицы при 500 кГц

Остановите другие программы вывода на дисплей, включая счётчик. В заводском
образе доступ к `/dev/gpiochip4` есть только у root. Флаг `--hold` удерживает
дескрипторы GPIO до окончания осмотра. Между тестами нажимайте Ctrl+C.

```bash
sudo /opt/ili9341/bin/python /home/pi/test_ili9341.py \
  --gpiochip /dev/gpiochip4 \
  --dc 22 \
  --reset 0 \
  --bus 1 \
  --device 0 \
  --speed 500000 --hold
```

Дождитесь отрисовки нижней границы. Проверьте все семь полос, обе строки
текста, две непрерывные оранжевые диагонали и ровную серую шахматную сетку.
Зелёные или фиолетовые пятна, сдвинутые клетки или синие диагонали означают
сбой даже при успешной передаче в Linux. Проверка при 1 МГц описана
в [сравнении режимов](troubleshooting.md#compare-ili9341-address-windows). Задавайте частоту явно. По умолчанию тест дисплея
использует 4 МГц, а тест тачскрина — 1 МГц.

После появления тестовой таблицы выведите русский текст.

```bash
sudo /opt/ili9341/bin/python /home/pi/test_ili9341.py \
  --gpiochip /dev/gpiochip4 \
  --dc 22 \
  --reset 0 \
  --bus 1 \
  --device 0 \
  --speed 500000 \
  --text 'Привет чат! Чо как?'
```

Не назначайте `DC` или `RESET` на линии 19, 20 и 21. В DTS производителя
PWM0, PWM1 и PWM2 управляют питанием GPU, CPU и логики. Запрос линии 19
переключает `vdd_gpu` из PWM в GPIO и вызывает предупреждение ядра.
Запрос линий 20 или 21 может полностью остановить плату.

## Проверить тачскрин

Для проверки по мишеням скопируйте оба файла в один каталог.

```bash
scp "${opts[@]}" tools/target/test_ili9341.py tools/target/test_xpt2046.py \
  "pi@${BOARD:?Укажите адрес платы}":/home/pi/

ssh "${opts[@]}" -t "pi@${BOARD:?Укажите адрес платы}" \
  'sudo /opt/ili9341/bin/python /home/pi/test_xpt2046.py --speed 500000'
```

При [проверке после установки](../reference/validation/README.md#ubuntu-installer-on-microsd) передайте `--speed 500000` в `test_xpt2046.py`.
Этот параметр задаёт частоту передачи на дисплей по CS0. Контроллером касания на CS1
управляет ядро. Перед каждым касанием дождитесь новой жёлтой мишени.

Скрипт находит устройство по имени `ADS7846 Touchscreen`. На экране
по очереди появятся пять мишеней. Нажмите на каждую и полностью отпустите.
При успешном касании мишень ненадолго станет зелёной. Диапазоны evdev,
давление, отсчёты и ошибка линейной подгонки сохраняются
в `/tmp/xpt2046-guided-samples.json`.

Диапазоны координат, калибровка и сообщения драйвера описаны в
[справочнике дисплея и тачскрина](../reference/display-and-touch.md).

## Дополнительные процедуры

- [Ручная сборка и проверка resource.img](resource-image.md) — нативный маршрут для того же заводского образа.
- [Диагностика и восстановление](troubleshooting.md) — SPI, GPIO, UART и возврат резервной копии.
- [Полный eFlasher-образ Ubuntu](../development/ubuntu-image.md) — сборочный маршрут в разработке.
- [Официальный Debian 13](../development/friendlyelec-debian.md) — отдельный неподтверждённый на плате вариант.

## Источники

- [Справочник FriendlyElec по NanoPi Zero2](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2)
- [Ядро FriendlyElec 6.1](https://github.com/friendlyarm/kernel-rockchip/tree/nanopi6-v6.1.y)
- [FriendlyElec sd-fuse RK3528](https://github.com/friendlyarm/sd-fuse_rk3528/tree/kernel-6.1.y)
- [Ubuntu 24.04 python3-libgpiod](https://packages.ubuntu.com/noble/python3-libgpiod)
- [Python gpiod 2.2.1](https://pypi.org/project/gpiod/2.2.1/)
