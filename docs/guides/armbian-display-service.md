<a name="start-the-ili9341-check-at-boot-on-armbian"></a>

# Автоматическая проверка ILI9341 при загрузке Armbian

Сначала [выведите таблицу вручную](peripherals/display.md#test). Если она должна появляться при каждой загрузке, настройте службу systemd. Служба один раз выводит таблицу
и удерживает две линии дисплея до остановки. [Протокол испытания](../reference/validation/README.md#unattended-display-on-armbian) по [№10](https://github.com/pOmelchenko/nanopi_zero2/issues/10)
относится к NanoPi Zero2 с Armbian Community Debian 13 Minimal `26.11.0-trunk.137`,
ядром `6.18.64-current-rockchip64` и systemd 257 на eMMC. Счётчик кнопки
запускают вручную. Перед запуском [счётчика](peripherals/button.md#цветной-счётчик) или другой программы, которая
пишет на дисплей, остановите службу.

<a name="what-gets-access"></a>

## Разграничение доступа

> The service test below used FPC25. The current service reads the
> [DC contact setting](../reference/display-and-touch.md#wiring) at startup.
> With FPC8 selected it requests GPIO4 line 12. The alternate wiring was
> tested manually, without the boot service.

| Этап | Необходимый доступ |
| --- | --- |
| Настройка дисплея | systemd запускает доверенный скрипт Python, принадлежащий root, с UID 0. Скрипт настраивает `/dev/spidev0.0` для CS0 на 500 кГц и запрашивает линии DC 22 и RESET 0 у `/dev/gpiochip4`. Для работы проверенных библиотек обоим устройствам нужен режим `rw`. Предельный набор полномочий содержит только `CAP_SETGID` и `CAP_SETUID` для сброса групп и смены пользователя. |
| Вывод изображения | Скрипт проверяет пути устройств, закрывает дескриптор контроллера и до инициализации и рисования переключает реальные, эффективные и сохранённые идентификаторы на динамическую учётную запись `np-display`. У процесса остаются дескриптор SPI и один запрос на две линии GPIO. Доступа к устройствам ввода нет. |
| Дополнительная проверка ввода | Отдельная команда вручную запускает через systemd процесс под другим динамическим пользователем `np10-input`. Процесс получает два дескриптора evdev только для чтения и наблюдает за кнопкой и ADS7846. Ему не нужны GPIO, SPI, сеть или членство в группе `input`. |

Разрешения действуют на весь узел устройства. Во время настройки доверенный
скрипт имеет доступ ко всему банку GPIO. При выводе изображения доступны только
запрошенные линии. Не предоставляйте обычным пользователям доступ ко всему банку.
**Не запрашивайте линии 19, 20 и 21.** Файлы установки, родительские каталоги
и зависимости Python должен контролировать администратор. Изменять udev,
sudoers и постоянные учётные записи не требуется.

В [описании службы](../../tools/target/nanopi-display.service) указан [префикс запуска `!`](https://manpages.debian.org/trixie/systemd/systemd.service.5.en.html) systemd, чтобы [скрипт](../../tools/target/display_service.py)
мог сбросить привилегии после открытия устройств. В системе без `libnss-systemd`
скрипт получает выделенные UID и GID по владельцу [закрытого рабочего каталога](https://manpages.debian.org/trixie/systemd/systemd.exec.5.en.html).
Запуск прекращается при неожиданных идентификаторах, слишком широких правах,
несоответствии платы или контроллера, оставшихся полномочиях или незакрытом
дескрипторе банка GPIO.

<a name="install-on-the-tested-fixture"></a>

## Установка на проверенной конфигурации

Выполните [подготовку и подключение в Armbian](armbian-spi.md#prepare-the-board). Сначала проверьте дисплей вручную.
На стенде DC подключён к FPC25, RESET к FPC23, дисплей использует SPI1 CS0.
Для дополнительной проверки нужны наложения `rk3528-spidev-touch` и
`rk3528-fpc14-button` и оба устройства ввода с ожидаемыми именами.
Сохраните доступ по SSH и подготовьте носитель восстановления.
Команды ниже не устанавливают наложения.

Используйте доверенную копию репозитория на плате. Выполняйте команды
от имени администратора в Bash из корня репозитория. Остановите все программы,
которые пишут на дисплей. Сверьте состав устройств, убедитесь, что доступ есть
только у root и линии 0 и 22 свободны.

```bash
uname -r
systemctl --version
stat -c '%n %U:%G %a' /dev/spidev0.0 /dev/gpiochip4
gpioinfo -c gpiochip4 0 4 22
grep -H . /sys/class/input/event*/device/name
```

Инструкция рассчитана на первую установку. Если какая-либо проверка не прошла,
сначала изучите существующую конфигурацию. Оставьте эту копию репозитория для удаления службы.

```bash
(
  set -eu
  sha256sum -c tools/SHA256SUMS
  for name in np-display np10-input; do
    if getent passwd "$name" || getent group "$name"; then exit 1; fi
  done
  dir=/usr/local/lib/nanopi-display
  unit=/etc/systemd/system/nanopi-display.service
  for path in "$dir" "$unit" "$unit.d" /run/nanopi-display; do
    if test -e "$path" || test -L "$path"; then exit 1; fi
  done
  for name in nanopi-display nanopi-input-check; do
    test "$(systemctl show -p LoadState --value "$name.service")" = not-found
  done
  if systemctl is-active --quiet nanopi-button-demo.service; then exit 1; fi
  systemd-analyze verify "$PWD/tools/target/nanopi-display.service"
  install -d -o root -g root -m 0755 "$dir"
  install -o root -g root -m 0644 tools/target/{test_ili9341,display_service,check_display_inputs}.py "$dir/"
  install -o root -g root -m 0644 tools/target/nanopi-display.service "$unit"
  systemctl daemon-reload
  test -z "$(systemctl show nanopi-display.service -p DropInPaths --value)"
  systemctl start nanopi-display.service
)
```

Перед включением автозапуска проверьте вывод команд. Служба сообщает о готовности
только после передачи полного кадра. Проверьте изображение на панели.

```bash
systemctl show nanopi-display.service -p ActiveState -p NRestarts -p DeviceAllow -p DevicePolicy
systemctl show nanopi-display.service ssh.service -p Id -p ExecMainStartTimestampMonotonic -p ActiveEnterTimestampMonotonic
journalctl -b -u nanopi-display.service --no-pager
pid=$(systemctl show -p MainPID --value nanopi-display.service)
grep -E '^(Uid|Gid|Groups|CapInh|CapPrm|CapEff|CapAmb|NoNewPrivs):' "/proc/$pid/status"
ls -l "/proc/$pid/fd"
gpioinfo -c gpiochip4 0 4 22
grep . /sys/bus/spi/devices/spi0.*/statistics/{errors,timedout}
```

Ожидаются четыре одинаковых ненулевых UID, соответствующие GID, отсутствие
дополнительных групп, нулевые наборы полномочий `CapInh`, `CapPrm`, `CapEff`, `CapAmb`
и `NoNewPrivs: 1`. Помимо стандартных потоков должны остаться только SPI
и `anon_inode:gpio-line`. Ненулевой предельный набор полномочий допустим.

<a name="verify-automatic-startup"></a>

## Проверка автозапуска

Когда можно безопасно перезагрузить плату, выведите другой кадр. Так вы отличите
новую отрисовку от сохранившегося изображения. Соединение SSH прервётся.

```bash
(
  set -eu
  systemctl stop nanopi-display.service
  /usr/bin/python3 -IBu /usr/local/lib/nanopi-display/test_ili9341.py \
    --bus 0 --speed 500000 --text "BOOT TEST"
  systemctl enable nanopi-display.service
  systemctl reboot
)
```

После подключения повторите проверку состояния и дескрипторов без ручного запуска
службы. На экране должны быть `ILI9341 OK`, семь цветных полос, оранжевые диагонали
и ровная серая сетка. Сверьте идентификатор загрузки и убедитесь, что число
перезапусков равно нулю. При сбое проверьте журнал, пути устройств, пакеты Python,
права на узлы и наличие других процессов вывода. Сохраните ограничения доступа.

<a name="check-that-ordinary-users-are-denied"></a>

### Проверка отказа в доступе обычным пользователям

Следующий тест пытается открыть устройства для чтения и для чтения с записью.
Команд устройствам он не отправляет. Запустите тест от администратора при
работающей службе. На стенде UID и GID пользователя `nobody` равны 65534.
У него не должно быть прав на устройства. Вторая проверка использует текущий
UID дисплея вне службы, без унаследованных дескрипторов.

```bash
(
  set -eu
  uid=$(stat -c %u /run/nanopi-display)
  test "$uid" -ge 61184
  test "$uid" -le 65519
  for id in 65534 "$uid"; do
    setpriv --reuid="$id" --regid="$id" --clear-groups --no-new-privs /usr/bin/python3 -IB - <<'PY'
import os
from pathlib import Path
assert os.geteuid() and not os.getgroups()
paths = ["/dev/gpiochip4", "/dev/spidev0.0"]
for name in ("ADS7846 Touchscreen", "NanoPi Zero2 header button"):
    entry, = [e for e in Path("/sys/class/input").glob("event*")
              if (e / "device/name").read_text().strip() == name]
    paths.append("/dev/input/" + entry.name)
for path in paths:
    for mode in (os.O_RDONLY, os.O_RDWR):
        try:
            fd = os.open(path, mode | os.O_NONBLOCK)
        except PermissionError:
            print("denied", os.getuid(), path, mode)
        else:
            os.close(fd)
            raise SystemExit("Непредусмотренный доступ к " + path)
PY
  done
)
```

Для полной конфигурации ожидаются 16 отказов. Проверка рассчитана на те же два
устройства ввода. Привилегированные пользователи и члены `input` сохраняют прежние права.

<a name="optional-input-check"></a>

## Дополнительная проверка ввода

Запускайте [наблюдатель](../../tools/target/check_display_inputs.py) заново перед каждой попыткой. Он находит устройства
по имени и родительскому устройству платформы, затем в процессе чтения проверяет
их идентификаторы и флаги дескрипторов. Изображение должно оставаться неподвижным.

```bash
/usr/bin/python3 -IBu /usr/local/lib/nanopi-display/check_display_inputs.py
journalctl -b -u nanopi-input-check.service -n 2 -f -o cat
```

Дождитесь нового сообщения `READY`. Удерживая стилус на экране, один раз нажмите
и отпустите кнопку, затем поднимите стилус. Десять секунд не трогайте экран и кнопку.
Завершите просмотр журнала сочетанием Ctrl+C. Временный процесс завершится сам,
при незаконченной проверке — через десять минут. Для досрочной остановки выполните
`systemctl stop nanopi-input-check.service`.

`PASS` означает, что оба устройства сообщили о нажатии и отпускании, а следующие
десять секунд отслеживаемые состояния не менялись. Отдельно сверьте число
и порядок событий. Одно касание может дать несколько пар. Программа проверяет
только `KEY_PROG1` и `BTN_TOUCH`. Она не распознаёт жесты, не калибрует координаты
и не запускает счётчик.

Для сравнения порядка и примерной длительности событий выполните
`journalctl -b -u nanopi-input-check.service -o short-monotonic --no-pager`.
При совмещённом испытании ожидайте касания, нажатия кнопки, отпускания кнопки
и отрыва стилуса в таком порядке.

<a name="disable-and-remove"></a>

## Отключение и удаление

Чтобы оставить файлы для ручного запуска, остановите проверку ввода и выполните
`systemctl disable --now nanopi-display.service`. Для полного удаления новой
установки сначала сравните файлы с той же доверенной копией репозитория.

```bash
(
  set -eu
  dir=/usr/local/lib/nanopi-display
  unit=/etc/systemd/system/nanopi-display.service
  test ! -L "$dir"
  test ! -L "$unit"
  cmp tools/target/nanopi-display.service "$unit"
  for file in display_service.py test_ili9341.py check_display_inputs.py; do
    cmp "tools/target/$file" "$dir/$file"
  done
  if systemctl is-active --quiet nanopi-input-check.service; then
    systemctl stop nanopi-input-check.service
  fi
  systemctl disable --now nanopi-display.service
  unlink "$unit"
  for file in display_service.py test_ili9341.py check_display_inputs.py; do
    unlink "$dir/$file"
  done
  rmdir "$dir"
  systemctl daemon-reload
)
```

Убедитесь, что у обеих служб `LoadState=not-found`, рабочий каталог удалён
и процесс дисплея не занимает линии 0 и 22. После освобождения линии могут
сохранить прежнее направление. Когда это безопасно, перезагрузите плату для
восстановления исходного состояния выводов и повторите проверки.

```bash
systemctl show nanopi-display.service nanopi-input-check.service -p Id -p LoadState
test ! -e /run/nanopi-display
stat -c '%n %U:%G %a' /dev/spidev0.0 /dev/gpiochip4 /dev/input/event*
gpioinfo -c gpiochip4 0 4 22
```
