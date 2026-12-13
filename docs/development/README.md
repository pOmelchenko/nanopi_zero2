# Разработка и квалификация NanoPi Zero2

Основной рабочий маршрут — [заводская FriendlyElec Ubuntu с SPI1](../guides/ubuntu-spi.md).
Результаты и конфигурации находятся в [справочнике проверок](../reference/validation/README.md).

The [microSD recovery test](../reference/validation/README.md#resource-recovery-from-microsd)
for [#5](https://github.com/pOmelchenko/nanopi_zero2/issues/5) covers the eMMC
`resource` partition on the tested Ubuntu system. The
[installer record](../reference/validation/README.md#ubuntu-installer-on-microsd)
for [#4](https://github.com/pOmelchenko/nanopi_zero2/issues/4) covers separate
fresh microSD installations and their repeats. The
[display comparison](../reference/validation/README.md#ili9341-transfer-comparison)
for [#13](https://github.com/pOmelchenko/nanopi_zero2/issues/13) records
the 500 kHz operating point and the limits of the 1 MHz observations.
The [Armbian microSD record](../reference/validation/README.md#armbian-on-microsd)
for [#6](https://github.com/pOmelchenko/nanopi_zero2/issues/6) covers the
Debian 13 build, both overlays and touch during display updates after reboot.
The [eMMC record](../reference/validation/README.md#armbian-on-emmc)
for [#19](https://github.com/pOmelchenko/nanopi_zero2/issues/19) covers a
cold boot without the card. Full restoration of Ubuntu remains untested.

## Сборочные варианты

- [Полный eFlasher-образ Ubuntu](ubuntu-image.md): сборка полного комплекта и его аппаратная установка не выполнены.
- [FriendlyElec Debian 13](friendlyelec-debian.md): проверены исходники и маршрут; аппаратная загрузка и вывод дисплея не выполнены.

## Незавершённые проверки

| Направление | Следующий проверяемый результат |
| --- | --- |
| XPT2046 on FriendlyElec Ubuntu | [Nine-point and five-minute results](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165) include split contacts and two out-of-range Y samples. Account for these before using gestures. |
| Armbian | Measure interrupt load during extended use. Repeat calibration and sustained tests on the selected Armbian system before transferring Ubuntu accuracy or timing claims. |
| Armbian Ubuntu | Проверка libgpiod v2 в venv и полного маршрута дисплея на указанной версии |
| Права и автозапуск | Проверенные ограниченные udev-правила либо отдельный systemd service, без общего passwordless sudo |

## Доступ и автоматический запуск

Пользователь `pi` входит в группу `sudo`, но на обследованной системе
`sudo -n` не работает: требуется интерактивный пароль. Для ручного теста это
нормально.

Для production лучше запускать приложение как root через отдельный systemd
service либо создать ограниченные udev rules и группы для `gpiochip` и
`spidev`. Не выдавать пользователю общий passwordless sudo только ради
дисплея.

## Как оформлять результат

Для каждой процедуры фиксировать плату и периферию, образ ОС, kernel/SDK,
commit исходников, команды, входные и выходные хеши, наблюдаемый результат,
границы проверки и восстановление. Подготовленные команды, успешная сборка
и физический запуск — разные статусы.

После аппаратной проверки оформить руководство в `docs/guides/` и добавить
результат в `docs/reference/validation/`. Крупные образы, бэкапы и логи
сохранять вне Git; в документации оставлять компактное описание и хеши.

## Qualification issues

- Ubuntu display and input · [#3](https://github.com/pOmelchenko/nanopi_zero2/issues/3) · [#4](https://github.com/pOmelchenko/nanopi_zero2/issues/4) · [#5](https://github.com/pOmelchenko/nanopi_zero2/issues/5) · [#13](https://github.com/pOmelchenko/nanopi_zero2/issues/13)
- Header button · [Ubuntu #2](https://github.com/pOmelchenko/nanopi_zero2/issues/2) · [Armbian microSD #17](https://github.com/pOmelchenko/nanopi_zero2/issues/17) · [Armbian results](../reference/validation/README.md#fpc14-on-armbian-microsd)
- Alternative images · [#6](https://github.com/pOmelchenko/nanopi_zero2/issues/6) · [#7](https://github.com/pOmelchenko/nanopi_zero2/issues/7) · [#8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) · [#9](https://github.com/pOmelchenko/nanopi_zero2/issues/9)
- Unattended startup · [#10](https://github.com/pOmelchenko/nanopi_zero2/issues/10)

Check the linked issues for scope, prerequisites and current decisions.
Only the documented test configuration carries a hardware result.
