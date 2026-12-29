# NanoPi Zero2 2407 mechanical model

Use the [colour STEP](step/NanoPi_Zero2_2407.step) for enclosure layout.
Open the [KiCad 10 project](kicad/NanoPi_Zero2_2407.kicad_pro) to move
components or change the [board](kicad/NanoPi_Zero2_2407.kicad_pcb).
The [FreeCAD model](freecad/PCB.FCStd) lets you hide either populated side,
the pads, the mask or the legend.
See [issue #59](https://github.com/pOmelchenko/nanopi_zero2/issues/59)
for the mechanical acceptance criteria.

| Component side | Card side |
| --- | --- |
| [![USB, Ethernet, UART and eMMC sockets](front.png)](front.png) | [![M.2, microSD and GPIO ribbon connectors](rear.png)](rear.png) |

This reconstruction includes the upright 2 × 4 header, the M.2 standoff
and empty sockets. Allow extra space for plugs, cable bends, button travel,
solder joints, microSD ejection, eMMC and M.2 modules. Check the actual
board before cutting a panel or committing to a standoff height.

## Datums and dimensions

View the processor side with Ethernet on the right. The KiCad grid origin
and module STEP origin are at the intersection of the straight left and
lower edges extended past the corner. X increases right and Y towards
the UART header in STEP. KiCad uses positive Y down. The rear mask is
at Z = 0 and the front mask at Z = 1.20. Dimensions below are in mm.

| Feature | Model geometry | Basis |
| --- | --- | --- |
| PCB | 45 × 45 × 1.2, R3 corners | FriendlyElec specification and DXF outline |
| Four mounting centres | X = 3.025 or 42.025, Y = 3.025 or 42.025, pitch 39 × 39 | DXF pin centres, rounded to 0.001 |
| Mounting bores | Ø3.20 clear, Ø5.65 lands | Estimated from photos. KiCad drill Ø3.25 allows for 0.025 plating per wall in the STEP export |
| Ethernet | Y = 14.225, face X = 47.500 | DXF package outline, 2.5 overhang |
| USB-C | Y = 32.225, face X = 46.314 | DXF package outline |
| USB-A | Y = 13.225, face X = 0.122 | Approximate body inside the DXF outline |
| UART | Pin 1 at (36.935, 43.095), 2.54 pitch | Square land and rear legend |
| GPIO FPC | Pin 1 at (16.25, 4.51), pin 30 at (30.75, 4.51) | DXF pad row, 0.5 pitch |
| M.2 | Socket centred at (17.325, 11.625), standoff at (17.326, 41.453) | DXF pads and 3.2 socket height on schematic sheet 15 |
| Module STEP | 47.500 × 45.015 × 17.830, Z from −3.215 to +14.615 | CAD bounds including MASK actuator, M.2 and RJ45 |

The DXF has no drill chart or component height drawing. The four Ø1
pin marks locate the corner holes. Their drawn diameter does not describe
the opening in the photographs. Most body heights, drill sizes, shell
details, pin lengths, markings and small component identities are estimates.
The 0.015 thick lettering on each side is display geometry.

## Editing and export

Keep [Zero2.pretty](kicad/Zero2.pretty), [fp-lib-table](kicad/fp-lib-table)
and [step/components](step/components) together in this directory structure.
All 35 component models are local. Enable **Use board stackup colors** in
the 3D Viewer for the blue mask. **User.Drawings** shows the board and
mounting dimensions. **F.Fab** and **B.Fab** show package outlines.

Use this placement study only for mechanical design. It omits the circuit,
routing, vias and internal stackup. Pad numbers outside CON28 and CON29
and many designators are local placement identifiers. Use the vendor
schematic for wiring. The footprints are unsuitable for fabrication.

To regenerate with KiCad 10.0.9 and FreeCAD 26.3, run from this directory.

```sh
kicad-cli pcb export step --grid-origin --no-extra-pad-thickness \
  --include-pads --include-soldermask --include-silkscreen --force \
  -o step/pcb.step kicad/NanoPi_Zero2_2407.kicad_pcb
```

1. Close the previous FreeCAD board. Run [Rebuild.FCMacro](freecad/Rebuild.FCMacro)
   in place with STEP face colours enabled. It groups the [KiCad export](step/pcb.step),
   turns the artwork into thin solids and checks the new module STEP by
   reading it back. The module uses the Z datums above.
2. Inspect both sides and save the new document as `freecad/PCB.FCStd`.
3. Run `python3 check_cad.py`. It runs DRC and checks library paths,
   placement counts, the stored KiCad STEP digest, module colours and
   the 3,644 solid records. Revisit the counts and coating planes after
   deliberate geometry or stackup changes.

## Source record

Accessed 2026-12-28 UTC. The [FriendlyElec wiki][wiki] specifies the
thickness and interfaces. [Schematic 2407][sch] identifies connectors,
buttons and the M.2 hardware. The [2407 DXF][dxf] supplied the contour,
pin patterns and package outlines. The model translates the DXF by
+3 mm along X and rounds the nominal outline to 45 mm. Body shapes and
colours were reconstructed using the [front][front], [rear][rear] and
[oblique][overview] photographs. No physical measurements were made.

| Source | SHA-256 |
| --- | --- |
| [NanoPi_Zero2_2407_DXF.zip][dxf] | `caac7b0b18f2a13f5da169dd86a9499e9b3ed048f0f6046f963155326e994b2b` |
| NanoPi_Zero2_2407.dxf inside the ZIP | `189c304922d59a8c53b6b25e9dc874610576a24fb515259765197e761266dff6` |
| [NanoPi_Zero2_2407_SCH.pdf][sch] | `f4e970473cf73b856b752e325ee8d3e41ad1e8ae8575bf7283ecbc4c5f427b22` |
| [NanoPi_Zero2_Front.jpg][front] | `649d75fd4f917da90bff152490c10ecc01a60fff266130d3d18ca62b8b09c071` |
| [NanoPi_Zero2_Back.jpg][rear] | `29f260f24eb1a4ea8321a31236e942e4f161dc8587a735a4e82c5c13e9555564` |
| [NanoPi_Zero2_Overview.jpg][overview] | `9feb4b32f1b3fe4242c9fe08763da60403379965fa0b6b2e136dba7e531e6002` |

[wiki]: https://wiki.friendlyelec.com/wiki/index.php/NanoPi_Zero2
[dxf]: https://wiki.friendlyelec.com/wiki/images/7/75/NanoPi_Zero2_2407_DXF.zip
[sch]: https://wiki.friendlyelec.com/wiki/images/3/37/NanoPi_Zero2_2407_SCH.pdf
[front]: https://wiki.friendlyelec.com/wiki/images/b/b6/NanoPi_Zero2_Front.jpg
[rear]: https://wiki.friendlyelec.com/wiki/images/2/2e/NanoPi_Zero2_Back.jpg
[overview]: https://wiki.friendlyelec.com/wiki/images/5/5a/NanoPi_Zero2_Overview.jpg
