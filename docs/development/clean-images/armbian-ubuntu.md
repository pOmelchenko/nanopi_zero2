# Armbian Ubuntu Minimal с microSD

[№7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) · [Маршруты](README.md) · [Матрица](../../reference/os-matrix.md)

## 1. Выбрать сборку

Кандидат в [каталоге Zero2](https://armbian.com/boards/nanopi-zero2) —
Ubuntu 26.04 Resolute Minimal, Community `26.11.0-trunk.137`, current `6.18.64`.
На 14.12.2026 [опубликованная сумма](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.sha)
указывала на этот архив. Запуск и локальную проверку архива ещё не проводили.

```text
85ded87b0e541657481cadf1a05b9bf4ca7e01c605e700f1bfb1581e8bdd71cc  Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz
```

Сверьте имя, SHA-256 и подпись конкретного файла. Ссылка обновляется.
При смене сборки зафиксируйте новый выбор в задаче. Запишите
[отдельную карту и пройдите первый вход](card.md). Для этого опыта
сохраняем eMMC. Возможность прямой записи по USB оценивается отдельно.

## 2. Проверить зависимости и включить периферию

1. Снимите [исходное состояние](README.md#baseline), версию Armbian,
   `fdtfile`, `overlay_prefix` и SHA-256 DTB. Сохраните параметры загрузки.
   Сверьте SPI1, CS, IRQ, контакты и банк GPIO по дереву именно Ubuntu.
2. Определите, какие пакеты из [списка для Armbian](../../guides/armbian-spi.md#prepare-the-board)
   нужны. Проверьте `python3 -c 'import gpiod; print(gpiod.__version__, hasattr(gpiod, "request_lines"))'`.
   Если системный модуль поддерживает API v2, оставьте его. Иначе проверьте
   отдельное окружение с доступом к PIL и spidev. Пример для Ubuntu 24.04
   требует проверки совместимости с версией Python в 26.04.
3. Только при отсутствии нужных устройств соберите [наложения](../../../tools/target/overlays)
   и проверьте их через `fdtoverlay` с фактическим DTB. Для совместимого дерева
   последовательно проверьте [дисплей](../../guides/armbian-spi.md#check-the-display-alone),
   [дисплей с тачскрином](../../guides/armbian-spi.md#enable-touch) и
   [кнопку](../../guides/armbian-spi.md#add-the-fpc14-button).
   При несовпадении привязок остановитесь до обновления `user_overlays`.
4. Проверьте тепловую зону. При отсутствии показаний сначала подтвердите
   драйвер и привязку канала. [Пример Debian](armbian-debian.md#sd-temperature)
   допустим только при полном совпадении условий.

## 3. Проверить результат и отмену

Выполните [общие тесты](checks.md), включая кириллицу, перезапуск и
холодный старт. В [отчёте](README.md#record) укажите Python, путь к модулю
gpiod, версию и воспроизводимые шаги. Удалите только добавленные наложения
из параметров загрузки и отдельное окружение, если его создавали для опыта.
Перезагрузитесь, сравните с исходным состоянием и проверьте повторную настройку.
