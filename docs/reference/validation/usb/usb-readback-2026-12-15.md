# NanoPi Zero2 · Чтение eMMC по USB-C с Mac

15 декабря 2026 г. Проверка связи для [№31](https://github.com/pOmelchenko/nanopi_zero2/issues/31) перед [переустановкой FriendlyElec Ubuntu](friendlyelec-ubuntu-2026-12-15.md). Тест проверяет вход в Maskrom, загрузку в ОЗУ и чтение разметки. Запись образов и загрузка установленной ОС в этот тест не входили.

## Стенд

- Mac arm64, macOS 27.2.1, libusb 1.0.30. Кабель USB-C ↔ USB-C, подключение с нажатой MASK. Отдельно подключён UART через ST-Link, 1 500 000 бод, 8N1.
- [rkdeveloptool 1.32](https://github.com/rockchip-linux/rkdeveloptool/tree/304f073752fd25c854e1bcf05d8e7f925b1f4e14), локальная сборка.
- [MiniLoaderAll.bin для RK3528 от FriendlyElec](https://downloads.friendlyelec.com/tools/rk3528/MiniLoaderAll.bin), 465 344 байта. Проверены заголовок, диапазоны секций и внутренняя CRC32 Rockchip `edbc9439`. Локально вычисленный SHA-256 `ec7b40d8fda20ebfc5fc81b5add9515793c987b45376c8deb85be0cc29e01a52`.

## Наблюдения по порядку

1. Команда `rkdeveloptool ld` нашла одно устройство Rockchip `2207:350c` в режиме Maskrom. До передачи загрузчика два запроса `rci` завершились ошибкой. Стандартные запросы дескриптора USB проходили.
2. Команда `rkdeveloptool db MiniLoaderAll.bin` выполнена один раз. Ответ `Downloading bootloader succeeded.` В UART виден старт инициализации DDR, версия v1.10.
3. После этого `rci` вернула сигнатуру `38 32 35 33` для RK3528. По `rfi` объём eMMC составил 488 554 496 секторов по 512 байт, всего 250 139 901 952 байта.
4. Командами `rl` прочитаны первые 34 и последние 33 сектора именно этого накопителя. Защитная MBR присутствует. Проверены CRC32 обоих заголовков GPT и обоих массивов записей. Массивы совпали, разделы не пересекаются. Найдены `uboot`, `misc`, `dtbo`, `resource`, `kernel`, `boot`, `recovery`, `rootfs`, `userdata`. Содержимое разделов не читали.
5. При работающем чтении eMMC команда `ld` по-прежнему выводила `Maskrom`. Два прямых запроса GET_DESCRIPTOR и macOS показали `bcdUSB=0x0200`. У этой версии [код определения режима](https://github.com/rockchip-linux/rkdeveloptool/blob/304f073752fd25c854e1bcf05d8e7f925b1f4e14/RKScan.cpp#L391-L402) выбирает Maskrom при нулевом младшем бите этого поля. В этой конфигурации после `db` следует проверить ответы `rci` и `rfi`. Одна надпись Maskrom не служит основанием для повторной отправки загрузчика.

Команды записи на eMMC, стирания и сброса не выполнялись.
