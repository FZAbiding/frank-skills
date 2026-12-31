"""Write two synthetic plates with upstream OCCT and remeasure the imported STEP geometry."""

import json
from math import isclose
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

repo = Path(__file__).resolve().parents[1]
source = Path(subprocess.check_output([sys.executable, repo / "scripts/upstream.py", "frank-cad"],
                                      text=True).strip())


def measure(step):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(step)) == IFSelect_RetDone
    assert reader.TransferRoots() > 0
    shape = reader.OneShape()
    assert not shape.IsNull() and BRepCheck_Analyzer(shape).IsValid()
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    centers = set()
    while explorer.More():
        surface = BRepAdaptor_Surface(TopoDS.Face_s(explorer.Current()))
        if surface.GetType() == GeomAbs_Cylinder:
            cylinder = surface.Cylinder()
            assert isclose(cylinder.Radius(), 2.0, abs_tol=1e-6)
            assert isclose(abs(cylinder.Axis().Direction().Z()), 1, abs_tol=1e-6)
            assert abs(cylinder.Location().Y()) < 1e-6
            centers.add(cylinder.Location().X())
        explorer.Next()
    assert len(centers) == 2
    return max(centers) - min(centers)


with TemporaryDirectory(prefix="frank-plate-") as folder:
    for pitch in (30, 36):
        design = {"documentId": f"plate-{pitch}", "units": "mm", "features": [
            {"id": "plate", "type": "box", "parameters": {"length": 60, "width": 20, "height": 4}},
            {"id": "left", "type": "hole", "parameters": {"x": -pitch / 2, "radius": 2}},
            {"id": "right", "type": "hole", "parameters": {"x": pitch / 2, "radius": 2}}]}
        document = Path(folder) / "plate.cadstudio.json"
        document.write_text(json.dumps(design))
        response = json.loads(subprocess.check_output([
            sys.executable, source / "scripts/headless_cad_writer.py", "--input", document,
            "--out-dir", folder, "--formats", "step"], text=True, cwd=folder, timeout=200))
        assert response["status"] == "pass" and not response["missingFormats"], response
        step = next(Path(item["path"]) for item in response["artifacts"] if item["kind"] == "step")
        actual = measure(step)
        assert isclose(pitch, actual, abs_tol=1e-6)
        print(f"上游写入后回读 {step.name}，孔距 {actual:g} mm，直径 4 mm")
