# Официальные источники NanoPi Zero2

Для выбора проверенной сборки используйте [матрицу ОС](../reference/os-matrix.md). В каталогах ниже со временем появляются новые выпуски. Сравнивайте полные имена образов и контрольные суммы.

| Материал | Источник | Назначение |
| --- | --- | --- |
| Справочник NanoPi Zero2 | [FriendlyElec](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2) | Плата, интерфейсы, образы ОС и штатная установка |
| Штатные образы Zero2 | [Загрузки FriendlyElec](https://download.friendlyelec.com/NanoPiZero2) | Комплекты для microSD, eFlasher и прямой записи eMMC по USB |
| Сборки Armbian | [Каталог Zero2](https://armbian.com/boards/nanopi-zero2) · [Первый вход](https://docs.armbian.com/getting-started/first-boot-and-login/) | Варианты дистрибутивов, контрольные суммы, мастер первого запуска |
| Электрическая схема `NanoPi_Zero2_2407_SCH.pdf` | [PDF FriendlyElec](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf) | разъём FPC на 30 контактов и сигналы платы |
| PCB drawing `NanoPi_Zero2_2407.dxf` | [FriendlyElec ZIP](https://wiki.friendlyelec.com/wiki/images/7/75/NanoPi_Zero2_2407_DXF.zip) | Outline, pad positions and legends for the [KiCad and STEP model](../../cad/README.md#source-record) |

<a name="con29"></a>

## Как сверяли распиновку

The CON29 contact order follows [sheet 16 of schematic 2407](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=16). The full pad function lists come from [sheet 9](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=9) and [sheet 10](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=10).

Проверенный 15.12.2026 PDF занимает 841730 байт. SHA-256 файла — `f4e970473cf73b856b752e325ee8d3e41ad1e8ae8575bf7283ecbc4c5f427b22`. Номер схемы относится к документу. Ревизия платы на стенде не установлена.

[CON29 review #55](https://github.com/pOmelchenko/nanopi_zero2/issues/55) ·
On sheet 16, `VCC5V0_SYS` branches to pins 1 and 2. Pin 3 runs down to
the ground symbol through junctions at pins 9, 16, 18, 26, 28 and 30.
The crossings at pins 4–8 have no junction dots. This identifies
[FPC3 as GND](../reference/hardware.md#fpc) on the 2407 schematic.
The review did not measure continuity on a physical board.

В каталоге сохранены ссылки на оригиналы. Если понадобится добавить файл, сохраните его без изменений вместе с точным URL, версией, датой получения и SHA-256.

Описание распиновки находится в [справочнике оборудования](../reference/hardware.md).
Версии программных исходников FriendlyElec и локальные DTS-патчи — в
[описании зависимости](../../tools/dependencies/friendlyelec-kernel/README.md).
