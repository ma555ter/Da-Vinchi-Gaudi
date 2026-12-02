import math
import os
import cadquery as cq

INPUT_STEP = "mechanics/artifacts/gaudi_sphere_m504.step"
OUTPUT_DIR = "mechanics/artifacts/sliced_12_parts"

SCALE_FACTOR = 1.5
NUM_SECTORS = 6
OMEGA_SHIFT_DEG = 0.357143

PIN_HOLE_D = 3.15
PIN_HOLE_DEPTH = 8.5
MAGNET_HOLE_D = 6.2
MAGNET_HOLE_DEPTH = 3.2
RIM_MID_RADIUS = 231.0

os.makedirs(OUTPUT_DIR, exist_ok=True)

def make_wedge_cutter(angle_start_deg: float, sector_angle_deg: float, z_min: float, z_max: float, radius: float = 350.0) -> cq.Workplane:
    a1 = math.radians(angle_start_deg)
    a2 = math.radians(angle_start_deg + sector_angle_deg)
    a_mid = (a1 + a2) / 2.0
    p0 = (0.0, 0.0)
    p1 = (radius * math.cos(a1), radius * math.sin(a1))
    p_mid = (radius * math.cos(a_mid), radius * math.sin(a_mid))
    p2 = (radius * math.cos(a2), radius * math.sin(a2))
    return (
        cq.Workplane("XY")
        .workplane(offset=z_min)
        .moveTo(*p0)
        .lineTo(*p1)
        .threePointArc(p_mid, p2)
        .close()
        .extrude(z_max - z_min)
    )

def drill_joinery_holes(part: cq.Workplane, angle_start_deg: float, sector_angle_deg: float, is_upper: bool) -> cq.Workplane:
    z_sign = 1.0 if is_upper else -1.0
    for edge_angle in [angle_start_deg, angle_start_deg + sector_angle_deg]:
        theta = math.radians(edge_angle)
        nx, ny = -math.sin(theta), math.cos(theta)
        for lat_deg in [20.0, 50.0]:
            phi = math.radians(lat_deg * z_sign)
            px = RIM_MID_RADIUS * math.cos(phi) * math.cos(theta)
            py = RIM_MID_RADIUS * math.cos(phi) * math.sin(theta)
            pz = RIM_MID_RADIUS * math.sin(phi)
            dir_sign = 1.0 if edge_angle == angle_start_deg else -1.0
            pin_cyl = (
                cq.Workplane(
                    cq.Plane(
                        origin=(px, py, pz),
                        xDir=(math.cos(theta), math.sin(theta), 0),
                        normal=(nx * dir_sign, ny * dir_sign, 0),
                    )
                )
                .circle(PIN_HOLE_D / 2.0)
                .extrude(PIN_HOLE_DEPTH)
            )
            part = part.cut(pin_cyl)

    mid_theta = math.radians(angle_start_deg + sector_angle_deg / 2.0)
    mx = RIM_MID_RADIUS * math.cos(mid_theta)
    my = RIM_MID_RADIUS * math.sin(mid_theta)
    mag_cyl = (
        cq.Workplane(
            cq.Plane(
                origin=(mx, my, 0.0),
                xDir=(1, 0, 0),
                normal=(0, 0, z_sign),
            )
        )
        .circle(MAGNET_HOLE_D / 2.0)
        .extrude(MAGNET_HOLE_DEPTH)
    )
    return part.cut(mag_cyl)

def main():
    raw_shape = cq.importers.importStep(INPUT_STEP)
    scaled_solids = [s.scale(SCALE_FACTOR) for s in raw_shape.solids().vals()]
    sphere = cq.Workplane(obj=cq.Compound.makeCompound(scaled_solids))
    sector_angle = 360.0 / NUM_SECTORS

    for half_name, is_upper, z_bounds in [
        ("upper_clear", True, (0.0, 300.0)),
        ("lower_base", False, (-300.0, 0.0)),
    ]:
        for i in range(NUM_SECTORS):
            start_deg = OMEGA_SHIFT_DEG + i * sector_angle
            cutter = make_wedge_cutter(start_deg, sector_angle, z_bounds[0], z_bounds[1])
            segment = sphere.intersect(cutter)
            segment = drill_joinery_holes(segment, start_deg, sector_angle, is_upper)
            out_path = os.path.join(OUTPUT_DIR, f"gaudi_sphere_{half_name}_part_{i+1:02d}.step")
            cq.exporters.export(segment, out_path)

if __name__ == "__main__":
    main()
