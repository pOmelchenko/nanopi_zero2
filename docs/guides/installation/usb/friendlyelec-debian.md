# Установка FriendlyElec Debian 13 с Mac на NanoPi Zero2 через USB-C

[Матрица ОС](../../../reference/os-matrix.md#usb) · [Протокол испытания](../../../reference/validation/usb/friendlyelec-debian-2026-12-15.md) · [Суммы файлов](../../../../tools/host/usb/friendlyelec-debian/reference-manifest.json) · [Задача №31](https://github.com/pOmelchenko/nanopi_zero2/issues/31)

На стенде Debian 13.3 с ядром `6.1.141 #61` загрузился с eMMC без microSD от отдельного блока питания. Вход через UART прошёл успешно.

Этот способ заменяет FriendlyElec Ubuntu 24.04 Core выпуска 20260914 на Debian 13 Trixie Core того же выпуска. Он рассчитан на RK3528 и eMMC на **250 139 901 952 байта** с проверенной разметкой Ubuntu. При другой исходной системе, другом размере eMMC или несовпадении сумм остановитесь. Установка на пустой накопитель и другие модели не испытывалась.

**Старая система и файлы на eMMC будут потеряны.** Сохраните нужные данные на другом носителе. Для восстановления подготовьте обычную загрузочную карту NanoPi Zero2 и ридер. Автоматический eFlasher может сам начать запись, оставьте его вне платы. Никакая microSD для установки по USB не нужна.

Файлы для Mac возьмите из одной ревизии. Сверьте их по [контрольным суммам](../../../../tools/SHA256SUMS) для `tools/host/usb/friendlyelec-debian/`. У разных систем совпадают имена скриптов, поэтому не смешивайте файлы между инструкциями.

## 1. Подготовить файлы на Mac

Создайте отдельную пустую папку с запасом 8 ГиБ и положите в неё [prepare.py](../../../../tools/host/usb/friendlyelec-debian/prepare.py), [transfer.py](../../../../tools/host/usb/friendlyelec-debian/transfer.py), [USB-комплект Debian](https://drive.google.com/file/d/1hXTA5TE3H3XA3DzJCixrMzH1gnpwwZv3/view) и [sha256sum.txt](https://drive.google.com/file/d/14-rrnfrppCNPTXGZu8jhrrp2PJB8GqRq/view) из [каталога производителя](https://drive.google.com/drive/folders/1-XAFVH-ycd6rhTULoVZfCkYEfmsU6WC8). Скрипт сам создаст `manifest.json`. Файл `reference-manifest.json` служит только для сравнения. Откройте Bash в этой папке.

На стенде использовали Mac с Apple Silicon, Python 3.12 и libusb. Для сборки нужны инструменты разработчика Xcode, autoconf, automake, libtool и pkg-config. При наличии Homebrew недостающие зависимости можно поставить командой `brew install python@3.12 libusb autoconf automake libtool pkg-config`. Дальше все команды, кроме консольной проверки Linux, выполняются на Mac.

```bash
set -euo pipefail
umask 077
python3.12 -IB prepare.py
```

Дождитесь `PREPARED` и суммы `fccaf1afe9fc68faf26b7aec6d558974087f62e8623f1e5260e5af4645d0ae7c`. [Подготовка](../../../../tools/host/usb/friendlyelec-debian/prepare.py) проверяет ZIP и девять образов по [испытанию Debian](https://github.com/pOmelchenko/nanopi_zero2/blob/639a2b03828302081bbfccc7f2f0b1cb15ba543f/docs/reference/validation/friendlyelec-debian-2026-12-14.md), разворачивает разреженные образы, создаёт в `debian.raw` обе GPT по `parameter.txt` и сверяет границы. Из-за новых GUID суммы самих таблиц между установками различаются.

**Особенность этого архива.** В `config.cfg` для userdata записано `0x49e000`. Для прямой записи нужно `0x3a6000`. Такое начало указано в `parameter.txt` и следует из размера ext4 системного раздела. Скрипт проверяет это до доступа к eMMC. Не переносите адреса вручную из Windows-конфигурации или другой версии ОС.

## 2. Собрать утилиту Rockchip

Проверенная версия [rkdeveloptool](https://github.com/rockchip-linux/rkdeveloptool/tree/304f073752fd25c854e1bcf05d8e7f925b1f4e14) собирается локально. Скрипт установки ожидает её по пути `./src/rkdeveloptool`.

```bash
curl -fLsS https://github.com/rockchip-linux/rkdeveloptool/archive/304f073752fd25c854e1bcf05d8e7f925b1f4e14.tar.gz -o rkdev.tar.gz
echo '389ba41af6986c16f1eeebdc1febcb0bf4b8acb7abd694d3d652e78504215843  rkdev.tar.gz' | shasum -a 256 -c -
mkdir src
tar -xzf rkdev.tar.gz -C src --strip-components=1
(cd src && autoreconf -i && ./configure && make -j3 'CXXFLAGS=-O2 -Wno-error=vla-cxx-extension')
python3.12 -IB transfer.py check
```

## 3. Подключить плату

Штатно выключите Linux через `sudo poweroff`, дождитесь выключения и отключите питание. Извлеките карту. Оставьте на Mac только одну цель прошивки Rockchip. Для наблюдения нужен отдельный адаптер UART по [схеме платы](../../../reference/hardware.md#uart). Подключите GND, TX и RX, оставьте питание адаптера неподключённым. Ethernet не требуется.

Удерживая MASK, подключите USB-C платы к Mac кабелем с передачей данных. Через три секунды отпустите MASK. В [руководстве FriendlyElec](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2) описан RKDevTool на Windows. Здесь проверяем отдельный путь с кабелем C ↔ C и macOS.

```bash
./src/rkdeveloptool ld
```

Должно быть одно устройство `2207:350c` в режиме Maskrom. Если вы впервые подключили выключенную плату с MASK, загрузите MiniLoader в оперативную память один раз.

```bash
./src/rkdeveloptool db debian.raw/MiniLoaderAll.bin
sleep 5
./src/rkdeveloptool rci
./src/rkdeveloptool rid
./src/rkdeveloptool rfi
```

Проверьте сигнатуру RK3528 `38 32 35 33`, тип EMMC `45 4D 4D 43` и объём `488554496 Sectors`. После успешного запуска MiniLoader команда `ld` может по-прежнему выводить Maskrom. Ориентируйтесь на ответы трёх запросов выше.

## 4. Сверить исходную установку

```bash
python3.12 -IB -u transfer.py inspect
```

Скрипт дважды считывает первые 140 МиБ и последние 33 сектора, сверяет разметку и SHA-256 исходного системного раздела. В `before-trixie` сохранены загрузочная область и резервная GPT. В копию не входят rootfs и пользовательские данные. Дождитесь сообщения «Ubuntu и загрузочные данные проверены». С этого момента не переставляйте кабели.

## 5. Заменить систему и проверить запись

**Следующая команда стирает eMMC.** Убедитесь, что резервные копии вне платы и можно заменить всю систему.

```bash
caffeinate -i "$(command -v python3.12)" -IB -u transfer.py --erase-emmc-install-debian
```

После `ef` проверяются первые 140 МиБ и контрольные участки на диске. На стенде сохранились первые 8 МиБ. В этом случае скрипт требует точного совпадения с копией до очистки и сверяет обе сохранившиеся копии загрузчика с Debian. Далее он записывает обе GPT, idbloader и восемь образов разделов. Для каждого выполняется обратное чтение с побайтным сравнением. Дождитесь `VERIFIED 9 + GPT`.

Если возникла ошибка, оставьте питание включённым и сохраните последнюю строку с ошибкой. Не запускайте повторное стирание вслепую. Проверяйте доступность платы через `ld`, `rci` и `rfi`. Для перехода на восстановление с карты сначала отключите питание.

## 6. Проверить холодный старт

Откройте терминал UART до снятия питания. Порт адаптера найдите по `ls /dev/cu.*`. Нужны 1 500 000 бит/с, 8N1, без управления потоком. Если используется pyserial, в отдельном окне Bash можно выполнить следующие команды.

```bash
read -r -p 'Путь к порту UART на Mac: ' port
python3.12 -m serial.tools.miniterm "$port" 1500000 --eol CR --raw
```

После успешной сверки плата остаётся в загрузчике. Отсоедините USB-C от Mac, оставьте UART, через 10 секунд подключите отдельный блок питания без MASK и карты. Войдите в Linux под `pi` с заводским паролем из [раздела Work with Debian Core](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2). В консоли платы проверьте систему.

```sh
cat /etc/os-release
cat /etc/debian_version
uname -srvm
tr ' ' '\n' </proc/cmdline | grep -E '^(root|storagemedia|androidboot.storagemedia)='
findmnt -no SOURCE,FSTYPE,OPTIONS -T /
lsblk -bo NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
for d in /sys/block/mmcblk*/device/type; do echo "$d $(cat "$d")"; done
ls -1 /sys/fs/ext4 | grep mmc
systemctl is-system-running
systemctl --failed --no-pager
```

Ожидаются Debian 13 Trixie и `storagemedia=emmc`. Параметр root должен указывать p8 на носителе типа MMC. Номер устройства может меняться. На корне используется OverlayFS, проверьте активные ext4 на p8 и p9. Перед подключением к сети смените штатный пароль. Для следующей смены ОС штатно выключите Linux.
