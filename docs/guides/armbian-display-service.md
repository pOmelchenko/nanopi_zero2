# Start the ILI9341 check at boot on Armbian

This opt-in systemd service draws the test pattern once and holds the two
display lines until stopped. The [hardware report](../reference/validation/README.md#unattended-display-on-armbian)
covers [#10](https://github.com/pOmelchenko/nanopi_zero2/issues/10) on
NanoPi Zero2, Armbian Community Debian 13 Minimal `26.11.0-trunk.137`,
kernel `6.18.64-current-rockchip64`, systemd 257 and eMMC. The button
counter stays manual. Stop the service before starting any other display
writer, including the [counter demo](armbian-spi.md#add-the-fpc14-button).

## What gets access

| Phase | Access and reason |
| --- | --- |
| Display setup | systemd starts a trusted root-owned Python launcher as UID 0. It configures `/dev/spidev0.0` for CS0 at 500 kHz and requests DC 22 and RESET 0 from `/dev/gpiochip4`. Both nodes need `rw` for the tested libraries. The capability bounding set contains only `CAP_SETGID` and `CAP_SETUID` to clear groups and switch identity. |
| Display operation | The launcher checks the platform paths, releases the chip handle and switches all real, effective and saved IDs to the dynamic `np-display` identity before initialization and drawing. The renderer retains the SPI handle and one GPIO request for those two offsets. No input devices are granted. |
| Optional input check | A separate manual command asks systemd to pass two read-only evdev descriptors to a different dynamic user, `np10-input`. It observes only the header button and the ADS7846 device. It needs no GPIO, SPI, network or input group membership. |

The device allow list applies to whole nodes. During setup the trusted
launcher can access the entire GPIO bank. The fixed line request limits
the renderer. Never grant a login user the bank or request offsets
19, 20 or 21. Keep the installation, parent directories and Python
dependencies under administrator control. No udev, sudoers or persistent
account changes are required.

The [unit](../../tools/target/nanopi-display.service) uses the systemd
[`!` execution prefix](https://manpages.debian.org/trixie/systemd/systemd.service.5.en.html)
so the [launcher](../../tools/target/display_service.py) can drop privileges
after opening the devices. The private [runtime directory](https://manpages.debian.org/trixie/systemd/systemd.exec.5.en.html)
supplies the allocated UID and GID on a system without `libnss-systemd`.
The launcher refuses unexpected IDs, permissive device modes, a wrong
board or controller, retained capabilities or an open bank descriptor.

## Install on the tested fixture

Use the [Armbian preparation and wiring](armbian-spi.md#prepare-the-board)
and verify the display manually first. The tested wiring uses FPC25 for
DC, FPC23 for RESET and SPI1 CS0. The optional check needs the
`rk3528-spidev-touch` and `rk3528-fpc14-button` overlays and both named
inputs. Keep a working SSH connection and recovery media available.
The steps below do not install overlays.

Use a trusted checkout of this repository on the board. Run the following
as an administrator in Bash from its root. Stop all display writers.
Check for exactly the expected devices, root-only modes and free lines
0 and 22 before proceeding.

```bash
uname -r
systemctl --version
stat -c '%n %U:%G %a' /dev/spidev0.0 /dev/gpiochip4
gpioinfo -c gpiochip4 0 4 22
grep -H . /sys/class/input/event*/device/name
```

This procedure assumes a fresh installation. If any check fails, inspect
the existing configuration before continuing. Keep the same checkout
for removal.

```bash
(
  set -eu
  sha256sum -c tools/SHA256SUMS
  for name in np-display np10-input; do
    if getent passwd "$name" || getent group "$name"; then exit 1; fi
  done
  dir=/usr/local/lib/nanopi-display
  unit=/etc/systemd/system/nanopi-display.service
  for path in "$dir" "$unit" "$unit.d" /run/nanopi-display; do
    if test -e "$path" || test -L "$path"; then exit 1; fi
  done
  for name in nanopi-display nanopi-input-check; do
    test "$(systemctl show -p LoadState --value "$name.service")" = not-found
  done
  if systemctl is-active --quiet nanopi-button-demo.service; then exit 1; fi
  systemd-analyze verify "$PWD/tools/target/nanopi-display.service"
  install -d -o root -g root -m 0755 "$dir"
  install -o root -g root -m 0644 tools/target/{test_ili9341,display_service,check_display_inputs}.py "$dir/"
  install -o root -g root -m 0644 tools/target/nanopi-display.service "$unit"
  systemctl daemon-reload
  test -z "$(systemctl show nanopi-display.service -p DropInPaths --value)"
  systemctl start nanopi-display.service
)
```

Check the output before enabling the unit. It signals readiness only
after transmitting the full frame. Confirm the image on the panel.

```bash
systemctl show nanopi-display.service -p ActiveState -p NRestarts -p DeviceAllow -p DevicePolicy
systemctl show nanopi-display.service ssh.service -p Id -p ExecMainStartTimestampMonotonic -p ActiveEnterTimestampMonotonic
journalctl -b -u nanopi-display.service --no-pager
pid=$(systemctl show -p MainPID --value nanopi-display.service)
grep -E '^(Uid|Gid|Groups|CapInh|CapPrm|CapEff|CapAmb|NoNewPrivs):' "/proc/$pid/status"
ls -l "/proc/$pid/fd"
gpioinfo -c gpiochip4 0 4 22
grep . /sys/bus/spi/devices/spi0.*/statistics/{errors,timedout}
```

Expect four identical nonzero UIDs, the matching GIDs, no supplementary
groups, zero inherited, permitted, effective and ambient capabilities
and `NoNewPrivs: 1`. Apart from standard streams, expect only SPI and
`anon_inode:gpio-line`. A nonzero capability bounding set is expected.

## Verify automatic startup

When a restart is safe, draw a different frame before rebooting to
distinguish a fresh draw from retained pixels. SSH will disconnect.

```bash
(
  set -eu
  systemctl stop nanopi-display.service
  /usr/bin/python3 -IBu /usr/local/lib/nanopi-display/test_ili9341.py \
    --bus 0 --speed 500000 --text "BOOT TEST"
  systemctl enable nanopi-display.service
  systemctl reboot
)
```

After reconnecting, repeat the status and descriptor checks without
starting the service manually. Confirm `ILI9341 OK`, seven color bars,
orange diagonals and an aligned gray grid. Check that the run belongs
to the new boot and has zero restarts. On failure inspect the journal,
the exact platform paths, installed Python packages, node modes and any
competing writer. Keep the restrictions in place.

### Check that ordinary users are denied

The following probe attempts read-only and read/write opens without
issuing any device commands. Run it from an administrator shell while
the unit is active. The tested system uses UID and GID 65534 for
`nobody`. It must have no assigned device privileges. The second probe
uses the current display UID outside the service with no inherited handles.

```bash
(
  set -eu
  uid=$(stat -c %u /run/nanopi-display)
  test "$uid" -ge 61184
  test "$uid" -le 65519
  for id in 65534 "$uid"; do
    setpriv --reuid="$id" --regid="$id" --clear-groups --no-new-privs /usr/bin/python3 -IB - <<'PY'
import os
from pathlib import Path
assert os.geteuid() and not os.getgroups()
paths = ["/dev/gpiochip4", "/dev/spidev0.0"]
for name in ("ADS7846 Touchscreen", "NanoPi Zero2 header button"):
    entry, = [e for e in Path("/sys/class/input").glob("event*")
              if (e / "device/name").read_text().strip() == name]
    paths.append("/dev/input/" + entry.name)
for path in paths:
    for mode in (os.O_RDONLY, os.O_RDWR):
        try:
            fd = os.open(path, mode | os.O_NONBLOCK)
        except PermissionError:
            print("denied", os.getuid(), path, mode)
        else:
            os.close(fd)
            raise SystemExit("unexpected access to " + path)
PY
  done
)
```

Expect 16 denials for the full fixture. This test assumes the same
two kernel input devices. Existing privileged users and members of
`input` retain their original access.

## Optional input check

Run the [observer](../../tools/target/check_display_inputs.py) once per
trial. It discovers both devices by name and platform parent each time,
then checks their identities and the descriptor flags inside the reader.
The display should remain unchanged.

```bash
/usr/bin/python3 -IBu /usr/local/lib/nanopi-display/check_display_inputs.py
journalctl -b -u nanopi-input-check.service -n 2 -f -o cat
```

Wait for the new `READY`. Hold the stylus on the panel, press and release
the button once, then lift the stylus. Wait ten seconds without touching
either input. Stop following the journal with Ctrl+C. The transient reader
exits on its own. It times out after ten minutes if the trial is incomplete.
To stop it early, run `systemctl stop nanopi-input-check.service`.

`PASS` means both devices reported complete down/up pairs followed by
ten seconds without another monitored key transition. Check the counts
and order independently. A split touch can produce multiple pairs.
The reader checks `KEY_PROG1` and `BTN_TOUCH` only. It does not interpret
gestures, calibrate coordinates or start the counter.

To compare the order and approximate duration of the contacts, run
`journalctl -b -u nanopi-input-check.service -o short-monotonic --no-pager`.
For an overlapping trial the expected order is touch down, button down,
button up and touch up.

## Disable and remove

To keep the files for manual use, stop any active input check and run
`systemctl disable --now nanopi-display.service`. To remove this fresh
installation entirely, use the same trusted checkout and compare the
files before deleting them.

```bash
(
  set -eu
  dir=/usr/local/lib/nanopi-display
  unit=/etc/systemd/system/nanopi-display.service
  test ! -L "$dir"
  test ! -L "$unit"
  cmp tools/target/nanopi-display.service "$unit"
  for file in display_service.py test_ili9341.py check_display_inputs.py; do
    cmp "tools/target/$file" "$dir/$file"
  done
  if systemctl is-active --quiet nanopi-input-check.service; then
    systemctl stop nanopi-input-check.service
  fi
  systemctl disable --now nanopi-display.service
  unlink "$unit"
  for file in display_service.py test_ili9341.py check_display_inputs.py; do
    unlink "$dir/$file"
  done
  rmdir "$dir"
  systemctl daemon-reload
)
```

Verify that both units report `LoadState=not-found`, that the runtime
directory is gone, and that no display process owns offsets 0 or 22.
The pins may retain their previous direction after release. Reboot when
safe to restore the boot pin state and repeat these checks.

```bash
systemctl show nanopi-display.service nanopi-input-check.service -p Id -p LoadState
test ! -e /run/nanopi-display
stat -c '%n %U:%G %a' /dev/spidev0.0 /dev/gpiochip4 /dev/input/event*
gpioinfo -c gpiochip4 0 4 22
```
