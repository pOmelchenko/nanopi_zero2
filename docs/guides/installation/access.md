# Первый вход и настройки Linux

[Матрица ОС](../../reference/os-matrix.md) · [Последовательная консоль](../../reference/hardware.md#uart)

## Вход с компьютера

Подключите Ethernet к маршрутизатору до подачи питания. В доверенной локальной сети найдите плату по выданному адресу DHCP. Если адрес неизвестен, проверьте кабель и консоль. Сверьте отпечаток ключа сервера через доверенный канал. Даже разные установки FriendlyElec могут иметь одинаковый штатный ключ. Для постоянной эксплуатации используйте уникальные ключи сервера.

В Bash на компьютере начните новый сеанс для каждой **новой системы**. Подставлять в команды адрес из чужого журнала не нужно.

```bash
read -r -p 'Адрес NanoPi из DHCP: ' BOARD
read -r -p 'Пользователь: ' ACCOUNT
state=$(mktemp -d "$HOME/nanopi-ssh.XXXXXXXX") || exit 1
opts=(-o "UserKnownHostsFile=$state/known_hosts" -o HostKeyAlias=nanopi-zero2 -o UpdateHostKeys=no)
ssh "${opts[@]}" -o StrictHostKeyChecking=ask -o PubkeyAuthentication=no "$ACCOUNT@$BOARD"
```

- **Armbian**. При первом входе на SD используйте `root` и начальный пароль из [инструкции Armbian](https://docs.armbian.com/getting-started/first-boot-and-login/). Задайте свой пароль и создайте обычного пользователя с sudo. При `Detected timezone: null` откажитесь от автоматического выбора языка. Дождитесь завершения мастера. Для следующих входов используйте созданную учётную запись.
- **FriendlyElec Core**. Пользователь `pi`, заводские данные — в [руководстве Zero2](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2). Выполните `passwd` в терминале платы. Установщик eFlasher создаёт отдельную систему. После установки повторите вход и смену пароля. Храните отдельные файлы известных узлов для SD и eMMC.

Для повторного доступа в том же терминале сохраните переменные. При смене адреса той же системы сверяйте аренду DHCP и обновляйте `BOARD`. Для новой установки повторите блок целиком. Не игнорируйте неожиданную смену отпечатка и не отключайте проверку SSH.

## Настройки на плате

Проверьте часы, локаль и сеть. При корректных значениях пропустите настройку.

```bash
id
hostnamectl
ip -br addr
timedatectl
readlink -f /etc/localtime
localectl status
locale -a
locale charmap
```

Часовой пояс выбирайте из `timedatectl list-timezones`, например `sudo timedatectl set-timezone Europe/Moscow`. При доступной сетевой синхронизации проверьте `timedatectl show -p NTPSynchronized` через несколько минут. Для выбора языка из установленных локалей используйте `sudo update-locale LANG=en_US.UTF-8`, только если `locale -a` показывает `en_US.utf8`. При необходимости добавьте локаль через `sudo dpkg-reconfigure locales` при установленном пакете `locales`. Откройте новый сеанс и проверьте `locale charmap` (ожидается `UTF-8`).

Wi-Fi необязателен. Не отключайте Ethernet до проверки второго сеанса. Если активен NetworkManager, выполните команды ниже. При другом сетевом менеджере используйте его настройки. Не запускайте два менеджера на одном интерфейсе.

```bash
systemctl is-active NetworkManager
nmcli device status
nmcli device wifi list
read -r -p 'Имя сети: ' ssid
sudo nmcli --ask device wifi connect "$ssid"
ip -br addr
```

Пароль вводите только в приглашении на плате. Проверьте вход по адресу беспроводного интерфейса. На стенде Wi-Fi проверяли у двух Armbian, у FriendlyElec использовали Ethernet.

## Ключ и повторный вход

Если нужен доступ по ключу, на компьютере в том же Bash после выхода из SSH введите имя **постоянного** пользователя. Используется уже существующий открытый ключ. Закрытый ключ остаётся на компьютере. Если вход по паролю отключён, добавьте открытый ключ через доверенную консоль.

```bash
read -r -p 'Пользователь для следующих входов: ' ACCOUNT
pub="$HOME/.ssh/id_ed25519.pub"
test -s "$pub" && ssh-copy-id -i "$pub" "${opts[@]}" "$ACCOUNT@$BOARD"
ssh "${opts[@]}" -o BatchMode=yes -o IdentitiesOnly=yes -i "${pub%.pub}" "$ACCOUNT@$BOARD" id
```

Проверьте права через `sudo -v` в интерактивном сеансе. Для переноса Armbian убедитесь, что вход работает ещё до установки. В FriendlyElec настраивайте постоянный доступ уже на eMMC.
