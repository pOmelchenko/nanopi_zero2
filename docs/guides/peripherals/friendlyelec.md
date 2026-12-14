# FriendlyElec — подготовка периферии на eMMC

[Debian 13](../installation/friendlyelec-debian.md) · [Ubuntu 24.04](../installation/friendlyelec-ubuntu.md) · [Схема модуля](../../reference/display-and-touch.md#wiring)

Только для выпуска **20260914** с ядром `6.1.141 #61`. У прежней заводской Ubuntu с ядром #27 другой [состав resource](../../reference/validation/friendlyelec-ubuntu-2026-12-14.md#working-sd-image). Не переносите на неё эти образы. Загрузчик читает один DTB для всей периферии.

Посмотрите [состав четырёх вариантов](#apply), прежде чем что-либо менять. Если нужный вариант уже установлен, переходите к [тесту дисплея](display.md#test), [проверке драйвера тачскрина](#touch) или [кнопки](button.md#test). Для [чтения температуры](temperature.md#friendlyelec) этот раздел менять не нужно.

### Если конфигурацию нужно изменить

Сначала [проверьте источник загрузки](../installation/eflasher.md#storage), оставьте слот пустым и [перенесите инструменты](tools.md), если ещё не сделали этого. До настройки проверьте, что штатная SD доступна для восстановления. Карта eFlasher для этого опасна. Дальнейшие действия зависят от установленной системы.

1. Установите пакеты для [Debian](#debian) или [Ubuntu](#ubuntu).
2. [Сохраните исходный раздел](#backup) и [соберите варианты на компьютере](#build).
3. Если используете сенсор, подключите T_IRQ на обесточенной плате до включения CS1. [Запишите нужный вариант](#apply) и проверьте его после перезагрузки.
4. При необходимости [вернитесь к исходной конфигурации](#undo).

<a name="debian"></a>

## Пакеты Debian 13

В системе уже есть Python 3, evtest, DTC и драйвер температуры. В интерактивном терминале на плате установите недостающие зависимости.

```bash
sudo apt-get update &&
sudo apt-get install --no-install-recommends --no-remove \
    gpiod python3-libgpiod python3-pil python3-spidev fonts-dejavu-core
```

При многократных предупреждениях `Tried to start delayed item` и зависании SSH не запускайте второй APT. Дождитесь восстановления связи. Проверьте `free -h`, `sudo journalctl -k -b | grep -Ei 'oom|killed process'`, `pgrep -a apt-get` и `sudo dpkg --audit`. В [испытании Debian](../../reference/validation/friendlyelec-debian-2026-12-14.md#display-software-and-memory-pressure) ядро завершило APT 3.0.3 после скачивания пакетов. При чистом результате проверки dpkg и отсутствии активной транзакции повторили только команду установки. Не удаляйте файлы блокировок вручную.

```bash
/usr/bin/python3 - <<'PY'
from PIL import Image, ImageFont
import gpiod
import spidev
assert hasattr(gpiod, "request_lines")
print(gpiod.__version__)
ImageFont.truetype("DejaVuSans.ttf", 18).getmask("Привет!")
PY
sudo gpiodetect
sudo gpioinfo -c gpiochip4 0 4 22
sudo gpioinfo -c gpiochip1 12
```

Ожидается доступ к API GPIO v2. Переходите к [копии раздела](#backup).

<a name="ubuntu"></a>

## Пакеты Ubuntu 24.04

Проверьте `python3 -V` (3.12) и свободное место через `df -h / /var/tmp`. В образе включён `noble-proposed`. Для этого запуска используйте только обычные подписанные источники Ubuntu Ports, обновления и исправления безопасности. Блок рассчитан на терминал с sudo. Перед подтверждением проверьте список зависимостей.

```bash
sudo bash -eu <<'APT'
tmp=$(mktemp -d /var/tmp/zero2-apt.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
chmod 0755 "$tmp"
mkdir -p "$tmp/lists/partial"
for suite in noble noble-updates noble-security; do
    echo "deb [arch=arm64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://ports.ubuntu.com/ubuntu-ports $suite main universe"
done >"$tmp/noble.list"
opts=(-o "Dir::Etc::sourcelist=$tmp/noble.list"
      -o Dir::Etc::sourceparts=-
      -o "Dir::State::lists=$tmp/lists"
      -o Dir::Cache::pkgcache= -o Dir::Cache::srcpkgcache=
      -o Acquire::Languages=none -o APT::Update::Error-Mode=any)
apt-get "${opts[@]}" update
apt-get "${opts[@]}" install --no-install-recommends --no-remove \
    python3-venv python3-pil python3-spidev fonts-dejavu-core </dev/tty
APT
```

На компьютере скачайте [готовый пакет gpiod 2.2.1 для CPython 3.12 и Linux aarch64](https://pypi.org/project/gpiod/2.2.1/#files). Сверьте имя файла и SHA-256 с индексом. В том же окне Bash, где [копировали инструменты](tools.md), укажите каталог загрузки. Оставьте `host` и `opts` от сеанса SSH. Массив `opts` из блока APT существует только на плате.

```bash
read -r -p 'Абсолютный путь к каталогу с пакетом: ' downloads
wheel=gpiod-2.2.1-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl
(
    cd "${downloads:?}" &&
    echo "71700d4d2eb7d3b573a01ea7a05a676538fa19d2cf1eab9e4f1f56feceda2754  $wheel" | shasum -a 256 -c - &&
    scp "${opts[@]}" "$wheel" "${host:?}:zero2/"
)
```

После успешного копирования выполните следующий блок в сеансе SSH на плате. Если окружение уже существует, сначала проверьте его без замены.

```bash
(
    set -eu
    cd "$HOME/zero2"
    wheel=gpiod-2.2.1-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl
    test "$(dpkg --print-architecture)" = arm64
    python3 -c 'import sys; assert sys.version_info[:2] == (3, 12)'
    echo "71700d4d2eb7d3b573a01ea7a05a676538fa19d2cf1eab9e4f1f56feceda2754  $wheel" | sha256sum -c
    test ! -e /opt/ili9341
    sudo python3 -m venv --system-site-packages /opt/ili9341
    sudo /opt/ili9341/bin/python -m pip --isolated install \
        --no-index --no-deps --no-cache-dir "./$wheel"
    /opt/ili9341/bin/python -c \
        'from gpiod.line import Direction, Value; import spidev, gpiod, PIL; print(gpiod.__version__)'
)
```

Для дальнейших тестов Ubuntu используйте `/opt/ili9341/bin/python`. В Debian достаточно `/usr/bin/python3`.

<a name="backup"></a>

## Сохраните исходные 16 МиБ

На плате сверьте модель, версию ОС, контроллер и объём eMMC по [проверке разделов](../installation/eflasher.md#storage). В проверенной разметке это `mmcblk2` на `ffbf0000.mmc`, единственный `resource` — p4 с сектора 40960 длиной 32768 секторов по 512 байт. При отличиях, смонтированном разделе, подкачке или зависимых устройствах остановитесь. До первого изменения нужны свободные GPIO4 0, 4, 22 и GPIO1 12. Не используйте FPC24 и линии GPIO4 19–21.

На плате следующий блок **только читает** раздел. Ожидается сумма для `stock.img` из [блока проверки раздела](#apply). Если раздел уже изменён, сохраните его отдельно и найдите исходную копию этой установки.

```bash
(
    set -eu
    umask 077
    p=/dev/mmcblk2p4
    test ! -b /dev/mmcblk0
    grep -qw 'storagemedia=emmc' /proc/cmdline
    grep -qw 'root=/dev/mmcblk2p8' /proc/cmdline
    test "$(cat /sys/block/mmcblk2/device/type)" = MMC
    readlink -f /sys/block/mmcblk2 | grep -q /ffbf0000.mmc/
    test "$(lsblk -nrpo NAME,PARTLABEL | awk '$2=="resource" {print $1}')" = "$p"
    test "$(cat /sys/block/mmcblk2/mmcblk2p4/start)" = 40960
    test "$(sudo blockdev --getsize64 "$p")" = 16777216
    mountpoint=$(lsblk -dnro MOUNTPOINT "$p")
    test -z "$mountpoint"
    holders=$(ls -A /sys/block/mmcblk2/mmcblk2p4/holders)
    test -z "$holders"
    if grep -Fq "$p" /proc/swaps; then exit 1; fi
    dir=$(mktemp -d "$HOME/zero2/resource.XXXXXXXX")
    sudo dd if="$p" bs=1M count=16 iflag=fullblock status=none >"$dir/stock.img"
    test "$(stat -c %s "$dir/stock.img")" = 16777216
    sudo cmp "$p" "$dir/stock.img"
    sha256sum "$dir/stock.img"
)
```

В последней строке видны сумма и путь. На компьютере в Bash из корня репозитория используйте `host` и `opts` из [шага копирования](tools.md). Собирайте варианты только из исходной копии. Перед добавлением кнопки повторите оба блока копирования для рабочего промежуточного состояния в отдельном сеансе с новым каталогом. Пометьте этот файл именем действующего варианта (`spi1.img` или `spi1-touch.img`) после сверки хеша. Не заменяйте им исходный `stock.img`.

```bash
read -r -p 'Абсолютный путь к копии на плате: ' remote_file
saved=$(mktemp -d "$HOME/zero2-stock.XXXXXXXX") || exit 1
STOCK="$saved/stock.img"
scp "${opts[@]}" "$host:$remote_file" "$STOCK" && shasum -a 256 "$STOCK"
```

Сверьте сумму на обоих устройствах. Оставьте оригинал вне платы. Нужна также копия прежней настройки `/etc/modules-load.d/nanopi-xpt2046.conf`, если файл существует.

<a name="build"></a>

## Подготовьте варианты на компьютере

Нужны Bash, Git, компилятор C, patch, DTC (проверен 1.8.1), Python 3 и shasum. Используйте [исходники ядра](https://github.com/friendlyarm/kernel-rockchip/tree/221af17f44d3b513b53b694d5b41614e53c5ab1b) без локальных изменений и отдельный рабочий каталог. Понадобится место под исходники и временные копии. Если исходники уже есть, задайте абсолютный путь в `KERNEL` и пропустите загрузку. Для нового каталога можно получить одну ревизию.

```bash
KERNEL=$(mktemp -d "$HOME/zero2-kernel.XXXXXXXX") || exit 1
git -C "$KERNEL" init &&
git -C "$KERNEL" fetch --depth 1 https://github.com/friendlyarm/kernel-rockchip.git 221af17f44d3b513b53b694d5b41614e53c5ab1b &&
git -C "$KERNEL" checkout --detach FETCH_HEAD
```

В том же Bash из корня репозитория NanoPi проверьте файл `STOCK`. Ожидаются 45 записей, исходное дерево должно побайтно совпасть с чистой сборкой. Каждый патч применяйте к исходному DTS. Кнопку добавляйте к варианту с обеими линиями выбора.

```bash
set -euo pipefail
export LC_ALL=C
: "${KERNEL:?Укажите каталог исходников ядра}"
: "${STOCK:?Укажите файл резервной копии раздела}"
KERNEL=$(cd "$KERNEL" && pwd -P)
assets="$PWD/tools/dependencies/friendlyelec-kernel"
rev=221af17f44d3b513b53b694d5b41614e53c5ab1b
test "$(git -C "$KERNEL" rev-parse HEAD)" = "$rev"
test -z "$(git -C "$KERNEL" status --porcelain)"
shasum -c -a 256 tools/SHA256SUMS
test "$(wc -c <"$STOCK")" -eq 16777216
echo "3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64  $STOCK" | shasum -a 256 -c -
work=$(mktemp -d)
work=$(cd "$work" && pwd -P)
d=arch/arm64/boot/dts/rockchip
name=rk3528-nanopi-rev01
mkdir -p "$work/$d"
cc -O2 "$KERNEL/scripts/resource_tool.c" -o "$work/resource_tool"
"$work/resource_tool" --unpack --image="$STOCK" "$work/original"
test "$(find "$work/original" -type f | wc -l)" -eq 45

build_tree() {
    cc -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
      -I "$KERNEL/include" -I "$KERNEL/$d" "$work/$d/$name.dts" \
      -o "$work/$1.pp"
    dtc -@ -b 0 -I dts -O dtb -o "$work/$1.dtb" "$work/$1.pp"
    shasum -a 256 "$work/$1.dtb"
}
cp "$KERNEL/$d/$name.dts" "$work/$d/"
build_tree base
cmp "$work/base.dtb" "$work/original/$name.dtb"
for variant in spi1 spi1-touch; do
    change="$assets/official-friendlyelec-$variant.patch"
    git -C "$KERNEL" apply --check "$change"
    cp "$KERNEL/$d/$name.dts" "$work/$d/"
    patch -d "$work" -F 0 -p1 <"$change"
    build_tree "$variant"
done
cat "$assets/nanopi-zero2-gpio-button.dtsi" >>"$work/$d/$name.dts"
build_tree all
printf 'Каталог сборки %s\n' "$work"
```

Переупакуйте и снова распакуйте каждый вариант. Сверьте дерево и остальные 44 файла. При любой ошибке остановитесь. Сверяйте также контрольные суммы готовых файлов перед передачей.

```bash
for variant in spi1 spi1-touch all; do
    pack="$work/$variant-files"
    image="$work/$variant.img"
    check="$work/$variant-unpacked"
    cp -R "$work/original" "$pack"
    cp "$work/$variant.dtb" "$pack/$name.dtb"
    (cd "$pack" && "$work/resource_tool" --dtbname --pack --image="$image" *)
    python3 - "$image" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
if not 0 < p.stat().st_size <= 16777216:
    raise SystemExit("Размер образа вне допустимых границ")
with p.open("r+b") as output:
    output.truncate(16777216)
PY
    "$work/resource_tool" --unpack --image="$image" "$check"
    diff -qr "$pack" "$check"
    diff -qr -x "$name.dtb" "$work/original" "$check"
    cmp "$work/$variant.dtb" "$check/$name.dtb"
    shasum -a 256 "$image"
done
```

Сверьте суммы с результатами для [Debian](../../reference/validation/friendlyelec-debian-2026-12-14.md#offline-dtb-comparison) и [Ubuntu](../../reference/validation/friendlyelec-ubuntu-2026-12-14.md#offline-build-comparison). На компьютере в той же оболочке передайте только проверенные файлы в новый каталог. Эту операцию выполняют один раз.

```bash
ssh "${opts[@]}" "$host" 'mkdir -m 700 "$HOME/zero2/images"' &&
scp "${opts[@]}" "$STOCK" "$work/spi1.img" "$work/spi1-touch.img" "$work/all.img" "$host:zero2/images/"
```

<a name="apply"></a>

## Выбор и запись раздела

| Файл | Состав |
| --- | --- |
| `stock.img` | Заводская конфигурация текущей установки, SPI1 отключена |
| `spi1.img` | Только дисплей, CS0 |
| `spi1-touch.img` | Дисплей и тачскрин, CS0 и CS1 |
| `all.img` | Дисплей, тачскрин и кнопка FPC14 |

Проверенные переходы на Debian — `stock.img` → `spi1.img` → `all.img`. На Ubuntu — `stock.img` → `spi1-touch.img` → `all.img`. На обеих ОС проверили возврат с `all.img` на исходный вариант и обратно. Если уже работает нужный вариант, пропустите запись. Для кнопки отдельно от SPI на этих выпусках нет аппаратного подтверждения.

На плате остановите программы дисплея и ввода. Ещё раз сверьте модель, контроллер, карту разделов и фактическую ёмкость. Убедитесь в наличии внешней копии и способа загрузить обычную SD независимо от eMMC. Обеспечьте стабильное питание. Откройте Bash и выполните `cd "$HOME/zero2/images"`. Введите два имени из таблицы, **сначала установленный вариант, затем желаемый**. Команда ниже проверяет файлы и читает раздел. Сверка рассчитана только на указанную выше разметку и версии.

```bash
read -r -p 'Что сейчас записано: ' before
read -r -p 'Какой файл установить: ' after
```

```bash
resource_step() {
  sudo python3 -I - "$before" "$after" "$1" <<'PY'
import fcntl, hashlib, os, stat, subprocess, sys
from pathlib import Path
src, dst, mode = sys.argv[1:]
def check(ok, message):
    if not ok:
        raise SystemExit(message)
def read(p):
    return Path(p).read_text().strip()
hashes = {
    "stock.img": "3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64",
    "spi1.img": "b2d711957129bc438ddd0278d6ec60b5f96af822de652ffc5198be254e3b429c",
    "spi1-touch.img": "0b3b85adc7c8636dd2782036cd82b4deb12708d5395c66fcd4e783fcf689c836",
    "all.img": "32ff31a7dc00873c2920ce14d85a75aa3b9282b43174ba3a7a5107adfe2a540d",
}
def image(name):
    check(name in hashes, "Неизвестный вариант")
    p = Path(name)
    check(p.is_file() and not p.is_symlink() and p.stat().st_size == 16777216, "Файл")
    data = p.read_bytes()
    check(hashlib.sha256(data).hexdigest() == hashes[name], "Сумма файла")
    return data
check(mode in ("check", "write") and src != dst, "Режим или одинаковые файлы")
original, current, wanted = image("stock.img"), image(src), image(dst)
release = set(read("/etc/os-release").splitlines())
check({"ID=debian", "VERSION_CODENAME=trixie"} <= release or
      {"ID=ubuntu", "VERSION_CODENAME=noble"} <= release, "Выпуск ОС")
check(read("/proc/device-tree/model").rstrip("\0") == "FriendlyElec NanoPi Zero2", "Модель")
check(os.uname().release == "6.1.141" and "#61 " in os.uname().version, "Ядро")
check({"storagemedia=emmc", "root=/dev/mmcblk2p8"} <= set(read("/proc/cmdline").split()), "Загрузка")
disk = Path("/sys/block/mmcblk2")
check(list(Path("/sys/block").glob("mmcblk[0-9]")) == [disk], "Проверьте слот")
check(read(disk/"device/type") == "MMC" and "ffbf0000.mmc" in disk.resolve().parts, "Контроллер")
check(all(Path("/sys/fs/ext4/mmcblk2p"+n).is_dir() for n in ("8","9")), "Корень и данные")
part = disk/"mmcblk2p4"
dev = "/dev/mmcblk2p4"
labels = subprocess.check_output(["/usr/bin/lsblk","-nrpo","NAME,PARTLABEL"], text=True)
check([r.split()[0] for r in labels.splitlines() if r.split()[-1:] == ["resource"]] == [dev], "Метка")
check(read(part/"start") == "40960" and read(part/"size") == "32768", "Границы")
check(not list((part/"holders").iterdir()) and dev not in read("/proc/swaps"), "Раздел занят")
check(all(r.split()[2] != read(part/"dev") for r in read("/proc/self/mountinfo").splitlines()), "Смонтирован")
flags = os.O_RDWR if mode == "write" else os.O_RDONLY
fd = os.open(dev, flags | os.O_EXCL | os.O_NOFOLLOW)
try:
    st = os.fstat(fd)
    check(stat.S_ISBLK(st.st_mode) and st.st_rdev == os.makedev(*map(int,read(part/"dev").split(":"))), "Устройство")
    check(os.lseek(fd,0,os.SEEK_END) == len(original), "Размер")
    check(os.pread(fd,len(current),0) == current, "Исходный раздел отличается")
    print("Проверено", dev, src, "→", dst, flush=True)
    if mode == "write":
        step = 1024 * 1024
        for offset in range(0,len(wanted),step):
            check(os.pwrite(fd,wanted[offset:offset+step],offset) == step, "Неполная запись")
        os.fsync(fd)
        fcntl.ioctl(fd, 0x1261)
        check(os.pread(fd,len(wanted),0) == wanted, "Ошибка чтения после записи")
        print("Совпали все 16 МиБ")
finally:
    os.close(fd)
PY
}
resource_step check
```

**Дальше изменится загрузочный раздел.** Только если проверка успешна, имена и направление верны, а копия на другом компьютере проверена, выполните в той же оболочке одну команду.

```bash
resource_step write
```

Дождитесь «Совпали все 16 МиБ». При сбое после начала записи **не перезагружайте плату**. Сохраните сообщение, сравните содержимое с копиями. При частичной записи защита не пропустит повтор вслепую. Потребуется [восстановление](../troubleshooting.md#restore-the-emmc-resource-partition-from-microsd) с исходным файлом именно этой установки.

Для Ubuntu с CS1 до перезапуска выполните [настройку автозагрузки](#module). При откате к штатной конфигурации сначала верните прежнюю политику модуля. После успешного сравнения выполните `sync` и `sudo systemctl reboot`. Подключитесь по SSH и подтвердите [носитель](../installation/eflasher.md#storage), устройства в `/sys/bus/spi/devices/` и ввод по имени.

<a name="touch"></a>

## Если нет тачскрина

На Debian при первом старте с `all.img` устройство CS1 было в дереве, но модуль не загрузился. В отдельной оболочке на плате проверьте наличие узла, псевдонимы и драйвер.

```bash
cs=/sys/bus/spi/devices/spi1.1
test -d "$cs" || exit 1
tr -d '\0' <"$cs/of_node/compatible"
echo
cat "$cs/modalias"
ls -l "$cs/driver" || echo 'На CS1 нет драйвера'
grep -H . /sys/class/input/event*/device/name
/usr/sbin/modinfo -F alias ads7846
/usr/sbin/modprobe -R "$(cat "$cs/modalias")" || echo 'Нет псевдонима модуля SPI'
/usr/sbin/modprobe -n -v ads7846
```

Если нет `spi1.1`, сначала проверьте вариант DTB и загрузку. При `ti,tsc2046`, псевдониме `spi:tsc2046` и доступном `ads7846.ko` загрузите драйвер по имени. Ещё раз записывать раздел не требуется.

```bash
sudo /usr/sbin/modprobe ads7846 &&
sudo udevadm settle --timeout=12 &&
test "$(readlink -f /sys/bus/spi/devices/spi1.1/driver)" = /sys/bus/spi/drivers/ads7846 &&
grep -H -x 'ADS7846 Touchscreen' /sys/class/input/event*/device/name
```

Должна появиться ровно одна строка `ADS7846 Touchscreen`. [Проверьте пять целей](touchscreen.md#test). На Debian автозагрузку включали после успешного теста.

<a name="module"></a>

## Автозагрузка ads7846

Проверьте наличие драйвера командой `/usr/sbin/modinfo ads7846`. Если уже есть правило загрузки, проверьте его и сохраните. Только при отсутствии конфликтов создайте файл на плате.

```bash
conf=/etc/modules-load.d/nanopi-xpt2046.conf
if test -L "$conf" || test -e "$conf"; then
    echo "Проверьте существующий файл перед продолжением."
    ls -l "$conf"
else
    sudo bash -c 'umask 022; set -o noclobber; printf "ads7846\n" >"$1"' bash "$conf"
fi
```

Проверьте `cat "$conf"`. Ожидается строка `ads7846`. После следующей загрузки **до ручной загрузки модуля** проверьте драйверы и имена устройств.

```bash
readlink -f /sys/bus/spi/devices/spi1.0/driver
readlink -f /sys/bus/spi/devices/spi1.1/driver
ls -l /dev/spidev1.0
grep -H . /sys/class/input/event*/device/name
systemctl is-active systemd-modules-load.service
```

Для CS0 ожидается `spidev`, для CS1 — `ads7846`. В варианте `all.img` нужен также один вход `NanoPi Zero2 header button`.

<a name="undo"></a>

## Возврат настроек

1. На загружающейся системе сверяйте текущий и целевой образ по [той же процедуре](#apply). Для полного возврата настроек периферии целевой файл — собственный `stock.img`. Если хотите отключить только кнопку, нужен ранее сверенный промежуточный образ с нужной конфигурацией SPI. Такой частичный откат на плате отдельно не проверяли.
2. Если в целевом варианте нет CS1, выведите из автозагрузки только созданный вами файл. Например, после проверки имени и отсутствия файла назначения используйте `sudo mv -n /etc/modules-load.d/nanopi-xpt2046.conf /etc/modules-load.d/nanopi-xpt2046.conf.disabled`. Сохраните прежние настройки и права, при возврате CS1 восстановите их.
3. После полной сверки перезагрузитесь без карты. На штатной конфигурации ожидайте SSH, отключённую SPI1, только два входа АЦП и показания температуры. Пакеты и учётные записи сохраняются. Если загрузки нет, используйте [обычную SD](../troubleshooting.md#restore-the-emmc-resource-partition-from-microsd), а не eFlasher.

[Проверить дисплей](display.md#test) · [Проверить тачскрин](touchscreen.md#test) · [Проверить кнопку](button.md#test)
