# Armbian Ubuntu 26.04 на NanoPi Zero2 через USB-C с Mac

[Матрица ОС](../../../reference/os-matrix.md#usb) · [Отчёт испытания](../../../reference/validation/usb/armbian-ubuntu-2026-12-15.md) · [Задача №31](https://github.com/pOmelchenko/nanopi_zero2/issues/31) · [Альтернатива через microSD](../armbian-ubuntu.md)

Здесь **Armbian Ubuntu Resolute Minimal для NanoPi Zero2** записывается сразу на eMMC. В образ уже входят загрузчик, раздел загрузки и корневая файловая система. Карта, eFlasher, установка по сети и перенос через `armbian-install` не требуются.

Для повтора на стенде подготовьте NanoPi Zero2 с RK3528 и eMMC на **250 139 901 952 байта**, Mac с Apple Silicon, кабель USB-C с передачей данных, отдельный блок питания и адаптер USB–UART с поддержкой 1 500 000 и 9 600 бод. Первый прогон выполняли после FriendlyElec Debian 13 Core от 14 сентября 2026 года, второй — поверх той же Armbian Ubuntu после её автоматического расширения. Скрипт проверяет эти исходные разметки. Первый вход можно пройти через UART без Ethernet и Wi-Fi. Для пустого накопителя или другой ОС он не подходит.

**При записи все данные на eMMC будут потеряны.** Сохраните нужные файлы вне платы. Заранее подготовьте способ возврата, например проверенный USB-комплект прежней ОС или обычную загрузочную карту NanoPi с ридером. Копии загрузочной области недостаточно для восстановления системы и файлов.

Файлы для Mac возьмите из одной ревизии. Сверьте их по [контрольным суммам](../../../../tools/SHA256SUMS) для `tools/host/usb/armbian-ubuntu/`. У разных систем совпадают имена скриптов, поэтому не смешивайте файлы между инструкциями.

## 1. Получить образ и MiniLoader

Скачайте на Mac в отдельную пустую папку [prepare.py](../../../../tools/host/usb/armbian-ubuntu/prepare.py), [transfer.py](../../../../tools/host/usb/armbian-ubuntu/transfer.py), [uart_login.py](../../../../tools/host/usb/uart_login.py), [подпись](../../../../tools/host/usb/armbian-ubuntu/archive.asc) и [контрольную сумму](../../../../tools/host/usb/armbian-ubuntu/archive.sha). Оставьте на Mac не менее 5 ГиБ. Нужны инструменты разработчика Xcode, Python 3.12, GnuPG с `gpgv` и libusb. Если используете Homebrew, недостающие зависимости можно поставить через `brew install python@3.12 gnupg libusb autoconf automake libtool pkg-config`.

Запускайте команды в Bash в этой папке, за пределами репозитория. При повторной установке начните с новой папки. Команды этого и следующих трёх разделов выполняйте на Mac. Если команда завершилась ошибкой, остановитесь.

```bash
set -euo pipefail
umask 077
file='Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz'
curl -fLsS "https://github.com/armbian/community/releases/download/26.11.0-trunk.137/$file" -o "$file"
curl -fLsS https://downloads.friendlyelec.com/tools/rk3528/MiniLoaderAll.bin -o MiniLoaderAll.bin
```

Сверьте полный отпечаток ключа подписи образов Armbian с ранее доверенным источником. На стенде применяли [тот же ключ, что в №7](https://github.com/pOmelchenko/nanopi_zero2/blob/639a2b03828302081bbfccc7f2f0b1cb15ba543f/docs/reference/validation/armbian-ubuntu-2026-12-14.md#stock-image). В комплекте сохранены [отдельная подпись](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.asc) и [сумма](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.sha) этого выпуска. Ссылки каталога со временем могут указывать на другой образ.

```bash
key=DF00FAF1C577104B50BF1D0093D6889F9F0E78D5
mkdir -m 700 gnupg
curl -fLsS "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x$key" -o image.key
gpg --homedir "$PWD/gnupg" --batch --show-keys --with-colons image.key | grep "^fpr:::::::::$key:"
gpg --homedir "$PWD/gnupg" --batch --dearmor -o image.gpg image.key
python3.12 -IB prepare.py extract
```

Дождитесь `RAW OK`, размера 2 592 079 872 байта и SHA-256 `18b9b1428a7f6f9eb176ab34e2bc6883ec96acbb571c6545c5763c11788c66f1`. Программа проверяет подпись, архив, MiniLoader, обе GPT, разделы и две части U-Boot. Повторно проверить уже распакованный файл можно командой `python3.12 -IB prepare.py check`.

## 2. Собрать rkdeveloptool 1.32

[Armbian описывает запись на Rockchip с macOS](https://docs.armbian.com/getting-started/writing-the-image/). На стенде использовали [эту ревизию Rockchip](https://github.com/rockchip-linux/rkdeveloptool/tree/304f073752fd25c854e1bcf05d8e7f925b1f4e14) и локальную сборку без установки в систему.

```bash
curl -fLsS https://github.com/rockchip-linux/rkdeveloptool/archive/304f073752fd25c854e1bcf05d8e7f925b1f4e14.tar.gz -o rkdev.tar.gz
echo '389ba41af6986c16f1eeebdc1febcb0bf4b8acb7abd694d3d652e78504215843  rkdev.tar.gz' | shasum -a 256 -c -
mkdir src
tar -xzf rkdev.tar.gz -C src --strip-components=1
(cd src && autoreconf -i && ./configure && make -j3 'CXXFLAGS=-O2 -Wno-error=vla-cxx-extension')
python3.12 -IB transfer.py check
```

## 3. Войти в Maskrom и проверить eMMC

1. Штатно выключите установленную ОС командой `sudo poweroff` на плате. После завершения отключите питание, извлеките microSD и отсоедините Ethernet. Отсоедините от Mac другие платы Rockchip.
2. Подключите [отладочный UART](../../../reference/hardware.md#uart). Для консоли нужны GND, TX и RX. Питание с адаптера оставьте отключённым.
3. Удерживая MASK, подключите USB-C платы к Mac. На стенде работал кабель C ↔ C. Через несколько секунд отпустите MASK. Введите `./src/rkdeveloptool ld`. Продолжайте только при **одном устройстве** с `2207:350c` в режиме `Maskrom`.

Загрузите [MiniLoader для RK3528](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2) в ОЗУ. Команду `db` выполните **один раз**.

```bash
./src/rkdeveloptool db MiniLoaderAll.bin
sleep 4
./src/rkdeveloptool rci
./src/rkdeveloptool rid
./src/rkdeveloptool rfi
./src/rkdeveloptool rcb
```

Ожидаются сигнатура чипа `38 32 35 33`, накопитель `45 4D 4D 43` (EMMC), ёмкость `488554496 Sectors` и `Direct LBA: enabled`. После успешной загрузки `ld` может по-прежнему выводить `Maskrom`. При ошибке любой проверки остановитесь.

Выберите исходную ОС, которая **сейчас стоит на eMMC**. В одном окне Bash задайте переменные из одной строки таблицы. Параметр записи пока только сохраняется, проверка выполняет чтение.

| Исходная ОС | Переменные в Bash | Что проверит программа |
| --- | --- | --- |
| FriendlyElec Debian 13 | `check=inspect write=--erase-debian-install-resolute` | Девять разделов, два экземпляра загрузчика, resource и SHA-256 исходного rootfs |
| Повтор той же Armbian Ubuntu | `check=inspect-ubuntu write=--reinstall-ubuntu` | Два раздела после расширения, обе части U-Boot, метки и размеры ext4 |

```bash
python3.12 -IB -u transfer.py "${check:?Укажите исходную ОС}"
```

Программа сохранит в `before-resolute` начало диска (140 МиБ для Debian или 16 МиБ для Ubuntu) и резервную GPT, затем сравнит их с повторным чтением. Дождитесь `INSPECT OK` и проверьте название исходной ОС. При ошибке не подбирайте параметры другой строки. Не меняйте порт USB, не подключайте другие платы и не удаляйте файлы проверки.

## 4. Стереть прежнюю систему и записать Ubuntu

**Следующая команда необратимо заменит ОС и пользовательские данные на eMMC.** Ещё раз проверьте, что нужная плата единственная и способ возврата подготовлен. Оставьте оба кабеля подключёнными до завершения сверки.

```bash
caffeinate -i python3.12 -IB -u transfer.py "${write:?Проверьте исходную ОС}"
```

Перед стиранием сценарий повторно сверяет устройство, начало диска и резервную GPT. Затем выполняет `ef`, проверяет состояние прежней разметки и записывает распакованный образ через `wl 0`. Командой `rl` читает весь записанный диапазон порциями до 128 МиБ и сравнивает каждый байт с файлом. При успехе последовательно видны `VERIFIED`, число байт и SHA-256 из шага 1. Дождитесь выхода программы. Плата останется в загрузчике.

Если проверка прервалась, сохраните сообщение и не запускайте установку повторно. При неизменном соединении и до первого старта команда `python3.12 -IB -u transfer.py verify` повторяет только чтение. Если содержимое расходится, остановитесь и выясните причину. Для восстановления вернитесь в Maskrom и используйте проверенный комплект своей ОС. После запуска Linux разделы и файлы могут измениться, поэтому сравнение с исходным образом выполняют до запуска.

## 5. Холодный старт без кабеля прошивки

На этой сборке используйте **1 500 000 бод для загрузчика** и **9 600 бод для входа в Linux**. В обоих случаях параметры порта — 8N1 без управления потоком. Меняется только скорость адаптера на Mac. Править файлы на плате для входа не требуется.

Откройте второе окно Терминала на Mac и запустите Bash в каталоге комплекта. Определите свой адаптер по выводу `list_ports`. Укажите полный путь к соответствующему устройству `/dev/cu.…`.

```bash
python3.12 -m venv .uart
.uart/bin/python -m pip install pyserial==3.5
.uart/bin/python -m serial.tools.list_ports -v
read -r -p 'Порт адаптера UART на Mac: ' port
.uart/bin/python -m serial.tools.miniterm "$port" 1500000 --eol CR --raw
```

Оставьте ST-Link подключённым, Ethernet отключите. Отсоедините USB-C NanoPi от Mac на 10 секунд и включите плату от отдельного блока питания без MASK и без microSD. Не нажимайте клавиши во время старта U-Boot. Дождитесь `Starting kernel`. На этой строке **смените скорость на Mac**. Для этого закройте miniterm сочетанием **Ctrl+]** в английской раскладке и в том же окне Bash запустите его снова.

```bash
.uart/bin/python -m serial.tools.miniterm "$port" 9600 --eol CR --raw
```

## 6. Пройти первый вход через UART

После чистой установки дождитесь автоматического входа. На стенде приглашение мастера появилось примерно через 35 секунд от начала вывода платы.

```text
Press Enter to start the first login setup on this console.
```

1. Нажмите Enter и следуйте подсказкам [мастера Armbian](https://docs.armbian.com/getting-started/first-boot-and-login/). Если порт открыли поздно и пропустили строку, дождитесь загрузки и нажмите Enter один раз.
2. Задайте пароли в локальном терминале. Введите имя пользователя латиницей, например `armbian`. Первая буква обязательна, дальше допустимы латинские буквы, цифры, дефис и подчёркивание. Для автономной проверки на вопрос `Connect via wireless?` ответьте `n`. Если часовой пояс не определился, не включайте автоматический выбор языка по местоположению.
3. Дождитесь завершения мастера. Не открывайте параллельно другой сеанс для первого входа.

Если мастер сообщает `illegal characters in username` и `User creation failed. Retrying on next login.`, проверьте раскладку. В появившейся оболочке root введите `exit`. Дождитесь `login:` в том же терминале, войдите под `root` с только что заданным паролем и снова нажмите Enter по приглашению мастера. В этой сборке повторный мастер снова предлагает задать пароль root, затем переходит к созданию обычного пользователя. Заново записывать образ не нужно. Без сети на этапе определения IP возможна строка `Network connection timeout!`.

При повторном входе в уже настроенную систему появится `nanopi-zero2 login:`. Используйте свою учётную запись. Если приглашение пропущено, можно закрыть miniterm и выполнить в том же окне команду ниже. [Утилита](../../../../tools/host/usb/uart_login.py) ожидает штатное имя узла и запрос логина, пароли она не подставляет.

```bash
.uart/bin/python uart_login.py "$port"
```

Если загрузчик виден, но входа нет, сначала проверьте скорость и отсутствие других терминалов на том же порту. При наличии Ethernet можно отдельно [подключиться по SSH](../access.md) и проверить `systemctl is-active serial-getty@ttyS0.service` и `sudo stty -F /dev/ttyS0 -a`. В этом выпуске получили `active` и `speed 9600 baud`. Параметр ядра `console=ttyS2,1500000` не показывает скорость работающей службы входа. Для этой диагностики повторная прошивка не нужна.

## 7. Сверить установленную систему

Выполните команды в открытом сеансе Linux **через UART**.

```sh
tty
stty -a | head -1
tr -d '\000' </proc/device-tree/model
echo
grep -E '^(ID|PRETTY_NAME|VERSION_ID)=' /etc/os-release
grep -E '^(BOARD|VERSION|BRANCH)=' /etc/armbian-release
uname -srvm
findmnt -no SOURCE,FSTYPE,TARGET -T /
findmnt -no SOURCE,FSTYPE,TARGET -T /boot
lsblk -bo NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
for d in /sys/block/mmcblk*/device/type; do
    test -r "$d" && echo "$d $(cat "$d")"
done
df -B1 --output=source,size,target / /boot
if test "$(id -u)" = 0 && test -e /root/.not_logged_in_yet; then
    echo 'Первый вход ещё не завершён'
fi
systemctl is-system-running
systemctl --failed --no-pager
```

Проверьте результаты.

- Порт — `/dev/ttyS0`, скорость — 9 600 бод.
- Плата — NanoPi Zero2, ОС — Ubuntu 26.04, сборка Armbian `26.11.0-trunk.137`, ядро — `6.18.64-current-rockchip64`.
- По `findmnt` и `lsblk` оба раздела находятся на одной eMMC типа `MMC`. На стенде `/boot` занял 512 МиБ на первом разделе, а `/` автоматически расширился на втором до 247 078 060 032 байт. [Размеры и результаты](../../../reference/validation/usb/armbian-ubuntu-2026-12-15.md#linux) приведены для накопителя на 250 ГБ.
- Мастер завершился и создал пользователя. Состояние systemd — `running`, отказавших служб нет.

Для завершения сеанса введите `exit` и дождитесь `login:`. Затем закройте miniterm сочетанием **Ctrl+]**. Само сочетание клавиш закрывает только порт на Mac и оставляет пользователя в системе. Если планируете отключить питание, вместо `exit` выполните `sudo poweroff`, дождитесь выключения платы и закройте miniterm.
