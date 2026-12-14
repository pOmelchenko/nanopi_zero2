# FriendlyElec Debian 13: сборочный маршрут SPI1

**Стадия разработки.** Для зафиксированных исходников проверены DTS, применимость
патча и скрипты сборки. Изменённый Debian на плате ещё не запускали.
Для [№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) начните со
[штатного Debian с microSD на eMMC](clean-images/friendlyelec-debian.md).
Сборка собственного установщика не входит в первый запуск.

Локальные пути `tools/` разрешаются от корня репозитория.
[Загрузочная схема](../reference/boot.md), [проводка](../reference/hardware.md)
и [версии исходников](../../tools/dependencies/friendlyelec-kernel/README.md)
задают входные условия. Для работы на уже проверенной системе выберите
[FriendlyElec Ubuntu](../guides/ubuntu-spi.md).

Use [500 kHz on this harness](../reference/validation/README.md#ili9341-transfer-comparison).
For the distribution files, follow the [stock Debian guide](../guides/friendlyelec-debian.md).
The full image build below is a separate experiment.

## Официальный Debian 13

Перед началом сверьтесь с [матрицей ОС](../reference/os-matrix.md).

### 1. Получить исходники и комплект образа

Собирайте образ в Linux x86_64 или ARM64. FriendlyElec рекомендует Ubuntu
20.04 или новее.

```bash
git clone --depth 1 --branch kernel-6.1.y \
  https://github.com/friendlyarm/sd-fuse_rk3528.git
cd sd-fuse_rk3528

wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/debian-trixie-core-arm64-images.tgz
tar xvzf debian-trixie-core-arm64-images.tgz

git clone --depth 1 --branch nanopi6-v6.1.y \
  https://github.com/friendlyarm/kernel-rockchip.git \
  kernel-rk3528
```

Если вершины веток отличаются от зафиксированных коммитов, повторно проверьте
узлы SPI в DTS и применимость патча.

<a name="2-применить-общий-vendor-patch"></a>

### 2. Применить патч к DTS производителя

```bash
NANOPI_SPI_REPO=/path/to/nanopi-zero2-spi

git -C kernel-rk3528 apply --check \
  "$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch"

git -C kernel-rk3528 apply \
  "$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch"

git -C kernel-rk3528 diff --check
git -C kernel-rk3528 diff -- \
  arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
```

<a name="3-собрать-kernel-resourceimg-и-rootfs"></a>

### 3. Собрать ядро, resource.img и корневую файловую систему

```bash
BUILD_THIRD_PARTY_DRIVER=0 \
KERNEL_SRC="$PWD/kernel-rk3528" \
./build-kernel.sh debian-trixie-core-arm64
```

Скрипт обновляет `kernel.img`, `resource.img` и модули ядра в `debian-trixie-core-arm64`.

<a name="4-собрать-установщик-очищенной-emmc"></a>

### 4. Собрать установщик eFlasher для eMMC

```bash
wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/emmc-flasher-images.tgz
tar xvzf emmc-flasher-images.tgz

./mk-emmc-image.sh debian-trixie-core-arm64 autostart=yes
```

Ожидаемый образ:

```text
out/rk3528-eflasher-debian-trixie-core-6.1-arm64-YYYYMMDD.img
```

**При загрузке с такой карты `autostart=yes` автоматически запустит перезапись
eMMC.** До установки сохраните данные и подготовьте способ восстановления.
Запишите образ на microSD для установки через eFlasher. Полный комплект
сохраняет согласованность ядра, DTB и модулей.

### 5. Проверить систему

```bash
cat /etc/os-release
uname -a

od -An -tc /proc/device-tree/spi@ff9d0000/status
ls -l /sys/class/spi_master/
ls -l /dev/spidev*

gpiodetect
gpioinfo /dev/gpiochip4
```

Ожидаются `okay` и `/dev/spidev1.0`. Фактическое имя всегда имеет приоритет:
номер до точки передаётся тесту через `--bus`, после точки — через `--device`.

<a name="6-скопировать-тест-установить-runtime-и-вывести-текст"></a>

### 6. Скопировать тест, установить зависимости и вывести текст

Скопируйте скрипт с рабочей станции из корня репозитория.

```bash
scp tools/target/test_ili9341.py root@192.168.1.88:/root/
```

Следующие команды выполните на NanoPi.

```bash
apt-get update
apt-get install -y \
  fonts-dejavu-core \
  gpiod \
  python3 \
  python3-libgpiod \
  python3-pil \
  python3-spidev \
  spi-tools

python3 -c \
  'from gpiod.line import Direction, Value; print("libgpiod v2 API: OK")'

python3 /root/test_ili9341.py \
  --gpiochip /dev/gpiochip4 \
  --dc 22 --reset 0 \
  --bus 1 --device 0 --speed 500000 \
  --text 'Привет чат! Чо как?'
```

Перед запуском сверьте GPIO4 и `/dev/gpiochip4`. При другой нумерации укажите
фактический путь. Смещения RESET=0 и DC=22 сохраняются. **Не используйте линии
19/20/21** — в DTS производителя они связаны с ШИМ-регуляторами GPU, CPU и логики.

## Критерии проверки

Соберите полный образ, сохраните его хеш, загрузите на NanoPi и проверьте
фактический SPI-путь и GPIO, тестовую таблицу и UTF-8, доступ по SSH,
перезагрузку и восстановление. Тачскрин требует отдельной проверки.
Запишите результаты в [справочнике проверок](../reference/validation/README.md).

## Источники

- [Справочник FriendlyElec по NanoPi Zero2](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2)
- [Ядро FriendlyElec 6.1](https://github.com/friendlyarm/kernel-rockchip/tree/nanopi6-v6.1.y)
- [FriendlyElec sd-fuse RK3528](https://github.com/friendlyarm/sd-fuse_rk3528/tree/kernel-6.1.y)
- [Debian 13 python3-libgpiod](https://packages.debian.org/trixie/python/python3-libgpiod)
