# ILI9341 DC on FPC8 with PWM3 on FPC25

[NanoPi Zero2 #56](https://github.com/pOmelchenko/nanopi_zero2/issues/56)

On 2026-12-15 the operator verified the display and the PWM waveform together
on a NanoPi Zero2 running Armbian Community 26.11.0-trunk.167, Debian 13.8,
kernel `6.18.68-current-rockchip64`. The board revision was not recorded.
See the [connector schematic, sheet 16](https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf#page=16).

## Wiring and setup

After Linux shut down, the operator removed power and moved only the ILI9341
DC wire from FPC25 to **FPC8** (GPIO4_B4, bank 4 offset 12). RESET stayed on
FPC23 (GPIO4_A0, offset 0). The [remaining connections](../display-and-touch.md#wiring)
were unchanged. The separate FPC14 button uses bank 1 offset 12.

The Armbian base DTB was `rk3528-nanopi-zero2.dtb` with SHA-256
`b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573`.
The existing boot overlays were `rk3528-spidev-touch`, `rk3528-fpc14-button`
and `rk3528-tsadc`. The [PWM3 overlay](../../../tools/target/overlays/rk3528-fpc25-pwm3.dts)
changed only the PWM3 node in an offline comparison with that combination.
The compiled DTBO had SHA-256
`35de237952d069c4d62064715de51b5ae7695046d65c2954ac1815640d14ab22`.

With FPC25 clear of the display, the test applied the overlay through
configfs for this boot. Pin 150 used `pwm3m0-pins` (GPIO4_C6, bank 4
offset 22). The controller at `ffa90030.pwm` appeared as `pwmchip2` on this
boot. Identify it by address each time. The chip index can change.
Channel 0 used normal polarity, a period of 1,000,000 ns and an active
time of 500,000 ns. PWM1 and PWM2 remained assigned to the power regulators.

## Concurrent check

With PWM3 running, the display test held both GPIO lines during inspection.
From `tools/target` the equivalent command is

```sh
/usr/bin/python3 -Bu test_ili9341.py --bus 0 --speed 500000 --dc 12 --reset 0 --hold
```

- The operator saw seven colour bars, the ILI9341 OK label, orange diagonals
  and a clean grey grid. The oscilloscope showed **1 kHz, 50% duty and about
  3.3 V** on FPC25 relative to FPC26 (GND).
- CS0 transmitted 153,698 bytes. Neither SPI chip select reported errors or
  timeouts. The PWM driver reported the same period and active time before
  and after the frame.
- Linux still listed one `ADS7846 Touchscreen` and one
  `NanoPi Zero2 header button`. This trial did not measure touch accuracy,
  button presses or PWM under load.

## Board default

The board received the updated utilities and a root-owned
`/etc/nanopi-zero2/ili9341-dc-fpc` containing `8`. A second run without
`--dc` or `--reset` claimed GPIO4 offsets 12 and 0, transferred another
153,698 bytes without SPI errors or timeouts, and left PWM3 at 1 kHz and
50% duty. The button demo and the touchscreen test resolved DC to offset 12.
The optional boot display service was not installed or tested on this board.

## Recovery

The boot configuration was unchanged. Linux warned that removing the live
overlay could leak memory. A normal reboot clears this temporary PWM setup.
To restore the previous wiring, stop display clients, set the contact file
to `25`, shut down, disconnect power and return DC to FPC25 before the next
boot. Never connect DC to an active PWM output.
