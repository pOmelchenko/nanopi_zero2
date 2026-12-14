# Инструменты NanoPi Zero2

Для четырёх ОС из [матрицы](os-matrix.md) сначала [перенесите инструменты](../guides/peripherals/tools.md) и установите зависимости своей системы. Для работы с экраном нужны Python 3, libgpiod v2, spidev, Pillow и шрифт DejaVu Sans.

- [Armbian Debian и Ubuntu](../guides/peripherals/armbian.md) — системный Python, `/dev/spidev0.0`, параметры `--bus 0 --speed 500000`.
- [FriendlyElec Debian](../guides/peripherals/friendlyelec.md#debian) — системный Python, [FriendlyElec Ubuntu](../guides/peripherals/friendlyelec.md#ubuntu) — `/opt/ili9341/bin/python`. В обеих системах используется `/dev/spidev1.0`, параметры `--bus 1 --speed 500000`.

На плате [сверьте шину и интерпретатор](../guides/peripherals/tools.md#session). При запуске задайте шину и частоту явно. По умолчанию тест дисплея выбирает шину 0 и 4 МГц, тест тачскрина и цветной счётчик — шину 1 и 1 МГц. Частота 500 кГц относится к выводу изображения на CS0.

<a name="fpc14-header-button"></a>

## Кнопка на FPC14

Для четырёх ОС начните с [подключения и проверки кнопки](../guides/peripherals/button.md). Для прежней Ubuntu с ядром `6.1.141 #27` доступна сборка на плате.

[`build_gpio_button.sh`](../../tools/target/build_gpio_button.sh) добавляет [фрагмент DTSI кнопки](../../tools/dependencies/friendlyelec-kernel/nanopi-zero2-gpio-button.dtsi) в копию текущего
раздела `resource`. Скрипту нужны объекты Git зафиксированной версии ядра.
См. [порядок сборки и установки](../guides/ubuntu-gpio-button.md).

[`button_counter.py`](../../tools/target/button_counter.py) находит устройство ввода по имени и считает нажатия
`KEY_PROG1` средствами стандартной библиотеки Python 3. См. [команду и пример вывода](../guides/ubuntu-gpio-button.md#check-the-button).

[`button_display.py`](../../tools/target/button_display.py) использует тот же декодер evdev и драйвер ILI9341 для
[цветного счётчика](../guides/ubuntu-gpio-button.md#color-counter-demo). После первого кадра передаются только изменённые области.
[Запуск на четырёх ОС](../guides/peripherals/button.md#test) использует общий набор файлов Python.

## Установщик FriendlyElec

Для выпуска **20260914** с ядром `6.1.141 #61` используйте [сборку на компьютере и сверку 16 МиБ](../guides/peripherals/friendlyelec.md#backup). Далее описан установщик, проверенный на прежней Ubuntu `#27`.

[`enable_spi1.sh`](../../tools/target/enable_spi1.sh) — автономный Bash-скрипт
с зафиксированным коммитом ядра и встроенными вариантами DTS-патча. Достаточно
скопировать один файл. При выключенной SPI1 обычный вызов устанавливает зависимости, собирает и проверяет образ. `--install`
разрешает запись раздела `resource`, `--reboot` — перезагрузку после записи,
`--touch` — XPT2046 на CS1 и автозагрузку `ads7846`.

Рабочий каталог по умолчанию — `/var/lib/nanopi-zero2-spi1`:
`kernel-rk3528/` содержит рабочую копию исходников ядра, `runs/` — образы и проверки,
`backups/` — резервные копии перед установкой. Его можно задать через
`--work-dir`. Подключите IRQ до включения тачскрина.

При уже работающих SPI1 и CS1 повторный запуск с `--touch` может перезаписать `/etc/modules-load.d/nanopi-xpt2046.conf` даже без `--install`. Сохраните прежний файл. Перед установкой проверьте носитель. Поиск единственной метки `resource` сам по себе не подтверждает, что выбрана загруженная eMMC. [Условия доработки установщика](https://github.com/pOmelchenko/nanopi_zero2/issues/44).

Требуется Bash с `mapfile` и Linux-инструменты сборки; скрипт сам устанавливает
APT-зависимости. Работает с официальным FriendlyElec-образом и от root.
Режимы и проверки перед записью: [руководство Ubuntu](../guides/ubuntu-spi.md#автоматическая-установка).

## Общий тест ILI9341

[`tools/target/test_ili9341.py`](../../tools/target/test_ili9341.py) поддерживает:

- полную инициализацию ILI9341 и RGB565;
- тестовую таблицу и UTF-8 текст через Pillow;
- `--gpiochip`, `--dc` и `--reset`;
- выбор устройства SPI в Linux через `--bus` и `--device`;
- частоту и поворот изображения.

[Проверка таблицы и кириллицы](../guides/peripherals/display.md#test) использует DC 22 и RESET 0 банка GPIO4. **Не задавайте линии 19–21 GPIO4**. В [версии 86cadb7](https://github.com/pOmelchenko/nanopi_zero2/blob/86cadb72f734a940105ca32c480524e44840fa82/tools/target/test_ili9341.py#L22-L58) программа передавала номера в libgpiod без проверки. Даже при наличии [программной защиты](https://github.com/pOmelchenko/nanopi_zero2/issues/42) сверьте [назначение контактов](hardware.md).

Буфер кадра передаётся через `writebytes2()`. Не заменяйте этот вызов
на `xfer2()`. Для отрисовки достаточно передачи, а дополнительное чтение
приводило к нестабильной работе SPI на RK3528.

<a name="guided-тест-xpt2046"></a>

## Проверка XPT2046 по мишеням

[`test_xpt2046.py`](../../tools/target/test_xpt2046.py) находит устройство ввода `ADS7846 Touchscreen` по имени,
определяет его `/dev/input/eventX` и показывает пять мишеней на ILI9341.
После нажатия и отпускания мишень становится зелёной. Скрипт не открывает CS1
напрямую. Он проверяет драйвер ядра, IRQ, координаты и давление при выводе на CS0.

Оба Python-файла держать в одном каталоге: тест тачскрина загружает
`test_ili9341.py` относительно своего пути. По умолчанию тест тачскрина выбирает
`--bus 1`, `--device 0`, 1 МГц, RESET=0, DC=22; результат сохраняет в
`/tmp/xpt2046-guided-samples.json`. Доступны `--event`, `--timeout`, `--output`
и параметры SPI/GPIO. Запуск описан в [проверке по пяти мишеням](../guides/peripherals/touchscreen.md#test), границы калибровки — в [справочнике тачскрина](display-and-touch.md).

<a name="restricted-boot-check-on-armbian"></a>

## Запуск дисплея с ограниченными правами в Armbian

[Служба systemd](../../tools/target/nanopi-display.service) и [скрипт запуска](../../tools/target/display_service.py) используют драйвер `test_ili9341.py`
на 500 кГц. При настройке скрипт открывает два устройства от root и сбрасывает
привилегии до вывода изображения. [Дополнительный наблюдатель](../../tools/target/check_display_inputs.py) читает события
кнопки и тачскрина по именам устройств под отдельной временной учётной записью.
См. [установку и удаление](../guides/armbian-display-service.md).

<a name="device-tree"></a>

## Дерево устройств

- [Датчик температуры в Armbian](../../tools/target/overlays/rk3528-tsadc.dts) включается отдельно. [В обеих системах FriendlyElec](../guides/peripherals/temperature.md#friendlyelec) он доступен сразу.
- [Кнопка FPC14 в Armbian](../../tools/target/overlays/rk3528-fpc14-button.dts) регистрирует то же устройство `KEY_PROG1` независимо от SPI.
- [Только дисплей в Armbian](../../tools/target/overlays/rk3528-spidev.dts) использует SPI1 CS0.
- [Дисплей и тачскрин в Armbian](../../tools/target/overlays/rk3528-spidev-touch.dts) используют CS0, CS1 и прерывание касания.
  Выберите ровно одно [наложение SPI](../guides/peripherals/armbian.md#enable).
- [Патчи FriendlyElec и версии исходников](../../tools/dependencies/friendlyelec-kernel/README.md) задают варианты ручной сборки
  для одного дисплея и для дисплея с тачскрином.

## Контроль целостности

[`tools/SHA256SUMS`](../../tools/SHA256SUMS) содержит контрольные суммы скриптов для платы, службы systemd,
исходников дерева устройств и патчей. Запустите проверку из корня репозитория.

```bash
# Linux:
sha256sum -c tools/SHA256SUMS
# macOS:
shasum -a 256 -c tools/SHA256SUMS
```
