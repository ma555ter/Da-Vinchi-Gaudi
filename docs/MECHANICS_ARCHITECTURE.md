# Unified Mechanics & Kinematics Architecture (`Da-Vinchi-Gaudi`)

## 1. Kinematic Transmission Chain ($M_{504} = 504$)
The mechanical system operates as a closed 3-DOF spherical planetary transformer synchronized with the 64-byte `gaudi_state` cache line (`core/gaudi_x86_64.asm`):

| Stage / Module | Invariant | Mechanical Function |
| :--- | :--- | :--- |
| **1. Impulse Generator** (`core/gaudi_x86_64.asm`) | $\mathbb{Z}_7$ Orbit ($j=0\dots 6$) | Branchless escapement mechanism (`!i`); every 7 ticks triggers $\Omega = 0/0$ phase reset (`T-SHIFT`), eliminating dead-center locking. |
| **2. Whole-Tone Train** (`mechanics/leonardo_gears.py`) | $z_1=21, z_2=24$ ($i=8/7$) | Bridges discrete *Staccato* impulses (21) with continuous *Legato* rotation (24), synchronizing at $G_{168} = 168$ and closing at $M_{504} = 504$. |
| **3. 3-DOF Spherical Reducer** (`mechanics/spherical_gear_504.py`) | $504 : 168 : 24$ (Ratio $3:1$) | A 168-tooth satellite ($R = 50\text{ mm}$) orbits inside a 504-tooth spherical ring ($R = 150\text{ mm}$), guided by a 24-sector carrier ($K_{24}$) up to $18^\circ$ axial tilt. |
| **4. Catenary Load Profile** (`catenary/arch_solver.py`) | $y = a \cosh(x/a)$ | Barrel curvature of meridional splines and housing converts lateral thrust into pure compression without bending moments. |
| **5. Vortex Lubrication** (`vortex/spiral_flow.py`) | $72 \times \varphi$ turns ($7 \times 72 = 504$) | Helical hydrodynamic film inside the $0.012\text{ mm}$ conformal clearance; net circulation closes to zero every 504 ticks. |

## 2. Structural FEA & Contact Verification (`mechanics/fea_stress_solver.py`)
- **Rated Torque & Tilt:** $T = 18\text{ N}\cdot\text{m}$ at $\beta = 12^\circ$ misalignment across $K_{21} = 21$ active load-sharing teeth.
- **Material & Conformal Geometry:** Case-hardened `40KhN2MA` steel ($r_{\text{pin}} = 0.83m$ in $r_{\text{socket}} = 0.85m$, module $m \approx 0.595\text{ mm}$).
- **Verified Safety Factors:** Peak tooth load $F_{\max} = 22.6\text{ N}$, root stress $\sigma_F = 42.8\text{ MPa}$ ($\text{SF}_{\text{bend}} = 25.25$), Hertz contact safety factor $\text{SF}_{\text{contact}} = 2.65$ (`PASS`).
