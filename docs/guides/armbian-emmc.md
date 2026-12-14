<a name="boot-the-nanopi-zero2-from-emmc"></a>

# Перенос Armbian на eMMC и загрузка NanoPi Zero2 без карты

Для первой установки с чистой карты откройте [Debian 13](installation/armbian-debian.md) или [Ubuntu 26.04](installation/armbian-ubuntu.md). Здесь подробно разобраны проверка носителей, перенос уже настроенной системы и восстановление доступа при сбое.

В Armbian Community Debian 13 Minimal `26.11.0-trunk.137` испытали два варианта.

- [На карте настроен только доступ](../reference/validation/README.md#clean-armbian-debian) — [перенос до подключения устройств](#clean-transfer).
- [На карте уже работают дисплей, тачскрин и кнопка](../reference/validation/README.md#armbian-on-emmc) — [определите оба носителя](#identify-both-media) и сохраните настройки этой карты.

Для Ubuntu используйте [её контрольные суммы загрузочных файлов](../reference/validation/armbian-ubuntu-2026-12-14.md#first-login-and-transfer).

**Установка заменяет всю таблицу разделов и содержимое eMMC.**
При проверке уже установленной ОС без переустановки переходите
к [проверке запуска](#check-the-cardless-boot).

<a name="clean-transfer"></a>

## Перенос до подключения периферии

Для [Debian 13](installation/armbian-debian.md) и [Ubuntu 26.04](installation/armbian-ubuntu.md)
пройдите первый вход на карте. После перезагрузки убедитесь, что снова можете войти по SSH.
Если настраивали Wi-Fi, убедитесь, что используете адрес беспроводного интерфейса
и тот же ключ узла. Сравните `locale`, `localectl status` и `timedatectl`
до и после переноса. При пустом `LANG` [задайте локаль на карте](installation/access.md#настройки-на-плате). Для сбоя генерации локалей на Debian есть [отдельное решение](../development/clean-images/armbian-debian.md#first-login-locale).

До запуска установщика пройдите [проверку перед заменой](../development/clean-images/README.md#write-gate)
и [определите носители](#identify-both-media). Сохраните нужные данные
вне карты и eMMC. Для возврата к исходной Ubuntu см. [подготовку копии](#prepare-recovery-before-writing).
Если заменяете другую ОС, используйте её фактическую разметку и данные.
Загрузочная карта обеспечивает доступ к плате. Восстановление содержимого
стёртой eMMC потребует отдельной проверенной копии.

<a name="dry-run"></a>

### Пробное копирование с чистой карты

Работайте в той же оболочке Bash от root, где проверяли носители. Следующий блок готовит список файлов и исключений. В №28 установили систему до настройки SPI. Сверили [хеши инструментов](../reference/validation/README.md#backup-and-installation-checks)
и проверили загрузчик на карте по [тем же смещениям](#verify-before-shutdown).
Команды не записывают eMMC.

```bash
set -euo pipefail
work=$(mktemp -d /run/nanopi-migration.XXXXXXXX)
export INSTALL_EXCLUDE="$work/exclude"
cp /usr/lib/armbian-install/exclude.txt "$INSTALL_EXCLUDE"
printf '\n/var/tmp/*\n' >> "$INSTALL_EXCLUDE"
grep -Fx '/ddbr/*' "$INSTALL_EXCLUDE"
mkdir "$work/empty"
rsync -axn --out-format='%n' --exclude-from="$INSTALL_EXCLUDE" / "$work/empty/" > "$work/files"
grep -E '^(etc/(netplan/|ssh/|locale.conf|timezone|passwd)|root/\.ssh/authorized_keys)' "$work/files"
```

Просмотрите `"$work/files"` локально. Проверьте пути SSH именно для
выбранной учётной записи, файлы сети, локали и пользователя. Не включайте
в перенос архивы восстановления, образы дисков и временные данные.
Убедитесь, что загрузочные файлы текущей карты находятся на отдельном
разделе. Установщик скопирует их отдельно.

Для чистой карты переходите сразу к [установке](#install-from-the-card) в той же оболочке. При запуске в отдельной службе передайте ей значение `INSTALL_EXCLUDE`. Путь должен быть доступен службе до завершения установки.

<a name="identify-both-media"></a>

## Определение обоих носителей

Выполняйте команды от root с рабочей карты. Обеспечьте стабильное питание.
Сохраните результаты без публикации. Нумерация устройств зависит от ядра.

```bash
grep -E '^(BOARD|VERSION)=' /etc/armbian-release
uname -r
findmnt -no SOURCE -T /
findmnt -no SOURCE -T /boot
lsblk -b -o NAME,TYPE,SIZE,PTTYPE,PARTLABEL,FSTYPE,MOUNTPOINTS
swapon --show
for d in /sys/block/mmcblk[0-9]; do
  readlink -f "$d"
  cat "$d/device/type"
  sha256sum "$d/device/cid"
done
grep -E '^(rootdev|rootfstype|fdtfile|user_overlays)=' /boot/armbianEnv.txt
```

На проверенном ядре Armbian контроллер SD определился как `ffc30000.mmc`.
На карте находились корневая и отдельная загрузочная файловые системы.
Контроллер `ffbf0000.mmc` обслуживал MMC объёмом 250 ГБ. До переноса
в №19 на ней было [девять разделов Ubuntu](../reference/boot.md), в №28 —
один раздел Armbian. Для каждого носителя сверьте тип, контроллер,
ёмкость и сохранённый идентификатор. Остановитесь при неоднозначности или
если целевой носитель занят монтированием, подкачкой, петлевым устройством
или другим потребителем. Аппаратные области `boot0` и `boot1` всегда оставляйте
доступными только для чтения.

Если у вас чистая карта, вернитесь к [пробному копированию](#dry-run). Следующий раздел описывает отдельный случай замены заводской Ubuntu с сохранением её содержимого.

<a name="prepare-recovery-before-writing"></a>

## Подготовка к восстановлению Ubuntu перед заменой в №19

1. Перезагрузитесь с карты и проверьте независимый доступ по SSH через Ethernet.
   Запишите UUID корневой и загрузочной файловых систем карты, список наложений
   и загрузочные файлы. Сверьте файлы загрузчика с данными на карте по смещениям ниже.
2. Сохраните исходную разметку, **обе копии GPT**, область загрузчика, разделы 1–8
   и содержимое `userdata`. Запишите точные смещения и размеры для этой eMMC.
   Копии `resource` недостаточно для восстановления заменённой таблицы разделов.
   См. [проверку резервной копии](../reference/validation/README.md#armbian-on-emmc).
3. Храните проверенные копии на рабочей станции и карте восстановления. Проверьте
   описи, хеши исходных разделов и сжатые потоки. Устраняйте несогласованность
   файловой системы на изолированном снимке до приёмки копии. При ошибке проверки
   остановитесь. Отключите все временные отображения устройств.
4. В этой сборке установщик исключает `/ddbr/*`. Храните копию для восстановления
   в этом каталоге. Расширьте список исключений для файлов, которые должны
   остаться только на карте. Подстройте три дополнительных шаблона под свою карту.
   Сохраните файлы демонстрационной программы, доступ по SSH и настройки сети.
   Продолжайте установку в той же оболочке.

```bash
work=$(mktemp -d /run/nanopi-migration.XXXXXXXX)
INSTALL_EXCLUDE="$work/exclude"
cp /usr/lib/armbian-install/exclude.txt "$INSTALL_EXCLUDE"
printf '\n/root/qualification6/\n/etc/nanopi-qualification\n/root/nanopi-button-demo/*.plus-button.dtb\n' >>"$INSTALL_EXCLUDE"
grep -Fx '/ddbr/*' "$INSTALL_EXCLUDE"
mkdir "$work/empty"
rsync -axn --out-format='%n' --exclude-from="$INSTALL_EXCLUDE" / "$work/empty/" >"$work/files"
grep -E '^(ddbr/|root/nanopi-button-demo/|etc/nanopi-qualification|root/qualification6/)' "$work/files"
```

Остановитесь при ошибке, пропущенном исключении или попадании файлов восстановления
в список. Пустой каталог `ddbr/` допустим. Проверьте пробный список без публикации.
Отдельную загрузочную файловую систему установщик копирует на другом этапе.

<a name="install-from-the-card"></a>

## Установка с карты

Остановите процессы записи и программы вывода на дисплей. Сверьте
[хеши установщика и загрузчика](../reference/validation/README.md#armbian-on-emmc). В этой версии отдельная команда `plan`
показывала `msdos`, а установка `emmc` читала GPT источника через
`install_source_table_type`. Установщик резервировал 16 МиБ под загрузчик
и отдавал остальное место одному корневому разделу ext4 с каталогом `/boot`.
При другой сборке, разметке источника или геометрии носителя проверьте эту логику заново.

Перед запуском подготовьте сеанс, который сохранится при разрыве SSH. В нём задайте путь к целой eMMC и ещё раз сверьте носитель. Чтение списка разделов не изменяет данные.

```bash
read -r -p "Путь к eMMC: " EMMC
lsblk -bo NAME,TYPE,SIZE,MOUNTPOINTS "${EMMC:?Укажите целую eMMC}"
```

**Следующая команда уничтожает прежнюю разметку.** Выполняйте её только после
независимой проверки. В `$EMMC` укажите всё проверенное устройство пользовательской
области eMMC, в `$INSTALL_EXCLUDE` — расширенный список исключений.
Не подставляйте раздел, карту, аппаратную загрузочную область или номер из журнала.

```bash
(
  set -euo pipefail
  : "${EMMC:?Укажите проверенную eMMC}" "${INSTALL_EXCLUDE:?Укажите список исключений}"
  [[ $EMMC =~ ^/dev/mmcblk[0-9]+$ ]]
  test -b "$EMMC"
  test -s "$INSTALL_EXCLUDE"
  test "$(cat "/sys/block/${EMMC##*/}/device/type")" = MMC
  for path in / /boot/armbianEnv.txt; do
    src=$(findmnt -no SOURCE -T "$path")
    parent=$(lsblk -dnro PKNAME "$src")
    test "$(cat "/sys/block/$parent/device/type")" = SD
  done
  mounts=$(lsblk -nrpo MOUNTPOINTS "$EMMC")
  test -z "$mounts"
  if grep -Fq "$EMMC" /proc/swaps; then exit 1; fi
  devices=$(lsblk -nrpo NAME "$EMMC")
  while read -r device; do
    holders="/sys/class/block/${device##*/}/holders"
    test -d "$holders"
    used=$(ls -A "$holders")
    test -z "$used"
  done <<<"$devices"
  lsblk -bo NAME,TYPE,SIZE,MOUNTPOINTS "$EMMC"
  read -r -p 'Для стирания повторите полный путь к eMMC: ' confirm
  test "$confirm" = "$EMMC"
  export INSTALL_EXCLUDE
  /usr/bin/armbian-install install --target "$EMMC" --boot emmc --fs ext4 --yes
)
```

Дождитесь успешного
завершения, синхронизируйте запись и убедитесь, что все целевые разделы
отмонтированы. Если установка прервалась, до любой новой записи изучите журнал
установщика и фактическую разметку, загрузившись с карты.

<a name="verify-before-shutdown"></a>

## Проверка перед выключением

Используйте то же проверенное устройство `EMMC` и укажите его новый
отмонтированный раздел ext4 командой `read -r -p "Раздел ext4: " ROOT_PART`. Выполняйте проверки в Bash,
при ошибке остановитесь. Смещения в байтах относятся к этой паре файлов
загрузчика на данной плате.

```bash
(
  set -eu
  : "${EMMC:?Укажите eMMC}" "${ROOT_PART:?Укажите новый корневой раздел}"
  test "$(lsblk -dnro PKNAME "$ROOT_PART")" = "${EMMC##*/}"
  test -z "$(lsblk -nrpo MOUNTPOINTS "$EMMC")"
  loader=/usr/lib/linux-u-boot-current-nanopi-zero2
  sfdisk --verify "$EMMC"
  parted -s "$EMMC" unit MiB print
  cmp -n "$(stat -c %s "$loader/idbloader.img")" "$EMMC" "$loader/idbloader.img" 32768 0
  cmp -n "$(stat -c %s "$loader/u-boot.itb")" "$EMMC" "$loader/u-boot.itb" 8388608 0
  e2fsck -fn "$ROOT_PART"
  blkid "$ROOT_PART"
)
```

Проверьте GPT, единственный раздел с началом на 16 МиБ и UUID, отличный от
обоих UUID карты. Подключите раздел только для чтения с `ro,noload`. Внутри него
`/etc/fstab` и `/boot/armbianEnv.txt` должны указывать новый UUID корневой
файловой системы. Убедитесь, что `/boot` независим от карты. Сверьте с исходной
системой ядро, initrd, загрузочный скрипт, DTB, ключи SSH и параметры сети.
Если переносили настроенную систему, сверьте наложения, файлы демонстрации
и настройки автозапуска служб. Убедитесь, что копия для восстановления
и метка карты отсутствуют.

Проверьте также запасные конфигурации загрузки. В №28 их не было.
В №19 три копии всё ещё ссылались на карту. После проверки цели мы изменили в них на eMMC только
`rootdev`, сверили остальные строки с оригиналами, отмонтировали раздел
и повторили проверку в режиме чтения. Файлы карты оставьте без изменений.
Убедитесь, что цель отмонтирована, выполните `sync` и `sudo poweroff`. Дождитесь остановки платы и снимите питание перед извлечением карты. После установки чистой системы продолжите с шага 4 для [Debian](installation/armbian-debian.md#ready) или [Ubuntu](installation/armbian-ubuntu.md#ready). Для переноса готовой конфигурации используйте проверку ниже.

<a name="check-the-cardless-boot"></a>

## Проверка загрузки без карты

Подключите Ethernet и включите плату без карты. [Уточните адрес платы](installation/access.md#address) и при подключении по SSH сверьте
ключ узла. Повторите проверку носителей. Сверьте UUID корня в командной строке
ядра с установленной файловой системой. Обе команды проверки монтирования
должны указывать на один и тот же раздел eMMC.

```bash
findmnt -no SOURCE,FSTYPE -T /
findmnt -no SOURCE,FSTYPE -T /boot
grep -o 'root=[^ ]*' /proc/cmdline
systemctl is-active ssh systemd-networkd
systemctl --failed
```

Только при уже настроенной периферии выполните дополнительные проверки.

```bash
readlink -f /sys/bus/spi/devices/spi0.{0,1}/driver
grep -H . /sys/class/input/event*/device/name
grep . /sys/bus/spi/devices/spi0.*/statistics/{errors,timedout}
```

После переноса с настроенной карты №19 ожидаются `spidev` на CS0, `ads7846` на CS1, `ADS7846 Touchscreen` и
`NanoPi Zero2 header button`. Используйте [команду ручного запуска](armbian-spi.md#add-the-fpc14-button) с
`--bus 0 --speed 500000`. Удерживая стилус на экране, нажмите кнопку один раз.
Проверьте смену мятного нуля на коралловую единицу, пару событий нажатия
и отпускания и счётчики SPI. Для измерения времени заранее запустите оба
процесса чтения и убедитесь, что оба зарегистрировали события. Проверьте,
нет ли лишних событий после отпускания.

<a name="if-boot-fails"></a>

## Если загрузка не удалась

Отключите питание, вставьте проверенную карту, включите плату и снова сверьте
источник обеих точек монтирования. Исследуйте eMMC только в режиме чтения.
До ремонта проверьте смещения загрузчика, UUID корня и загрузочные файлы.
Для возврата на Ubuntu потребуются проверенная исходная разметка и данные,
включая обе копии GPT и `userdata`. До запуска без карты проверьте восстановленные
области, хеши разделов и файловую систему. **Полный возврат не проверен.**
Для [восстановления `resource`](troubleshooting.md#restore-the-emmc-resource-partition-from-microsd) нужна исходная разметка Ubuntu.
