# NanoPi Zero2 2407 mechanical model

Use the [colour STEP](step/NanoPi_Zero2_2407.step) for enclosure layout.
For a lighter Fusion import, use the [compact STEP](step/NanoPi_Zero2_2407_Compact.step).
It has a single board solid, finished holes and the same 379 placements.
The full version also models the pads, mask and silkscreen.
Open the [KiCad 10 project](kicad/NanoPi_Zero2_2407.kicad_pro) to move
components or change the [board](kicad/NanoPi_Zero2_2407.kicad_pcb).
The [FreeCAD model](freecad/PCB.FCStd) lets you hide either populated side,
the pads, the mask or the legend.
See the [mechanical acceptance criteria](https://github.com/pOmelchenko/nanopi_zero2/issues/59)
and [footprint check](https://github.com/pOmelchenko/nanopi_zero2/issues/61).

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

## KiCad footprints

TP1 uses `TestPoint:TestPoint_Pad_D1.0mm` from the standard KiCad 10
footprints. Its exposed circular pad matches the DXF at (27.435, 10.058).
The white ring is the library footprint's silkscreen. For library updates
and DRC, `KICAD10_FOOTPRINT_DIR` must contain `TestPoint.pretty`.

The other 383 placements use 47 [local footprints](kicad/Zero2.pretty).
Keep these and the [library table](kicad/fp-lib-table) with the board.
Matching a package body or pin pitch alone can change the copper. The
comparison used the DXF pad centres and sizes to 0.001 mm, pad shape and
mounting type. Keep the assumed drill sizes where the DXF omits them.

| Example | FriendlyElec 2407 DXF | Standard KiCad 10 footprint |
| --- | --- | --- |
| 209 chip resistors and capacitors, 0201 | 0.560 pitch, 0.360 × 0.320 lands | 0.640 pitch, 0.460 × 0.400 lands |
| X1, X9 | 0.889 × 0.787 rectangular lands | 0.900 × 0.800 rounded lands |
| CON28 | 2.54 pitch, Ø1.50 lands with square pin 1 | 2.54 pitch, Ø1.70 lands with square pin 1 |

For 33 other 0201 capacitors, the DXF uses a semicircular end on each
land. Include the arc when measuring the bounds in the local footprint
axes, especially for C115 at 45°. The vertices alone span 0.144 mm.
The [local footprint](kicad/Zero2.pretty/MLCC_0201_P0_495.kicad_mod)
approximates the full extents with 0.294 × 0.300 mm rectangles on
0.4946 mm centres. Use the original DXF for detailed pad contours.

## KiCad models

The STEP files and FreeCAD document contain the complete assembly. To edit
the board in 3D or rebuild it, install the **KiCad 10 standard 3D model
libraries**. In **Preferences → Configure Paths**, `KICAD10_3DMODEL_DIR`
should point to the directory containing `Capacitor_SMD.3dshapes` and
the other model directories.

Of the 379 populated positions, 361 reference 22 standard STEP models
directly. These cover all 329 chip capacitors and resistors, the LEDs,
crystals, inductors, common-mode chokes, small semiconductors, Ethernet
PHY, 2 × 4 UART header and Molex 53398-0271 RTC connector. The four mounting
holes and TP1 have no component body. Generic packages approximate body
size, contact layout and height. They do not identify the fitted parts
or establish their pinouts.

The footprints set any required model offset and rotation at 1:1 scale.

The remaining 18 positions use 13 [local models](step/components).

| Positions | Why the local geometry matters |
| --- | --- |
| U1000, U3000 | The RK3528A and LPDDR4X need the 401- and 200-land BGA patterns and their respective body outlines. |
| LAN1, USB2 | The short Ethernet and USB-A shells have specific overhangs, mounting tabs and contact rows. |
| USB-C1 | The GCT USB4105 model has similar locating pins, but its 1.10 and 0.80 mm shell tabs exceed the modelled 0.77 and 0.40 mm slots. |
| CON26, CON27 | The two eMMC sockets use 34 and 30 contacts at 0.4 mm pitch with a low mating height. |
| CON5, G1 | The rear M.2 Key E socket and standoff set the card plane and underside clearance. |
| CON29, MICROSD1 | The 30-pin Hirose FH12 is 19.1 mm wide against 16.56 mm here. The Hirose DM3 sockets have different shell and contact positions from the A102. |
| K1–K3 | The three side switches need the actuator position at the board edge and the seven-land pattern. |
| T1–T4 | Each six-land Ethernet transformer occupies about 3.2 × 3.3 mm. The library's HALO transformer spans 10.92 × 14.22 mm. |

## Body detail and markings

The [front][front] and [rear][rear] photographs guide the blue mask and
white lettering. The [2407 DXF][dxf] supplies the text, leader lines and
polarity marks. Both faces use editable KiCad text. The model approximates
the typeface, ink thickness and edges of the eMMC and M.2 outlines.
The reverse artwork reads from the card side.

The local models include USB spring tabs and shield openings, an RJ45
latch window, a stamped microSD cover, eMMC side contacts and the FPC
latch and contact comb. The switches have separate plungers, covers and
retainers. Filter terminals follow the six local lands. The BGA covers
and M.2 standoff have finished edges. Internal contact shapes, colours
and button travel are estimates. Use the mechanical datums above for fit.

## Editing and export

Keep the directory structure intact. Enable **Use board stackup colors** in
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
3. Run `python3 check_cad.py --rebuild-compact` to refresh the compact STEP.
   The script adjusts the dielectric, model offsets and plated drill sizes
   in a temporary board copy. It accounts for 0.025 mm of plating on
   each wall and keeps the original unplated drill sizes.
4. Run `python3 check_cad.py` to verify the stored files. The checker runs
   DRC and checks mounting centres, connector origins, TP1, the 33 capacitor
   pairs, model references, white ink, mirrored labels, the KiCad STEP digest,
   module colours, solid counts and compact placements.
5. Run [CheckFit.FCMacro](freecad/CheckFit.FCMacro) to verify the compact
   assembly bounds, mounting bores and component intersections in FreeCAD.
   Both exports use [step_values.py](step_values.py) to share repeated
   numeric values without rounding them.

On 2026-12-29 UTC KiCad reported zero DRC violations. FreeCAD read back
3,045 closed solids in the full model. All 1,027 component solids matched
the compact assembly by face count, bounds, centroid, surface area and volume.
The compact check found no component intersections above 0.00001 mm³.
All four mounting bores in both versions cleared a 1.599 mm radius probe
and intercepted a 1.601 mm radius probe. These checks cover model geometry.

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
