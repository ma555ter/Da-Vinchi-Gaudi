#!/usr/bin/env python3
"""
Da Vinchi !i Gaudi — Inverted Catenary Vault & Klein Equator Solver
===================================================================
Models Gaudí's funicular catenary arches y(x) = H - a * (cosh(x / a) - 1)
bridging the continuous organic domain (21/24) with the discrete linear
pyramid slope of Gizah (24/32) across the 168 m reference module.
"""

import argparse
from pathlib import Path
from typing import Tuple

import matplotlib
import numpy as np

CAT_DIR = Path(__file__).resolve().parent
REPO_ROOT = CAT_DIR.parent
OUTPUT_DIR = CAT_DIR / "output"

class GaudiCatenaryDomain:
    def __init__(
        self,
        h_gaudi: float = 172.5,
        h_gizah: float = 146.6,
        h_ref_168: float = 168.0,
        x_cross: float = 33.88,
        y_cross: float = 103.49,
    ):
        self.h_gaudi = h_gaudi
        self.h_gizah = h_gizah
        self.h_ref = h_ref_168
        self.x_cross = x_cross
        self.y_cross = y_cross

        # Solve for exact catenary parameter `a` passing through (x_cross, y_cross)
        # H_gaudi - a * (cosh(x_cross / a) - 1) = y_cross
        def residual(a: float) -> float:
            return self.h_gaudi - a * (np.cosh(self.x_cross / a) - 1.0) - self.y_cross

        lo, hi = 1.0, 500.0
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if residual(lo) * residual(mid) <= 0.0:
                hi = mid
            else:
                lo = mid
        self.a_param = 0.5 * (lo + hi)

        # Half-span at ground level y = 0: cosh(x_base / a) = 1 + H_gaudi / a
        self.x_base_gaudi = float(self.a_param * np.arccosh(1.0 + self.h_gaudi / self.a_param))

        # Linear Gizah slope passing through apex (0, h_gizah) and (x_cross, y_cross)
        self.gizah_slope = (self.h_gizah - self.y_cross) / self.x_cross
        self.x_base_gizah = float(self.h_gizah / self.gizah_slope)

    def y_catenary(self, x: np.ndarray) -> np.ndarray:
        return self.h_gaudi - self.a_param * (np.cosh(x / self.a_param) - 1.0)

    def y_linear(self, x: np.ndarray) -> np.ndarray:
        return self.h_gizah - self.gizah_slope * np.abs(x)

    def arc_length(self, x_max: float) -> float:
        """Exact funicular arc length from apex (0) to x_max: s = a * sinh(x / a)."""
        return float(self.a_param * np.sinh(x_max / self.a_param))

    def klein_equator_coupling(self) -> dict:
        """Maps catenary tension states to the Klein bottle K^2 (u=252, v=84) equator."""
        s_cross = self.arc_length(self.x_cross)
        s_total = self.arc_length(self.x_base_gaudi)
        tension_ratio = s_cross / s_total

        return {
            "catenary_a_m": round(self.a_param, 4),
            "gaudi_apex_m": self.h_gaudi,
            "gizah_apex_m": self.h_gizah,
            "reference_module_m": self.h_ref,
            "intersection_pt_m": (self.x_cross, self.y_cross),
            "half_span_gaudi_m": round(self.x_base_gaudi, 3),
            "half_span_gizah_m": round(self.x_base_gizah, 3),
            "arc_length_to_cross_m": round(s_cross, 3),
            "arc_length_total_m": round(s_total, 3),
            "klein_equator_ratio": round(tension_ratio, 5),
        }

def render_catenary_plot(domain: GaudiCatenaryDomain, out_png: Path, show_gui: bool = True) -> None:
    if not show_gui:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    x_max = max(domain.x_base_gaudi, domain.x_base_gizah) * 1.05
    x = np.linspace(-x_max, x_max, 600)
    yg = np.maximum(0.0, domain.y_catenary(x))
    yz = np.maximum(0.0, domain.y_linear(x))

    fig = plt.figure(figsize=(12.5, 5.5), facecolor="#0d1117")

    # Panel 1: 2D Architectural Profile Sublation (Gaudi Catenary !i Gizah Linear)
    ax1 = fig.add_subplot(121, facecolor="#0d1117")
    ax1.plot(x, yg, color="#ff7b72", linewidth=2.2, label=f"Gaudí Catenary (H={domain.h_gaudi}m, a={domain.a_param:.2f}m)")
    ax1.plot(x, yz, color="#58a6ff", linewidth=1.8, linestyle="--", label=f"Gizah Linear (H={domain.h_gizah}m)")
    ax1.axhline(domain.h_ref, color="#3fb950", linestyle=":", linewidth=1.2, label="M168 Reference Module (168m)")

    # Mark Klein Equator equilibrium points (±33.88m, 103.49m)
    ax1.scatter(
        [-domain.x_cross, domain.x_cross], [domain.y_cross, domain.y_cross],
        color="#00ffcc", s=85, zorder=6, marker="D",
        label=f"Klein Equator (±{domain.x_cross}m, {domain.y_cross}m)"
    )
    ax1.set_title("Da Vinchi !i Gaudi — Funicular & Linear Profile Sublation", color="white", fontsize=10.5)
    ax1.set_xlabel("Half-Span x (m)", color="#8b949e")
    ax1.set_ylabel("Elevation y (m)", color="#8b949e")
    ax1.tick_params(colors="#8b949e")
    ax1.grid(color="#21262d", linestyle="-", linewidth=0.6)
    ax1.legend(loc="upper right", facecolor="#161b22", labelcolor="white", fontsize=7.5)

    # Panel 2: 3D 24-Ribbed Hyperbolic-Catenary Vault (24 : 21 discretization)
    ax2 = fig.add_subplot(122, projection="3d", facecolor="#0d1117")
    n_ribs = 24  # z1 digital grid
    angles = np.linspace(0.0, np.pi, n_ribs)
    r_vals = np.linspace(0.0, domain.x_base_gaudi, 80)
    z_arch = domain.y_catenary(r_vals)

    for idx, phi in enumerate(angles):
        xr = r_vals * np.cos(phi)
        yr = r_vals * np.sin(phi)
        color = "#00ffcc" if idx % 3 == 0 else "#a371f7"
        alpha = 0.85 if idx % 3 == 0 else 0.45
        ax2.plot(xr, yr, z_arch, color=color, linewidth=1.1, alpha=alpha)
        ax2.plot(-xr, -yr, z_arch, color=color, linewidth=1.1, alpha=alpha)

    # Highlight horizontal ring at Klein equator height y_cross = 103.49m
    ring_theta = np.linspace(0.0, 2.0 * np.pi, 200)
    ax2.plot(
        domain.x_cross * np.cos(ring_theta),
        domain.x_cross * np.sin(ring_theta),
        np.full_like(ring_theta, domain.y_cross),
        color="#ff7b72", linewidth=2.0, label="Tension Equator Ring (103.49m)"
    )
    ax2.set_title("24-Ribbed Catenary Vault (8×3 Triad Lattice)", color="white", fontsize=10.5)
    ax2.legend(loc="upper left", facecolor="#161b22", labelcolor="white", fontsize=7.5)
    ax2.axis("off")

    plt.tight_layout()
    plt.savefig(str(out_png), dpi=200, facecolor="#0d1117")
    if show_gui:
        plt.show()
    plt.close(fig)

def main() -> None:
    parser = argparse.ArgumentParser(description="GAUDI Catenary Arch & Klein Equator Solver")
    parser.add_argument("--no-gui", action="store_true", help="Disable matplotlib GUI window")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    domain = GaudiCatenaryDomain()
    metrics = domain.klein_equator_coupling()

    print("[CATENARY] Inverted Funicular Vault & Gizah Profile Sublation")
    for k, v in metrics.items():
        print(f"           {k}: {v}")

    png_path = OUTPUT_DIR / "gaudi_catenary_sublation.png"
    render_catenary_plot(domain, png_path, show_gui=not args.no_gui)
    print(f"[PNG]      Saved: {png_path.relative_to(REPO_ROOT)}")

if __name__ == "__main__":
    main()
