# Инструменты NanoPi Zero2

Все исполняемые скрипты находятся в `tools/target/` и работают в Linux
самой NanoPi. Команды копирования выполняются с рабочей станции из корня
репозитория. Для тестов дисплея и тачскрина нужны libgpiod v2, spidev, Pillow
и DejaVu Sans для UTF-8.
Установка зависимостей: [Ubuntu](../guides/ubuntu-spi.md#установить-runtime),
[Armbian](../guides/armbian-spi.md#prepare-the-board).

<a name="fpc14-header-button"></a>

## Кнопка на FPC14

[`build_gpio_button.sh`](../../tools/target/build_gpio_button.sh) добавляет [фрагмент DTSI кнопки](../../tools/dependencies/friendlyelec-kernel/nanopi-zero2-gpio-button.dtsi) в копию текущего
раздела `resource`. Скрипту нужны объекты Git зафиксированной версии ядра.
См. [порядок сборки и установки](../guides/ubuntu-gpio-button.md).

[`button_counter.py`](../../tools/target/button_counter.py) находит устройство ввода по имени и считает нажатия
`KEY_PROG1` средствами стандартной библиотеки Python 3. См. [команду и пример вывода](../guides/ubuntu-gpio-button.md#check-the-button).

[`button_display.py`](../../tools/target/button_display.py) использует тот же декодер evdev и драйвер ILI9341 для
[цветного счётчика](../guides/ubuntu-gpio-button.md#color-counter-demo). После первого кадра передаются только изменённые области.
По умолчанию выбраны настройки Ubuntu `--bus 1 --speed 1000000`.
Для [счётчика в Armbian](../guides/armbian-spi.md#add-the-fpc14-button) используйте те же файлы Python с `--bus 0 --speed 500000`.

## Установщик FriendlyElec

[`enable_spi1.sh`](../../tools/target/enable_spi1.sh) — автономный Bash-скрипт
с зафиксированным коммитом ядра и встроенными вариантами DTS-патча. Достаточно
скопировать один файл. Обычный вызов собирает и проверяет образ; `--install`
разрешает запись раздела `resource`, `--reboot` — перезагрузку после записи,
`--touch` — XPT2046 на CS1 и автозагрузку `ads7846`.

Рабочий каталог по умолчанию — `/var/lib/nanopi-zero2-spi1`:
`kernel-rk3528/` содержит рабочую копию исходников ядра, `runs/` — образы и проверки,
`backups/` — резервные копии перед установкой. Его можно задать через
`--work-dir`. Не включать тачскрин до подключения его IRQ.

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

В проверенной сборке Armbian для **обоих** тестов укажите `--bus 0 --speed 500000`.
В ядре FriendlyElec псевдонимы SPI задают `/dev/spidev1.0`. Укажите `--bus 1`.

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
и параметры SPI/GPIO. Запуск — в [руководстве Ubuntu](../guides/ubuntu-spi.md#проверить-тачскрин),
границы калибровки — в [справочнике тачскрина](display-and-touch.md).

<a name="restricted-boot-check-on-armbian"></a>

## Запуск дисплея с ограниченными правами в Armbian

[Служба systemd](../../tools/target/nanopi-display.service) и [скрипт запуска](../../tools/target/display_service.py) используют драйвер `test_ili9341.py`
на 500 кГц. При настройке скрипт открывает два устройства от root и сбрасывает
привилегии до вывода изображения. [Дополнительный наблюдатель](../../tools/target/check_display_inputs.py) читает события
кнопки и тачскрина по именам устройств под отдельной временной учётной записью.
См. [установку и удаление](../guides/armbian-display-service.md).

<a name="device-tree"></a>

## Дерево устройств

- [Кнопка FPC14 в Armbian](../../tools/target/overlays/rk3528-fpc14-button.dts) регистрирует то же устройство `KEY_PROG1` независимо от SPI.
- [Только дисплей в Armbian](../../tools/target/overlays/rk3528-spidev.dts) использует SPI1 CS0.
- [Дисплей и тачскрин в Armbian](../../tools/target/overlays/rk3528-spidev-touch.dts) используют CS0, CS1 и прерывание касания.
  Выберите ровно одно [наложение SPI](../guides/armbian-spi.md#enable-touch).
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
