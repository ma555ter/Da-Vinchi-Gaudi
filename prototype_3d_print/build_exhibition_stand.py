import math
import os
import cadquery as cq

OUTPUT_DIR = "mechanics/artifacts/exhibition_stand"
os.makedirs(OUTPUT_DIR, exist_ok=True)

SPHERE_OUTER_R = 237.0
CRADLE_LAT_DEG = 65.0
EQUATOR_HEIGHT = 245.0
TILT_ANGLE_DEG = 12.0

RING_INNER_R = SPHERE_OUTER_R * math.cos(math.radians(CRADLE_LAT_DEG)) + 0.4
RING_OUTER_R = RING_INNER_R + 22.0
RING_Z_HEIGHT = EQUATOR_HEIGHT - SPHERE_OUTER_R * math.sin(math.radians(CRADLE_LAT_DEG))

def build_sphere_cradle() -> cq.Workplane:
    cradle = cq.Workplane("XY").circle(RING_OUTER_R).circle(RING_INNER_R - 8.0).extrude(RING_Z_HEIGHT + 14.0)
    sphere_cutter = cq.Workplane("XY").workplane(offset=EQUATOR_HEIGHT).sphere(SPHERE_OUTER_R + 0.3)
    cradle = cradle.cut(sphere_cutter)

    for i in range(4):
        ang = math.radians(45.0 + i * 90.0)
        leg = cq.Workplane("XY").transformed(rotate=(0, 0, math.degrees(ang))).center(RING_OUTER_R + 28.0, 0).box(75.0, 26.0, 14.0)
foot_hole = cq.Workplane("XY").transformed(rotate=(0, 0, math.degrees(ang))).center(RING_OUTER_R + 52.0, 0).circle(3.25).extrude(14.0)
cradle = cradle.union(leg).cut(foot_hole)
flange = cq.Workplane("XY").center(RING_OUTER_R + 10.0, 0).box(32.0, 76.0, 24.0)
cradle = cradle.union(flange)
for y_off in [-24.0, 24.0]:
bolt_hole = cq.Workplane("YZ").workplane(offset=RING_OUTER_R - 10.0).center(y_off, 12.0).circle(2.6).extrude(45.0)
cradle = cradle.cut(bolt_hole)
return cradle
def build_drive_pedestal() -> cq.Workplane:
x_start = RING_OUTER_R + 26.0
x_bracket = SPHERE_OUTER_R + 35.0
span_x = x_bracket - x_start
base_plate = cq.Workplane("XY").center(x_start + span_x / 2.0, 0).box(span_x + 20.0, 86.0, 14.0)
mate_flange = cq.Workplane("XY").center(x_start + 8.0, 0).box(16.0, 76.0, 24.0)
column = (
cq.Workplane("XZ")
.moveTo(x_start + 12.0, 14.0)
.lineTo(x_bracket - 15.0, EQUATOR_HEIGHT - 25.0)
.lineTo(x_bracket + 12.0, EQUATOR_HEIGHT - 25.0)
.lineTo(x_start + 48.0, 14.0)
.close()
.extrude(28.0, both=True)
)
head_plane = cq.Plane(
origin=(x_bracket, 0, EQUATOR_HEIGHT - 15.0),
xDir=(0, 1, 0),
normal=(math.cos(math.radians(TILT_ANGLE_DEG)), 0, -math.sin(math.radians(TILT_ANGLE_DEG))),
)
mount_pad = cq.Workplane(head_plane).rect(60.0, 56.0).extrude(14.0)
pedestal = base_plate.union(mate_flange).union(column).union(mount_pad)
for y_off in [-24.0, 24.0]:
b_hole = cq.Workplane("YZ").workplane(offset=x_start - 2.0).center(y_off, 12.0).circle(2.6).extrude(25.0)
pedestal = pedestal.cut(b_hole)
for dx in [-18.0, 18.0]:
for dy in [-18.0, 18.0]:
m4_hole = cq.Workplane(head_plane).center(dx, dy).circle(2.1).extrude(14.0)
pedestal = pedestal.cut(m4_hole)
return pedestal
def main():
cq.exporters.export(build_sphere_cradle(), os.path.join(OUTPUT_DIR, "01_sphere_cradle_base.step"))
cq.exporters.export(build_drive_pedestal(), os.path.join(OUTPUT_DIR, "02_drive_pedestal_12deg.step"))
if name == "main":
main()
