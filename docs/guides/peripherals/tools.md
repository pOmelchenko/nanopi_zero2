# Как перенести инструменты на плату

После установки на eMMC откройте на компьютере Bash. Используйте адрес и учётную запись из [инструкции входа](../installation/access.md). Если вы создали отдельный файл известных узлов, выполняйте команды в том же окне с массивом `opts`. Для обычного SSH задайте `opts=()` и проверьте отпечаток сервера. Для дальнейших команд нужен пользователь с sudo либо root.

```bash
git clone https://github.com/pOmelchenko/nanopi_zero2.git
cd nanopi_zero2
shasum -a 256 -c tools/SHA256SUMS
```

Если репозиторий уже есть на компьютере, откройте его корень и выполните только проверку сумм. Убедитесь, что все суммы совпали. Введите фактическое имя пользователя и адрес, например выбранные при первом входе. Каталог `zero2` в домашнем каталоге платы должен отсутствовать. При повторном запуске с той же версией инструментов на плате достаточно задать переменные и выполнить последнюю команду SSH отдельно для проверки существующей копии.

```bash
read -r -p 'Пользователь: ' ACCOUNT
read -r -p 'Адрес платы: ' BOARD
host="$ACCOUNT@$BOARD"
ssh "${opts[@]}" "$host" 'mkdir -m 700 "$HOME/zero2"' &&
  scp "${opts[@]}" -r tools "$host:zero2/" &&
  ssh "${opts[@]}" "$host" 'cd "$HOME/zero2" && sha256sum -c tools/SHA256SUMS'
```

После 16 строк `OK` подключитесь через `ssh "${opts[@]}" "$host"`. Используйте ту же учётную запись и после перезагрузок. Все тесты запускайте в интерактивном терминале на плате. Вход под root позволяет опустить `sudo`. Не меняйте права всего банка GPIO ради запуска программы.

<a name="session"></a>

## Перед запуском тестов

Сначала завершите настройку устройств для своей ОС. В каждом новом сеансе SSH на плате откройте Bash от пользователя, которому копировали инструменты. Проверьте конфигурацию перед выбором шины.

```bash
cd "$HOME/zero2/tools/target"
cat /etc/os-release
uname -a
ls -l /dev/spidev* /sys/bus/spi/devices/
grep -H . /sys/class/input/event*/device/name
```

Выберите **одну** строку по установленной системе и найденному CS0. Номер контроллера SPI1 в схеме общий, номер шины Linux зависит от дерева устройств.

- Armbian Debian или Ubuntu, `/dev/spidev0.0` — `BUS=0 PY=/usr/bin/python3`
- FriendlyElec Debian, `/dev/spidev1.0` — `BUS=1 PY=/usr/bin/python3`
- FriendlyElec Ubuntu, `/dev/spidev1.0` — `BUS=1 PY=/opt/ili9341/bin/python`

```bash
test -c "/dev/spidev${BUS:?}.0" && test -x "${PY:?}" &&
  "$PY" -c 'import PIL, spidev, gpiod; assert hasattr(gpiod, "request_lines"); print("OK")'
```

Если нет `OK`, проверьте пакеты, CS0 и загрузку правильного DTB. Запускайте по одной программе, работающей с экраном. Перед следующим тестом остановите предыдущий с помощью Ctrl+C. При активной [службе экрана](../armbian-display-service.md) сначала остановите её.

[Настройки Armbian](armbian.md) · [Настройки FriendlyElec](friendlyelec.md) · [Тест экрана](display.md#test)
