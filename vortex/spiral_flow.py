#!/usr/bin/env python3
import math
def run_vortex(ticks=504):
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    orbits = ticks // 7
    circulation = sum(math.sin(2.0 * math.pi * (t % 7) / 7.0) for t in range(ticks))
    print(f"[VORTEX !i FLOW] Ticks={ticks} | Z7 Orbits={orbits} | Phi={phi:.6f} | Net Circulation={circulation:.2e} (Zero-closure)")
if __name__ == "__main__":
    run_vortex()
