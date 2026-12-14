# NanoPi Zero2

Подготовка ОС, подключение дисплея ILI9341 и тачскрина XPT2046,
диагностика и восстановление NanoPi Zero2 (RK3528).

**[Матрица четырёх ОС](docs/reference/os-matrix.md)** показывает, что проверено
на плате. [Основной сценарий для всех четырёх ОС](docs/development/clean-images/README.md) —
загрузка с microSD, установка на eMMC и проверка периферии без карты.
Для [Armbian Debian](docs/development/clean-images/armbian-debian.md) проверили
[перенос до включения периферии](docs/guides/armbian-emmc.md#clean-transfer).
[Прямую установку с ПК по USB-C](docs/development/clean-images/usb.md) проверяем отдельно.

## Начать работу

| Задача | Документ |
| --- | --- |
| Подключить дисплей и тачскрин, сверить контакты 30-контактного разъёма FPC | [Аппаратный справочник](docs/reference/hardware.md) |
| Install Ubuntu with eFlasher and set up SPI1, touch and the FPC14 switch | [FriendlyElec Ubuntu 24.04 Core](docs/guides/friendlyelec-ubuntu.md) |
| Install stock Debian with eFlasher, enable the display and inputs, and verify rollback | [FriendlyElec Debian 13 Core](docs/guides/friendlyelec-debian.md) |
| Включить SPI1 и проверить дисплей с тачскрином на официальной Ubuntu | [FriendlyElec Ubuntu 24.04](docs/guides/ubuntu-spi.md) |
| Менять цвет экрана при каждом нажатии кнопки FPC14 | [Кнопка в Ubuntu](docs/guides/ubuntu-gpio-button.md) · [Счётчик](docs/guides/ubuntu-gpio-button.md#color-counter-demo) |
| Подготовить `resource.img` вручную на NanoPi | [Сборка DTB на плате](docs/guides/resource-image.md) |
| Проверить дисплей, тачскрин и кнопку в Armbian с microSD | [SPI в Armbian](docs/guides/armbian-spi.md) · [Счётчик](docs/guides/armbian-spi.md#add-the-fpc14-button) |
| [Armbian Ubuntu 26.04 Minimal](docs/guides/armbian-ubuntu.md) | [microSD → eMMC · #7](docs/reference/validation/armbian-ubuntu-2026-12-14.md) |
| Перенести Armbian на eMMC | [Резервная копия и установка](docs/guides/armbian-emmc.md) · [Загрузка без карты](docs/guides/armbian-emmc.md#check-the-cardless-boot) |
| Вывести тестовую таблицу при загрузке Armbian с eMMC | [Служба дисплея, проверка ввода и удаление](docs/guides/armbian-display-service.md) |
| Включить датчик температуры RK3528 | [Наложение TSADC в Armbian и откат](docs/guides/armbian-temperature.md) · [Проверка на eMMC](docs/reference/validation/README.md#armbian-soc-temperature) |
| Найти причину сбоя или восстановить загрузку | [Диагностика и восстановление](docs/guides/troubleshooting.md) |
| Сверить ОС, ядро, диапазоны координат и результаты | [Журнал испытаний](docs/reference/validation/README.md) |

**Меняйте подключение только при отключённом питании.** Сигнальные линии
работают при 3,3 В. RESET — FPC23, DC — FPC25. FPC24 и линии 19, 20 и 21
`gpiochip4` заняты регуляторами питания. Запрос этих GPIO может остановить плату.

## Проверенная конфигурация

| Вариант | Результат и границы проверки |
| --- | --- |
| FriendlyElec Ubuntu 24.04.3, ядро `6.1.141 #27`, eMMC | ILI9341 на `/dev/spidev1.0` и XPT2046 через `ads7846` вместе работают после перезагрузки |
| [Восстановление раздела eMMC с microSD](docs/guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd) | Заводской и рабочий образы `resource` по 16 МиБ восстановили, побайтно сверили и с каждым загрузили Ubuntu с eMMC |
| [Armbian 26.11.0-trunk.137 на microSD](docs/reference/validation/README.md#armbian-on-microsd), Debian 13, ядро `6.18.64-current-rockchip64` | ILI9341 на `/dev/spidev0.0` при 500 кГц, XPT2046 через `ads7846` на CS1, повторная проверка при обновлении экрана после перезагрузки |
| [Та же сборка Armbian на eMMC](docs/reference/validation/README.md#armbian-on-emmc) | Холодный старт без карты, SSH по Ethernet, обновление счётчика FPC14 и обмен с тачскрином. Полный возврат на Ubuntu не проверен |
| Armbian 26.8, Debian 13, ядро `6.18.41-current-rockchip64` | Ранняя проверка только дисплея на `/dev/spidev0.0` |
| Stock FriendlyElec eFlasher, 20260914 | Verified all nine written images on [Ubuntu 24.04](docs/reference/validation/friendlyelec-ubuntu-2026-12-14.md#installation-and-readback) and [Debian 13](docs/reference/validation/friendlyelec-debian-2026-12-14.md#installation-and-readback) before the first eMMC boot |

Результаты относятся к указанным сборкам и панели `2.8" TFT 240xRGBx320 V1.1`.
Измерения собраны в [журнале испытаний](docs/reference/validation/README.md), открытые вопросы — в [разделе разработки](docs/development/README.md).

## Структура репозитория

```text
docs/
  guides/                          процедуры с указанной аппаратной проверкой
  reference/                       распиновка, загрузка, инструменты, результаты
  vendor/                          каталог официальных источников
  development/                     незавершённые сборки и квалификация
tools/
  target/                          скрипты Linux и наложения для NanoPi
  dependencies/friendlyelec-kernel/ версии исходников и патчи DTS производителя
  SHA256SUMS                       контрольные суммы скриптов, наложений и патчей
```

[Каталог документации](docs/README.md) связывает руководства со справочником,
официальными источниками и работами в разработке. Образы ОС, резервные копии и результаты
прогонов хранятся вне отслеживаемых файлов.

## Инструменты

Пути в командах отсчитываются от корня репозитория. На подготовленной
официальной Ubuntu с подключёнными дисплеем и тачскрином выполните команды ниже.

```bash
scp tools/target/enable_spi1.sh pi@192.168.1.88:/home/pi/
ssh -t pi@192.168.1.88 \
  'sudo bash /home/pi/enable_spi1.sh --touch --install --reboot'
```

Без `--touch` настраивается только дисплей. Перед записью подготовьте UART
или карту восстановления по [руководству Ubuntu](docs/guides/ubuntu-spi.md). Режимы работы и проверка
целостности описаны в [справочнике инструментов](docs/reference/tools.md).

```bash
git clone https://github.com/pOmelchenko/nanopi_zero2.git
cd nanopi_zero2
```

## Развитие документации

Рабочая процедура содержит применимую конфигурацию, команды, проверяемый
результат и способ восстановления. [Раздел разработки](docs/development/README.md)
содержит незавершённые варианты и критерии проверки; физический результат
фиксируется в справочнике проверенных конфигураций.
