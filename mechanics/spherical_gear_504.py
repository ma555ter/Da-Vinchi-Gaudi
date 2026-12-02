#!/usr/bin/env python3
"""
GAUDI Spherical Gear & Separator Kinematics / CAD Generator
Synchronized with 64-byte gaudi_state (M504 = 21 * 24 = 3 * 168 = 7 * 72).
"""

import json
import math
from pathlib import Path


def load_project_db(db_path: str = "project_db.json") -> dict:
    with open(db_path, "r", encoding="utf-8") as f:
        return json.load(f)


def verify_gaudi_spherical_kinematics(db: dict) -> dict:
    inv = db["00_core_gaudi_isa"]["invariants"]
    sph = db["01_mechanics_and_geometry"]["spherical_internal_gear"]

    m504 = inv["M504_macro_cycle"]      # 504
    g168 = inv["G168_psl2_7"]           # 168
    k24 = inv["k24_legato"]             # 24
    k21 = inv["k21_staccato"]           # 21
    z7 = inv["Z7_orbit"]                # 7

    assert m504 == k21 * k24 == 3 * g168 == z7 * inv["omega_resets"], "M504 invariant mismatch"

    r_ring = sph["sphere_inner_radius_mm"]       # 150.0 мм
    orbit = sph["carrier_orbit_radius_mm"]       # 100.0 мм
    module = (2.0 * r_ring) / m504               # ~0.595238 мм

    r_socket = module * 0.85
    r_pin = module * 0.78
    nominal_clearance = r_socket - r_pin

    omega_resets_counted = 0
    for tick in range(1, m504 + 1):
        if tick % z7 == 0:
            omega_resets_counted += 1
        carrier_angle = (2.0 * math.pi * tick) / m504
        sat_spin_angle = carrier_angle * (1.0 - (m504 / g168))

    assert omega_resets_counted == inv["omega_resets"], "Omega reset count mismatch"
    assert math.isclose(carrier_angle, 2.0 * math.pi, rel_tol=1e-12)
    assert math.isclose(sat_spin_angle, -4.0 * math.pi, rel_tol=1e-12)

    return {
        "status": "PASS",
        "macro_cycle": m504,
        "gear_ratio": f"{m504}:{g168} (3:1)",
        "separator_sectors": k24,
        "omega_resets": omega_resets_counted,
        "module_mm": round(module, 6),
        "nominal_clearance_mm": round(nominal_clearance, 6),
        "orbit_radius_mm": orbit,
    }


def export_step_if_available(db: dict, out_dir: str = "mechanics/artifacts") -> None:
    try:
        import cadquery as cq
    except ImportError:
        return

    sph = db["01_mechanics_and_geometry"]["spherical_internal_gear"]
    r_in = sph["sphere_inner_radius_mm"]
    r_sat = sph["satellite_pitch_radius_mm"]
    z_ring = sph["equator_teeth_z_ring"]
    module = (2.0 * r_in) / z_ring

    Path(out_dir).mkdir(parents=True, exist_ok=True)

    z_cut = (r_in + 12.0) * math.sin(math.radians(75.0))
    shell = cq.Workplane("XY").sphere(r_in + 12.0).cut(cq.Workplane("XY").sphere(r_in))
    shell = shell.cut(cq.Workplane("XY").workplane(offset=z_cut).box(400, 400, 200, centered=(True, True, False)))
    shell = shell.cut(cq.Workplane("XY").workplane(offset=-z_cut).box(400, 400, 200, centered=(True, True, True)))

    sockets = [
        cq.Vector(r_in * math.cos(2 * math.pi * i / z_ring), r_in * math.sin(2 * math.pi * i / z_ring), 0.0)
        for i in range(z_ring)
    ]
    outer_ring = shell.cut(cq.Workplane("XY").pushPoints(sockets).sphere(module * 0.85))
    cq.exporters.export(outer_ring, f"{out_dir}/gaudi_sphere_m504.step")

    sat_body = cq.Workplane("XY").sphere(r_sat).union(cq.Workplane("XY").cylinder(r_sat * 2.6, 12.0))
    cq.exporters.export(sat_body, f"{out_dir}/gaudi_satellite_g168.step")

    cage = cq.Workplane("XY").sphere(r_in - 0.3).cut(cq.Workplane("XY").sphere(r_in - 5.3))
    cage_z = (r_in - 0.3) * math.sin(math.radians(32.0))
    cage = cage.cut(cq.Workplane("XY").workplane(offset=cage_z).box(400, 400, 200, centered=(True, True, False)))
    cage = cage.cut(cq.Workplane("XY").workplane(offset=-cage_z).box(400, 400, 200, centered=(True, True, True)))
    cq.exporters.export(cage, f"{out_dir}/gaudi_separator_k24.step")


if __name__ == "__main__":
    db_data = load_project_db()
    report = verify_gaudi_spherical_kinematics(db_data)
    print(f"[GAUDI SPHERICAL] Status={report['status']} | Ratio={report['gear_ratio']} | Separator={report['separator_sectors']} | Clearance={report['nominal_clearance_mm']}mm")
    export_step_if_available(db_data)
