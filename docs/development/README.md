# Разработка и квалификация NanoPi Zero2

Этот раздел нужен для проверки нового образа, повторения опыта на другой плате или сборки своего установщика. Если вы хотите просто запустить Linux, выберите [готовый образ и инструкцию](../reference/os-matrix.md).

## Как спланировать испытание

1. Сравните свою плату и выпуск ОС с [отчётами о предыдущих испытаниях](../reference/validation/README.md).
2. Для повторной установки с карты возьмите [общую методику](clean-images/README.md) и дополнение для своего образа. Для USB-C используйте [инструкцию для своей исходной системы](clean-images/usb.md).
3. Запишите, что наблюдали на плате и какие проверки выполнили только на компьютере. В разделе [проверки устройств](clean-images/checks.md) есть порядок действий для оператора.

## Итоги установок с microSD

В [серии №26](https://github.com/pOmelchenko/nanopi_zero2/issues/26) на одной NanoPi Zero2 проверили четыре системы. Каждую установили с чистого образа и проверили холодный старт с eMMC без карты при подключённой периферии. Для [Debian от FriendlyElec](clean-images/friendlyelec-debian.md) до настройки зафиксировали только автоматический перезапуск.

## Итоги установок по USB-C

В [серии №31](https://github.com/pOmelchenko/nanopi_zero2/issues/31) с Mac записали все четыре системы напрямую на eMMC и проверили их через UART. [Условия переходов](clean-images/usb.md) · [Отчёты](../reference/validation/README.md#usb)

## Незавершённые проверки

- Для длительной работы измерьте нагрузку от прерываний на выбранной Armbian. Для XPT2046 учитывайте [ранние касания при передаче кадра](../reference/validation/friendlyelec-debian-2026-12-14.md#early-taps-during-a-display-transfer) и [разрывы контакта и выходы за диапазон Y](https://github.com/pOmelchenko/nanopi_zero2/issues/3#issuecomment-7661857165).

## Сборочные варианты

В испытаниях [Ubuntu](https://github.com/pOmelchenko/nanopi_zero2/issues/29) и [Debian](https://github.com/pOmelchenko/nanopi_zero2/issues/9) использовали штатные установщики FriendlyElec.

- [Собственный eFlasher для Ubuntu](ubuntu-image.md) не планируется. [Задачу №8](https://github.com/pOmelchenko/nanopi_zero2/issues/8) закрыли без сборки и испытаний на плате.
- Для [собственного комплекта Debian](friendlyelec-debian.md) проверили исходные файлы. Установку этого комплекта на плату не проверяли.

## Как оформлять результат

Заполните [протокол](clean-images/README.md#record). Разделите подготовку, сборку, запуск на плате и проверку восстановления. Сохраните исходные файлы, резервные копии и журналы вне Git. Укажите версии, проверенные команды, хеши и ограничения. После испытаний обновите соответствующее руководство и ссылки в матрице.

## Результаты прежних испытаний

[Журнал испытаний](../reference/validation/README.md) хранит измерения и условия, в которых их получили.

<a name="qualification-issues"></a>

## Задачи по проверке платы

- Дисплей и ввод в Ubuntu · [№3](https://github.com/pOmelchenko/nanopi_zero2/issues/3) · [№4](https://github.com/pOmelchenko/nanopi_zero2/issues/4) · [№5](https://github.com/pOmelchenko/nanopi_zero2/issues/5) · [№13](https://github.com/pOmelchenko/nanopi_zero2/issues/13)
- Кнопка на разъёме · [Ubuntu №2](https://github.com/pOmelchenko/nanopi_zero2/issues/2) · [Armbian на microSD №17](https://github.com/pOmelchenko/nanopi_zero2/issues/17) · [Результаты Armbian](../reference/validation/README.md#fpc14-on-armbian-microsd)
- Чистые установки · [Методика №32](https://github.com/pOmelchenko/nanopi_zero2/issues/32) · [Armbian Debian №28](https://github.com/pOmelchenko/nanopi_zero2/issues/28) · [Armbian Ubuntu №7](https://github.com/pOmelchenko/nanopi_zero2/issues/7)
- Чистые установки с eFlasher · [FriendlyElec Debian №9](https://github.com/pOmelchenko/nanopi_zero2/issues/9) · [FriendlyElec Ubuntu №29](https://github.com/pOmelchenko/nanopi_zero2/issues/29)
- Предыдущая методика · [№27](https://github.com/pOmelchenko/nanopi_zero2/issues/27) · Первая карта Armbian · [№6](https://github.com/pOmelchenko/nanopi_zero2/issues/6) · Собственный eFlasher · [№8](https://github.com/pOmelchenko/nanopi_zero2/issues/8)
- Автозапуск · [№10](https://github.com/pOmelchenko/nanopi_zero2/issues/10) · [Служба Armbian](../guides/armbian-display-service.md) · [Результаты и ограничения на eMMC](../reference/validation/README.md#unattended-display-on-armbian)

Изменения самой документации прослеживаются по задачам [структуры руководств](https://github.com/pOmelchenko/nanopi_zero2/issues/38), [сверки справочника](https://github.com/pOmelchenko/nanopi_zero2/issues/40) и [обзора платы и навигации](https://github.com/pOmelchenko/nanopi_zero2/issues/47).

В задачах указаны условия проверки и принятые решения. Результат испытания
относится только к описанной конфигурации.
