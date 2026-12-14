# FriendlyElec Ubuntu 24.04 Core с microSD на eMMC

[№29](https://github.com/pOmelchenko/nanopi_zero2/issues/29) · [Маршруты](README.md) · [Матрица](../../reference/os-matrix.md)

For the 20260914 release, see the [Noble Core procedure](../../guides/friendlyelec-ubuntu.md)
and [dated record](../../reference/validation/friendlyelec-ubuntu-2026-12-14.md).
The working SD has five more resource entries than the earlier factory
system. Always compare the original DTB and save the complete partition
from the actual installation.

## 1. Проверить рабочую SD и установить ОС на eMMC

Для Ubuntu 24.04 Noble Core arm64 на RK3528 найдите два штатных файла.
Примеры имён требуют сверки с фактическим выпуском.

- Рабочая microSD — `rk3528-sd-ubuntu-noble-core-6.1-arm64-YYYYMMDD.img.gz`.
- Установщик — `rk3528-eflasher-ubuntu-noble-core-6.1-arm64-YYYYMMDD.img.gz`.

Пройдите [проверку SD и установку через eFlasher](eflasher.md).
До включения с картой установщика подтвердите [готовность к замене eMMC](README.md#write-gate).
Настройки рабочей SD в штатный комплект не входят. Продолжайте только
после [самостоятельного старта с eMMC](README.md#standalone) и проверки SSH
без карты. Отдельно запишите различия двух установок.

## 2. Сравнить с прежней системой

Снимите [исходные показатели](README.md#baseline). Сравните с
[заводской 24.04.3](../../reference/validation/README.md) с ядром `6.1.141 #27`.
Проверьте [источник DTB](../../reference/boot.md), размер и SHA-256
раздела `resource`, версию дерева и привязки линий. Должен быть ровно один
раздел с такой меткой на подтверждённой eMMC. Сохраните его полную
побайтно проверенную копию вне платы. Убедитесь в доступности независимой
системы для [восстановления](../../guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd).
При отличии базы проверьте совместимость отдельно. Защиту скриптов не отключайте.

## 3. Включить только недостающие функции

1. Для подключённого XPT2046 сразу выберите [совместный режим](../../guides/ubuntu-spi.md#choose-the-installation-mode-before-writing).
   После проверки исходного DTB выполните из корня пакета
   `sudo bash tools/target/enable_spi1.sh --touch`. Без `--install`
   установщик готовит и проверяет образ, может установить зависимости.
   Сверьте изменения до записи. Если есть рабочий CS0 с другим DTB,
   сначала разберите различия. Не ставьте поверх него второй патч SPI.
2. Только для согласованной цели и совместимой базы пройдите
   [установку с тачскрином](../../guides/ubuntu-spi.md#run-the-installer).
   Проверьте чтение обратно, перезагрузку, CS0 и CS1. Сверьте Python API v2.
   При libgpiod 1.x используйте [окружение Ubuntu](../../guides/ubuntu-spi.md#установить-runtime).
3. Если нет устройства кнопки, сохраните вторую копию `resource` **после SPI**.
   [Соберите вариант с кнопкой](../../guides/ubuntu-gpio-button.md#build-from-the-installed-image)
   из установленного образа. Сверьте сохранность других файлов и узлов.
   После [записи и сравнения](../../guides/ubuntu-gpio-button.md#install-on-emmc)
   проверьте оба имени ввода и дисплей.
4. Проверьте температуру штатным драйвером. При отсутствии показаний
   исследуйте дерево FriendlyElec и конфигурацию ядра отдельно.
   Наложения Armbian для этого загрузчика не проверены.

Выполните [общие тесты](checks.md) с фактическими `BUS` и `PY`.
В предыдущем опыте работали `BUS=1` и `PY=/opt/ili9341/bin/python`.
После перезапуска и холодного старта заполните [отчёт](README.md#record).
Для отмены только кнопки верните копию после SPI, для отмены обеих
доработок — исходную копию этой установки. Укажите, что проверено на плате.
