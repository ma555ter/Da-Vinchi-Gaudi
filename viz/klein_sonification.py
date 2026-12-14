#!/usr/bin/env python3
"""
Da Vinchi !i Gaudi — Klein Bottle Sonification & Phase Trajectory Visualizer
"""

import argparse
import ctypes
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Tuple

import matplotlib
import numpy as np
import wave

VIZ_DIR = Path(__file__).resolve().parent
REPO_ROOT = VIZ_DIR.parent
CORE_ASM_PATH = REPO_ROOT / "core" / "gaudi_x86_64.asm"
BUILD_DIR = REPO_ROOT / "build"
OUTPUT_DIR = VIZ_DIR / "output"


class GaudiState64(ctypes.Structure):
    _fields_ = [
        ("z1_re", ctypes.c_double),
        ("z1_im", ctypes.c_double),
        ("z2_re", ctypes.c_double),
        ("z2_im", ctypes.c_double),
        ("p13_re", ctypes.c_double),
        ("p13_im", ctypes.c_double),
        ("tick_chir", ctypes.c_uint64),
        ("throat_rem", ctypes.c_uint64),
    ]

    def reset(self) -> None:
        self.z1_re, self.z1_im = 1.0, 0.0
        self.z2_re, self.z2_im = 1.0, 0.0
        self.p13_re, self.p13_im = 1.0, 0.0
        self.tick_chir = 0
        self.throat_rem = 168

    @property
    def tick(self) -> int:
        return int(self.tick_chir & 0x7FFFFFFFFFFFFFFF)

    @property
    def chirality(self) -> int:
        return int((self.tick_chir >> 63) & 1)


def alloc_aligned_state() -> Tuple[GaudiState64, ctypes.Array]:
    raw_buf = ctypes.create_string_buffer(128)
    addr = ctypes.addressof(raw_buf)
    aligned_addr = (addr + 63) & ~63
    state = GaudiState64.from_address(aligned_addr)
    state.reset()
    return state, raw_buf


class GaudiEngine:
    def __init__(self, force_python: bool = False):
        self.backend_name = "Python/NumPy Reference Fallback"
        self._lib = None

        is_linux_x64 = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
        if not force_python and is_linux_x64 and shutil.which("nasm") and shutil.which("gcc") and CORE_ASM_PATH.exists():
            try:
                self._lib = self._compile_and_load()
                self.backend_name = "x86-64 NASM SIMD (SSE3 Branchless !i)"
            except Exception as exc:
                print(f"[WARN] Сборка NASM пропущена ({exc}), используется Python fallback.")

    def _compile_and_load(self) -> ctypes.CDLL:
        BUILD_DIR.mkdir(parents=True, exist_ok=True)
        obj_file = BUILD_DIR / "gaudi_x86_64.o"
        so_file = BUILD_DIR / "libgaudi.so"

        if not so_file.exists() or CORE_ASM_PATH.stat().st_mtime > so_file.stat().st_mtime:
            subprocess.run(["nasm", "-f", "elf64", str(CORE_ASM_PATH), "-o", str(obj_file)], check=True)
            subprocess.run(["gcc", "-shared", "-o", str(so_file), str(obj_file)], check=True)

        lib = ctypes.CDLL(str(so_file))
        lib.gaudi_step_504.argtypes = [ctypes.POINTER(GaudiState64), ctypes.c_uint64]
        lib.gaudi_step_504.restype = None
        return lib

    def step(self, state: GaudiState64, ticks: int = 1) -> None:
        if self._lib is not None:
            self._lib.gaudi_step_504(ctypes.byref(state), ticks)
            return

        w24 = np.exp(1j * 2.0 * np.pi / 24.0)
        w21 = np.exp(-1j * 2.0 * np.pi / 21.0)
        w13 = np.exp(1j * 2.0 * np.pi / (13.0 * 168.0))

        z1 = complex(state.z1_re, state.z1_im)
        z2 = complex(state.z2_re, state.z2_im)
        p13 = complex(state.p13_re, state.p13_im)
        tick = state.tick
        chir = state.chirality
        throat = state.throat_rem

        for _ in range(ticks):
            z1 *= w24
            z2 *= w21
            p13 *= w13
            throat -= 1
            if throat == 0:
                throat = 168
                z1 = z1 * p13
                z1, z2 = np.conj(z2), np.conj(z1)
                chir ^= 1
            tick = (tick + 1) % 504

        state.z1_re, state.z1_im = z1.real, z1.imag
        state.z2_re, state.z2_im = z2.real, z2.imag
        state.p13_re, state.p13_im = p13.real, p13.imag
        state.throat_rem = throat
        state.tick_chir = (chir << 63) | tick


def render_klein_wav(
    z1_hist: np.ndarray,
    z2_hist: np.ndarray,
    p13_hist: np.ndarray,
    chir_hist: np.ndarray,
    out_wav: Path,
    tick_dur: float = 0.065,
    sr: int = 44100,
) -> None:
    n_ticks = len(z1_hist)
    samples_per_tick = int(sr * tick_dur)
    total_samples = n_ticks * samples_per_tick

    left_ch = np.zeros(total_samples, dtype=np.float64)
    right_ch = np.zeros(total_samples, dtype=np.float64)

    t_local = np.linspace(0.0, tick_dur, samples_per_tick, endpoint=False)
    base_env = np.exp(-t_local * 14.0) * (1.0 - np.exp(-t_local * 400.0))

    f1_base = 240.0
    f2_base = 210.0

    for t in range(n_ticks):
        s0 = t * samples_per_tick
        s1 = s0 + samples_per_tick

        z1, z2, p13, chir = z1_hist[t], z2_hist[t], p13_hist[t], chir_hist[t]
        phi1, phi2, phi13 = np.angle(z1), np.angle(z2), np.angle(p13)

        amp1 = 0.22 + (0.25 if t % 8 == 0 else 0.0) + (0.20 if t % 6 == 0 else 0.0) + (0.25 if t % 24 == 0 else 0.0)
        fm1 = 1.5 * z1.imag * np.sin(2.0 * np.pi * (f1_base * 2.0) * t_local + phi1)
        sig1 = amp1 * base_env * np.sin(2.0 * np.pi * f1_base * t_local + phi1 + fm1)
        if t % 24 == 0:
            sig1 += 0.35 * np.exp(-t_local * 10.0) * np.sin(2.0 * np.pi * (f1_base * 0.5) * t_local)

        amp2 = 0.22 + (0.28 if t % 7 == 0 else (0.12 if t % 3 == 0 else 0.0)) + (0.28 if t % 21 == 0 else 0.0)
        fm2 = 1.5 * z2.imag * np.sin(2.0 * np.pi * (f2_base * 1.5) * t_local + phi2)
        sig2 = amp2 * base_env * np.sin(2.0 * np.pi * f2_base * t_local + phi2 + fm2)
        if t % 21 == 0:
            sig2 += 0.25 * np.exp(-t_local * 45.0) * np.sin(2.0 * np.pi * (f2_base * 5.0) * t_local)

        if (t + 1) % 168 == 0:
            sweep = np.linspace(420.0, 840.0, samples_per_tick)
            throat_wave = 0.55 * np.exp(-t_local * 6.0) * np.sin(2.0 * np.pi * sweep * t_local + phi13)
            sig1 += throat_wave
            sig2 -= throat_wave

        if chir == 0:
            left_ch[s0:s1], right_ch[s0:s1] = sig1, sig2
        else:
            left_ch[s0:s1], right_ch[s0:s1] = sig2, sig1

    stereo = np.vstack((left_ch, right_ch)).T
    peak = np.max(np.abs(stereo))
    if peak > 0:
        stereo = (stereo / peak) * 0.90

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.int16(stereo * 32767).tobytes())


def render_klein_plot(
    z1_hist: np.ndarray,
    z2_hist: np.ndarray,
    p13_hist: np.ndarray,
    out_png: Path,
    show_gui: bool = True,
) -> None:
    if not show_gui:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    n_steps = len(z1_hist)
    u = np.angle(z1_hist) + np.angle(p13_hist)
    v = np.angle(z2_hist)

    R = 2.5
    r_eff = R + np.cos(u / 2.0) * np.sin(v) - np.sin(u / 2.0) * np.sin(2.0 * v)
    X = r_eff * np.cos(u)
    Y = r_eff * np.sin(u)
    Z = np.sin(u / 2.0) * np.sin(v) + np.cos(u / 2.0) * np.sin(2.0 * v)

    fig = plt.figure(figsize=(12.5, 5.6), facecolor="#0d1117")

    ax1 = fig.add_subplot(121, projection="3d", facecolor="#0d1117")
    ax1.scatter(X[:504], Y[:504], Z[:504], c=np.arange(504), cmap="plasma", s=14, alpha=0.9)
    throats_504 = [167, 335, 503]
    ax1.scatter(
        X[throats_504], Y[throats_504], Z[throats_504],
        color="#00ffcc", s=95, marker="D", label="Throat !i (168, 336, 504)"
    )
    ax1.set_title("Da Vinchi !i Gaudi — Klein Bottle K² (M504)", color="white", fontsize=11)
    ax1.legend(loc="upper left", facecolor="#161b22", labelcolor="white", fontsize=8)
    ax1.axis("off")

    ax2 = fig.add_subplot(122, facecolor="#0d1117")
    ax2.plot(X, Y, color="#58a6ff", linewidth=0.35, alpha=0.65)
    throat_all = np.arange(167, n_steps, 168)
    ax2.scatter(
        X[throat_all], Y[throat_all],
        c=np.arange(len(throat_all)), cmap="cool", s=18, zorder=5,
        label=f"{len(throat_all)} !i nodes (precession 13)"
    )
    ax2.set_title(f"Hypercycle {n_steps} ticks (504 × 13)", color="white", fontsize=11)
    ax2.set_aspect("equal")
    ax2.legend(loc="upper right", facecolor="#161b22", labelcolor="white", fontsize=8)
    ax2.axis("off")

    plt.tight_layout()
    plt.savefig(str(out_png), dpi=200, facecolor="#0d1117")
    if show_gui:
        plt.show()
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="GAUDI Processor: Klein Bottle Sonification & Verification")
    parser.add_argument("--ticks", type=int, default=6552, help="Hypercycle ticks count")
    parser.add_argument("--tick-dur", type=float, default=0.065, help="Single tick duration in sec for WAV")
    parser.add_argument("--no-gui", action="store_true", help="Disable matplotlib GUI window")
    parser.add_argument("--python-fallback", action="store_true", help="Force Python reference engine")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    engine = GaudiEngine(force_python=args.python_fallback)
    print(f"[GAUDI] Engine: {engine.backend_name}")

    state, _buf = alloc_aligned_state()
    assert ctypes.sizeof(GaudiState64) == 64

    engine.step(state, 504)
    print(f"[M504]  tick={state.tick}, chirality={state.chirality}, throat_rem={state.throat_rem}")
    print(f"        |z1|={np.hypot(state.z1_re, state.z1_im):.15f}, |z2|={np.hypot(state.z2_re, state.z2_im):.15f}")

    state.reset()
    n_steps = max(504, args.ticks)
    z1_hist = np.zeros(n_steps, dtype=np.complex128)
    z2_hist = np.zeros(n_steps, dtype=np.complex128)
    p13_hist = np.zeros(n_steps, dtype=np.complex128)
    chir_hist = np.zeros(n_steps, dtype=int)

    for t in range(n_steps):
        engine.step(state, 1)
        z1_hist[t] = complex(state.z1_re, state.z1_im)
        z2_hist[t] = complex(state.z2_re, state.z2_im)
        p13_hist[t] = complex(state.p13_re, state.p13_im)
        chir_hist[t] = state.chirality

    err_z1 = np.max(np.abs(np.abs(z1_hist) - 1.0))
    err_z2 = np.max(np.abs(np.abs(z2_hist) - 1.0))
    print(f"[{n_steps}] tick={state.tick}, chirality={state.chirality}, max_drift=({err_z1:.2e}, {err_z2:.2e})")
    assert err_z1 < 1e-11 and err_z2 < 1e-11

    wav_path = OUTPUT_DIR / "gaudi_klein_504.wav"
    png_path = OUTPUT_DIR / f"gaudi_klein_{n_steps}.png"

    render_klein_wav(z1_hist[:504], z2_hist[:504], p13_hist[:504], chir_hist[:504], wav_path, tick_dur=args.tick_dur)
    print(f"[WAV]   Saved: {wav_path.relative_to(REPO_ROOT)}")

    render_klein_plot(z1_hist, z2_hist, p13_hist, png_path, show_gui=not args.no_gui)
    print(f"[PNG]   Saved: {png_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
