# NanoPi Zero2 header button on FriendlyElec Ubuntu

The button produces Linux input events named `KEY_PROG1` (148). Applications
choose what a press does. The [Device Tree fragment](../../tools/dependencies/friendlyelec-kernel/nanopi-zero2-gpio-button.dtsi)
works with the factory DTS, the ILI9341 variant and the ILI9341 plus XPT2046
variant. All three passed the native build. The ILI9341 plus XPT2046 variant passed
[eMMC readback, boot and physical button checks](../reference/validation/README.md#fpc14-header-button-on-friendlyelec-ubuntu--2026-12-13)
on Ubuntu 24.04.3 arm64, kernel `6.1.141 #27`.
If the button and display are already configured, skip to the
[color counter demo](#color-counter-demo).

## Connect the switch

Shut down the board and disconnect power before wiring. Use a normally
open momentary switch. On a four-leg switch, choose two terminals that
connect only while pressed.

| Switch terminal | 30-pin FPC |
| --- | --- |
| Signal | **14** · GPIO1_B4, bank 1 line 12 |
| Ground | **16** · GND |

The internal pull-up holds the released input high at 3.3 V. Pressing the
switch grounds the input. Leave the power pins disconnected. **Avoid FPC24**.
It controls the GPU supply through PWM0. See the [pinout](../reference/hardware.md).

The `gpio-keys` driver uses `GPIO_ACTIVE_LOW`. The pin group selects
`<1 RK_PB4 RK_FUNC_GPIO &pcfg_pull_up>`. The debounce interval is 20 ms.
The driver falls back to software debounce when the controller rejects
the request. A pulse shorter than the interval can disappear entirely.
To tune the interval, change `debounce-interval` in the DTSI and rebuild
from the original backup.

## Build from the installed image

Use Bash from this repository's root on the NanoPi. The following commands
assume the verified [eMMC layout](../reference/boot.md). Confirm the boot
medium, parent device and partition label before continuing. Keep a recovery
microSD available. The backup includes the current display and touch setup.

```bash
sudo apt update
sudo apt install build-essential device-tree-compiler git patch python3 evtest
lsblk -o PATH,SIZE,PARTLABEL,MOUNTPOINTS
sha256sum -c tools/SHA256SUMS
run=$(mktemp -d "$HOME/nanopi-button.XXXXXXXX")
resource=$(lsblk -lnpo PATH,PARTLABEL /dev/mmcblk2 | awk '$2 == "resource" {print $1}')
(
    set -eu
    test -d "${run:?}"
    test -b "$resource"
    sudo cat "$resource" > "$run/resource.before-button.img"
    test "$(stat -c %s "$run/resource.before-button.img")" = "$(sudo blockdev --getsize64 "$resource")"
    sha256sum "$run/resource.before-button.img"
)
```

Copy `resource.before-button.img` to a separate workstation and verify its
SHA-256 there. Keep the same shell open on the board. If you have the
[existing kernel checkout](resource-image.md), set `kernel` to
its absolute path and skip the fetch. Otherwise fetch the pinned commit.

```bash
kernel="$run/kernel-rockchip"
git init -q "$kernel"
git -C "$kernel" fetch --depth=1 https://github.com/friendlyarm/kernel-rockchip.git \
  221af17f44d3b513b53b694d5b41614e53c5ab1b
```

Build a new image from the verified backup.

```bash
tools/target/build_gpio_button.sh "$kernel" \
  "$run/resource.before-button.img" "$run/resource.button.img"
```

The builder reads the pinned Git objects and prefers the vendor `dtc`
when present. It compares the rebuilt DTB with the installed one byte
for byte and checks every entry after repacking. If the comparison fails,
investigate the local DTB before proceeding. If the builder reports that
the button is already present, skip installation.

## Install on eMMC

**This block writes the resource partition and reboots the board.** Run it
only after verifying the off-board backup. Run the subshell as a standalone
command so that Bash stops on any failed check. If readback fails, keep
the board powered on and restore the verified backup before rebooting.

```bash
(
    set -euo pipefail
    test -b "$resource"
    test "$(lsblk -dn -o PKNAME "$resource")" = mmcblk2
    test "$(lsblk -dn -o PARTLABEL "$resource")" = resource
    mounts=$(lsblk -dn -o MOUNTPOINTS "$resource")
    test -z "$mounts"
    size=$(sudo blockdev --getsize64 "$resource")
    test "$size" = "$(stat -c %s "$run/resource.button.img")"
    sudo cmp "$run/resource.before-button.img" "$resource"
    sudo dd if="$run/resource.button.img" of="$resource" bs=1M conv=fsync status=progress
    sudo dd if="$resource" bs=1M iflag=direct status=none | cmp "$run/resource.button.img" -
    sudo reboot
)
```

## Check the button

After boot, return to the repository root. Discover devices by name because
adding the button can change the touchscreen event number. Start the
[Python counter](../../tools/target/button_counter.py) with the switch
released. It needs only the Python 3 standard library.

```bash
grep -H . /sys/class/input/event*/device/name
sudo python3 tools/target/button_counter.py
```

Expect no events while idle. Press and release four times, then hold for
at least two seconds and release. Expect five counts and five releases.
The output starts with these lines.

```text
Нажатий: 1
Кнопка отпущена
Нажатий: 2
Кнопка отпущена
```

Stop with Ctrl+C. The counter ignores autorepeat. To check for duplicates
and repeats, run `sudo evtest`, select **NanoPi Zero2 header button** and
repeat the sequence. Each cycle should give exactly this pair of key
events, with no `value 2` during the hold. `EV_SYN` ends each input packet.

```text
EV_KEY  KEY_PROG1  value 1
EV_KEY  KEY_PROG1  value 0
```

The driver owns the line. Read evdev instead of requesting the GPIO.
For a custom action, handle `value == 1` in `count_presses`.

## Color counter demo

Use the [ILI9341 wiring](../reference/hardware.md) and
[Ubuntu display environment](ubuntu-spi.md#установить-runtime). The demo
uses SPI1 CS0 at 1 MHz, RESET on FPC23 and DC on FPC25. Stop other display
clients first. Keep `button_display.py`, `button_counter.py` and
`test_ili9341.py` in the same directory.

Run from the board repository root. Press Ctrl+C to exit.

```bash
sudo /opt/ili9341/bin/python tools/target/button_display.py
```

The display starts at zero on mint. Each press advances the counter and
cycles through coral, blue, yellow, violet and mint. Holding or releasing
the switch leaves the count unchanged. Only the number panel and palette
are redrawn. Multiple presses in one input batch share a final frame.
The log records the evdev timestamp in microseconds, key value and count.
The demo exits on event loss. Restarting resets the counter.

To keep the demo running after disconnecting SSH, use a transient service
instead of the foreground command. It stops on reboot.

```bash
sudo systemd-run --collect --unit=nanopi-button-demo \
  /opt/ili9341/bin/python -Bu "$PWD/tools/target/button_display.py"
sudo journalctl -b -u nanopi-button-demo -n 12 -o cat
```

Stop the service with `sudo systemctl stop nanopi-button-demo` before
using another display client.

## Troubleshooting and recovery

If the input device is missing, check the loaded DTB and driver messages.

```bash
tr -d '\0' < /proc/device-tree/gpio-keys-header/label
sudo dmesg | grep -Ei 'gpio.keys|header button|pinctrl'
```

If the board fails to boot, follow the [microSD recovery procedure](troubleshooting.md#восстановление-friendlyelec-ubuntu).
Locate the target eMMC by its boot layout. Restore the **pre-button**
`resource.before-button.img` to its `resource` partition and compare the
partition with that backup before booting from eMMC again.

## Sources

- [Pinned FriendlyElec board DTS](https://github.com/friendlyarm/kernel-rockchip/blob/221af17f44d3b513b53b694d5b41614e53c5ab1b/arch/arm64/boot/dts/rockchip/rk3528-nanopi-rev01.dts)
- [Debounce in gpio_keys](https://github.com/friendlyarm/kernel-rockchip/blob/221af17f44d3b513b53b694d5b41614e53c5ab1b/drivers/input/keyboard/gpio_keys.c)
- [NanoPi Zero2 schematic, sheet 16](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=16)
