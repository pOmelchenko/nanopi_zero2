<a name="friendlyelec-kernel-и-сборка-образов"></a>

# Ядро FriendlyElec и сборка образов

Здесь хранятся изменения исходного описания платы для сборок FriendlyElec. Для обычной установки ОС достаточно [штатного образа](../../../docs/reference/os-matrix.md). Для уже установленной системы выберите процедуру по [версии ядра и составу раздела](../../../docs/reference/boot.md).

В [`source.lock.json`](source.lock.json) закреплены две версии исходников — kernel-rockchip `221af17f44d3b513b53b694d5b41614e53c5ab1b`
и sd-fuse_rk3528 `b35de9f870e0a0702ea33369154c9ec12494bcd1`.
Исходники исследовали 2026-08-01. Их копии в репозитории нет.

| Патч | Назначение |
| --- | --- |
| [official-friendlyelec-spi1.patch](official-friendlyelec-spi1.patch) | SPI1, CS0 и spidev для дисплея |
| [official-friendlyelec-spi1-touch.patch](official-friendlyelec-spi1-touch.patch) | CS0 для дисплея, CS1 и ads7846 для XPT2046, IRQ FPC4 и измеренные диапазоны исходных координат |

Выберите один патч и примените его к чистому DTS NanoPi указанной версии. Скрипт
[`enable_spi1.sh`](../../target/enable_spi1.sh) содержит те же варианты и использует
[`spi1_resource.py`](../../target/spi1_resource.py) для проверки носителя и установки.
Для ручной сборки используйте файлы патчей из таблицы.

Перед записью образа чисто собранный DTB должен совпасть с заводским,
после перепаковки все ресурсы, кроме целевого DTB, должны сохраниться.
Новый коммит производителя или образ ОС требует повторной проверки применимости.
Для Debian и Ubuntu 20260914 с ядром `6.1.141 #61` используйте [сборку на компьютере](../../../docs/guides/peripherals/friendlyelec.md#build). В варианте с кнопкой добавляйте [фрагмент FPC14](nanopi-zero2-gpio-button.dtsi) к DTS с дисплеем и тачскрином. [Сборка на плате](../../../docs/guides/resource-image.md) относится к прежней Ubuntu с ядром `#27`.

Исходники: [проверенная версия ядра](https://github.com/friendlyarm/kernel-rockchip/tree/221af17f44d3b513b53b694d5b41614e53c5ab1b),
[проверенная версия sd-fuse](https://github.com/friendlyarm/sd-fuse_rk3528/tree/b35de9f870e0a0702ea33369154c9ec12494bcd1).
SHA-256 патчей: [`tools/SHA256SUMS`](../../SHA256SUMS).
