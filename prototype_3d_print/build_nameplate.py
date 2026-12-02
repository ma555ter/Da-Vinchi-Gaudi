import os
OUTPUT_DIR = "mechanics/artifacts/exhibition_stand"
os.makedirs(OUTPUT_DIR, exist_ok=True)
SVG_CONTENT = """






"""
def export_svg():
with open(os.path.join(OUTPUT_DIR, "gaudi_nameplate.svg"), "w", encoding="utf-8") as f:
f.write(SVG_CONTENT)
def export_3d_step():
import cadquery as cq
plate = cq.Workplane("XY").rect(160.0, 65.0).extrude(2.0).edges("|Z").fillet(3.0)
outer_rim = cq.Workplane("XY").workplane(offset=2.0).rect(156.0, 61.0).extrude(0.8).edges("|Z").fillet(2.0)
inner_cut = cq.Workplane("XY").workplane(offset=2.0).rect(153.0, 58.0).extrude(0.8).edges("|Z").fillet(1.5)
plate = plate.union(outer_rim.cut(inner_cut))
lines = [
("DA-VINCHI-GAUDI  •  M504 : G168", 5.8, 19.0, "bold"),
("WHOLE-TONE DRIVE 24:21 (8:7)  |  TILT 12°", 3.6, 8.0, "regular"),
("Z7 ORBIT  •  PSL(2,7)  •  72 OMEGA RESETS", 3.4, -2.0, "regular"),
("y = a·cosh(x/a)  |  CONFORMAL GEARING", 3.4, -11.0, "regular"),
("Sergey Loginov  •  DOI: 10.5281/zenodo.24723558", 2.8, -21.0, "regular"),
]
for text_str, f_size, y_pos, kind in lines:
txt = cq.Workplane("XY").workplane(offset=2.0).center(0, y_pos).text(text_str, fontsize=f_size, distance=0.8, kind=kind, halign="center", valign="center")
plate = plate.union(txt)
for sx in [-74.5, 74.5]:
for sy in [-27.0, 27.0]:
plate = plate.cut(cq.Workplane("XY").center(sx, sy).circle(1.35).extrude(3.0))
cq.exporters.export(plate, os.path.join(OUTPUT_DIR, "gaudi_nameplate_3d.step"))
if name == "main":
export_svg()
export_3d_step()
