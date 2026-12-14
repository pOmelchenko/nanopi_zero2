# Официальные источники NanoPi Zero2

Для выбора проверенной сборки используйте [матрицу ОС](../reference/os-matrix.md). В каталогах ниже со временем появляются новые выпуски. Сравнивайте полные имена образов и контрольные суммы.

| Материал | Источник | Назначение |
| --- | --- | --- |
| Справочник NanoPi Zero2 | [FriendlyElec](https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2) | Плата, интерфейсы, образы ОС и штатная установка |
| Штатные образы Zero2 | [Загрузки FriendlyElec](https://download.friendlyelec.com/NanoPiZero2) | Комплекты для microSD, eFlasher и прямой записи eMMC по USB |
| Сборки Armbian | [Каталог Zero2](https://armbian.com/boards/nanopi-zero2) · [Первый вход](https://docs.armbian.com/getting-started/first-boot-and-login/) | Варианты дистрибутивов, контрольные суммы, мастер первого запуска |
| Электрическая схема `NanoPi_Zero2_2407_SCH.pdf` | [PDF FriendlyElec](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf) | разъём FPC на 30 контактов и сигналы платы |

## Как сверяли распиновку

Нумерация и функции сигналов взяты с [листа 16 схемы 2407](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=16), разъём CON29. Проверенный 15.12.2026 PDF занимает 841730 байт. SHA-256 файла — `f4e970473cf73b856b752e325ee8d3e41ad1e8ae8575bf7283ecbc4c5f427b22`. Номер схемы относится к документу. Ревизия платы на стенде не установлена.

В каталоге сохранены ссылки на оригиналы. Если понадобится добавить файл, сохраните его без изменений вместе с точным URL, версией, датой получения и SHA-256.

Описание распиновки находится в [справочнике оборудования](../reference/hardware.md).
Версии программных исходников FriendlyElec и локальные DTS-патчи — в
[описании зависимости](../../tools/dependencies/friendlyelec-kernel/README.md).
