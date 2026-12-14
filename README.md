# NanoPi Zero2

Установка Linux на NanoPi Zero2 (RK3528) и подключение дисплея ILI9341, тачскрина XPT2046 и кнопки через 30-контактный разъём FPC.

<a name="начать-работу"></a>

**[Выбрать ОС и открыть пошаговую инструкцию →](docs/reference/os-matrix.md)**

1. Подготовьте microSD, ридер, питание и Ethernet с DHCP. Сохраните нужные данные с карты и eMMC на другом носителе.
2. Установите систему по инструкции для выбранной ОС. Проверьте вход по SSH после запуска без карты.
3. Отключите питание, сверьте [схему подключения и распиновку](docs/reference/hardware.md) и подключите устройства.
4. Включите [дисплей](docs/guides/peripherals/display.md), [тачскрин](docs/guides/peripherals/touchscreen.md) и [кнопку](docs/guides/peripherals/button.md). Проверьте [температуру](docs/guides/peripherals/temperature.md).

> **Важно.** Карта eFlasher может стереть eMMC сразу после включения. Храните её отдельно. Сигналы FPC работают на 3,3 В. Не используйте FPC24 и линии 19–21 банка GPIO4. Они управляют питанием платы.

<a name="проверенная-конфигурация"></a>
<a name="структура-репозитория"></a>
<a name="инструменты"></a>
<a name="развитие-документации"></a>

[Диагностика и восстановление](docs/guides/troubleshooting.md) · [Все разделы](docs/README.md) · [Результаты испытаний](docs/reference/validation/README.md)
