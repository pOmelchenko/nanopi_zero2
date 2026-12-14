# Armbian Community — перенос системы без периферии

[Debian 13](armbian-debian.md) · [Ubuntu 26.04](armbian-ubuntu.md) · [Установка и восстановление](../armbian-emmc.md)

На проверенных выпусках переносится работающая система с учётными записями и настройками сети. Дисплей, кнопку и тачскрин настраивайте после переноса. При уже настроенной карте см. [отдельную процедуру](../armbian-emmc.md#identify-both-media).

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

1. Убедитесь, что повторный вход по SSH с карты работает, её можно использовать для восстановления, данные eMMC сохранены и проверены на другом носителе. Проверьте [условия замены](../../development/clean-images/README.md#write-gate). **Перенос удаляет прежнюю разметку eMMC.**
2. На NanoPi откройте Bash с правами root через `sudo -i`. Проверьте `armbian-install --api detect`. Отличайте неиспользуемую eMMC от SD, с которой сейчас загружены. На eMMC не должно быть подключённых разделов, подкачки или зависимых устройств.
3. Выполните [пробное копирование](../armbian-emmc.md#clean-transfer) и просмотрите список файлов. Не потеряйте настройки сети и SSH. До запуска установщика проверьте, что загружаемые с карты `boot.scr` и `uInitrd` соответствуют выбранной ОС.
4. В той же оболочке используйте [установку с карты](../armbian-emmc.md#install-from-the-card). Через `read -r -p "Путь к eMMC: " EMMC` укажите путь к **целому проверенному устройству** типа MMC, без номера раздела. Сверьте его командой `lsblk -bo NAME,TYPE,SIZE,MOUNTPOINTS "$EMMC"` ещё раз. Если работаете через меню `sudo armbian-install`, выбирайте систему и загрузчик на одной eMMC, [режим `emmc`](https://docs.armbian.com/getting-started/install-to-internal-storage/), ext4. Используйте один способ установки. Команда `plan` на этом выпуске могла показывать `msdos`, поэтому проверьте фактическую GPT.
5. До выключения укажите путь к новому разделу на eMMC через `read -r -p "Раздел ext4: " ROOT_PART`. Выполните [проверку записи](../armbian-emmc.md#verify-before-shutdown). Ожидается единственный раздел ext4 с началом 16 МиБ, новый UUID, тот же UUID в `fstab` и `armbianEnv.txt`, загрузчик, ядро и DTB сверены с картой.
6. После успешной проверки выполните `sync` и `sudo poweroff`. Дождитесь остановки, снимите питание, выньте SD и включите плату без карты. Проверьте SSH и [носитель](#media). Если плата не стартовала, загрузите сохранённую [карту для диагностики](../armbian-emmc.md#if-boot-fails).
