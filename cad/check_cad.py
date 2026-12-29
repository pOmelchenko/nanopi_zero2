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
# Substrate, pad and barrel solids, mask, legend, front and rear components.
SOLIDS = 1 + 1800 + 2 + 206 + 471 + 382


def board_models():
    """Compare embedded model paths with the local land pattern library."""
    source = BOARD.read_text(encoding="utf-8")
    library = {path.stem: MODEL.findall(path.read_text(encoding="utf-8"))
               for path in (BOARD.parent / "Zero2.pretty").glob("*.kicad_mod")}
    fields = re.split(r'\(footprint\s+"Zero2:([^"]+)"', source)[1:]
    if len(fields) != 2 * 384 or set(fields[::2]) != set(library):
        raise ValueError("Check the 2407 placements and Zero2.pretty footprints.")
    models = {}
    for name, body in zip(fields[::2], fields[1::2]):
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', body)[1]
        paths = MODEL.findall(body)
        if paths != library[name]:
            raise ValueError(f"{ref} disagrees with Zero2:{name}")
        if ref in {"H1", "H2", "H3", "H4", "TP1"} and not paths:
            continue
        if len(paths) != 1 or ref in models or not paths[0].startswith((STOCK, LOCAL)):
            raise ValueError(f"Check the model for {ref}")
        models[ref] = paths[0]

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
