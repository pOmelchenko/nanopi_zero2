# Проверка microSD и вход в Armbian

Для [Debian](armbian-debian.md) и [Ubuntu](armbian-ubuntu.md) используйте
отдельную карту и ридер на компьютере. Сначала пройдите [подготовку](README.md).
Сверьте подпись архива и контрольную сумму для того же имени файла.
Для отдельной подписи используйте
`gpgv --keyring "$KEYRING" "$SIGNATURE" "$img"`, где `KEYRING` — абсолютный
путь к заранее проверенной связке ключей Armbian, `SIGNATURE` — файл подписи
именно этого архива. При ошибке проверки остановитесь.

Определите размер и SHA-256 распакованного потока, например в Bash на Mac.
Переменная `img` должна содержать путь к архиву `.img.xz`.

```bash
set -euo pipefail
: "${img:?Укажите проверенный архив}"
bytes=$(xz -dc "$img" | wc -c)
raw=$(xz -dc "$img" | shasum -a 256)
printf 'bytes=%s SHA256=%s\n' "$bytes" "${raw%% *}"
```

1. Сравните список дисков до и после подключения ридера. Для macOS используйте
   `diskutil list external physical` и `diskutil info` с выбранным диском.
   Проверьте тип, ёмкость и возможность стирания. Не продолжайте при сомнении.
2. Запишите исходный образ на **всю карту** программой, которая поддерживает
   xz и проверку записи. Отключите персонализацию первого старта. Не соглашайтесь
   на форматирование разделов по запросу ОС.
3. После проверки записи заново определите диск. При необходимости подключите
   его повторно. Размонтируйте разделы и задайте `CARD` путём к устройству всей
   карты. В той же оболочке с доступом на чтение проверьте ровно длину образа.
   На карте большего размера хеш всего устройства будет другим.

```bash
python3 - "${CARD:?Нужен путь к карте}" "$bytes" "${raw%% *}" <<'PY'
import hashlib, sys
device, size, expected = sys.argv[1:]
left = int(size)
if left <= 0:
    raise SystemExit("empty image")
digest = hashlib.sha256()
with open(device, "rb") as stream:
    while left:
        block = stream.read(min(left, 4 * 1024 * 1024))
        if not block:
            raise SystemExit("short read")
        digest.update(block)
        left -= len(block)
if digest.hexdigest() != expected:
    raise SystemExit("image mismatch")
print("OK", int(size), digest.hexdigest())
PY
```

При ошибке остановитесь до загрузки. После сверки извлеките карту штатно.
Вставьте её в обесточенную плату. Подключите Ethernet к роутеру, подайте
питание и найдите адрес по DHCP. Пройдите [первый вход Armbian](https://docs.armbian.com/getting-started/first-boot-and-login/),
задайте пароль и создайте пользователя. Если SSH недоступен, проверьте
последовательную консоль. Не добавляйте ключи в образ заранее.

Снимите [исходные показатели](README.md#baseline). Сразу после входа и после
каждой загрузки убедитесь, что корень и файлы загрузки принадлежат именно SD.
Для обычного раздела на MMC используйте следующую проверку.

```bash
set -euo pipefail
root=$(findmnt -no SOURCE -T /)
test "$(findmnt -no SOURCE -T /boot/armbianEnv.txt)" = "$root"
parent=$(lsblk -dnro PKNAME "$root")
[[ $parent =~ ^mmcblk[0-9]+$ ]]
test "$(cat "/sys/block/$parent/device/type")" = SD
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
cat /proc/swaps
```

Сверьте размер карты, убедитесь, что eMMC не смонтирована и не используется
для подкачки. Если носитель неясен, остановитесь. Не запускайте
`armbian-install`. При неудачной загрузке выключите плату, снимите питание,
извлеките карту и проверьте прежнюю загрузку с eMMC. Исправляйте только карту.
