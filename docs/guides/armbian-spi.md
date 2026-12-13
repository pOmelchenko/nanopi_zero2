# Armbian on microSD with ILI9341 and XPT2046

Use the [pinned Debian 13 Minimal image and checksums](../reference/validation/README.md#armbian-on-microsd)
for [#6](https://github.com/pOmelchenko/nanopi_zero2/issues/6).
This procedure covers NanoPi Zero2, Armbian Community `26.11.0-trunk.137`
and `6.18.64-current-rockchip64`. A rolling download can change. Recheck
the DTB, bindings and physical results after updates. The previous
26.8 display result has a different kernel and overlay prefix.

Keep a working recovery path. Write the verified [Armbian image](https://github.com/armbian/community/releases/download/26.11.0-trunk.137/Armbian_community_26.11.0-trunk.137_Nanopi-zero2_trixie_current_6.18.64_minimal.img.xz)
to a spare microSD, finish first boot over Ethernet and confirm that
both `/` and `/boot` come from that card. The [FriendlyElec Ubuntu procedure](ubuntu-spi.md)
uses a different boot layout. Leave its `resource` partition alone.
Installing Armbian to internal storage is outside this test.

Power down before wiring. Follow the [shared harness](../reference/display-and-touch.md).
Leave display SDO open. Connect T_DO to FPC20 and T_IRQ to FPC4.
RESET goes to FPC23, DC to FPC25. **Keep FPC24 and GPIO4 lines 19, 20
and 21 free. Requesting those lines can halt the board.**

## Prepare the board

As root on the board, inspect the running system before selecting any pins.

```bash
uname -r
grep -E '^(BOARD|VERSION|BUILD_REPOSITORY_COMMIT)=' /etc/armbian-release
findmnt -no SOURCE /
findmnt -no SOURCE /boot
lsblk -o NAME,TYPE,SIZE,FSTYPE,PARTLABEL,MOUNTPOINTS
grep -E '^(overlay_prefix|fdtfile|user_overlays)=' /boot/armbianEnv.txt
sha256sum /boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
```

On this build `overlay_prefix=rockchip-rk3528` and
`fdtfile=rockchip/rk3528-nanopi-zero2.dtb`. Keep both settings. The
card was `mmcblk1` under Armbian. Always identify it again after changing OS.

```bash
apt-get update
apt-get install --no-install-recommends device-tree-compiler gpiod \
  python3 python3-libgpiod python3-pil python3-spidev fonts-dejavu-core spi-tools
gpiodetect
readlink -f /sys/bus/gpio/devices/gpiochip4
gpioinfo -c gpiochip4 0 4 22
```

Verify that `gpiochip4` is bank `gpio4` at `ffb20000.gpio`, and that
offsets 0 and 22 are free. The display script needs the libgpiod v2 API.
For an Armbian Ubuntu 24.04 userspace with libgpiod 1.x, the alternative
is a virtual environment with `gpiod==2.2.1`. That variant remains untested.

<details>
<summary>Optional Python setup for Ubuntu 24.04</summary>

```bash
apt-get install -y python3-dev python3-pip python3-venv
python3 -m venv --system-site-packages /opt/ili9341
/opt/ili9341/bin/pip install 'gpiod==2.2.1'
/opt/ili9341/bin/python -c 'from gpiod.line import Direction, Value'
```

Use `/opt/ili9341/bin/python` for the display and touch tests in that environment.

</details>

From the workstation, set `BOARD` to the board's SSH host. Run from the
NanoPi repository root.

```bash
ssh root@"$BOARD" 'mkdir -p /root/qualification6'
scp tools/target/overlays/rk3528-spidev*.dts \
  tools/target/test_ili9341.py tools/target/test_xpt2046.py \
  root@"$BOARD":/root/qualification6/
```

## Check the display alone

On the board compile both alternatives and test each against the original
DTB. Install only the display overlay first. Keep the two Python files together.

```bash
cd /root/qualification6
dtb=/boot/dtb/rockchip/rk3528-nanopi-zero2.dtb
for n in rk3528-spidev rk3528-spidev-touch; do
  dtc -@ -I dts -O dtb -o "$n.dtbo" "$n.dts" || exit 1
  fdtoverlay -i "$dtb" -o "$n.test.dtb" "$n.dtbo" || exit 1
done
sha256sum *.dtbo
install -d -m 0755 /boot/overlay-user
install -m 0644 rk3528-spidev.dtbo /boot/overlay-user/
cp -an /boot/armbianEnv.txt /boot/armbianEnv.txt.before-spi
```

Edit `/boot/armbianEnv.txt`. On a fresh image add a single line.

```ini
user_overlays=rk3528-spidev
```

If the key already exists, preserve unrelated names on that line. Choose
**one** of the two SPI overlays. Both own CS0. Reboot, then run as root.

```bash
cd /root/qualification6
ls /sys/bus/spi/devices/
readlink -f /sys/bus/spi/devices/spi0.0/driver
spi-config -d /dev/spidev0.0 -q
python3 test_ili9341.py --bus 0 --device 0 --speed 500000 --hold
```

Hardware SPI1 appeared as Linux `spi0`. Expect only `spi0.0` with
`spidev`. The overlay's 10 MHz ceiling is independent of the requested
500 kHz test speed. Use the TX-only path and leave `--read-id` off.
Inspect all seven color bars, `ILI9341 OK`, orange diagonals and the
aligned gray checkerboard. Stop with Ctrl+C. For an optional UTF-8 test
use `python3 test_ili9341.py --bus 0 --speed 500000 --text 'Привет!'`
with the DejaVu font installed.

## Enable touch

Only continue after the complete pattern is visible. Save the working
**post-first-boot** configuration on the same card.

```bash
cd /root/qualification6
cp -an /boot/armbianEnv.txt /boot/armbianEnv.txt.display-only
cmp /boot/armbianEnv.txt /boot/armbianEnv.txt.display-only
install -m 0644 rk3528-spidev-touch.dtbo /boot/overlay-user/
```

If the comparison fails, preserve the current working file separately.
Replace the exact `rk3528-spidev` token in `user_overlays` with
`rk3528-spidev-touch`. On the fixture the resulting line was
`user_overlays=rk3528-spidev-touch`. Reboot, then check both drivers.

```bash
for d in /sys/bus/spi/devices/spi0.*; do
  echo "$d"
  readlink -f "$d/driver"
done
gpioinfo -c gpiochip4 4
grep ads7846 /proc/interrupts
grep -H 'ADS7846 Touchscreen' /sys/class/input/event*/device/name
cd /root/qualification6
python3 test_xpt2046.py --bus 0 --device 0 --speed 500000 \
  --timeout 420 --output guided.json
```

Expect `spidev` on CS0, `ads7846` on CS1 and an active-low `pendown`
consumer on GPIO4_A4. Only CS0 exposes a spidev node. The touch script
locates the evdev device by name. Its default display bus is 1, so pass
`--bus 0` explicitly here.

Touch and release each yellow target once with a stylus. Allow several
seconds for the green acknowledgement and next target. Check for
`EVDEV TOUCH OK`, five samples in `guided.json` and an increasing
`ads7846` count. The fitted errors describe these samples only.

## Repeat with display traffic

Reboot again with the same combined overlay. Recheck the drivers and
identify the input by name each time. The IRQ number changed between
boots on this board. Use the event stream to count contacts. The IRQ
counter can advance many times per contact.

The following shorter visual check uses the same 160 × 32 update area
as the [measured run](../reference/validation/README.md#armbian-on-microsd).
Wait for the moving marker, hold the center cross with a stylus for a
few seconds, then release it. Expect continued motion and a green target.
Compare the IRQ count before and after the contact and during ten quiet
seconds. Check both SPI error counters.

```bash
cd /root/qualification6
grep ads7846 /proc/interrupts
python3 - <<'PY'
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
from PIL import Image, ImageDraw
import test_xpt2046 as touch

lcd = touch.load_display_module()
target = (120, 160)
font = lcd.load_font(18)
with closing(lcd.ILI9341("/dev/gpiochip4", 22, 0, 0, 0, 500000, 0)) as panel:
    panel.initialize()
    panel.show(touch.make_target(2, target, font))
    fd = os.open(touch.find_event_device(), os.O_RDONLY | os.O_NONBLOCK)
    try:
        with ThreadPoolExecutor(1) as worker:
            sample = worker.submit(touch.capture_touch, fd, 60)
            step = 0
            while not sample.done():
                bar = Image.new("RGB", (160, 32), "#2b5175")
                x = abs(step % 36 - 18) * 8
                ImageDraw.Draw(bar).rectangle((x, 0, x + 15, 31), fill="yellow")
                panel.show_region(bar, 40, 232)
                step += 1
            print(sample.result())
        panel.show(touch.make_target(2, target, font, success=True))
    finally:
        os.close(fd)
PY
grep ads7846 /proc/interrupts
sleep 10
grep ads7846 /proc/interrupts
grep . /sys/bus/spi/devices/spi0.*/statistics/{errors,timedout}
```

## Roll back

To return to display only, replace the exact `rk3528-spidev-touch`
token with `rk3528-spidev`. Compare with the saved display configuration
and account for any later changes. To disable both, remove only the
selected SPI token and drop the key if empty. Keep the current root
device, DTB and unrelated boot options. Reboot and check the SPI devices
again. If the card cannot boot, edit the card's boot filesystem from
another Linux system. For a board with a known working eMMC system, power down, remove
the card and power on to return to that system. See
[hardware diagnostics](troubleshooting.md) for wiring and UART checks.
