# Инструменты NanoPi Zero2

Для [прямой записи по USB-C](../development/clean-images/usb.md) используйте [файлы для Mac](../../tools/host/usb) только из инструкции выбранной ОС. Имена скриптов совпадают, но образы и проверки разметки различаются. Работайте в отдельной пустой папке вне репозитория.

Для настройки устройств в Linux выберите программу по задаче.

| Задача | Что запустить на NanoPi | Что наблюдать |
| --- | --- | --- |
| [Проверить кнопку](../guides/peripherals/button.md#test) | `button_counter.py` | Нажатия и отпускания в терминале |
| [Показать изображение](../guides/peripherals/display.md#test) | `test_ili9341.py` | Таблица или текст на дисплее |
| [Измерить координаты](../guides/peripherals/touchscreen.md#test) | `test_xpt2046.py` | Касания мишеней и файл с результатами |
| [Связать кнопку с дисплеем](../guides/peripherals/button.md#цветной-счётчик) | `button_display.py` | Число и цвет при каждом нажатии |

Для [установщика SPI прежней Ubuntu](#установщик-friendlyelec) и [файлов дерева устройств](#device-tree) проверьте совместимость ядра до начала работы.

## Как выбрать параметры экрана

> **DC selection** · The [board wiring setting](display-and-touch.md#wiring)
> selects FPC8 (GPIO4 offset 12) or the original FPC25 (offset 22).
> The defaults described below assume the original harness.

[Перенесите инструменты](../guides/peripherals/tools.md) и установите зависимости своей системы. Для работы с экраном нужны Python 3, libgpiod v2, spidev, Pillow и шрифт DejaVu Sans.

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
`KEY_PROG1` средствами стандартной библиотеки Python 3. [Проверка в терминале](../guides/peripherals/button.md#test) подходит для четырёх ОС. [Пример вывода на прежней Ubuntu](../guides/ubuntu-gpio-button.md#check-the-button) показывает те же события.

[`button_display.py`](../../tools/target/button_display.py) использует тот же декодер evdev и драйвер ILI9341 для
[цветного счётчика](../guides/peripherals/button.md#цветной-счётчик). После первого кадра передаются только изменённые области.
Для старой версии см. [запуск счётчика на Ubuntu с ядром #27](../guides/ubuntu-gpio-button.md#color-counter-demo).

## Установщик FriendlyElec

Для выпуска **20260914** с ядром `6.1.141 #61` используйте [сборку на компьютере и сверку 16 МиБ](../guides/peripherals/friendlyelec.md#backup).

Для прежней Ubuntu с ядром `6.1.141 #27` [запускайте установщик](../guides/ubuntu-spi.md#run-the-installer) через [`enable_spi1.sh`](../../tools/target/enable_spi1.sh). Bash собирает образ. [`spi1_resource.py`](../../tools/target/spi1_resource.py) на системном Python 3 проверяет носитель и управляет записью, откатом и перезагрузкой. Скопируйте оба файла из одной ревизии.

- По умолчанию работает `--check`. Сборка с APT требует `--build` или `--install`.
- Только `--install` разрешает менять `resource` и автозагрузку. Носитель `--media emmc` или `--media sd` должен совпасть с загруженной системой. При двух разделах `resource` скрипт останавливается.
- По умолчанию каталог `/var/lib/nanopi-zero2-spi1` содержит исходники в `kernel-rk3528/`, промежуточные образы в `runs/` и [копии для отката](../guides/ubuntu-spi.md#rollback) в `backups/spi-…/`. Для `--work-dir` нужен абсолютный путь с существующим родителем. Все каталоги пути должны принадлежать root и запрещать запись группе и остальным.

[Автономные тесты #44](../../tests/test_spi1_resource.py) запускаются из корня репозитория без sudo. Команда `python3 -IB -m unittest discover -s tests -p test_spi1_resource.py -v` использует временные файлы и имитирует системные данные Linux. Нативную сборку ядра, реальный ввод-вывод MMC и перезапуск на плате эта проверка не выполняет.

## Общий тест ILI9341

[`tools/target/test_ili9341.py`](../../tools/target/test_ili9341.py) поддерживает:

- полную инициализацию ILI9341 и RGB565;
- тестовую таблицу и UTF-8 текст через Pillow;
- `--gpiochip`, `--dc` и `--reset`;
- выбор устройства SPI в Linux через `--bus` и `--device`;
- частоту и поворот изображения.

[Проверка таблицы и кириллицы](../guides/peripherals/display.md#test) использует DC 22 и RESET 0 банка GPIO4. **Не задавайте линии 19–21 GPIO4**. В [версии 86cadb7](https://github.com/pOmelchenko/nanopi_zero2/blob/86cadb72f734a940105ca32c480524e44840fa82/tools/target/test_ili9341.py#L22-L58) программа передавала номера в libgpiod без проверки. Даже при наличии [программной защиты](https://github.com/pOmelchenko/nanopi_zero2/issues/42) сверьте [назначение контактов](display-and-touch.md#wiring).

Буфер кадра передаётся через `writebytes2()`. Не заменяйте этот вызов
на `xfer2()`. Для отрисовки достаточно передачи, а дополнительное чтение
приводило к нестабильной работе SPI на RK3528.

<a name="guided-тест-xpt2046"></a>

## Проверка XPT2046 по мишеням

[`test_xpt2046.py`](../../tools/target/test_xpt2046.py) находит устройство ввода `ADS7846 Touchscreen` по имени,
определяет его `/dev/input/eventX` и показывает на ILI9341 [пять мишеней](../guides/peripherals/touchscreen.md#test) или [сетку 9 + 9](../guides/peripherals/touchscreen.md#grid) с флагом `--grid`.
После принятого касания мишень становится зелёной. Скрипт пишет в дисплей на CS0.
С CS1 работает драйвер ядра. Координаты и давление поступают через evdev.

Держите `test_ili9341.py` рядом с `test_xpt2046.py`. По умолчанию тест выбирает
`--bus 1`, `--device 0`, 1 МГц, RESET=0, DC=22 и сохраняет результат в
`/tmp/xpt2046-guided-samples.json`. Параметр `--event` задаёт устройство ввода,
`--timeout` — время ожидания одной мишени в секундах. Для обоих режимов указывайте
[шину своей ОС](../guides/peripherals/tools.md#session), `--speed 500000` и отдельный путь
`--output` для каждого прогона. Границы калибровки описаны в [справочнике тачскрина](display-and-touch.md).

<a name="restricted-boot-check-on-armbian"></a>

## Запуск дисплея с ограниченными правами в Armbian

[Служба systemd](../../tools/target/nanopi-display.service) и [скрипт запуска](../../tools/target/display_service.py) используют драйвер `test_ili9341.py`
на 500 кГц. При настройке скрипт открывает два устройства от root и сбрасывает
привилегии до вывода изображения. [Дополнительный наблюдатель](../../tools/target/check_display_inputs.py) читает события
кнопки и тачскрина по именам устройств под отдельной временной учётной записью.
См. [установку и удаление](../guides/armbian-display-service.md).

<a name="device-tree"></a>

## Дерево устройств

> [Armbian overlay menu and reboot check](validation/armbian-config-overlays-2026-12-15.md) ·
> On the tested Zero2, `armbian-config --cmd DTO001` lists six entries and
> checks `spidev-touch`, `fpc14-button` and `tsadc` from `overlays=`.
> It does not show the selection from `user_overlays=`. Avoid duplicates.

- [Датчик температуры в Armbian](../../tools/target/overlays/rk3528-tsadc.dts) включается отдельно. [В обеих системах FriendlyElec](../guides/peripherals/temperature.md#friendlyelec) он доступен сразу.
- [Кнопка FPC14 в Armbian](../../tools/target/overlays/rk3528-fpc14-button.dts) регистрирует то же устройство `KEY_PROG1` независимо от SPI.
- [Только дисплей в Armbian](../../tools/target/overlays/rk3528-spidev.dts) использует SPI1 CS0.
- [Дисплей и тачскрин в Armbian](../../tools/target/overlays/rk3528-spidev-touch.dts) используют CS0, CS1 и прерывание касания.
  Выберите ровно одно [наложение SPI](../guides/peripherals/armbian.md#enable).
- [Патчи FriendlyElec и версии исходников](../../tools/dependencies/friendlyelec-kernel/README.md) задают варианты ручной сборки
  для одного дисплея и для дисплея с тачскрином.

## Контроль целостности

[`tools/SHA256SUMS`](../../tools/SHA256SUMS) содержит контрольные суммы комплектов USB-C для Mac, скриптов для платы, службы systemd,
исходников дерева устройств и патчей. Запустите проверку из корня репозитория.

```bash
# Linux:
sha256sum -c tools/SHA256SUMS
# macOS:
shasum -a 256 -c tools/SHA256SUMS
```
