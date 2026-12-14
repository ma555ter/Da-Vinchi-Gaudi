# Da Vinchi !i Gaudi

**Sublation of Mechanical Blueprint and Organic Geometry via the GAUDI Processor ($K^2 = \mathbb{M}^2 \# \mathbb{M}^2$).**

[![DOI](https://zenodo.org)](https://doi.org)

## Overview
The system bridges discrete mechanical ratios (`24/32`) and continuous organic progression (`21/24`) inside a boundaryless non-orientable manifold ($\partial K^2 = \emptyset$, $\chi(K^2) = 0$) over an $M_{504} = 504$ tick macrocycle.

* **Sublation Operator (`!i`):** Performs branchless complex conjugation and dual-cell exchange ($z_1 \leftrightarrow z_2^*$) with Fibonacci precession (`13`) at every 168-tick throat twist.
* **L1 Cache Line State (`gaudi_state64`):** Packs three complex rotors (`z1`, `z2`, `p13`), chirality bit, and throat countdown into a single 64-byte SIMD-aligned structure.

## Repository Structure
* `core/gaudi_x86_64.asm` — Branchless SSE3 assembly kernel (`OP_GAUDI_STEP`, `gaudi_step_504`)
* `viz/klein_sonification.py` — 3D Klein bottle immersion visualizer and stereo WAV synthesizer
* `project_db.json` — Parametric tree binding `504–3` fractal nodes to hardware registers and kinematics
* `mechanics/` & `catenary/` — Gear ratios (`24:21`) and catenary geometry models

## Quick Start
```bash
python3 viz/klein_sonification.py --no-gui
```

## License
MIT License — [euler-kernel.com](https://euler-kernel.com)
