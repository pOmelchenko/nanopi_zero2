# Armbian Debian 13 Minimal на NanoPi Zero2

[Матрица](../../reference/os-matrix.md) · [Результаты и ограничения](../../reference/validation/README.md#clean-armbian-debian) · [Дополнительные возможности](#options)

**13 Trixie Minimal, Linux 6.18.64-current-rockchip64**. Сначала запустите Debian с карты и настройте учётную запись и сеть. Затем `armbian-install` перенесёт систему вместе с этими настройками на eMMC.

Для установки подготовьте NanoPi с модулем eMMC, питание через USB-C, компьютер с ридером, microSD и кабель Ethernet для подключения к маршрутизатору с DHCP. Экран и клавиатура не нужны.

<a name="sd"></a>

## 1. Подготовьте microSD

Скачайте [Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz). Это сборка Community `26.11.0-trunk.137`. В [каталоге Armbian](https://armbian.com/boards/nanopi-zero2) выпуск может смениться. Возьмите подпись именно этого файла.

- SHA-256 архива — `928d70d6b4286900a67b7384c47ab7340353a9c8e9bdd699dd5586af82b5cbcd`.
- Распакованный образ — 2596274176 байт, SHA-256 `0264cd6f61f983c4511fb7ff5653f8100e55949c0fc089149015e49fa03b724e`.

[Проверьте и запишите карту на компьютере](card.md). Вставьте подготовленную карту в обесточенную плату, подключите Ethernet к маршрутизатору и включите питание.

<a name="login"></a>

## 2. Войдите в систему на microSD

[Найдите IP-адрес платы в своей сети](access.md#address). [Пройдите мастер Armbian](access.md#как-подключиться) под `root`, создайте пользователя с sudo, настройте сеть и время. При `Detected timezone: null` выберите **n**. Ответ **Y** мог запустить генерацию всех 509 локалей. Если это уже произошло, [восстановите локаль](../../development/clean-images/armbian-debian.md#first-login-locale) до переноса. Проверьте повторный вход после `sudo reboot` с картой.

<a name="emmc"></a>

## 3. Перенесите систему на eMMC

Сначала проверьте [носители](armbian.md#media). Корень и загрузочные файлы должны находиться на SD. **Сохраните нужные данные, установка сотрёт eMMC.** Следуйте [порядку переноса и проверки](armbian.md#transfer). Для этой сборки используйте `armbian-install` в режиме `emmc` с ext4. Проверяйте настройки локали и файлы SSH при пробном копировании.

<a name="ready"></a>

## 4. Проверьте запуск без карты

[Уточните адрес платы](access.md#address) и войдите по SSH с той же учётной записью, которую создали на карте. [Проверьте носитель](armbian.md#media) с `expected=MMC` и UUID корня. Проверьте [часы, локаль и сеть](access.md#настройки-на-плате). Если настраивали Wi-Fi, проверьте вход и по его адресу. Сохраните карту для восстановления.

**Установка завершена**, если Debian запускается с eMMC без microSD и вы можете войти по SSH.

<a name="options"></a>

## По желанию

Без внешних устройств можно [узнать температуру процессора](../peripherals/temperature.md#armbian). Для работы с разъёмом FPC выберите нужное устройство ниже. [Настройки Armbian](../peripherals/armbian.md#debian) хранятся в файлах на загрузочном разделе.

<a name="display"></a>
<a name="5-подключите-дисплей-по-spi"></a>

### Изображение по SPI

Для одного дисплея выберите `rk3528-spidev`. С уже подключённым тачскрином можно использовать общее наложение `rk3528-spidev-touch`. [Подключите дисплей и выведите таблицу](../peripherals/display.md). На этой сборке ожидается `/dev/spidev0.0`.

<a name="touch"></a>
<a name="6-включите-тачскрин"></a>

### Сенсорный ввод

Замените `rk3528-spidev` на `rk3528-spidev-touch`, сохранив остальные наложения. [Подключение XPT2046 и пять пробных касаний](../peripherals/touchscreen.md).

<a name="button"></a>
<a name="7-добавьте-кнопку-и-проверьте-запуск"></a>

### Кнопка

За обработку нажатий отвечает отдельное наложение `rk3528-fpc14-button`. [Проверка событий и запуск счётчика](../peripherals/button.md).

[Вернуть настройки Armbian](../peripherals/armbian.md#undo) · [Диагностика](../troubleshooting.md)
