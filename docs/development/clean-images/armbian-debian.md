# Armbian Debian 13 Minimal с microSD на eMMC

[№28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) · [Маршруты](README.md) · [Матрица](../../reference/os-matrix.md)

[Проверка 14 декабря](../../reference/validation/README.md#clean-armbian-debian)
началась с исходного образа. Настроили доступ на карте и перенесли систему.
SPI, кнопку и TSADC включили после запуска с eMMC без карты.
Независимый повтор по обновлённой инструкции остаётся открытым.

В [прежнем опыте](../../reference/validation/README.md#tested-inputs)
перед загрузкой изменили SSH, метку и наложение дисплея. При
[переносе на eMMC](../../reference/validation/README.md#armbian-on-emmc)
копировали уже настроенную ОС. Оба результата полезны для сравнения.

## 1. Проверить и записать образ

Возьмите [Armbian Community 26.11.0-trunk.137, Trixie Minimal, current 6.18.64](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz).
Сверьте подпись по доверенному ключу Armbian. В Bash на компьютере с
`xz` и `shasum` проверьте архив и содержимое. Команды читают файл без записи.

```bash
set -euo pipefail
img=Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz
echo "928d70d6b4286900a67b7384c47ab7340353a9c8e9bdd699dd5586af82b5cbcd  $img" | shasum -a 256 -c -
raw=$(xz -dc "$img" | shasum -a 256)
test "${raw%% *}" = 0264cd6f61f983c4511fb7ff5653f8100e55949c0fc089149015e49fa03b724e
```

Следуйте [инструкции записи карты и первого входа](card.md).
До загрузки должны совпасть все **2 596 274 176 байт** по SHA-256.
После первого запуска файловая система может измениться.

<a name="first-login-locale"></a>

### Если мастер показывает `Detected timezone: null`

На сборке `26.11.0-trunk.137` ответ **Y** при таком значении запустил
генерацию всех 509 локалей. Выберите **n**. По коду этой версии затем
должен появиться список локалей. Выберите нужную локаль и часовой пояс
вручную. Эту ветку мастера на стенде ещё не проверяли.

Если уже видна пустая строка `Generating locales:`, оставьте окно открытым.
В другом сеансе с правами root проверьте состояние без запуска второго мастера.
Для SSH используйте удалённую команду без выделения терминала.

```sh
ps -eo pid,ppid,tty,etime,comm | grep -E 'locale-gen|localedef|bash'
grep -cEv '^(#|$)' /etc/locale.gen
grep -Fxc 'LANG=' /etc/locale.conf
head -n 8 /etc/locale.gen
```

В [испытании №28](../../reference/validation/README.md#clean-armbian-debian)
были пустой `LANG`, раскомментированная преамбула и все строки из
`/usr/share/i18n/SUPPORTED`. Ctrl+C на этом шаге мастер игнорировал.
Только при совпадении симптомов проверьте PID и родителя `locale-gen`
по `/proc/PID/status` и `/proc/PPID/cmdline`. Убедитесь, что родитель —
`/usr/lib/armbian/armbian-firstlogin`, а `/proc/PID/fd/0` указывает
на `/etc/locale.gen`. Сохраните исходные файлы. Отправьте `TERM` только
этому процессу `locale-gen`. Дождитесь выхода `localedef`, проверьте
SSH и отсутствие `/root/.not_logged_in_yet`. Мастер сам удаляет этот файл.

Ниже приведено исправление для указанного образа и выбора
`en_US.UTF-8` с московским временем. Применяйте его от root в отдельной
оболочке Bash с карты до переноса. При другом содержимом файла
разберите отличия вручную.

```bash
set -euo pipefail
test ! -e /root/.not_logged_in_yet
test -f /etc/locale.gen && test ! -L /etc/locale.gen || exit 1
test "$(readlink -f /etc/default/locale)" = /etc/locale.conf
test "$(cat /etc/timezone)" = Etc/UTC
test "$(readlink -f /etc/localtime)" = /usr/share/zoneinfo/Etc/UTC
if pgrep -x 'localedef|locale-gen'; then exit 1; fi
echo '9d708f1a090aa961c685e0fc3353375ea3ca50147217dfee1d293561c6af296a  /etc/locale.gen' | sha256sum -c -
grep -Fx 'LANG=' /etc/locale.conf
test -f /usr/share/zoneinfo/Europe/Moscow
work=$(mktemp -d)
cp -a /etc/locale.gen /etc/locale.conf /etc/localtime /etc/timezone "$work/"
awk '/^en_US\.UTF-8 UTF-8$/ {print; n++; next} NF {print "# "$0; next} {print} END {if(n!=1)exit 1}' \
  "$work/locale.gen" > "$work/selected.gen"
install -m 0644 "$work/selected.gen" /etc/locale.gen
locale-gen
locale -a | grep -Fx en_US.utf8
env -u LC_ALL LANG=C.UTF-8 update-locale --reset LANG=en_US.UTF-8
timedatectl set-timezone Europe/Moscow
if [ "$(cat /etc/timezone)" = Etc/UTC ]; then printf '%s\n' Europe/Moscow >/etc/timezone; fi
test "$(readlink -f /etc/localtime)" = /usr/share/zoneinfo/Europe/Moscow
timedatectl show -p Timezone -p NTPSynchronized
```

У созданного пользователя проверьте конец `~/.bashrc` и `~/.xsessionrc`.
В нашем случае мастер добавил в оба файла пустые строки присваивания
`export LC_ALL=`, `export LANG=`, `export LANGUAGE=`. Сохраните файлы
и удалите только эти три добавленные строки от имени владельца. В новом
сеансе входа проверьте `locale`, `locale charmap`, `localectl status` и
`timedatectl`. Переменные клиента SSH могут отличаться от системных.
Проверьте также вход через `su -l` от root. Не переносите на eMMC
незавершённый первый вход.

## 2. Проверить носитель и исходную конфигурацию

Снимите [исходные показатели](README.md#baseline). Убедитесь, что корень
и файлы загрузки принадлежат SD, а разделы eMMC не используются.
Идентифицируйте карту заново после каждой загрузки с неё. Если запустилась
прежняя ОС или носитель неясен, остановитесь до запуска установщика.

```sh
grep -E '^(BOARD|VERSION|BUILD_REPOSITORY_COMMIT)=' /etc/armbian-release
grep -E '^(overlay_prefix|fdtfile|user_overlays)=' /boot/armbianEnv.txt
sha256sum /boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
```

Ожидаем `6.18.64-current-rockchip64` и DTB
`b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573`.
При отличии сначала объясните расхождение. Не устанавливайте наложения
вслепую. Зафиксируйте, доступны ли SPI и `soc-thermal` до изменений.

## 3. Перенести систему и проверить загрузку

После проверки доступа и [согласования замены](README.md#write-gate)
[перенесите систему через `armbian-install`](card.md#migrate).
Для этой сборки следуйте [проверенному переносу до настройки SPI](../../guides/armbian-emmc.md#clean-transfer).
Сверьте загрузчик, новый UUID, версии и файлы на eMMC.
Выполните [холодный старт без карты](README.md#standalone) и повторите
команды раздела 2. Проверьте, что SSH и настройки первого входа сохранились,
а корень и `/boot` находятся на eMMC. В №19 и №28 оба находились на одном разделе.
Здесь до настройки периферии наложения из №19 не ожидаются.

<a name="peripherals"></a>

## 4. Подготовить периферию на eMMC

Из руководства по SPI используйте шаги настройки и проверки устройств.
Там описан опыт на карте. После каждой перезагрузки текущего опыта
подтверждайте eMMC, оставляя слот пустым.

1. Изучите [подготовку платы](../../guides/armbian-spi.md#prepare-the-board).
   Сохраните исходные файлы загрузки вне eMMC. Установите недостающие
   зависимости. Проверьте банк GPIO и Python API v2. Если мастер отключил
   вход root по SSH, копируйте файлы от обычного пользователя и выполняйте
   административные действия локально через `sudo`.
2. Если нет SPI, проверьте и подключите [CS0](../../guides/armbian-spi.md#check-the-display-alone).
   Запишите фактический номер шины. Проверьте таблицу. Затем
   [замените наложение на совместное](../../guides/armbian-spi.md#enable-touch).
   Два наложения SPI одновременно ставить нельзя. Если CS0 есть штатно,
   проверьте возможность добавить только недостающий CS1 без дублирования узлов.
3. Проверьте CS0, CS1 и события XPT2046. Подключите [кнопку](../../guides/armbian-spi.md#add-the-fpc14-button)
   только если её ещё нет. Сохраняйте единственную строку `user_overlays`.
   После каждой перезагрузки сверяйте имена устройств.
4. Если `soc-thermal` уже работает, оставьте его настройки. Иначе сверьте
   все условия [установки TSADC на eMMC](../../guides/armbian-temperature.md).
   При несовпадении ядра, DTB, раздела или набора наложений остановитесь
   и проверьте применимость отдельно.
5. Выполните [общие проверки](checks.md). В №28 использовали
   `BUS=0` и `PY=/usr/bin/python3`. Проверьте их перед запуском. Повторите
   [короткую серию](checks.md#short-check) после перезагрузки и холодного старта без карты.
   Сначала используйте стилус, затем проверьте кнопку при касании пальцем.
   Для отката снимайте изменения в обратном порядке, начиная с TSADC.
   [Верните конфигурацию SPI](../../guides/armbian-spi.md#roll-back)
   из копии именно этой eMMC. Если ОС не стартует, используйте
   [рабочую SD для доступа к eMMC](../../guides/armbian-emmc.md#if-boot-fails). В [протоколе](README.md#record) разделите
   исходное состояние карты, результат переноса и проверку после настройки.
