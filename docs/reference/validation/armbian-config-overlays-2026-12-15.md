# NanoPi Zero2 overlays in armbian-config

[NanoPi Zero2 #57](https://github.com/pOmelchenko/nanopi_zero2/issues/57)

On 2026-12-15 a NanoPi Zero2 booted from eMMC with three overlays managed by
`armbian-config`. The test used Armbian Community `26.11.0-trunk.167`,
Debian 13, kernel `6.18.68-current-rockchip64` and `armbian-config`
`26.8.0-trunk.426.1215.122921`. The [display wiring](armbian-fpc8-pwm3-2026-12-15.md)
used DC on FPC8 and RESET on FPC23. The separate button was on FPC14.

## After the reboot

The interactive `armbian-config --cmd DTO001` checklist showed the following
selection. The operator can reopen this menu and use **Back** to inspect it
without changing the next boot.

```text
[*] fpc14-button
[ ] fpc24-pwm0
[ ] fpc25-pwm3
[ ] spidev
[*] spidev-touch
[*] tsadc
```

The boot ID changed, SSH returned and systemd reported `running` with no failed
units. Both the root filesystem and the boot partition were on eMMC.

- Linux registered exactly one `NanoPi Zero2 header button` with code 148
  and one `ADS7846 Touchscreen`. Check by name because event numbers can change.
  Button presses and touch coordinates were outside this test.
- SPI exposed `/dev/spidev0.0` on CS0 and bound `ads7846` on CS1. Running
  `test_ili9341.py --bus 0 --speed 500000` with the board defaults transferred
  153,698 bytes on CS0. Neither chip select reported errors or timeouts.
- On 2026-12-16 the operator confirmed that the 240 × 320 test pattern sent
  after the reboot displayed correctly on the ILI9341. The colour bars, grid
  and `ILI9341 OK` label were visible without distortion.
- The live TSADC node was enabled. The `soc-thermal` zone reported 46.1 °C.
  PWM0 and PWM3 were disabled. PWM1 and PWM2 remained assigned to the ARM and
  logic supplies.

## Migration on this board

Before migration, `/boot/armbianEnv.txt` contained a single
`user_overlays=rk3528-spidev-touch rk3528-fpc14-button rk3528-tsadc` entry
and no `overlays` entry. Those three files matched their catalog counterparts
byte for byte. The installed boot script uses `overlay_prefix=rockchip-rk3528`
to resolve short names from the catalog.

The original configuration was backed up off the board and at
`/boot/armbianEnv.txt.before-dto001`. An atomic replacement changed only
the selection line, preserving the original order.

```text
overlays=spidev-touch fpc14-button tsadc
```

With `fdtoverlay`, the old and new selections produced byte-identical DTBs.
The menu order with the button first also passed the
offline node and pin checks. Only the original order was booted. The menu
was reopened after reboot and closed with **Back**. The test did not use
**Save** to rewrite the file. Checksums confirmed that the boot environment
matched the intended replacement, and the original files in
`/boot/overlay-user/`, boot script and base DTB were unchanged.

## Discovery before migration

Before the change the dialog reported `No overlay matches` for
`overlay_prefix=rockchip-rk3528`. Installing the six catalog files made all
six entries visible with empty checkboxes. The menu reads `overlays=` only.
Enabling an entry while it remains in `user_overlays=` can apply it twice.

## Catalog and checks

The [six DTS sources](../../../tools/target/overlays) were compiled with
`dtc -@` on the Mac and the board. All six pairs of binaries matched. For each
source `rk3528-<name>.dts`, the catalog file was
`/boot/dtb/rockchip/overlay/rockchip-rk3528-<name>.dtbo`.
Only new files were created. The directory resolves to the current kernel's
DTB package, so check the catalog again after a kernel upgrade.

| Entry | Function | SHA-256 of installed DTBO |
| --- | --- | --- |
| `fpc14-button` | Button on FPC14 | `4c11b7ea8e82a489d075dd92a3ede698476b6c5b1aa2f99648fc2f0a60d4d445` |
| `fpc24-pwm0` | PWM0 on FPC24 | `25aef6fb1a5f2d1e87437bace98861e1726c859745a61da0d0ee71a7f28c256d` |
| `fpc25-pwm3` | PWM3 on FPC25 | `35de237952d069c4d62064715de51b5ae7695046d65c2954ac1815640d14ab22` |
| `spidev` | SPI1 CS0 only | `179555e3fa1ec7a69018ed3a9b06715e805a33892541187bc5310f0dffbb3913` |
| `spidev-touch` | SPI1 CS0 and XPT2046 on CS1 | `cbf834dc7ab143b9f04e1be9f41ef2d5783cc9acc46d42ff5937f36f89383478` |
| `tsadc` | SoC temperature sensor | `110e817e980e480bb3ca870725402cc660caa9511a1ed59af22d81e8c2858cf2` |

All 47 nonempty combinations with at most one SPI variant applied with
`fdtoverlay` to a scratch copy of the base DTB. Its SHA-256 was
`b0689857d0898231b75be2e2d6ee87a33566ae0f7ba3638d36fe3526839dc573`.
This establishes that the files compose offline. It does not qualify every
combination on hardware.

- Use only one of `spidev` and `spidev-touch`. Both configure SPI1 CS0.
- The [FPC24 overlay](../../../tools/target/overlays/rk3528-fpc24-pwm0.dts)
  is specific to the checked Armbian power configuration. GPU power comes
  from `vdd_logic` via PWM2. Follow the [power restrictions](../hardware.md#критическое-предупреждение).
  Keep PWM0 reserved on FriendlyElec configurations that use it for `vdd_gpu`.
- For FPC25, [move display DC to FPC8](armbian-fpc8-pwm3-2026-12-15.md) before
  using PWM3. Neither PWM overlay sets a frequency or duty cycle.

## Recovery

On the tested board, compare `/boot/armbianEnv.txt.before-dto001` with
`/boot/armbianEnv.txt`. If only the selection changed, return to the original
configuration by replacing the `overlays=` line above with the original
`user_overlays=` line. Preserve unrelated edits and confirm that all three
original files still exist in `/boot/overlay-user/`. Sync, reboot and check the
input names, SPI drivers and thermal zone again. The menu should then show
empty checkboxes. This rollback was documented without running it.

The six catalog files can remain installed. To remove them, first verify
that no entry references them through `overlays=`. Remove only files matching
the catalog paths and hashes above. Keep the original user overlays.
