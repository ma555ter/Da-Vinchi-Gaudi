#!/usr/bin/env python3
"""
Da Vinchi !i Gaudi — 3-DOF Spherical Internal Gear Kinematics & STL Generator
"""

import argparse
import math
import struct
from pathlib import Path
from typing import List, Tuple

import numpy as np

MECH_DIR = Path(__file__).resolve().parent
REPO_ROOT = MECH_DIR.parent
OUTPUT_DIR = MECH_DIR / "output"

class SphericalGearKinematics:
    def __init__(self, z_ring: int = 504, z1_teeth: int = 24, z2_teeth: int = 21, module_mm: float = 1.5):
        self.z_ring = z_ring
        self.z1 = z1_teeth
        self.z2 = z2_teeth
        self.m = module_mm

        self.throat_lcm = math.lcm(self.z1, self.z2)  # 168
        assert self.z_ring % self.throat_lcm == 0, "Ring gear must be an integer multiple of LCM(z1, z2) = 168"
        self.throat_divisions = self.z_ring // self.throat_lcm  # 3

        self.r_ring = 0.5 * self.m * self.z_ring      # 378.0 mm at m=1.5
        self.r_z1 = 0.5 * self.m * self.z1            # 18.0 mm
        self.r_z2 = 0.5 * self.m * self.z2            # 15.75 mm

        self.i_ring_z1 = self.z_ring / self.z1        # 21.0
        self.i_ring_z2 = self.z_ring / self.z2        # 24.0
        self.i_z1_z2 = self.z1 / self.z2              # 8 / 7

    def verify_meshing(self) -> dict:
        revs_z1_at_throat = self.throat_lcm / self.z1
        revs_z2_at_throat = self.throat_lcm / self.z2
        beat_delta = self.z1 - self.z2

        return {
            "z_ring": self.z_ring,
            "z1_davinci": self.z1,
            "z2_gaudi": self.z2,
            "throat_lcm": self.throat_lcm,
            "pitch_diameter_ring_mm": round(2.0 * self.r_ring, 3),
            "pitch_diameter_z1_mm": round(2.0 * self.r_z1, 3),
            "pitch_diameter_z2_mm": round(2.0 * self.r_z2, 3),
            "ratio_z1_z2": f"{self.z1}/{self.z2} (8:7)",
            "revs_per_168_throat": {"z1": revs_z1_at_throat, "z2": revs_z2_at_throat},
            "phase_slip_quantum": beat_delta,
        }

def generate_spherical_gear_triangles(
    z_teeth: int,
    module_mm: float,
    sphere_radius_mm: float,
    face_width_deg: float = 12.0,
    internal: bool = False,
    sector_fraction: float = 1.0,
) -> np.ndarray:
    n_teeth_gen = max(1, int(round(z_teeth * sector_fraction)))
    samples_per_tooth = 12
    n_theta = n_teeth_gen * samples_per_tooth

    theta_span = 2.0 * np.pi * (n_teeth_gen / z_teeth)
    theta = np.linspace(0.0, theta_span, n_theta, endpoint=False)

    tooth_phase = z_teeth * theta
    addendum = 0.85 * module_mm
    profile = np.tanh(2.2 * np.sin(tooth_phase)) * addendum
    sign = -1.0 if internal else 1.0

    r_pitch = 0.5 * module_mm * z_teeth
    r_profile = r_pitch + sign * profile

    half_lat = np.deg2rad(face_width_deg * 0.5)
    lat_steps = 5
    lats = np.linspace(-half_lat, half_lat, lat_steps)
    r_back = r_pitch + (-sign) * (2.2 * module_mm)

    triangles: List[Tuple[np.ndarray, np.ndarray, np.ndarray]] = []

    def polar_sphere_pt(r_cyl: np.ndarray, ang: np.ndarray, lat: float) -> np.ndarray:
        scale = np.cos(lat)
        x = r_cyl * scale * np.cos(ang)
        y = r_cyl * scale * np.sin(ang)
        z = sphere_radius_mm * np.sin(lat)
        return np.stack([x, y, np.full_like(x, z)], axis=-1)

    for j in range(lat_steps - 1):
        p00 = polar_sphere_pt(r_profile, theta, lats[j])
        p10 = np.roll(p00, -1, axis=0)
        p01 = polar_sphere_pt(r_profile, theta, lats[j + 1])
        p11 = np.roll(p01, -1, axis=0)

        limit = n_theta if sector_fraction >= 1.0 else n_theta - 1
        for i in range(limit):
            if internal:
                triangles.append((p00[i], p01[i], p11[i]))
                triangles.append((p00[i], p11[i], p10[i]))
            else:
                triangles.append((p00[i], p11[i], p01[i]))
                triangles.append((p00[i], p10[i], p11[i]))

    b_bot = polar_sphere_pt(np.full_like(theta, r_back), theta, lats[0])
    b_top = polar_sphere_pt(np.full_like(theta, r_back), theta, lats[-1])
    t_bot = polar_sphere_pt(r_profile, theta, lats[0])
    t_top = polar_sphere_pt(r_profile, theta, lats[-1])

    limit = n_theta if sector_fraction >= 1.0 else n_theta - 1
    for i in range(limit):
        i_next = (i + 1) % n_theta
        triangles.append((t_top[i], b_top[i], b_top[i_next]))
        triangles.append((t_top[i], b_top[i_next], t_top[i_next]))
        triangles.append((t_bot[i], b_bot[i_next], b_bot[i]))
        triangles.append((t_bot[i], t_bot[i_next], b_bot[i_next]))
        triangles.append((b_bot[i], b_top[i_next], b_top[i]))
        triangles.append((b_bot[i], b_bot[i_next], b_top[i_next]))

    if sector_fraction < 1.0:
        for idx in (0, n_theta - 1):
            triangles.append((t_bot[idx], t_top[idx], b_top[idx]))
            triangles.append((t_bot[idx], b_top[idx], b_bot[idx]))

    return np.array(triangles, dtype=np.float32)

def write_binary_stl(filepath: Path, triangles: np.ndarray, header_text: str = "GAUDI M504 Spherical Gear") -> None:
    filepath.parent.mkdir(parents=True, exist_ok=True)
    n_tris = len(triangles)
    header = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\0")

    v0 = triangles[:, 0, :]
    v1 = triangles[:, 1, :]
    v2 = triangles[:, 2, :]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, norms, out=np.zeros_like(normals), where=norms > 1e-12)

    with open(filepath, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", n_tris))
        for i in range(n_tris):
            f.write(struct.pack("<3f", *normals[i]))
            f.write(struct.pack("<3f", *v0[i]))
            f.write(struct.pack("<3f", *v1[i]))
            f.write(struct.pack("<3f", *v2[i]))
            f.write(struct.pack("<H", 0))

def main() -> None:
    parser = argparse.ArgumentParser(description="GAUDI 3-DOF Spherical Gear Train (504:168:24:21) Generator")
    parser.add_argument("--module", type=float, default=1.5, help="Gear module in mm (default: 1.5x prototype scale)")
    parser.add_argument("--sector", type=int, default=12, help="Ring sector division (12 -> 42-tooth printable arc)")
    parser.add_argument("--no-stl", action="store_true", help="Run kinematic verification only")
    args = parser.parse_args()

    kin = SphericalGearKinematics(z_ring=504, z1_teeth=24, z2_teeth=21, module_mm=args.module)
    report = kin.verify_meshing()

    print("[MECHANICS] 3-DOF Spherical Gear Train (504 : 168 : 24 : 21)")
    for k, v in report.items():
        print(f"            {k}: {v}")

    if args.no_stl:
        return

    sec_frac = 1.0 / max(1, args.sector)
    ring_tris = generate_spherical_gear_triangles(
        z_teeth=504, module_mm=args.module, sphere_radius_mm=kin.r_ring,
        face_width_deg=12.0, internal=True, sector_fraction=sec_frac
    )
    z1_tris = generate_spherical_gear_triangles(
        z_teeth=24, module_mm=args.module, sphere_radius_mm=kin.r_ring,
        face_width_deg=12.0, internal=False, sector_fraction=1.0
    )
    z2_tris = generate_spherical_gear_triangles(
        z_teeth=21, module_mm=args.module, sphere_radius_mm=kin.r_ring,
        face_width_deg=12.0, internal=False, sector_fraction=1.0
    )

    ring_path = OUTPUT_DIR / f"m504_internal_ring_1_{args.sector}.stl"
    z1_path = OUTPUT_DIR / "planet_24_davinci.stl"
    z2_path = OUTPUT_DIR / "planet_21_gaudi.stl"

    write_binary_stl(ring_path, ring_tris, f"GAUDI M504 Internal Ring (1/{args.sector} sector)")
    write_binary_stl(z1_path, z1_tris, "GAUDI Planet z1 (24 teeth - Da Vinci)")
    write_binary_stl(z2_path, z2_tris, "GAUDI Planet z2 (21 teeth - Gaudi)")

    print(f"[STL]       Saved: {ring_path.relative_to(REPO_ROOT)} ({len(ring_tris)} triangles)")
    print(f"[STL]       Saved: {z1_path.relative_to(REPO_ROOT)} ({len(z1_tris)} triangles)")
    print(f"[STL]       Saved: {z2_path.relative_to(REPO_ROOT)} ({len(z2_tris)} triangles)")

if __name__ == "__main__":
    main()
