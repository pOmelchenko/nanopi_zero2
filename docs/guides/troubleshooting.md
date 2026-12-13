# Диагностика и восстановление NanoPi Zero2

Применимо к конфигурациям из [справочника проверок](../reference/validation/README.md).
Сначала сверить [распиновку и запрет GPIO регуляторов](../reference/hardware.md).

## Дисплей и GPIO

### Плата зависает сразу после запуска скрипта

1. Отключить питание.
2. Убедиться, что `DC` идёт на FPC 25, а `RESET` — на FPC 23.
3. Никогда не передавать скрипту `--dc 19`, `--dc 20`, `--dc 21`,
   `--reset 19`, `--reset 20` или `--reset 21` для `/dev/gpiochip4`.
4. On FriendlyElec Ubuntu start with the [500 kHz pattern](ubuntu-spi.md#check-the-full-pattern-at-500-khz).
   Leave `--read-id` off. The display SDO line is disconnected on the shared harness.

### Подсветка есть, изображения нет

Проверить `CS`, `DC`, `RESET`, MOSI и SCK, затем наличие `/dev/spidev1.0`
в FriendlyElec Ubuntu или `/dev/spidev0.0` в указанной сборке Armbian.
`LED` управляет только подсветкой и сам по себе не подтверждает работу SPI.
MISO для первой проверки можно не подключать.

### Изображение искажено или нестабильно

Check the entire pattern at 500 kHz before changing the harness. Power
off before checking the common ground or shortening wires. Repeat on the
same image after each change.

```bash
# Armbian Debian с пакетным libgpiod v2:
python3 /root/test_ili9341.py --speed 500000

# FriendlyElec Ubuntu с подготовленным venv:
sudo /opt/ili9341/bin/python /home/pi/test_ili9341.py --bus 1 --speed 500000 --hold
```

### Compare ILI9341 address windows

On the [Ubuntu fixture](../reference/validation/README.md#ili9341-transfer-comparison)
stop the previous test with Ctrl+C. Leave the harness in place. Compare
the 500 kHz result above with the same pattern at 1 MHz. Run each test
separately. Inspect the finished image before pressing Ctrl+C.

```bash
cd /home/pi
sudo /opt/ili9341/bin/python test_ili9341.py --bus 1 --speed 1000000 --hold
```

The standard path sets one address window, then sends one TX-only
`writebytes2()` call per row. To repeat the diagnostic from
[#13](https://github.com/pOmelchenko/nanopi_zero2/issues/13), reset the
address window for every row at the same requested clock. This changes
the command sequence and the spacing between rows. Keep image data,
orientation and SPI mode unchanged.

```bash
cd /home/pi
sudo /opt/ili9341/bin/python - <<'PY'
from contextlib import closing
from signal import pause
import test_ili9341 as t

image = t.make_test_pattern(240, 320)
with closing(t.ILI9341("/dev/gpiochip4", 22, 0, 1, 0, 1_000_000, 0)) as display:
    display.initialize()
    for y in range(image.height):
        display.show_region(image.crop((0, y, image.width, y + 1)), 0, y)
    print("Inspect the complete pattern. Press Ctrl+C to finish.", flush=True)
    try:
        pause()
    except KeyboardInterrupt:
        pass
PY
```

Count good and bad frames separately for each configuration. Exclude
frames interrupted by a reboot or reset. Record the first affected row
and whether the diagonals also change color. A complete SPI write only
confirms completion on the host. The display has no readback path on
this [harness](../reference/display-and-touch.md).

### Вместо кириллицы квадраты

```bash
apt-get install --reinstall -y fonts-dejavu-core
ls -l /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
```

## Тачскрин

Проверить подключение CS1/FPC22, MISO/FPC20 и IRQ/FPC4, загрузку `ads7846`
и наличие `ADS7846 Touchscreen`. Имя `/dev/input/eventX` определять по устройству,
а не фиксировать по номеру. Проверка, сообщения vendor-драйвера и признаки
сбоя описаны в [справочнике дисплея и тача](../reference/display-and-touch.md).

## UART

Отладочный UART NanoPi Zero2 работает на нестандартной скорости:

```text
1500000 baud, 8N1
```

В проверенной конфигурации на macOS адаптер появился как
`/dev/cu.usbserial-31110`. `pyserial-miniterm` корректно работал с этой
скоростью, тогда как `screen` мог показывать нечитаемые символы:

```bash
python3 -m serial.tools.miniterm \
  /dev/cu.usbserial-31110 1500000 \
  --raw
```

Если зависла вся SoC, UART также перестаёт отвечать — тогда нужен power cycle.

## Восстановление FriendlyElec Ubuntu

### Restore the eMMC resource partition from microSD

Use the [tested configuration](../reference/validation/README.md#resource-recovery-from-microsd)
only with a matching NanoPi Zero2, kernel and partition layout. Keep stable
power and Ethernet or a UART console (`1500000 8N1`) available. A full eFlasher
installation can overwrite the system. Use a standalone SD boot image with
no automatic installer. See the [media preparation record](https://github.com/pOmelchenko/nanopi_zero2/issues/5#issuecomment-7669966736).

1. Keep two independently verified 16 MiB partition images off the board.
   Record the factory image and the current working image separately, with
   the kernel digest and private media identities. A manual backup may be
   named `resource.img.before-spi`. Installer backups live under
   `/var/lib/nanopi-zero2-spi1/backups/`. Check their contents against
   the saved manifest before selecting an image.
2. With power disconnected, insert the prepared card and boot. Verify the
   rescue marker, SSH host key, kernel and backing device. On this fixture
   the command line reported `storagemedia=sd` and the mounted root came
   from the SD card. Stop if the eMMC supplies any mount, swap or active
   device mapping.

   ```sh
   cat /etc/nanopi-rescue /proc/cmdline
   findmnt -rn -o SOURCE,FSTYPE,TARGET
   lsblk -b -o NAME,PKNAME,PARTLABEL,START,SIZE,MOUNTPOINTS
   cat /proc/swaps
   ```

3. Match both media by type, capacity and saved CID fingerprint in
   `/sys/block/mmcblk*/device/`. **Both drives have a partition called
   `resource`.** Require exactly one match on the verified MMC parent.
   Check its holders in sysfs, start sector (40960 in 512-byte sectors),
   size (16777216 bytes) and full current digest. Check the kernel partition
   against the saved digest. Stop if any identity, extent or byte differs.
4. Copy both images to a private directory on tmpfs. Verify sizes, RSCE
   headers and SHA-256 there. Compare the current partition directly with
   the expected starting image. Open only the verified partition exclusively,
   recheck its device number, size and current bytes, then write the selected
   image in 16 full 1 MiB blocks. Call `fsync` and close it. Stop on any
   short transfer or I/O error. Stay in recovery until readback passes.
5. In the RAM directory, set `target` to the verified partition, `image`
   to the staged replacement and `expected` to its saved SHA-256. Run the
   checks in the same shell. Use a fresh directory without an existing
   `readback.img`. Any failure means stay in recovery.

   ```sh
   set -eu
   test -b "$target"
   test -f "$image"
   test "$(blockdev --getsize64 "$target")" = 16777216
   test "$(stat -c %s "$image")" = 16777216
   dd if="$target" of=readback.img bs=1M count=16 iflag=direct,fullblock status=none
   cmp "$image" readback.img
   printf '%s  %s\n' "$expected" "$image" "$expected" readback.img "$expected" "$target" | sha256sum -c -
   ```

6. Require all three hashes to match the saved replacement digest. Recheck
   the kernel and SD resource, inspect `dmesg` for storage errors, then sync
   and shut down. On this read-only SD system, logind can time out. Use
   `systemctl --no-block --job-mode=replace-irreversibly start poweroff.target`
   and wait for shutdown. Disconnect power before removing the card.
7. Boot without the card. Verify SSH, `storagemedia=emmc`, kernel and resource
   hashes, SPI1 status and input names under `/sys/class/input/event*/device/name`.
   The factory image disables SPI1 and lacks the header button. To return to
   the working configuration, repeat from step 2 with the two roles reversed.
   Test the [display and touch](ubuntu-spi.md) and [button](ubuntu-gpio-button.md)
   physically. Unexpected initial bytes or a damaged boot chain require
   separate diagnosis. The [installer test](https://github.com/pOmelchenko/nanopi_zero2/issues/4)
   has its own acceptance criteria.

If the board also fails to boot from independent media, capture UART output
before considering loader mode or eFlasher. Both require a separate recovery
plan with the appropriate backups and authorization.
