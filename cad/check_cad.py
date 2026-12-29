"""Check the NanoPi Zero2 2407 project with the installed KiCad 10 libraries."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from step_values import compact_step


ROOT = Path(__file__).resolve().parent
BOARD = ROOT / "kicad" / "NanoPi_Zero2_2407.kicad_pcb"
COMPACT = ROOT / "step" / "NanoPi_Zero2_2407_Compact.step"
STOCK = "${KICAD10_3DMODEL_DIR}/"
LOCAL = "${KIPRJMOD}/../step/components/"
MODEL = re.compile(r'\(model\s+"([^"]+)"')
TEST_POINT = "TestPoint:TestPoint_Pad_D1.0mm"
# Footprint origins in mm from the lower left, viewed from the processor side.
DATUMS = {
    "H1": ("F", 42.025, 42.025), "H2": ("F", 3.025, 42.025),
    "H3": ("F", 3.025, 3.025), "H4": ("F", 42.025, 3.025),
    "TP1": ("F", 27.435, 10.058), "CON28": ("F", 33.125, 41.825),
    "CON29": ("B", 23.500, 2.350), "CON5": ("B", 17.325, 11.625),
    "G1": ("B", 17.326, 41.453), "MICROSD1": ("B", 37.975, 30.325),
    "USB2": ("F", 5.122, 13.225), "USB-C1": ("F", 42.669, 32.225),
    "LAN1": ("F", 40.005, 14.225),
}
# Substrate, pad and barrel solids, mask, legend, front and rear components.
SOLIDS = 1 + 1800 + 2 + 215 + 554 + 473


def check_artwork(source):
    """Check white inks, visible labels and the orientation of the reverse side."""
    expected = {
        "F": (19, {"NanoPi", "Zero2", "2407", "USB2.0", "RTC", "eMMC", "U3803"}),
        "B": (22, {"NanoPi", "Zero2", "2407", "microSD", "M.2 KEY-E 2230", "GPIO"}),
    }
    texts = re.findall(r'\(gr_text\s+"([^"]+)"([^"]*?\(layer "([FB])\.SilkS"\).*?)\n\t\)',
                       source, re.S)
    for side, (count, labels) in expected.items():
        if not re.search(rf'\(layer "{side}\.SilkS"\s+\(type "[^"]+"\)\s+\(color "White"\)', source):
            raise ValueError(f"Check the {side} silkscreen colour.")
        found = [name for name, body, layer in texts if layer == side]
        if len(found) != count or not labels.issubset(found):
            raise ValueError(f"Check the {side} silkscreen labels.")
    for name, body, side in texts:
        if ("(justify mirror)" in body) != (side == "B"):
            raise ValueError(f"Check the orientation of {name}.")


def board_models():
    """Check all footprint identifiers and their embedded model paths."""
    source = BOARD.read_text(encoding="utf-8")
    check_artwork(source)
    library = {"Zero2:" + path.stem: MODEL.findall(path.read_text(encoding="utf-8"))
               for path in (BOARD.parent / "Zero2.pretty").glob("*.kicad_mod")}
    library[TEST_POINT] = []
    fields = re.split(r'\(footprint\s+"([^"]+)"', source)[1:]
    if len(fields) != 2 * 384 or set(fields[::2]) != set(library):
        raise ValueError("Check the 2407 placements and footprint libraries.")
    if "(grid_origin 125 125)" not in source or "(thickness 1.2)" not in source:
        raise ValueError("Check board thickness and STEP grid origin.")
    models, seen = {}, set()
    curved_pairs = 0
    for name, body in zip(fields[::2], fields[1::2]):
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', body)[1]
        if ref in seen:
            raise ValueError(f"Duplicate reference {ref}")
        seen.add(ref)
        if ref in DATUMS:
            side = re.search(r'\(layer "([FB])\.Cu"\)', body)[1]
            at = re.search(r"\(at ([^)]*)\)", body)[1].split()
            x, y = map(float, at[:2])
            if len(at) != 2 or (side, round(x - 125, 6), round(125 - y, 6)) != DATUMS[ref]:
                raise ValueError(f"Check the 2407 drawing position of {ref}.")
        paths = MODEL.findall(body)
        if (ref == "TP1") != (name == TEST_POINT):
            raise ValueError(f"Only TP1 should use {TEST_POINT}.")
        if ref == "TP1" and not re.search(
                r'\(pad "1" smd circle\s+\(at 0 0\)\s+\(size 1 1\)\s+\(layers "F.Cu" "F.Mask"\)', body):
            raise ValueError("TP1 requires an exposed 1 mm front pad.")
        if name == "Zero2:MLCC_0201_P0_495":
            curved_pairs += 1
            offsets = re.findall(r'\(pad "\d" smd rect\s+\(at ([-\d.]+) 0\b', body)
            if sorted(offsets) != ["-0.2473", "0.2473"] or body.count("(size 0.294 0.3)") != 2:
                raise ValueError(f"Check the curved DXF pad extents at {ref}.")
        if ref in {"H1", "H2", "H3", "H4"} and (
                name != "Zero2:Mount_D3.2" or "(drill 3.25)" not in body):
            raise ValueError(f"Check the mounting bore at {ref}.")
        if paths != library[name]:
            raise ValueError(f"{ref} disagrees with {name}")
        if ref in {"H1", "H2", "H3", "H4", "TP1"} and not paths:
            continue
        if len(paths) != 1 or not paths[0].startswith((STOCK, LOCAL)):
            raise ValueError(f"Check the model for {ref}")
        models[ref] = paths[0]

    if not DATUMS.keys() <= seen:
        raise ValueError(f"Missing 2407 references {sorted(DATUMS.keys() - seen)}")
    if curved_pairs != 33:
        raise ValueError("Expected 33 small-pitch 0201 capacitor pairs.")
    stock = [p for p in models.values() if p.startswith(STOCK)]
    local = {p[len(LOCAL):] for p in models.values() if p.startswith(LOCAL)}
    if (len(models), len(stock), len(set(stock)), len(local)) != (379, 361, 22, 13):
        raise ValueError("Check the stock and local model counts.")
    if local != {p.name for p in (ROOT / "step/components").glob("*.step")}:
        raise ValueError("Missing or unused STEP file in step/components.")
    return models


def check_components(path, models):
    """KiCad can export an assembly even when a model cannot be loaded."""
    step = path.read_text(encoding="utf-8")
    refs = Counter(re.findall(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\(\s*'\d+',\s*'([^']+)'", step))
    products = set(re.findall(r"PRODUCT\(\s*'([^']+)'", step))
    missing = {ref for ref, model in models.items()
               if refs[ref] != 1 or Path(model).stem not in products}
    if missing:
        raise ValueError(f"Missing STEP components in {path.name}: {sorted(missing)}")


def export_compact(work):
    """Use one board solid with all fitted models at the module's actual Z planes."""
    # The raw export omits the physical thickness of coatings. Put their
    # thickness into the dielectric of a temporary copy. KiCad 10 still
    # lifts each model by 0.050 mm. Leave the 0.015 mm legend allowance.
    source = BOARD.read_text(encoding="utf-8")
    for thickness, value, count in (("1.11", "1.2", 1), ("0.035", "0", 2), ("0.01", "0", 2)):
        field = f"(thickness {thickness})"
        if source.count(field) != count:
            raise ValueError("Check the two-layer mechanical stackup.")
        source = source.replace(field, f"(thickness {value})")

    # Without the pad layer KiCad cuts the drill diameters directly.
    # Account for the 25 um barrel on both walls of each plated hole.
    def finished_hole(match):
        prefix, oval, dims = match.groups()
        values = " ".join(f"{float(d) - 0.05:g}" for d in dims.split())
        return prefix + (oval or "") + values + ")"

    drill = (r'(\(pad "[^"]*" thru_hole \w+\s+\(at [^)]*\)\s+'
             r'\(size [^)]*\)\s+\(drill )(oval )?([\d. ]+)\)')
    source, holes = re.subn(drill, finished_hole, source)
    if holes != 39:
        raise ValueError("Check plated holes and slots in the compact STEP.")
    source, changed = re.subn(
        r"(\(offset\s+\(xyz [-.0-9]+ [-.0-9]+ )0\)", r"\g<1>-0.035)", source)
    if changed != 379:
        raise ValueError("Recheck model offsets before exporting the compact assembly.")
    board = work / BOARD.name
    board.write_text(source.replace(LOCAL, (ROOT / "step/components").as_posix() + "/"),
                     encoding="utf-8")
    probe = work / COMPACT.name
    probe.touch()
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--grid-origin", "--no-dnp",
                    "--no-extra-pad-thickness", "--force", "-o", probe, board], check=True)
    compact_step(probe)
    return probe


def component_placements(step, root, poses):
    """Follow OCCT placement relationships from each root occurrence to its model and frame."""
    def links(kind, pattern):
        return dict(re.findall(r"(#\d+)\s*=\s*" + kind + pattern, step))

    shapes = links("PRODUCT_DEFINITION_SHAPE", r"\('[^']*','[^']*',\s*(#\d+)\)")
    definitions = links("PRODUCT_DEFINITION", r"\('[^']*','[^']*',\s*(#\d+),")
    versions = links("PRODUCT_DEFINITION_FORMATION", r"\('[^']*','[^']*',\s*(#\d+)\)")
    products = links("PRODUCT", r"\(\s*'([^']*)'")
    usages = {key: (ref, product) for key, ref, product in re.findall(
        r"(#\d+)\s*=\s*NEXT_ASSEMBLY_USAGE_OCCURRENCE\('\d+',\s*'([^']+)',"
        r"\s*'[^']*',\s*#\d+,\s*(#\d+),", step)}
    transforms = {key: (source, target) for key, source, target in re.findall(
        r"(#\d+)\s*=\s*ITEM_DEFINED_TRANSFORMATION\('','',\s*(#\d+),\s*(#\d+)\)", step)}
    relations = links(r"\(\s*REPRESENTATION_RELATIONSHIP",
                      r"\('','',\s*#\d+,\s*" + root + r"\)\s*"
                      r"REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION\((#\d+)\)")
    result = {}
    for relation, shape in re.findall(
            r"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION\((#\d+),\s*(#\d+)\)", step):
        if relation not in relations:
            continue
        ref, product = usages[shapes[shape]]
        source, target = transforms[relations[relation]]
        if ref in result:
            raise ValueError(f"Duplicate root reference {ref}.")
        result[ref] = (products[versions[definitions[product]]], poses[source], poses[target])
    if len(result) != len(poses) - 1:
        raise ValueError("Missing or unexpected root component placements.")
    return result


def placements(path):
    """Read each KiCad root placement as an origin, Z axis and X reference direction."""
    step = path.read_text(encoding="utf-8")
    root, axes = re.search(r"(#\d+)\s*=\s*SHAPE_REPRESENTATION\('[^']*',\(([^)]+)\)", step).groups()
    ids = set(re.findall(r"#\d+", axes))
    # Resolve values rather than comparing exporter-specific entity numbers.
    layout = re.findall(
        r"(#\d+)\s*=\s*AXIS2_PLACEMENT_3D\('',\s*(#\d+),\s*(#\d+),\s*(#\d+)\)", step)
    frames = {key: (point, z_axis, x_axis) for key, point, z_axis, x_axis in layout if key in ids}
    if frames.keys() != ids:
        raise ValueError(f"Incomplete root placement in {path.name}.")
    needed = {key for frame in frames.values() for key in frame}
    records = re.findall(
        r"(#\d+)\s*=\s*(CARTESIAN_POINT|DIRECTION)\('',\s*\(([^)]*)\)\)", step)
    values = {(key, kind): tuple(map(float, s.split(",")))
              for key, kind, s in records if key in needed}
    poses = {key: (values[point, "CARTESIAN_POINT"], values[z_axis, "DIRECTION"],
                   values[x_axis, "DIRECTION"]) for key, (point, z_axis, x_axis) in frames.items()}
    if Counter(origin[2] for origin, _, _ in poses.values()) != {0: 2, 1.215: 153, -0.015: 226}:
        raise ValueError(f"Check the component planes in {path.name}.")
    if "OPEN_SHELL(" in step or step.count("ADVANCED_FACE(") != 7076:
        raise ValueError(f"Check the solid geometry in {path.name}.")
    return component_placements(step, root, poses)


def check_board(rebuild_compact):
    models = board_models()
    check_components(ROOT / "step/pcb.step", models)
    with TemporaryDirectory() as work:
        subprocess.run(["kicad-cli", "pcb", "drc", "--exit-code-violations",
                        "-o", Path(work) / "drc.txt", BOARD], check=True)
        probe = export_compact(Path(work))
        check_components(probe, models)
        current = placements(probe)
        if rebuild_compact:
            COMPACT.write_bytes(probe.read_bytes())
        check_components(COMPACT, models)
        if current != placements(COMPACT):
            raise ValueError("Rebuild the compact STEP after moving components.")


def check_snapshot():
    with ZipFile(ROOT / "freecad" / "PCB.FCStd") as archive:
        doc = ElementTree.fromstring(archive.read("Document.xml"))
    stored = doc.find(".//Object[@name='PCB']//Property[@name='SourceSHA256']/String")
    digest = sha256((ROOT / "step/pcb.step").read_bytes()).hexdigest()
    if stored is None or stored.get("value") != digest:
        raise ValueError("Run Rebuild.FCMacro and save the new document as PCB.FCStd.")

    module = (ROOT / "step" / "NanoPi_Zero2_2407.step").read_bytes()
    if module.count(b"MANIFOLD_SOLID_BREP(") != SOLIDS or b"OPEN_SHELL(" in module:
        raise ValueError("Check the exported module solids.")
    colours = {tuple(round(255 * float(v)) for v in group.split(b","))
               for group in re.findall(rb"COLOUR_RGB\('[^']*',([^)]+)\)", module)}
    if not {(7, 82, 139), (251, 251, 251), (235, 186, 74)} <= colours:
        raise ValueError("Check the mask, silkscreen and pad colours.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild-compact", action="store_true",
                        help="replace the compact STEP after checking the new export")
    check_board(parser.parse_args().rebuild_compact)
    check_snapshot()
    print("Zero2 DRC, 361 stock and 18 local placements, KiCad STEP digest, "
          f"colours and {SOLIDS} STEP solids and compact placements verified.")
