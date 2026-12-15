# Предупреждение LC_CTYPE при входе по SSH с Mac

Если вы уже можете войти на NanoPi по SSH под `root`, но при входе Bash несколько раз выводит такое предупреждение, проверьте локаль сеанса.

```text
-bash: warning: setlocale: LC_CTYPE: cannot change locale (UTF-8): No such file or directory
```

**Проверено 15 декабря 2026 года** на NanoPi Zero2 с Armbian Community `26.11.0-trunk.167`, Debian 13.8 Trixie и OpenSSH Server 10.0p1. Другие дистрибутивы не проверяли. [Задача №51](https://github.com/pOmelchenko/nanopi_zero2/issues/51).

Правило ниже задаёт `LC_CTYPE=C.UTF-8` для **всех новых подключений по SSH под `root`**, даже если клиент передаёт корректное значение. Системный язык, вход через UART и сеансы других пользователей остаются без изменений.

## 1. Проверьте, какую локаль получает плата

**На Mac** откройте тот же терминал, из которого подключались к плате. В Bash укажите [адрес NanoPi](access.md#address). Если при [первом входе](access.md) вы сохранили ключ сервера в отдельном файле, используйте те же параметры `opts`. Для стандартного файла известных узлов оставьте `opts` пустым.

```bash
read -r -p 'Адрес NanoPi: ' BOARD
printf 'LC_CTYPE=%s\n' "${LC_CTYPE-}"
ssh "${opts[@]}" -G "root@${BOARD:?Укажите адрес платы}" | grep -i '^sendenv '
```

Если терминал выводит `LC_CTYPE=UTF-8`, а в списке `sendenv` есть `LC_*` или `LC_CTYPE`, [клиент SSH может передать это значение](https://manpages.debian.org/trixie/openssh-client/ssh_config.5.en.html#SendEnv) на плату.

**На NanoPi** выполните следующие команды в сеансе `root`, где появилось предупреждение.

```bash
printf 'LANG=%s LC_CTYPE=%s LC_ALL=%s\n' "$LANG" "${LC_CTYPE-}" "${LC_ALL-}"
locale charmap
env -u LC_ALL LC_CTYPE=C.UTF-8 locale charmap
grep -E '^[[:space:]]*Include' /etc/ssh/sshd_config
/usr/sbin/sshd -T -C user=root,host=localhost,addr=127.0.0.1 | grep -E '^(acceptenv|setenv) '
```

На стенде получили `LANG=en_US.UTF-8`, `LC_CTYPE=UTF-8` и пустую `LC_ALL`. Первый вызов `locale charmap` вернул `ANSI_X3.4-1968` с предупреждениями, второй — `UTF-8` без предупреждений.

На этой системе `UTF-8` — название кодировки. Для `LC_CTYPE` нужно имя установленной локали, например `C.UTF-8`. При пустой `LC_ALL` [glibc проверяет `LC_CTYPE` раньше `LANG`](https://manpages.debian.org/trixie/manpages-dev/setlocale.3.en.html), поэтому смена одного `LANG` не устраняет предупреждение.

Продолжайте, если симптомы совпали, второй вызов вернул `UTF-8`, в `Include` указан путь `/etc/ssh/sshd_config.d/*.conf`, а `acceptenv` содержит `LC_*` или `LC_CTYPE`. Если уже есть правило `SetEnv` для `LC_CTYPE`, сначала проверьте его.

## 2. Задайте локаль для SSH на плате

**Оставьте текущий сеанс открытым** до проверки входа из второго окна. Дождитесь окончания обновления пакетов. Выполните блок в Bash под `root` на плате. Директива [`SetEnv` на сервере](https://manpages.debian.org/trixie/openssh-server/sshd_config.5.en.html#SetEnv) заменит переданное клиентом значение до запуска Bash.

```bash
(
  set -eu
  file=/etc/ssh/sshd_config.d/60-root-ctype.conf
  test ! -e "$file" && test ! -L "$file" || { echo "Файл уже существует: $file" >&2; exit 1; }
  /usr/sbin/sshd -t
  test "$(env -u LC_ALL LC_CTYPE=C.UTF-8 locale charmap)" = UTF-8
  ( set -C; printf '%s\n' 'Match User root' '    SetEnv LC_CTYPE=C.UTF-8' > "$file" )
  trap 'unlink "$file"' EXIT
  chmod 0644 "$file"
  /usr/sbin/sshd -t
  /usr/sbin/sshd -T -C user=root,host=localhost,addr=127.0.0.1 |
    grep -Fx 'setenv LC_CTYPE=C.UTF-8'
  systemctl reload ssh
  trap - EXIT
)
```

Блок проверяет конфигурацию до и после записи файла. При ошибке проверки или перечитывания настроек он удаляет созданный файл. При успехе вы увидите `setenv LC_CTYPE=C.UTF-8`. Перезагрузка платы не требуется.

## 3. Проверьте новый вход

**Во втором окне Bash на Mac** снова укажите адрес платы. Если использовали отдельный файл с ключом сервера, [восстановите параметры `opts`](access.md). Команда специально передаёт проблемное значение через новое соединение.

```bash
read -r -p 'Адрес NanoPi: ' BOARD
env -u LC_ALL -u LANG LC_CTYPE=UTF-8 ssh "${opts[@]}" -o ControlPath=none -o SendEnv=LC_CTYPE "root@${BOARD:?Укажите адрес платы}"
```

**На NanoPi** выполните в новом сеансе команды проверки.

```bash
printf 'LC_CTYPE=%s\n' "$LC_CTYPE"
locale charmap
```

Ожидаются две строки без предупреждений.

```text
LC_CTYPE=C.UTF-8
UTF-8
```

На стенде до исправления Bash выдал восемь предупреждений при одном входе, после исправления — ни одного. В первом окне прежнее окружение сохранится до переподключения.

## Как отменить изменение

На плате в сеансе `root` выполните следующий блок. Он удалит файл только при точном совпадении с инструкцией. После проверки конфигурации и перечитывания настроек снова подключитесь к плате.

```bash
(
  set -eu
  file=/etc/ssh/sshd_config.d/60-root-ctype.conf
  test -f "$file" && test ! -L "$file" || exit 1
  printf '%s\n' 'Match User root' '    SetEnv LC_CTYPE=C.UTF-8' | cmp - "$file"
  unlink "$file"
  /usr/sbin/sshd -t
  systemctl reload ssh
)
```
