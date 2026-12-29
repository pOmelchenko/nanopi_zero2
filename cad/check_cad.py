"""Check the self-contained NanoPi Zero2 2407 mechanical project."""

from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
BOARD = ROOT / "kicad" / "NanoPi_Zero2_2407.kicad_pcb"


def check_board():
    with TemporaryDirectory() as work:
        subprocess.run(["kicad-cli", "pcb", "drc", "--exit-code-violations",
                        "-o", Path(work) / "drc.txt", BOARD], check=True)

    source = BOARD.read_text(encoding="utf-8")
    footprints = re.findall(r'\(footprint "Zero2:([^"]+)"', source)
    models = re.findall(r'\(model "([^"]+)"', source)
    if len(footprints) != 384 or len(models) != 379:
        raise ValueError("Check the 2407 assembly, four mounting holes and TP1.")
    for name in set(footprints):
        if not (BOARD.parent / "Zero2.pretty" / (name + ".kicad_mod")).is_file():
            raise ValueError(f"Missing local footprint {name}")
    prefix = "${KIPRJMOD}/../step/components/"
    for path in set(models):
        if not path.startswith(prefix) or not (ROOT / "step/components" / path[len(prefix):]).is_file():
            raise ValueError(f"Missing or non-local model {path}")


def check_snapshot():
    with ZipFile(ROOT / "freecad" / "PCB.FCStd") as archive:
        doc = ElementTree.fromstring(archive.read("Document.xml"))
    stored = doc.find(".//Object[@name='PCB']//Property[@name='SourceSHA256']/String")
    digest = sha256((ROOT / "step/pcb.step").read_bytes()).hexdigest()
    if stored is None or stored.get("value") != digest:
        raise ValueError("Run Rebuild.FCMacro and save the new document as PCB.FCStd.")

    module = (ROOT / "step" / "NanoPi_Zero2_2407.step").read_bytes()
    # Substrate, pad and barrel solids, mask, legend, front and rear components.
    expected = 1 + 1800 + 2 + 206 + 818 + 817
    if module.count(b"MANIFOLD_SOLID_BREP(") != expected or b"OPEN_SHELL(" in module:
        raise ValueError("Check the exported module solids.")
    colours = {tuple(round(255 * float(v)) for v in group.split(b","))
               for group in re.findall(rb"COLOUR_RGB\('[^']*',([^)]+)\)", module)}
    if not {(7, 82, 139), (251, 251, 251), (235, 186, 74)} <= colours:
        raise ValueError("Check the mask, silkscreen and pad colours.")


if __name__ == "__main__":
    check_board()
    check_snapshot()
    print("Zero2 DRC, libraries, KiCad STEP digest, colours and 3644 STEP solids verified.")
