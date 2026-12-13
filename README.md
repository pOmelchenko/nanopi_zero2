# NanoPi Zero2

Практическая документация для NanoPi Zero2 / RK3528: подготовка ОС,
аппаратные интерфейсы, подключение SPI-дисплея ILI9341 и тачскрина XPT2046,
диагностика и восстановление. Репозиторий работает самостоятельно.

## Начать работу

| Задача | Документ |
| --- | --- |
| Подключить дисплей и тачскрин, сверить 30-pin FPC | [Аппаратный справочник](docs/reference/hardware.md) |
| Включить SPI1 и проверить дисплей/тач на официальной Ubuntu | [FriendlyElec Ubuntu 24.04](docs/guides/ubuntu-spi.md) |
| Connect the FPC14 button and change the ILI9341 color on each press | [Ubuntu button guide](docs/guides/ubuntu-gpio-button.md) · [Counter demo](docs/guides/ubuntu-gpio-button.md#color-counter-demo) |
| Подготовить resource.img вручную на NanoPi | [Нативная сборка DTB](docs/guides/resource-image.md) |
| Check display, touch and the FPC14 counter on Armbian microSD | [Armbian SPI](docs/guides/armbian-spi.md) · [Button demo](docs/guides/armbian-spi.md#add-the-fpc14-button) |
| Migrate Armbian to internal storage | [Backup and installation](docs/guides/armbian-emmc.md) · [Check a cardless boot](docs/guides/armbian-emmc.md#check-the-cardless-boot) |
| Draw a test pattern at boot on Armbian eMMC | [Restricted display service, optional input check and removal](docs/guides/armbian-display-service.md) |
| Найти причину сбоя или восстановить загрузку | [Диагностика и восстановление](docs/guides/troubleshooting.md) |
| Сверить ОС, ядро, диапазоны тача и результаты | [Проверенные конфигурации](docs/reference/validation/README.md) |

**Перед подключением:** сигнальные линии — 3.3 V; провода переставлять при
отключённом питании. RESET — FPC23, DC — FPC25. FPC24 и линии 19/20/21
`gpiochip4` заняты регуляторами питания: запрос этих GPIO может остановить плату.
Полная схема и предупреждения находятся в аппаратном справочнике.

## Проверенная конфигурация

| Вариант | Результат и границы проверки |
| --- | --- |
| FriendlyElec Ubuntu 24.04.3, kernel `6.1.141 #27`, eMMC | Основной маршрут: ILI9341 на `/dev/spidev1.0`, XPT2046 через `ads7846`, совместная работа после перезагрузки |
| [eMMC recovery from microSD](docs/guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd) | Restored the factory and working 16 MiB `resource` images, compared every byte and booted each from eMMC on the Ubuntu fixture |
| [Armbian 26.11.0-trunk.137 on microSD](docs/reference/validation/README.md#armbian-on-microsd), Debian 13, kernel `6.18.64-current-rockchip64` | ILI9341 at 500 kHz on `/dev/spidev0.0`, XPT2046 via `ads7846` on CS1 and a repeat under display traffic after reboot |
| [Same Armbian build on eMMC](docs/reference/validation/README.md#armbian-on-emmc) | Cold boot without a card, Ethernet SSH, display update from the FPC14 counter and touchscreen traffic. Full Ubuntu rollback remains untested. |
| Armbian 26.8 rolling, Debian 13, kernel `6.18.41-current-rockchip64` | Earlier display-only check on `/dev/spidev0.0` |
| Полные eFlasher-образы Ubuntu / Debian 13 FriendlyElec | Сборочные процедуры описаны в [разработке](docs/development/README.md); сборка полного Ubuntu-образа и аппаратный запуск Debian не выполнены |

These results apply to the specified builds and the tested
`2.8" TFT 240xRGBx320 V1.1` panel. See the [validation log](docs/reference/validation/README.md)
for the measured results and [development](docs/development/README.md) for open checks.

## Структура репозитория

```text
docs/
  guides/                          процедуры с указанной аппаратной проверкой
  reference/                       распиновка, загрузка, инструменты, результаты
  vendor/                          каталог официальных источников
  development/                     незавершённые сборки и квалификация
tools/
  target/                          Linux-скрипты и overlay для самой NanoPi
  dependencies/friendlyelec-kernel/ версии исходников и патчи vendor DTS
  SHA256SUMS                       контрольные суммы скриптов, overlay и патчей
```

[Каталог документации](docs/README.md) связывает руководства со справочником,
официальными источниками и работами в разработке. Образы ОС, бэкапы и результаты
прогонов хранятся вне отслеживаемых файлов.

## Инструменты

Локальные пути в командах разрешаются от корня репозитория. Для подготовленной
официальной Ubuntu и подключённого по схеме дисплея с тачем:

```bash
scp tools/target/enable_spi1.sh pi@192.168.1.88:/home/pi/
ssh -t pi@192.168.1.88 \
  'sudo bash /home/pi/enable_spi1.sh --touch --install --reboot'
```

Без `--touch` устанавливается только дисплей. Перед записью подготовить UART
или recovery/microSD по [руководству Ubuntu](docs/guides/ubuntu-spi.md).
Требования, режимы и проверка целостности: [справочник инструментов](docs/reference/tools.md).

```bash
git clone https://github.com/pOmelchenko/nanopi_zero2.git
cd nanopi_zero2
```

## Развитие документации

Рабочая процедура содержит применимую конфигурацию, команды, проверяемый
результат и способ восстановления. [Раздел разработки](docs/development/README.md)
содержит незавершённые варианты и критерии проверки; физический результат
фиксируется в справочнике проверенных конфигураций.
