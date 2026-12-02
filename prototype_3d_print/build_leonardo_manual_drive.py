import math
import os
import cadquery as cq

OUTPUT_DIR = "mechanics/artifacts/manual_drive_24_21"
os.makedirs(OUTPUT_DIR, exist_ok=True)

MODULE = 3.0
Z_LEGATO = 24
Z_STACCATO = 21
PRESSURE_ANGLE_DEG = 20.0
GEAR_THICKNESS = 14.0
BACKLASH_MM = 0.25
BEARING_OD = 22.15
BEARING_H = 7.0
SHAFT_D = 8.0
CRANK_RADIUS = 60.0
TILT_ANGLE_DEG = 12.0

def generate_involute_gear(z: int, module: float, thickness: float, backlash: float = 0.25) -> cq.Workplane:
    pitch_r = (module * z) / 2.0
    outer_r = pitch_r + module * 1.0
    root_r = pitch_r - module * 1.25
    base_r = pitch_r * math.cos(math.radians(PRESSURE_ANGLE_DEG))
    tooth_angle = (math.pi / z) - (backlash / pitch_r)
    inv_alpha = math.tan(math.radians(PRESSURE_ANGLE_DEG)) - math.radians(PRESSURE_ANGLE_DEG)
    half_angle_base = (tooth_angle / 2.0) + inv_alpha

    r_start = max(base_r, root_r)
    steps = 12
    right_flank, left_flank = [], []
    for i in range(steps + 1):
        r = r_start + (outer_r - r_start) * (i / steps)
        alpha = math.acos(min(1.0, base_r / r))
        inv = math.tan(alpha) - alpha
        theta = half_angle_base - inv
        right_flank.append((r * math.cos(theta), r * math.sin(theta)))
        left_flank.append((r * math.cos(-theta), r * math.sin(-theta)))
    left_flank.reverse()

    all_pts = []
    step_angle = 2.0 * math.pi / z
    for k in range(z):
        rot = k * step_angle
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        rot_prev = (k - 0.5) * step_angle
        all_pts.append((root_r * math.cos(rot_prev), root_r * math.sin(rot_prev)))
        for x, y in left_flank + right_flank:
            all_pts.append((x * cos_r - y * sin_r, x * sin_r + y * cos_r))

    gear = cq.Workplane("XY").polyline(all_pts).close().extrude(thickness)
    return gear.edges("|Z").fillet(0.3)

def build_legato_wheel_24() -> cq.Workplane:
    gear = generate_involute_gear(Z_LEGATO, MODULE, GEAR_THICKNESS, BACKLASH_MM)
    for i in range(6):
        ang = math.radians(i * 60.0)
        hole = cq.Workplane("XY").center(20.5 * math.cos(ang), 20.5 * math.sin(ang)).circle(5.5).extrude(GEAR_THICKNESS)
        gear = gear.cut(hole)

    shaft_hole = cq.Workplane("XY").circle((SHAFT_D + 0.5) / 2.0).extrude(GEAR_THICKNESS)
    bearing_pocket = cq.Workplane("XY").workplane(offset=GEAR_THICKNESS - BEARING_H).circle(BEARING_OD / 2.0).extrude(BEARING_H)
    gear = gear.cut(shaft_hole).cut(bearing_pocket)

    arm = (
        cq.Workplane("XY")
        .workplane(offset=GEAR_THICKNESS)
        .moveTo(0, -7.0)
        .lineTo(CRANK_RADIUS, -5.0)
        .threePointArc((CRANK_RADIUS + 5.0, 0), (CRANK_RADIUS, 5.0))
        .lineTo(0, 7.0)
        .close()
        .extrude(6.0)
    )
    arm_cut = cq.Workplane("XY").workplane(offset=GEAR_THICKNESS).circle(13.0).extrude(6.0)
    arm = arm.cut(arm_cut)
    handle_hole = cq.Workplane("XY").workplane(offset=GEAR_THICKNESS).center(CRANK_RADIUS, 0).circle(3.1).extrude(6.0)
    return gear.union(arm).cut(handle_hole)

def build_staccato_gear_21() -> cq.Workplane:
    gear = generate_involute_gear(Z_STACCATO, MODULE, GEAR_THICKNESS, BACKLASH_MM)
    for j in range(7):
        ang = math.radians(j * (360.0 / 7.0))
        mark = cq.Workplane("XY").center(19.0 * math.cos(ang), 19.0 * math.sin(ang)).circle(1.75).extrude(GEAR_THICKNESS)
        gear = gear.cut(mark)
    shaft_hole = cq.Workplane("XY").circle((SHAFT_D + 0.5) / 2.0).extrude(GEAR_THICKNESS)
    bearing_pocket = cq.Workplane("XY").workplane(offset=GEAR_THICKNESS - BEARING_H).circle(BEARING_OD / 2.0).extrude(BEARING_H)
    return gear.cut(shaft_hole).cut(bearing_pocket)

def build_handle_knob() -> cq.Workplane:
    knob = cq.Workplane("XY").circle(6.5).extrude(28.0).faces(">Z").workplane().circle(10.0).extrude(8.0).edges(">Z").fillet(3.0)
    bore = cq.Workplane("XY").circle(3.2).extrude(36.0)
    return knob.cut(bore)

def build_angled_bracket() -> cq.Workplane:
    center_dist = MODULE * (Z_LEGATO + Z_STACCATO) / 2.0
    plate = (
        cq.Workplane("XY")
        .moveTo(0, -18.0)
        .lineTo(center_dist, -16.0)
        .threePointArc((center_dist + 16.0, 0), (center_dist, 16.0))
        .lineTo(0, 18.0)
        .threePointArc((-18.0, 0), (0, -18.0))
        .close()
        .extrude(10.0)
    )
    foot = (
        cq.Workplane(
            cq.Plane(
                origin=(-18.0, 0, -15.0),
                xDir=(0, 1, 0),
                normal=(math.cos(math.radians(TILT_ANGLE_DEG)), 0, -math.sin(math.radians(TILT_ANGLE_DEG))),
            )
        )
        .rect(50.0, 40.0)
        .extrude(10.0)
    )
    bracket = plate.union(foot)
    hole1 = cq.Workplane("XY").center(0, 0).circle(4.05).extrude(10.0)
    hole2 = cq.Workplane("XY").center(center_dist, 0).circle(4.05).extrude(10.0)
    return bracket.cut(hole1).cut(hole2)

def main():
    cq.exporters.export(build_legato_wheel_24(), os.path.join(OUTPUT_DIR, "01_legato_wheel_z24.step"))
    cq.exporters.export(build_staccato_gear_21(), os.path.join(OUTPUT_DIR, "02_staccato_gear_z21.step"))
    cq.exporters.export(build_handle_knob(), os.path.join(OUTPUT_DIR, "03_handle_knob.step"))
    cq.exporters.export(build_angled_bracket(), os.path.join(OUTPUT_DIR, "04_bracket_67_5mm_12deg.step"))

if __name__ == "__main__":
    main()
