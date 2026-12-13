# ILI9341 и XPT2046

Дисплей `2.8" TFT 240xRGBx320 V1.1`, ILI9341-compatible, RGB565.
XPT2046 подключён к той же SPI1-шине на отдельном CS1. Полная разводка —
в [аппаратном справочнике](hardware.md), процедуры — в [руководстве Ubuntu](../guides/ubuntu-spi.md).

## Аппаратно проверенный XPT2046

Проверенная общая SPI1-схема:

- дисплей: CS0/FPC21, RESET/FPC23, DC/FPC25;
- touch `T_CLK` разделяет FPC17 с SCK дисплея;
- touch `T_DIN` разделяет FPC19 с MOSI дисплея;
- touch `T_CS` идёт отдельно на CS1/FPC22;
- touch `T_DO` идёт на MISO/FPC20; SDO самого дисплея не подключён;
- touch `T_IRQ` идёт на FPC4/GPIO4_A4/gpiochip4 line 4.

Все сигналы имеют уровень 3.3 V. Жгут переставлять только при полностью
отключённом питании. FPC24 и gpiochip4 lines 19/20/21 не использовать.

The [Armbian microSD check](validation/README.md#armbian-on-microsd)
uses the same harness with `vcc_3v3` and `pendown-gpios` in a
[standalone overlay](../../tools/target/overlays/rk3528-spidev-touch.dts).
Use [bus 0 on that build](../guides/armbian-spi.md#enable-touch).

The following fragment and calibration describe FriendlyElec Ubuntu.

```dts
num-cs = <2>;
pinctrl-0 = <&spi1_pins &spi1_csn0 &spi1_csn1>;

touchscreen@1 {
    compatible = "ti,tsc2046";
    reg = <1>;
    interrupts = <RK_PA4 IRQ_TYPE_EDGE_FALLING>;
    spi-max-frequency = <1000000>;
    pendown-gpio = <&gpio4 RK_PA4 GPIO_ACTIVE_LOW>;
    vcc-supply = <&vcc_3v3_s3>;
    ti,x-min = /bits/ 16 <250>;
    ti,x-max = /bits/ 16 <3800>;
    ti,y-min = /bits/ 16 <350>;
    ti,y-max = /bits/ 16 <3650>;
    ti,x-plate-ohms = /bits/ 16 <400>;
    ti,pressure-max = /bits/ 16 <2000>;
    ti,debounce-max = /bits/ 16 <10>;
    ti,debounce-tol = /bits/ 16 <50>;
    ti,debounce-rep = /bits/ 16 <2>;
    touchscreen-inverted-x;
};
```

Raw-калибровка проведена экранными мишенями, а не угадана: X уменьшался слева
направо (`~3520 -> ~514`), Y увеличивался сверху вниз (`~500 -> ~3490`). Поэтому
оси не меняются местами, X инвертируется в DT ровно один раз. После драйвера
ядро объявило диапазоны X `0..3550`, Y `350..3650`, pressure `0..2000`.
Точный прогон стилусом для этого экземпляра дал диагностическую проекцию
`pixel_x = 0.0663308 * event_x + 4.3834` и
`pixel_y = 0.0891104 * event_y - 17.605`, с максимальной ошибкой `2.1 px`.
Эти коэффициенты не следует слепо переносить на другой экземпляр панели.

[Guided-проверка в руководстве Ubuntu](../guides/ubuntu-spi.md#проверить-тачскрин)
записывает диапазоны, samples, pressure и линейную ошибку в
`/tmp/xpt2046-guided-samples.json`.

Vendor kernel при загрузке модуля печатает сообщения вида
`SPI driver ads7846 has no spi_device_id for ti,tsc2046`. Это известная
особенность его неполной SPI ID-таблицы: OF binding и input device после этого
успешно создаются. Ошибками считаются отсутствие `ADS7846 Touchscreen`, IRQ
storm, зависший `BTN_TOUCH`, SPI transfer errors или потеря SSH.
В проверенном прогоне IRQ-счётчик не изменился за пять секунд без касаний
(`delta=0`), то есть активного idle storm не было.

Проверенный `resource.img` с дисплеем и тачем имел SHA-256:

```text
4c34f6602fa120ad5599e6502348b62cd3a444bc832cf37a13590fc6f86543c4
```

Hash относится только к обследованному заводскому образу и служит для аудита,
а не как универсальная проверка других релизов.

## Применение калибровки

Проекция относится к конкретному экземпляру модуля и портретной ориентации.
UI применяет либо эту evdev-проекцию, либо калибровку своего input-стека.
Одновременное применение обоих преобразований даёт повторную коррекцию.

The [Ubuntu nine-point repeat and five-minute test](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165)
used a separate portrait fit. The independent pass had 4.83 px maximum
error. Retain the raw samples for diagnosis and bound the projected
position to the display. Two Y values in the stress run exceeded the
advertised maximum. The [Armbian cardless check](validation/README.md#armbian-on-emmc)
did not establish a new calibration.
