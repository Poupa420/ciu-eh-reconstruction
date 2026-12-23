"""Independent IFC check: FreeCAD (separate IFC importer) opens the IFC and saves views.
Run: freecad scripts/screenshot_ifc_freecad.py   (GUI; exits by itself)"""
import os, FreeCAD, FreeCADGui
from importers import importIFC
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
doc = FreeCAD.newDocument("ifccheck")
importIFC.insert(os.path.join(P, "ifc", "CIU_EH_Building.ifc"), doc.Name)  # classic importer: one object per IFC product
doc.recompute()
shapes = [o for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Volume > 1e-6]
bb = FreeCAD.BoundBox()
for o in shapes:
    bb.add(o.Shape.BoundBox)
with open(os.path.join(P, "renders", "screenshots", "freecad_ifc_check.txt"), "w") as f:
    f.write(f"objects={len(doc.Objects)} solids={len(shapes)}\nbbox_mm X {bb.XMin:.0f}..{bb.XMax:.0f} Y {bb.YMin:.0f}..{bb.YMax:.0f} Z {bb.ZMin:.0f}..{bb.ZMax:.0f}\n")
    from collections import Counter
    f.write(str(Counter(getattr(o, "IfcType", o.TypeId) for o in doc.Objects)) + "\n")
v = FreeCADGui.ActiveDocument.ActiveView
for name, fn in [("isometric", v.viewIsometric), ("top", v.viewTop), ("front", v.viewFront)]:
    fn(); v.fitAll()
    v.saveImage(os.path.join(P, "renders", "screenshots", f"freecad_ifc_{name}.png"), 1600, 1000, "White")
FreeCADGui.getMainWindow().close()
