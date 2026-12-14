<a name="armbian-community--перенос-системы-без-периферии"></a>

# Как перенести Armbian с microSD на eMMC

[Debian 13](armbian-debian.md) · [Ubuntu 26.04](armbian-ubuntu.md) · [Установка и восстановление](../armbian-emmc.md)

На проверенных выпусках переносится работающая система с учётными записями и настройками сети. Сначала проверьте, где работает текущая система, затем установите её на второй носитель. Если на карте уже настроена периферия, выберите [вариант для готовой системы](../armbian-emmc.md#identify-both-media).

<a name="media"></a>

## Где находятся корень и загрузчик

В отдельном сеансе Bash на NanoPi запустите блок сначала с `expected=SD` на рабочей карте. После установки без карты замените эту строку на `expected=MMC`. Проверка рассчитана на обычные разделы без LVM и шифрования.

```bash
set -euo pipefail
expected=SD
parent_of() {
    local source parent
    source=$(findmnt -no SOURCE -T "$1") || return 1
    parent=$(lsblk -dnro PKNAME "$source") || return 1
    [[ $parent =~ ^mmcblk[0-9]+$ ]] || return 1
    printf '%s\n' "$parent"
}
root_disk=$(parent_of /)
boot_disk=$(parent_of /boot/armbianEnv.txt)
test "$root_disk" = "$boot_disk"
test "$(cat "/sys/block/$root_disk/device/type")" = "$expected"
printf 'Корень и загрузка на %s (%s)\n' "$root_disk" "$expected"
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
cat /proc/swaps
```

Перепроверьте контроллеры и размеры [по инструкции определения носителей](../armbian-emmc.md#identify-both-media). У карты корень и `/boot` на разных разделах одной SD. У eMMC оба пути на одном разделе MMC. Номер `mmcblk` заранее не назначайте.

<a name="transfer"></a>

## Перенос

1. Проверьте повторный вход по SSH с карты. **Перенос удаляет прежнюю разметку eMMC.** Убедитесь, что карта пригодна для восстановления, а нужные данные eMMC сохранены и проверены на другом носителе.
2. На NanoPi запустите Bash от root через `sudo -i` в сеансе, который сохранится при разрыве SSH. Выполните `armbian-install --api detect`. На целевой eMMC не должно быть подключённых разделов, подкачки или зависимых устройств.
3. Выполните [пробное копирование](../armbian-emmc.md#dry-run). Убедитесь, что в списке есть файлы сети и SSH. До запуска установщика проверьте, что загружаемые с карты `boot.scr` и `uInitrd` соответствуют выбранной ОС.
4. В той же оболочке перейдите к [установке с карты](../armbian-emmc.md#install-from-the-card). Для этих сборок выбирайте [режим `emmc`](https://docs.armbian.com/getting-started/install-to-internal-storage/) с ext4. Команда и меню `sudo armbian-install` выполняют одну операцию. Используйте один способ.
5. [Сверьте запись и выключите плату](../armbian-emmc.md#verify-before-shutdown). Снимите питание, выньте SD и включите плату без карты. Вернитесь к шагу 4 для [Debian](armbian-debian.md#ready) или [Ubuntu](armbian-ubuntu.md#ready). Если плата не стартовала, загрузите [карту для диагностики](../armbian-emmc.md#if-boot-fails).
