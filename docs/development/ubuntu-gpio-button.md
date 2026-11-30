# Физическая кнопка на NanoPi Zero2 под Ubuntu

Пример для FriendlyELEC Ubuntu 24.04.3, ядро `6.1.141 #27`. Кнопка появляется
в Linux как устройство ввода `NanoPi Zero2 header button` и выдаёт событие
`KEY_PROG1` (код 148). Действие при нажатии выбирает приложение.
Фрагмент [Device Tree](../../tools/dependencies/friendlyelec-kernel/nanopi-zero2-gpio-button.dtsi)
можно добавить к заводской конфигурации, дисплею ILI9341 или дисплею с XPT2046.
Сборка и содержимое DTB проверены для всех трёх вариантов. Нажатия на физической
NanoPi и пригодность выбранного интервала для конкретной кнопки предстоит проверить.

## Подключение и дребезг

При отключённом питании подключить два вывода нормально разомкнутой кнопки.
Для четырёхконтактной тактовой кнопки выбрать пару, которая замыкается только при нажатии.

| Вывод кнопки | Контакт 30-pin FPC |
| --- | --- |
| Первый | **14**, `GPIO1_B4`, линия 12 банка GPIO1 |
| Второй | **16**, GND |

Встроенная подтяжка к 3,3 В держит отпущенный вход в логической единице.
Нажатие соединяет его с землёй. Отдельный провод питания к кнопке не нужен.
**FPC24 управляет питанием GPU через PWM0.** Раскладка дисплея, тача и регуляторов
приведена в [аппаратном справочнике](../reference/hardware.md).

В DTS свойство `pinctrl-0` выбирает для драйвера `gpio-keys` группу
`<1 RK_PB4 RK_FUNC_GPIO &pcfg_pull_up>`. Сам драйвер запрашивает вход с
`GPIO_ACTIVE_LOW`. Свойство `debounce-interval = <20>` задаёт 20 мс подавления
дребезга. Если контроллер не поддерживает аппаратную фильтрацию, драйвер
применяет программную задержку перед чтением состояния. Интервал можно изменить
в DTSI и пересобрать образ из сохранённой исходной копии. Короткий импульс,
который полностью укладывается в этот интервал, может не дать события.

## Подготовить образ на плате

Команды рассчитаны на Bash в Ubuntu, загруженной с eMMC. Исходный файл
`resource.before-button.img` сохраняет и текущую конфигурацию дисплея/тача.
До установки скопировать его на рабочую станцию для восстановления через microSD.

Из корня этого репозитория установить инструменты и найти раздел `resource`.
Для указанного заводского образа eMMC — `/dev/mmcblk2`; сверить устройство по
`lsblk` и загрузочной конфигурации своей платы.

```bash
sudo apt update
sudo apt install build-essential device-tree-compiler git patch python3 evtest
lsblk -o PATH,SIZE,PARTLABEL,MOUNTPOINTS
run=$(mktemp -d "$HOME/nanopi-button.XXXXXXXX")
resource=$(lsblk -lnpo PATH,PARTLABEL /dev/mmcblk2 | awk '$2 == "resource" {print $1}')
test -b "$resource" && sudo cat "$resource" > "$run/resource.before-button.img"
```

Скрипт читает закреплённый коммит из Git и сравнивает базовый DTB с извлечённым
из резервной копии побайтно. Если в системе уже есть checkout из процедуры
[сборки SPI](../guides/resource-image.md), передать его путь как первый аргумент
при наличии прав чтения. Для новой рабочей копии и сборки:

```bash
kernel="$run/kernel-rockchip"
git init -q "$kernel"
git -C "$kernel" fetch --depth=1 https://github.com/friendlyarm/kernel-rockchip.git \
  221af17f44d3b513b53b694d5b41614e53c5ab1b
tools/target/build_gpio_button.sh "$kernel" \
  "$run/resource.before-button.img" "$run/resource.button.img"
```

Скрипт сохраняет новый файл только после проверки собранного образа. При отличии
от известной базы он останавливается. В таком случае стоит выяснить, какие ещё
изменения внесены в активный DTB. Если собранный поставщиком `dtc` уже есть в
переданном checkout, скрипт использует его. Сведения о формате:
[resource.img на NanoPi](../reference/boot.md).

## Установить и проверить

Следующий блок **записывает раздел eMMC**. Выполнять его после переноса резервной
копии на рабочую станцию. Проверки внутри блока сверяют размер, метку и текущее
содержимое раздела перед записью. После записи образ читается обратно для сравнения.

```bash
(
    set -eu
    test -b "$resource"
    test "$(lsblk -dn -o PARTLABEL "$resource")" = resource
    test "$(sudo blockdev --getsize64 "$resource")" = "$(stat -c %s "$run/resource.button.img")"
    sudo cmp "$run/resource.before-button.img" "$resource"
    sudo dd if="$run/resource.button.img" of="$resource" bs=1M conv=fsync status=progress
    sudo cmp "$run/resource.button.img" "$resource"
) && sudo reboot
```

После загрузки выполнить `sudo evtest` и выбрать **NanoPi Zero2 header button**
по имени в списке. Номер `eventX` ядро назначает при загрузке. Замкнуть и
отпустить кнопку несколько раз. Ожидается по одному событию каждого вида за цикл:

```text
EV_KEY  KEY_PROG1  value 1
EV_KEY  KEY_PROG1  value 0
```

При удержании кнопки повторов не ожидается. Это сокращённое представление
событий. `EV_SYN` в выводе `evtest` завершает пакет ввода. Линию кнопки
к этому моменту уже занимает драйвер `gpio-keys`.

Если устройства в `evtest` нет, проверить, что загрузился новый DTB:

```bash
tr -d '\0' < /proc/device-tree/gpio-keys-header/label
sudo dmesg | grep -Ei 'gpio.keys|header button|pinctrl'
```

Для отката использовать сохранённый **до установки кнопки** файл
`resource.before-button.img`. Если система не загрузилась, запустить
[восстановление через microSD](../guides/troubleshooting.md#восстановление-friendlyelec-ubuntu),
выбрать именно раздел `resource` целевой eMMC и после восстановления сравнить
его с этой копией.

## Пример приложения на Python

[Счётчик нажатий](../../tools/target/button_counter.py) читает события Linux
Input на Ubuntu arm64. После загрузки DTB с кнопкой запустить из корня репозитория:

```bash
sudo python3 tools/target/button_counter.py
```

Приложение находит устройство по имени `NanoPi Zero2 header button` и использует
только стандартную библиотеку Python 3. Оно увеличивает счётчик на каждом
нажатии `KEY_PROG1` и выводит отдельную строку при отпускании. Например, два
нажатия с отпусканием дадут такой вывод:

```text
Нажатий: 1
Кнопка отпущена
Нажатий: 2
Кнопка отпущена
```

Удержание кнопки не увеличивает счётчик. За подавление дребезга отвечает
`gpio-keys` с интервалом из DTS. Для своего действия при нажатии добавь вызов
в ветку `value == 1` функции `count_presses`. Остановка — `Ctrl+C`.

## Исходники

- [DTS платы в закреплённом ядре FriendlyELEC](https://github.com/friendlyarm/kernel-rockchip/blob/221af17f44d3b513b53b694d5b41614e53c5ab1b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts)
- [Обработка debounce в драйвере gpio_keys](https://github.com/friendlyarm/kernel-rockchip/blob/221af17f44d3b513b53b694d5b41614e53c5ab1b/drivers/input/keyboard/gpio_keys.c)
- [Схема NanoPi Zero2, лист 16](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=16)
