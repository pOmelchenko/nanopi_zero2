# Armbian Debian 13 Minimal с microSD на eMMC

При повторе проверьте, как мастер первого входа задаёт локаль, и сравните настройки до и после переноса. Сверку файлов при откате и загрузку после отката запишите отдельно.

[Пошаговое руководство](../../guides/installation/armbian-debian.md) · [Результаты первого прогона](../../reference/validation/README.md#clean-armbian-debian) · [Бланк повторной проверки](README.md#record)

[№28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) · [Методика](README.md) · [Матрица](../../reference/os-matrix.md)

## 1. Проверить и записать образ

Для повторения №28 возьмите Trixie Minimal `26.11.0-trunk.137`. [Сверьте подпись и обе суммы](../../guides/installation/armbian-debian.md#sd). Сохраните сведения об образе и результате чтения карты. До первого запуска не правьте SSH, метку раздела и наложения.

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

После [согласования замены](README.md#write-gate) пройдите [перенос](../../guides/installation/armbian.md#transfer). Сверьте загрузчик, новый UUID, версии и файлы на eMMC. Повторите проверки раздела 2 после [холодного старта без карты](README.md#standalone). Убедитесь, что SSH, локаль и настройки первого входа сохранились.

<a name="peripherals"></a>

## 4. Подготовить периферию на eMMC

Зафиксируйте каждую смену [состава наложений](../../guides/peripherals/armbian.md#enable). Проверьте конфигурацию до и после TSADC, устройствам ввода сопоставьте их имена. В №28 использовали `BUS=0` и `PY=/usr/bin/python3`. Выполните [общие проверки](checks.md) и [короткий повтор](checks.md#short-check) после каждого запуска. Если проверяете [откат](../../guides/peripherals/armbian.md#undo), запишите, удалось ли загрузиться после возврата, отдельно от сверки копии.
