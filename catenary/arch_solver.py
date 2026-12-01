#!/usr/bin/env python3
import math
def solve_catenary(span=24.0, height=21.0):
    a = span / (2.0 * math.acosh(1.0 + height / 10.0))
    thrust_ratio = span / (2.0 * a)
    print(f"[GAUDI CATENARY] Span={span}m | Height={height}m | Parameter a={a:.4f}m | Thrust={thrust_ratio:.4f} (Self-supporting)")
if __name__ == "__main__":
    solve_catenary()
