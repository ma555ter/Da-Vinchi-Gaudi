#!/usr/bin/env python3
import json, math

def solve_linear(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(i + 1, n):
            f = M[r][i] / M[i][i]
            for c in range(i, n + 1):
                M[r][c] -= f * M[i][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x

def run_gaudi_fea(db_path="project_db.json"):
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)
    sph = db["01_mechanics_and_geometry"]["spherical_internal_gear"]
    fea = db["03_fea_structural_analysis"]
    loads = fea["load_case"]
    m1, m2 = fea["materials"]["ring_40khn2ma"], fea["materials"]["satellite_brazh9_4"]

    r_sat_m = sph["satellite_pitch_radius_mm"] / 1000.0
    mod = (2.0 * sph["sphere_inner_radius_mm"]) / sph["equator_teeth_z_ring"]
    r_pin, r_sock = mod * 0.83, mod * 0.85
    f_tot = (loads["input_torque_nm"] / r_sat_m) * loads["dynamic_load_factor_kv"]
    n = loads["active_teeth_sharing_load"]

    k_nodes = [1.0 - 0.35 * (((i - (n - 1) / 2.0) / ((n - 1) / 2.0)) ** 2) for i in range(n)]
    K = [[0.0] * (n + 1) for _ in range(n + 1)]
    rhs = [0.0] * (n + 1)
    for i in range(n):
        K[i][i], K[i][n], K[n][i] = 1.0 / k_nodes[i], -1.0, 1.0
    rhs[n] = f_tot

    f_max = max(solve_linear(K, rhs)[:n])
    e_star = 1.0 / (((1.0 - m1["poisson_ratio"]**2) / (m1["elastic_modulus_gpa"]*1000)) + ((1.0 - m2["poisson_ratio"]**2) / (m2["elastic_modulus_gpa"]*1000)))
    r_star = 1.0 / ((1.0 / r_pin) - (1.0 / r_sock))
    sig_h = (1.0 / math.pi) * ((6.0 * f_max * (e_star**2)) / (r_star**2)) ** (1.0 / 3.0)
    sig_b = (f_max / (math.pi * (r_pin**2))) * 1.45

    sf_b, sf_c = m2["yield_strength_mpa"] / sig_b, m2["contact_endurance_mpa"] / sig_h
    status = "PASS" if min(sf_b, sf_c) >= fea["acceptance_criteria"]["min_safety_factor"] else "FAIL"
    print(f"[GAUDI FEA] Status={status} | MaxLoad={f_max:.1f}N | Root={sig_b:.1f}MPa | SF_bend={sf_b:.2f} | SF_contact={sf_c:.2f}")

if __name__ == "__main__":
    run_gaudi_fea()
