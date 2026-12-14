# GAUDI Processor Instruction Set Architecture (`GAUDI-ISA v2.0`)

**Branchless Complex Sublation Engine over a Boundaryless Klein Bottle Manifold ($K^2 = \mathbb{M}^2 \# \mathbb{M}^2$)**

---

## 1. Architectural Philosophy

The **GAUDI Processor** (`core/gaudi_x86_64.asm`) eliminates conditional control flow (`jcc` / `div`) by embedding discrete mechanical ratios (`24/32`) and continuous organic progressions (`21/24`) inside a closed, non-orientable 2-manifold without boundary ($\partial K^2 = \emptyset$, $\chi(K^2) = 0$).

* **Zero Stagnation ($\chi(K^2) = 0$):** By the Poincaré–Hopf theorem, a Klein bottle admits a smooth, nowhere-vanishing tangent vector field. Hardware execution mirrors this topological property: the SIMD pipeline executes a fixed-latency, branchless instruction stream across the entire $M_{504} = 504$ tick macrocycle and $H_{6552} = 6552$ tick hypercycle.
* **Sublation Operator (`!i`):** Instead of branching on boundary conditions, `!i` resolves opposition through simultaneous **complex conjugation** and **dual-cell exchange** ($z_1 \leftrightarrow z_2^*$) coupled with an irrational **Fibonacci precession shift (`13`)** at every 168-tick throat twist.

---

## 2. L1 Cache Line State (`gaudi_state64`)

The entire processor state fits inside a single **64-byte L1 cache line** (`align 64`), guaranteeing zero cache-line splits and deterministic single-cycle L1 residency on x86-64 architectures.

| Offset | Size (Bytes) | Field Name | Type | Description & Topological Role |
| :--- | :--- | :--- | :--- | :--- |
| `0x00` | `8` | `z1_re` | `float64` | Real component $\text{Re}(z_1)$ of the Digital Cell (`24/32` gear, Da Vinci / McLaren) |
| `0x08` | `8` | `z1_im` | `float64` | Imaginary component $\text{Im}(z_1)$ of the Digital Cell |
| `0x10` | `8` | `z2_re` | `float64` | Real component $\text{Re}(z_2)$ of the Analog Cell (`21/24` gear, Gaudí / Kharms) |
| `0x18` | `8` | `z2_im` | `float64` | Imaginary component $\text{Im}(z_2)$ of the Analog Cell |
| `0x20` | `8` | `p13_re` | `float64` | Real component $\text{Re}(p_{13})$ of the Fibonacci precession rotor |
| `0x28` | `8` | `p13_im` | `float64` | Imaginary component $\text{Im}(p_{13})$ of the Fibonacci precession rotor |
| `0x30` | `8` | `tick_chir` | `uint64` | **Bits `[0..62]`**: Macrocycle tick counter $t \in [0, 503]$<br>**Bit `63`**: Chirality flag $\sigma \in \{0: \mathbb{M}^2_+, \; 1: \mathbb{M}^2_-\}$ |
| `0x38` | `8` | `throat_rem` | `uint64` | Countdown timer to the next $K^2$ throat twist ($168 \to 0$) |

---

## 3. Unitary Rotor Constants (`.rodata`)

All rotations are pre-encoded as IEEE-754 double-precision unitary complex numbers $w = \cos(\Delta\theta) + i\sin(\Delta\theta)$ stored in 16-byte aligned XMM vectors:

1. **Digital Gear Rotor (`rotor_24`):**
   $$w_{24} = \exp\left(+i \frac{2\pi}{24}\right) = \cos(15^\circ) + i\sin(15^\circ) \approx 0.9659258262890683 + 0.25881904510252074i$$
   Completes **7 full revolutions** per 168-tick throat module and **21 revolutions** per $M_{504}$ macrocycle.

2. **Analog Gear Rotor (`rotor_21`):**
   $$w_{21} = \exp\left(-i \frac{2\pi}{21}\right) \approx 0.9555728057861407 - 0.29475517441090420i$$
   Counter-rotates against $z_1$, completing **8 full revolutions** per 168-tick throat module and **24 revolutions** per $M_{504}$ macrocycle.

3. **Fibonacci Precession Rotor (`rotor_13`):**
   $$w_{13} = \exp\left(+i \frac{2\pi}{13 \times 168}\right) \approx 0.9999958601151099 + 0.00287745661942849i$$
   Accumulates phase continuously across each 168-tick half-turn so that at every throat traversal $p_{13} = \exp(i \frac{2\pi k}{13})$, rotating the Klein bottle gluing axis by $\frac{2\pi}{13}$ and closing the hypercycle at $504 \times 13 = 6552$ ticks.

---

## 4. Instruction Pipeline (`OP_GAUDI_STEP`)

Each invocation of `OP_GAUDI_STEP rdi` advances `gaudi_state64` by 1 tick through four deterministic stages:

### Stage 1: Complex SIMD Multiplication (`CMUL_SIMD`)
Using SSE3 `unpcklpd`, `unpckhpd`, `shufpd`, `mulpd`, and `addsubpd`, the three rotors update in parallel:
$$z_1 \leftarrow z_1 \cdot w_{24}, \qquad z_2 \leftarrow z_2 \cdot w_{21}, \qquad p_{13} \leftarrow p_{13} \cdot w_{13}$$

### Stage 2: Branchless Throat Detection (`168 -> 0`)
Instead of `div` or conditional jumps, `throat_rem` is decremented and converted into a 64-bit hardware bitmask `rax`:
```nasm
dec     qword [rdi + gaudi_state64.throat_rem]
setz    al
movzx   eax, al
neg     rax     ; rax = 0xFFFFFFFFFFFFFFFF on ticks {168, 336, 504}, else 0x0
```
`rax` is broadcast across `xmm3` (`punpcklqdq xmm3, xmm3`) to form a 128-bit SIMD selection mask.

### Stage 3: The `!i` Sublation Operator (Throat Twist)
When the 128-bit mask `xmm3` is active (`0xFF..FF`), three atomic transformations occur simultaneously:
1. **Precession Injection:** $z_1$ absorbs the accumulated Fibonacci rotor $p_{13}$ ($z_1 \leftarrow z_1 \cdot p_{13}$).
2. **IEEE-754 Sign-Bit Conjugation:** `xorpd` with `[0x0, 0x8000000000000000]` flips the sign bit of the imaginary lane in 1 cycle without touching the mantissa:
   $$z_1^* = \text{Re}(z_1) - i\,\text{Im}(z_1), \qquad z_2^* = \text{Re}(z_2) - i\,\text{Im}(z_2)$$
3. **Cross-Cell Swap (`xorpd` / `andpd` blend):**
   $$\begin{pmatrix} z_1' \\ z_2' \end{pmatrix} = \begin{cases} \begin{pmatrix} z_1 \\ z_2 \end{pmatrix}, & \text{if } t \not\equiv 0 \pmod{168} \\[8pt] \begin{pmatrix} z_2^* \\ (z_1 \cdot p_{13})^* \end{pmatrix}, & \text{if } t \equiv 0 \pmod{168} \end{cases}$$

### Stage 4: Chirality Inversion & Modulo-504 Wrap
Bit `63` of `tick_chir` is toggled via `xor` with `(chir_bit & rax)`, flipping orientation ($\mathbb{M}^2_+ \leftrightarrow \mathbb{M}^2_-$), while bits `[0..62]` increment modulo `504` via branchless `cmove`.

---

## 5. ABI Calling Convention (`gaudi_step_504`)

* **Signature (System V AMD64 ABI):**
  ```c
  void gaudi_step_504(gaudi_state64 *state, uint64_t steps);
  ```
* **Arguments:**
  * `rdi`: Pointer to a 64-byte aligned `gaudi_state64` structure.
  * `rsi`: Number of ticks to execute (e.g., `504` for one macrocycle, `6552` for one hypercycle).
* **Clobbered Registers:** `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `xmm0`–`xmm6`.

---

## 6. Numerical Precision Invariants

Across a complete $H_{6552} = 6552$ tick hypercycle (39 Klein bottle throat inversions):
$$\max_{0 \le t < 6552} \left| \, |z_1(t)| - 1.0 \, \right| < 10^{-13}, \qquad \max_{0 \le t < 6552} \left| \, |z_2(t)| - 1.0 \, \right| < 10^{-13}$$
