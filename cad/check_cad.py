"""Check the NanoPi Zero2 2407 project with the installed KiCad 10 libraries."""

from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
BOARD = ROOT / "kicad" / "NanoPi_Zero2_2407.kicad_pcb"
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
SOLIDS = 1 + 1800 + 2 + 207 + 471 + 382


def board_models():
    """Check all footprint identifiers and their embedded model paths."""
    source = BOARD.read_text(encoding="utf-8")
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
    refs = set(re.findall(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\(\s*'\d+',\s*'([^']+)'", step))
    products = set(re.findall(r"PRODUCT\(\s*'([^']+)'", step))
    missing = {model for ref, model in models.items()
               if ref not in refs or Path(model).stem not in products}
    if missing:
        raise ValueError(f"Missing STEP components in {path.name}: {sorted(missing)}")


def check_board():
    models = board_models()
    check_components(ROOT / "step/pcb.step", models)
    with TemporaryDirectory() as work:
        subprocess.run(["kicad-cli", "pcb", "drc", "--exit-code-violations",
                        "-o", Path(work) / "drc.txt", BOARD], check=True)
        probe = Path(work) / "components.step"
        # KiCad on macOS reads the destination's file attributes before writing.
        probe.touch()
        subprocess.run(["kicad-cli", "pcb", "export", "step", "--no-board-body",
                        "--force", "-o", probe, BOARD], check=True)
        check_components(probe, models)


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
    check_board()
    check_snapshot()
    print("Zero2 DRC, 361 stock and 18 local placements, KiCad STEP digest, "
          f"colours and {SOLIDS} STEP solids verified.")
