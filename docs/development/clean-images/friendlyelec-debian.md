# FriendlyElec Debian 13 Core с microSD на eMMC

[№9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) · [Маршруты](README.md) · [Матрица](../../reference/os-matrix.md)

For the tested 20260914 release, follow the [installation and peripheral guide](../../guides/friendlyelec-debian.md).
Use the [dated board record](../../reference/validation/friendlyelec-debian-2026-12-14.md)
to distinguish the working SD, the separate eFlasher installation,
the required touchscreen module load and the verified rollback.
The checklist below also applies when selecting a new release.

## 1. Проверить рабочую SD и установить ОС на eMMC

Для Debian 13 Trixie Core arm64 на RK3528 найдите два штатных файла.
Примеры имён требуют сверки с фактическим выпуском.

- Рабочая microSD — `rk3528-sd-debian-trixie-core-6.1-arm64-YYYYMMDD.img.gz`.
- Установщик — `rk3528-eflasher-debian-trixie-core-6.1-arm64-YYYYMMDD.img.gz`.

Пройдите [проверку SD и установку через eFlasher](eflasher.md).
До включения с картой установщика подтвердите [готовность к замене eMMC](README.md#write-gate).
Настройки рабочей SD в штатный комплект не входят. Продолжайте только
после [самостоятельного старта с eMMC](README.md#standalone) и проверки SSH
без карты. Отдельно запишите различия двух установок.

## 2. Определить способ настройки

1. Снимите [исходные показатели](README.md#baseline). Сверьте версию ядра,
   [схему загрузки](../../reference/boot.md), используемый DTB и исходники
   именно этой сборки. Запишите конфигурацию SPI1, CS, IRQ, драйверов
   `spidev`, `ads7846`, `gpio-keys` и температуры. Проверьте Python API v2.
2. При необходимости правки загрузки определите активный раздел и подготовьте
   способ восстановления. Для одного `resource` на целевой eMMC сохраните
   раздел полностью вне платы, проверьте размер, содержимое и хеш. Если
   источник дерева не подтверждён, остановитесь до любых изменений.
3. Сравните [исходники и изменения DTS](../../../tools/dependencies/friendlyelec-kernel/README.md)
   с установленным деревом. В [сборочном опыте](../friendlyelec-debian.md)
   проверяли применимость патча CS0. Для тачскрина нужен отдельный вариант
   `official-friendlyelec-spi1-touch.patch` с обоими CS. Не суммируйте патчи.
   Проверьте `git apply --check` на точной ревизии, соберите DTB и сравните
   узлы до и после. Кнопку добавляйте отдельным изменением с проверкой
   `nanopi-zero2-gpio-button.dtsi` и занятости GPIO1_B4.
4. Если структура совпадает с [образом FriendlyElec](../../guides/resource-image.md),
   проверьте перепаковку на копии, перечень и хеши остальных файлов.
   Зафиксируйте проверенную команду сборки и границы записи до установки.
   Скрипты для Ubuntu в Debian не проверены. Если нужны другие модули
   или ядро, зафиксируйте ограничение и сначала подготовьте совместимый
   комплект с возможностью возврата. Не выдавайте изменённый образ за исходный.

## 3. Проверить настройку и восстановление

После каждой согласованной записи сверяйте раздел полным чтением, загрузку
и доступ по SSH. Выполните [общие проверки](checks.md), включая кириллицу,
отдельные касания, кнопку и одновременную работу. Повторите после
перезагрузки и холодного старта. Для №9 нужен фактический возврат изменённой
конфигурации загрузки, сравнение с исходной копией, проверка запуска и SSH.
При совпадении разметки используйте [опыт с независимой картой](../../guides/troubleshooting.md#restore-the-emmc-resource-partition-from-microsd).
Заполните [протокол](README.md#record) с точными ревизиями и ограничениями.
