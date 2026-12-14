# Armbian Ubuntu 26.04 Minimal на NanoPi Zero2

[Матрица](../../reference/os-matrix.md) · [Результаты и ограничения](../../reference/validation/armbian-ubuntu-2026-12-14.md) · [ОС уже установлена — к периферии](#display)

**26.04 Resolute Minimal, Linux 6.18.64-current-rockchip64**. Понадобятся компьютер с ридером, microSD, Ethernet с DHCP, питание и отдельное место для нужных копий. На карте настройте доступ. Система вместе с этими настройками переедет на eMMC. Периферию включайте уже после переноса.

<a name="sd"></a>

## 1. Подготовьте microSD

Скачайте [Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz). Это сборка Community `26.11.0-trunk.137`. В [каталоге Armbian](https://armbian.com/boards/nanopi-zero2) выпуск может смениться. Сверьте [контрольную сумму](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.sha) и [подпись](https://dl.armbian.com/nanopi-zero2/Resolute_current_minimal.asc) с выпуском.

- SHA-256 архива — `85ded87b0e541657481cadf1a05b9bf4ca7e01c605e700f1bfb1581e8bdd71cc`.
- Распакованный образ — 2592079872 байт, SHA-256 `18b9b1428a7f6f9eb176ab34e2bc6883ec96acbb571c6545c5763c11788c66f1`.

[Проверьте и запишите карту на компьютере](card.md). До первого старта не меняйте образ. Вставьте рабочую карту в обесточенную плату, подключите Ethernet к маршрутизатору и включите питание.

<a name="login"></a>

## 2. Войдите в систему на microSD

[Пройдите мастер Armbian](access.md) под `root`, создайте пользователя с sudo, настройте сеть и время. При `null` выберите локаль вручную. Сверьте `timedatectl` и `readlink -f /etc/localtime`. На проверенной системе в `/etc/timezone` оставалось UTC при верном активном поясе. Не применяйте исправление файлов из Debian. Проверьте повторный вход после `sudo reboot` с картой.

<a name="emmc"></a>

## 3. Перенесите систему на eMMC

Сначала проверьте [носители](armbian.md#media). Корень и загрузочные файлы должны находиться на SD. **Сохраните нужные данные, установка сотрёт eMMC.** Следуйте [порядку переноса и проверки](armbian.md#transfer). Для этой сборки используйте `armbian-install` в режиме `emmc` с ext4. Загрузочные файлы Ubuntu отличаются от Debian. [Суммы Ubuntu](../../reference/validation/armbian-ubuntu-2026-12-14.md#first-login-and-transfer) приведены для сверки.

## 4. Проверьте запуск без карты

После выключения, извлечения карты и включения подключитесь с прежней учётной записью. Если адрес изменился, найдите его по DHCP. Проверьте [источник загрузки](armbian.md#media) с `expected=MMC`, UUID корня и [состояние системы](access.md). Проверьте Ethernet и, если настраивали, вход по адресу Wi-Fi. Сохраните SD для восстановления.

<a name="display"></a>

## 5. Подключите дисплей по SPI

Меняйте проводку только при снятом питании. Сверьте [распиновку](../../reference/hardware.md). Подключите дисплей, включите плату без карты и [скопируйте инструменты](../peripherals/tools.md), если ещё этого не делали. Начните с наложения `rk3528-spidev` на чистой установке. Если уже работает совместное наложение, оставьте его.

[Подготовьте пакеты и загрузочную конфигурацию Armbian](../peripherals/armbian.md#ubuntu), затем [проверьте ILI9341](../peripherals/display.md#test) на 500 кГц. Ожидается `/dev/spidev0.0`.

<a name="touch"></a>

## 6. Включите тачскрин

Замените одиночное наложение SPI на `rk3528-spidev-touch`, сохранив остальные настройки. [Подключите XPT2046 и пройдите пять мишеней](../peripherals/touchscreen.md).

<a name="button"></a>

## 7. Добавьте кнопку и проверьте запуск

Добавьте `rk3528-fpc14-button`, сохранив наложение для общей шины. [Проверьте кнопку FPC14](../peripherals/button.md), затем [температуру](../peripherals/temperature.md#armbian). Повторите [короткую проверку](../peripherals/button.md#restart) после перезагрузки и включения без карты. Демо запускается вручную.

При сбое — [откат настроек](../peripherals/armbian.md#undo) и [диагностика](../troubleshooting.md).
