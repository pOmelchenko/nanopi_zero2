# Повторная установка FriendlyElec Ubuntu 24.04 на NanoPi Zero2 с Mac

[Матрица ОС](../../../reference/os-matrix.md#usb) · [Задача №31](https://github.com/pOmelchenko/nanopi_zero2/issues/31) · [Протокол](../../../reference/validation/usb/friendlyelec-ubuntu-2026-12-15.md) · [Контрольные суммы](../../../../tools/host/usb/friendlyelec-ubuntu/manifest.json)

После записи через USB-C плата с отдельным блоком питания загрузила Ubuntu 24.04.3 LTS с eMMC без microSD. Через UART подтвердили ядро `6.1.141 #61` и источник загрузки. [Результаты холодного старта](../../../reference/validation/usb/friendlyelec-ubuntu-2026-12-15.md#холодный-старт-от-отдельного-блока-питания) приведены в протоколе.

Способ рассчитан на eMMC на **488 554 496 секторов**, где уже установлена FriendlyElec Noble сборки 20260914 с исходной таблицей разделов. Установленные пакеты и настройки SPI могут отличаться. На пустой eMMC, другой ОС и другой разметке этот способ не проверен. Он сохраняет GPT и совпадающий с образом загрузчик первого этапа. Замена файловой системы уничтожает доступ к прежним настройкам и файлам. Для гарантированного уничтожения старых данных этот способ не подходит.

Файлы для Mac возьмите из одной ревизии. Сверьте их по [контрольным суммам](../../../../tools/SHA256SUMS) для `tools/host/usb/friendlyelec-ubuntu/`. У разных систем совпадают имена скриптов, поэтому не смешивайте файлы между инструкциями.

## До подключения платы

1. Сохраните нужные данные вне eMMC. Убедитесь, что разрешена замена данных на выбранном модуле. Подготовьте независимую загрузочную microSD и ридер на случай восстановления. Карту с автоматическим eFlasher при проверке USB не вставляйте.
2. Возьмите [USB-комплект Noble 20260914](https://drive.google.com/file/d/1hjdpmw78EuIpgv0d85jXrvcGg52BR0ma/view) и [sha256sum.txt](https://drive.google.com/file/d/14-rrnfrppCNPTXGZu8jhrrp2PJB8GqRq/view) из [папки производителя](https://drive.google.com/drive/folders/1-XAFVH-ycd6rhTULoVZfCkYEfmsU6WC8). Создайте на Mac отдельную пустую папку с запасом 10 ГиБ. Положите в неё эти два файла, [prepare.py](../../../../tools/host/usb/friendlyelec-ubuntu/prepare.py) и [manifest.json](../../../../tools/host/usb/friendlyelec-ubuntu/manifest.json). Запустите Bash в этой папке. Остановитесь при любой ошибке.
3. На Mac со средствами сборки Xcode и Homebrew понадобятся Python 3.12, libusb, pkg-config, autoconf, automake, libtool и pyserial. Для компиляции использовался [исходный код Rockchip](https://github.com/rockchip-linux/rkdeveloptool/tree/304f073752fd25c854e1bcf05d8e7f925b1f4e14). Команды ниже предполагают, что зависимости уже установлены.

```bash
set -euo pipefail
umask 077
archive=rk3528-usb-ubuntu-noble-core-6.1-arm64-20260914.zip
grep -F "  $archive" sha256sum.txt | shasum -a 256 -c -
echo "dbd2db2de74718e71cc66f3333442bc78c7fd21713ad92f8d127f1c05056082a  $archive" | shasum -a 256 -c -
unzip -p "$archive" "${archive%.zip}/MiniLoaderAll.bin" > MiniLoaderAll.bin
echo 'ec7b40d8fda20ebfc5fc81b5add9515793c987b45376c8deb85be0cc29e01a52  MiniLoaderAll.bin' | shasum -a 256 -c -
curl -fLsS https://github.com/rockchip-linux/rkdeveloptool/archive/304f073752fd25c854e1bcf05d8e7f925b1f4e14.tar.gz -o rkdev.tar.gz
echo '389ba41af6986c16f1eeebdc1febcb0bf4b8acb7abd694d3d652e78504215843  rkdev.tar.gz' | shasum -a 256 -c -
mkdir src
tar -xzf rkdev.tar.gz -C src --strip-components=1
(cd src && autoreconf -i && ./configure && make -j3 'CXXFLAGS=-O2 -Wno-error=vla-cxx-extension')
rk="$PWD/src/rkdeveloptool"
```

## Вход в Maskrom

Штатно выключите установленную систему, отключите питание и извлеките microSD. Подключите отдельный USB–UART по [схеме платы](../../../reference/hardware.md#uart), только землю, TX и RX. Питание с адаптера не подключайте. Отключите остальные цели прошивки. Для первого входа достаточно UART, Ethernet можно отключить. Зажмите MASK, подключите кабель USB-C с передачей данных от Mac, через три секунды отпустите MASK. В [инструкции производителя](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2) описан RKDevTool на Windows. В этом опыте использовались macOS и кабель C ↔ C.

```bash
"$rk" ld
```

Продолжайте только при одном устройстве `2207:350c` в Maskrom. Один раз отправьте загрузчик в оперативную память.

```bash
"$rk" db MiniLoaderAll.bin
sleep 5
"$rk" rci
"$rk" rid
"$rk" rfi
```

Проверьте RK3528 (`38 32 35 33`), тип EMMC (`45 4D 4D 43`) и ёмкость `488554496 Sectors`. При расхождении остановитесь. Даже при успешном чтении `ld` может показывать Maskrom. Не повторяйте `db` по этому признаку.

## Проверка до записи

Следующие команды считывают данные с платы. Временный файл `rootfs-before.bin` оставьте на Mac до конца проверки. Параметры рассчитаны только на указанный выше носитель и исходную установку.

```bash
mkdir before-noble
"$rk" rl 0 286720 before-noble/lba0-to-rootfs.bin
"$rk" rl 488554463 33 before-noble/gpt-secondary.bin
"$rk" rl 286720 4587520 rootfs-before.bin
shasum -a 256 rootfs-before.bin > before-noble/rootfs.sha256
python3.12 -IB prepare.py
```

Дождитесь `PREPARED`. Программа проверяет распаковку, начальные адреса, размеры ext4, обе GPT, загрузчик, исходную ОС и суммы восьми файлов для записи. Она работает только с файлами на компьютере.

**Не копируйте адрес userdata из config.cfg.** В этом ZIP поле содержит `0x49e000`. Развёрнутый rootfs занимает 4 587 520 секторов с `0x46000`. Следующий свободный сектор — `0x4a6000`, как в `parameter.txt` и обеих GPT. Использование первого значения для прямой записи пересекло бы последние 16 МиБ rootfs. Поведение программы Windows при таком расхождении не проверяли.

## Запись и сверка

**С этого шага текущая система и данные на eMMC будут заменены.** Оставьте плату подключённой до успешной сверки. Границы берутся из проверенного комплекта. Вручную подставлять другие адреса нельзя. Выполняйте в той же оболочке Bash, с включённым `set -euo pipefail`. При ошибке оставьте питание включённым, запишите последний успешный шаг. Не запускайте весь блок повторно вслепую.

```bash
(
  set -euo pipefail
  test "$(shasum -a 256 manifest.json | cut -d' ' -f1)" = f75f90cb70a167d43b85234f8b6cb929711a89bd3fc93004204774e16ff7ee72
  test -n "$rk" && test -x "$rk"
  mkdir readback
  dd if=before-noble/lba0-to-rootfs.bin of=readback/gpt.expected bs=512 count=34
  check_target() {
    local list
    list=$("$rk" ld)
    test "$(printf '%s\n' "$list" | grep -c 'DevNo=')" = 1
    printf '%s\n' "$list" | grep -i 'Vid=0x2207,Pid=0x350c'
    "$rk" rci | grep '38 32 35 33'
    "$rk" rid | grep '45 4D 4D 43'
    "$rk" rfi | grep '488554496 Sectors'
    "$rk" rl 0 34 readback/gpt.bin
    "$rk" rl 488554463 33 readback/backup.bin
    cmp readback/gpt.expected readback/gpt.bin
    cmp before-noble/gpt-secondary.bin readback/backup.bin
  }
  check_target
  "$rk" rl 64 604 readback/idbloader.img
  cmp noble.raw/idbloader.img readback/idbloader.img
  python3.12 -IB - <<'PY'
import hashlib, json, pathlib
for name, data in json.loads(pathlib.Path("manifest.json").read_text()).items():
    if name.endswith(".img"):
        with (pathlib.Path("noble.raw") / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != data["sha256"]:
                raise SystemExit("Повреждён файл " + name)
PY
  while read -r part start count; do
    check_target
    test "$(stat -f %z "noble.raw/$part.img")" = "$((count * 512))"
    "$rk" wl "$start" "noble.raw/$part.img"
    "$rk" rl "$start" "$count" "readback/$part.img"
    cmp "noble.raw/$part.img" "readback/$part.img"
    echo "Совпало $part"
  done <<'PARTS'
uboot 16384 8192
misc 24576 8192
dtbo 32768 8192
resource 40960 32768
kernel 73728 81920
boot 155648 65536
rootfs 286720 4587520
userdata 4874240 409600
PARTS
  check_target
  "$rk" rl 64 604 readback/idbloader-after.img
  cmp noble.raw/idbloader.img readback/idbloader-after.img
  echo 'Проверены восемь образов, загрузчик и GPT'
)
```

Команды сгруппированы для повторения и дополнены явной проверкой типа eMMC через `rid`. На стенде те же вызовы `wl` и `rl` выполнялись из Python, большие разделы при чтении разбивались на блоки по 128 МиБ. Независимый повтор приведённого блока на плате не проводился. Успех сверки ещё не подтверждает запуск Linux.

## Холодный старт

Подключите терминал к порту адаптера на Mac. Найдите его по `ls /dev/cu.*`, используйте 1 500 000 бит/с, 8N1 без управления потоком. Например, если в используемом Python установлен pyserial, выполните в отдельном окне Bash следующие команды.

```bash
read -r -p 'Путь к порту ST-Link на Mac: ' port
python3.12 -m serial.tools.miniterm "$port" 1500000 --eol CR --raw
```

Если после записи Linux уже запустился, сначала выполните на плате `sudo poweroff` и дождитесь завершения выключения. После успешной сверки в загрузчике или полного выключения Linux отсоедините кабель прошивки. Оставьте UART подключённым. Через 10 секунд подайте питание от отдельного блока без нажатия MASK и без microSD. Дождитесь входа в Linux. Войдите под `pi` со штатным паролем из [FriendlyCore User Account](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2). Сетевое подключение для проверки не требуется. Выполните в консоли платы следующие команды.

```sh
cat /etc/os-release
uname -srvm
cat /proc/device-tree/model
echo
tr ' ' '\n' </proc/cmdline | grep -E '^(root|storagemedia|androidboot.storagemedia)='
findmnt -no SOURCE,FSTYPE,OPTIONS -T /
lsblk -bo NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
for d in /sys/block/mmcblk*/device/type; do echo "$d $(cat "$d")"; done
ls -1 /sys/fs/ext4 | grep mmc
systemctl is-system-running
```

Проверьте Ubuntu 24.04.3, ядро 6.1.141, `storagemedia=emmc` и раздел p8 на контроллере MMC. Номер устройства заранее не фиксируйте. Корень может отображаться как OverlayFS, проверьте нижний слой и раздел p9 с данными. Установите собственный пароль до подключения платы к сети. Для следующей смены ОС сначала штатно выключите Linux.
