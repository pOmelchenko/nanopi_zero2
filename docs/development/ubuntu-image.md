# Полный eFlasher-образ FriendlyElec Ubuntu

В примерах SSH и SCP откройте Bash на компьютере и задайте адрес платы командой `read -r -p "Адрес платы: " BOARD`. Сверьте пользователя и отпечаток SSH при первом входе.

Для проверки штатного образа с нуля выберите [установку Ubuntu с microSD через штатный eFlasher](clean-images/friendlyelec-ubuntu.md).
Сборка своего образа — отдельный опыт.

**Стадия разработки.** Для `ubuntu-noble-core-arm64` описан порядок сборки.
Полный комплект ещё не собирали и не устанавливали на плату.
Испытания отслеживает [№8](https://github.com/pOmelchenko/nanopi_zero2/issues/8).
На заводской Ubuntu проверена [сборка resource.img на плате](../guides/resource-image.md).
Версии исходников и патчи указаны в [описании зависимости](../../tools/dependencies/friendlyelec-kernel/README.md).
Пути `tools/` отсчитываются от корня репозитория.

## Собрать полный образ

Ядро, `resource.img`, модули и корневая файловая система образуют единый комплект.
Сравните этот способ с другими вариантами в [матрице ОС](../reference/os-matrix.md).

Собирайте образ в Linux x86_64 или ARM64. FriendlyElec рекомендует Ubuntu
20.04 или новее.

<a name="1-получить-официальный-комплект-и-kernel"></a>

### 1. Получить официальный комплект и ядро

```bash
git clone --depth 1 --branch kernel-6.1.y \
  https://github.com/friendlyarm/sd-fuse_rk3528.git
cd sd-fuse_rk3528

wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/ubuntu-noble-core-arm64-images.tgz
tar xvzf ubuntu-noble-core-arm64-images.tgz

git clone --depth 1 --branch nanopi6-v6.1.y \
  https://github.com/friendlyarm/kernel-rockchip.git \
  kernel-rk3528
```

При проверке 01.08.2026 использовали следующие версии исходников.

```text
friendlyarm/kernel-rockchip
221af17f44d3b513b53b694d5b41614e53c5ab1b

friendlyarm/sd-fuse_rk3528
b35de9f870e0a0702ea33369154c9ec12494bcd1
```

Если HEAD веток изменился, повторите `git apply --check` и проверьте
SPI-разделы DTS.

### 2. Применить изменение DTS

```bash
NANOPI_SPI_REPO=/path/to/nanopi-zero2-spi
PATCH="$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1.patch"
# Для подключённого XPT2046 используйте общий патч вместо варианта только для дисплея:
# PATCH="$NANOPI_SPI_REPO/tools/dependencies/friendlyelec-kernel/official-friendlyelec-spi1-touch.patch"

git -C kernel-rk3528 apply --check \
  "$PATCH"

git -C kernel-rk3528 apply \
  "$PATCH"

git -C kernel-rk3528 diff --check
git -C kernel-rk3528 diff -- \
  arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts
```

Патч меняет только `rk3528-nanopi-rev01.dts`. В ядре производителя уже заданы
`CONFIG_SPI_ROCKCHIP=y` и `CONFIG_SPI_SPIDEV=y`. Менять настройки драйверов
для spidev не потребуется. Для варианта с тачскрином доступны
`CONFIG_TOUCHSCREEN_ADS7846=m` и установленный `ads7846.ko`.
В готовой корневой файловой системе добавьте `ads7846` в `/etc/modules-load.d/`.

<a name="3-собрать-kernel-и-resourceimg"></a>

### 3. Собрать ядро и resource.img

```bash
BUILD_THIRD_PARTY_DRIVER=0 \
KERNEL_SRC="$PWD/kernel-rk3528" \
./build-kernel.sh ubuntu-noble-core-arm64
```

Скрипт обновляет в `ubuntu-noble-core-arm64`:

```text
kernel.img
resource.img
rootfs.img с соответствующими модулями ядра
```

### 4. Собрать установщик eMMC

```bash
wget \
  https://downloads.friendlyelec.com/os-images/rk3528/images/emmc-flasher-images.tgz
tar xvzf emmc-flasher-images.tgz

./mk-emmc-image.sh ubuntu-noble-core-arm64 autostart=yes
```

Ожидаемый результат:

```text
out/rk3528-eflasher-ubuntu-noble-core-6.1-arm64-YYYYMMDD.img
```

**При загрузке с такой карты `autostart=yes` автоматически запустит перезапись
eMMC.** Сохраните данные и подготовьте способ восстановления. Запишите образ
на microSD и установите систему на eMMC по инструкции FriendlyElec.

## Обновление только resource.img на тестовой плате

Обновление одного раздела быстрее полной установки, но при ошибке плата может
перестать загружаться. Используйте этот вариант только для разработки при наличии
UART и загрузочной карты восстановления.

Скопируйте собранный файл на плату.

```bash
scp ubuntu-noble-core-arm64/resource.img \
  "pi@${BOARD:?Укажите адрес платы}":/home/pi/resource.img.new
```

На обследованной плате `resource` — `/dev/mmcblk2p4`. Перед записью проверьте
это повторно.

```bash
lsblk -o NAME,PATH,SIZE,PARTLABEL,FSTYPE,MOUNTPOINTS /dev/mmcblk2
lsblk -n -o PARTLABEL /dev/mmcblk2p4
```

Вторая команда обязана вывести только:

```text
resource
```

Сначала сохраните текущий раздел.

```bash
sudo dd \
  if=/dev/mmcblk2p4 \
  of=/home/pi/resource.img.before-spi \
  bs=1M status=progress conv=fsync

sha256sum /home/pi/resource.img.before-spi
sha256sum /home/pi/resource.img.new
```

Только после проверки PARTLABEL и резервной копии запишите новый ресурс.

```bash
sudo dd \
  if=/home/pi/resource.img.new \
  of=/dev/mmcblk2p4 \
  bs=1M status=progress conv=fsync

sync
sudo reboot
```

На другой разметке нельзя вслепую использовать `/dev/mmcblk2p4`: запись не в
тот раздел может сделать систему незагружаемой.

## Проверка готового решения

После сборки и установки выполните [проверки Ubuntu](../guides/ubuntu-spi.md),
сохраните версии и хеши образов, результаты холодной загрузки, дисплея,
тачскрина и восстановления. До этого полный образ остаётся сборочным вариантом.
