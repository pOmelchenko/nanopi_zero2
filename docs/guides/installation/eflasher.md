# FriendlyElec Core 20260914 — работа с двумя образами

[Debian 13](friendlyelec-debian.md) · [Ubuntu 24.04](friendlyelec-ubuntu.md) · [Инструкция производителя](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2#Flash_Official_OS_to_eMMC)

**Рабочая SD** загружает Linux с карты и позволяет проверить плату, не меняя eMMC. **eFlasher** загружает установщик, который автоматически заменяет разметку и данные **всей eMMC**. Для него достаточно одного установочного образа, настройки с рабочей карты не копируются.

<a name="storage"></a>

## Как различить системы

В сеансе SSH на целевой ОС проверьте носитель. На обеих системах под корнем виден OverlayFS. Каталог `/data` может быть скрыт, хотя слой записи работает. Сверяйте аргументы ядра, типы устройств в sysfs и **оба** активных раздела ext4.

```bash
cat /etc/os-release
uname -rv
tr ' ' '\n' </proc/cmdline | grep -E '^(storagemedia|androidboot.storagemedia|root)='
findmnt -no SOURCE,FSTYPE,OPTIONS -T /
lsblk -bo NAME,TYPE,SIZE,FSTYPE,PARTLABEL,MOUNTPOINTS
ls /sys/fs/ext4
for d in /sys/block/mmcblk[0-9]; do
    readlink -f "$d"
    cat "$d/device/type"
done
tr -d '\0' </proc/device-tree/model
echo
```

- У рабочей карты ожидайте `storagemedia=sd`, контроллер `ffc30000.mmc`, тип SD и разделы p8/p9 одного диска. В испытаниях корень был на `mmcblk0p8`.
- У установленной ОС ожидайте `storagemedia=emmc`, контроллер `ffbf0000.mmc`, тип MMC, p8 и p9 на eMMC. На стенде это `mmcblk2`. После извлечения карты второго носителя SD быть не должно.

При другой разметке или неоднозначном источнике загрузки остановитесь. Метка `resource` может быть на обоих дисках. Для проверки установки этих данных достаточно.

<details>
<summary>Дополнительно для испытаний — исходное состояние устройств</summary>

```bash
tr -d '\0' </proc/device-tree/aliases/spi1
echo
tr -d '\0' </proc/device-tree/spi@ff9d0000/status
echo
ls /sys/bus/spi/devices/
grep -H . /sys/class/input/event*/device/name
grep -H . /sys/class/thermal/thermal_zone*/{type,temp}
cat /proc/swaps
```

До настройки SPI1 отключена, есть два устройства АЦП и показания `soc-thermal`.

</details>

<a name="install"></a>

## Установка на eMMC

1. Убедитесь, что знаете модель и ёмкость заменяемой eMMC, нужные данные скопированы и доступны вне платы. Проверьте возможность загрузиться с обычной SD. При одной карте сохраните её проверенный архив и имейте отдельный ридер. Для важных данных одной загрузочной карты недостаточно.
2. Если запущена рабочая SD, выполните `sudo poweroff`, дождитесь остановки, снимите питание и выньте её. Запишите и проверьте на компьютере [отдельный образ eFlasher](card.md) из руководства вашей ОС. При одной карте эта запись заменяет рабочую SD.
3. Подключите ридер повторно. На разделе exFAT проверьте `eflasher.conf` и файлы каталога, указанного в `autoStart`. Для этого выпуска ожидаются `autoExit=false` и `autoRebootWhenSDBeEjected=true`. В `info.conf` проверьте `require-board=rk3528`, `version=20260914` и `os-id` нужной ОС. В `parameter.txt` проверьте разметку GPT. Первые загрузочные разделы двух установщиков совпадают, по ним ОС определить нельзя. При другом режиме или расхождении не загружайте карту.
4. Извлеките карту штатно. Только если eMMC можно стереть, вставьте карту в обесточенную NanoPi, подключите Ethernet и подайте питание. Запись стартует автоматически. SYS сначала мигает медленно, при записи быстро и после завершения снова медленно. Дождитесь **всей последовательности**. Если начало пропущено, [проверьте состояние по SSH](#status). Не выключайте питание и не вынимайте карту во время записи.
5. Только при подтверждённом успехе выньте карту, оставив питание подключённым. При указанной настройке плата сама перезапустится. Больше не вставляйте eFlasher при включении. Вернитесь к шагу 4 для [Debian](friendlyelec-debian.md#ready) или [Ubuntu](friendlyelec-ubuntu.md#ready).
6. При сбое сохраните сообщение и этап. Убедитесь, что запись закончилась. Для диагностики загрузите [обычную SD и начните с чтения](../troubleshooting.md#restore-the-emmc-resource-partition-from-microsd). Не перезапускайте автоматически установщик.

<a name="status"></a>

## Как проверить завершение по SSH

На доверенной сети воспользуйтесь [входом в eFlasher](https://wiki.friendlyelec.com/wiki/index.php/EFlasher#Remote_Login_to_eFlasher). Это временная система установщика. В ней выполните только чтение.

```bash
tr -d '\0' </proc/device-tree/model
echo
findmnt -no SOURCE -T /
lsblk -bo NAME,TYPE,SIZE,FSTYPE,PARTLABEL,MOUNTPOINT
tail -n 16 /tmp/eflasher-gui.log
cat /tmp/sd_monitor.json
```

Сопоставьте модель, ёмкость eMMC и выбранный каталог. Ожидаются успешные записи, `all done.` в конце журнала и `waiting_user` без ошибки. Одного разрыва SSH или медленного мигания недостаточно. Во время испытаний до извлечения дополнительно сравнили обе GPT и девять записанных образов на [Debian](../../reference/validation/friendlyelec-debian-2026-12-14.md#installation-and-readback) и [Ubuntu](../../reference/validation/friendlyelec-ubuntu-2026-12-14.md#installation-and-readback).
