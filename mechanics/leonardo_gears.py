#!/usr/bin/env python3
import math
def solve_gears(z1=21, z2=24):
    ratio = z2 / z1
    sync = math.lcm(z1, z2)
    macro = z1 * z2
    print(f"[DA VINCHI GEARS] z1={z1} / z2={z2} | Ratio={ratio:.6f} (8/7) | Sync G_168={sync} | Macro M_504={macro}")
if __name__ == "__main__":
    solve_gears()
