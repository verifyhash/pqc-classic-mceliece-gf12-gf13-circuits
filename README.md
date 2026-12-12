# Low-AND Zero-NOT Boolean Circuits, Bristol Fashion Netlists, and Constant-Time AVX2 Bitsliced Multipliers/Inverters for NIST Round 4 Classic McEliece (GF(2^12) and GF(2^13))

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Explicit **zero-NOT `{AND, XOR}` Boolean circuits**, native **Bristol Fashion netlists**, plain-text **100%-symmetric ($U = V$) bilinear tensors**, and a standalone constant-time **C++20 AVX2/portable verifier** targeting both standardized finite fields of **Classic McEliece** (NIST PQC Round 4 finalist & ISO/IEC candidate):
- $\mathbb{F}_{2^{12}} = \mathbb{F}_2[x]/(x^{12} + x^3 + 1)$ (`0x1009`, `mceliece348864`)
- $\mathbb{F}_{2^{13}} = \mathbb{F}_2[x]/(x^{13} + x^4 + x^3 + x + 1)$ (`0x201b`, `mceliece460896`, `mceliece6688128`, `mceliece6960119`, `mceliece8192128`)

Every inverter is **exhaustively verified over all $2^m$ field elements** (`4,096 / 4,096` for $\mathbb{F}_{2^{12}}$, `8,192 / 8,192` for $\mathbb{F}_{2^{13}}$), and every symmetric multiplier is **algebraically proven over all $m^2$ basis pairs** (covering all $2^{2m}$ inputs by bilinearity) in both `.slp` and Bristol Fashion `.txt` formats with zero dead gates and zero NOT gates.

## Headline Verified Circuit Metrics

| Classic McEliece Primitive | Field Modulus | **AND Gates** | **XOR Gates** | **NOT** | **Total Gates** | **GD** | **AD** | Proof / Verification |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`GF(2^12)` Tower Inverter** ($\mathbb{F}_{((2^3)^2)^2}$) | `0x1009` | **`66`** | `201` | `0` | **`267`** | `38` | `5` | Exhaustive `4,096 / 4,096` |
| **`GF(2^12)` Symmetric Multiplier** ($U = V$) | `0x1009` | **`42`** | `235` | `0` | **`277`** | `21` | `1` | Exact `144 / 144` basis |
| **`GF(2^13)` Trace-Conjugated Inverter** | `0x201b` | **`189`** | `1173` | `0` | **`1362`** | `91` | `4` | Exhaustive `8,192 / 8,192` |
| **`GF(2^13)` Symmetric Multiplier** ($U = V$) | `0x201b` | **`48`** | `300` | `0` | **`348`** | `28` | `1` | Exact `169 / 169` basis |

### Direct Comparison Against Published Baselines (Honest Pareto Trade-Offs)

1. **Against live `PQClean` Classic McEliece AVX2 bitsliced arithmetic** (`PQClean/crypto_kem/mceliece348864/avx2` & `mceliece6688128/avx2`, which use schoolbook `vec256_mul_asm.S` and Itoh–Tsujii `vec256_inv`):
   - **`GF(2^12)` Inverter (`mceliece348864`):** `PQClean` `vec256_inv` executes `5` schoolbook multiplications (`720` `vpand` + `~780` `vpxor`, `~1,500` ops). Our composite-field tower $\mathbb{F}_{((2^3)^2)^2}$ inverter executes **`66` AND + `201` XOR = `267` total gates** (**`-90.8%` ANDs**, **`-82.2%` total gates**) — fewer total gates than a *single* `PQClean` `GF(2^12)` schoolbook multiplication (`287` gates)!
   - **`GF(2^12)` Multiplier (`mceliece348864`):** `PQClean` uses `144` AND + `143` XOR = `287` ops; our symmetric multiplier uses **`42` AND + `235` XOR = `277` total gates** (`-70.8%` ANDs, and `277` vs. `287` total).
   - **`GF(2^13)` Multiplier (`460896/6688128/6960119/8192128`):** `PQClean` uses `169` AND + `192` XOR = `361` ops; our symmetric multiplier uses **`48` AND + `300` XOR = `348` total gates** (`-71.6%` ANDs, and `348` vs. `361` total).
   - **`GF(2^13)` Inverter (`460896/6688128/6960119/8192128`):** `PQClean` `vec256_inv` executes `4` schoolbook multiplications (`676` AND, `~1,670` total ops); our trace-conjugated Itoh–Tsujii inverter executes **`189` AND + `1173` XOR = `1362` total gates** (`-72.0%` ANDs).
2. **Against Swapnil Jain (`gf2m-circuits`, Oct 2026 — minimizing total gates):**
   - For `GF(2^12)/0x1009`, `final_f12.slp` achieves `78` AND + `132` XOR = `210` total gates. Our symmetric multiplier trades higher XOR count (`235` vs. `132`) for **`-46.2%` fewer AND gates** (`42` vs. `78`) — the critical metric for Boolean masking / MPC / FHE — while our full **`GF(2^12)` inverter (`66` ANDs)** uses fewer AND gates than their single multiplier (`78` ANDs).
   - For `GF(2^13)/0x201b`, `final_f13.slp` achieves `94` AND + `189` XOR = `283` total gates. Our symmetric multiplier achieves **`-48.9%` fewer AND gates** (`48` vs. `94`) at higher XOR count (`300` vs. `189`).
3. **Algebraic attribution:** The symmetric bilinear ranks $\mu_2^{\text{sym}}(12) = 42$ and $\mu_2^{\text{sym}}(13) = 48$ match established bilinear complexity bounds in Cenk–Özbudak (2010) and Ballet–Bonnecaze–Tukumuli surveys; composite-field tower inversion follows Paar (1996) / Itoh–Tsujii (1988). Our contribution is: (i) the fused 66-AND / `267`-gate zero-NOT $\mathbb{F}_{((2^3)^2)^2}$ inverter for Classic McEliece `0x1009` using an exact 3-AND quadratic $\mathbb{F}_{2^3}$ core and shared linear transforms, (ii) the **trace-conjugation trick** ($x \cdot y = c^{-2}(cx)(cy)$ with $u_0(cx) = \text{Tr}(x)$, collapsing `Tr(x) * Tr(x^{2^k}) = Tr(x)` to 0 ANDs on every Frobenius step of `GF(2^13)` Itoh–Tsujii inversion: `47+47+47+48 = 189` ANDs), and (iii) standalone verified `.slp`, Bristol Fashion, and constant-time C++20/AVX2 artifacts. None of the gate counts are claimed to be globally optimal.

## Measured 256-Lane AVX2 Bitsliced Performance (`Intel Core i7-14650HX`)

*(Compiled with `g++ -O3 -march=native -std=c++20 verify_mceliece_avx2.cpp`; baseline is a C++20 AVX2 implementation of `PQClean`'s exact schoolbook `vec256_mul` and Itoh–Tsujii `vec256_inv` in the same binary. Cycle ratios vary across microarchitectures and compiler versions.)*

| Bitsliced 256-Lane Kernel | PQClean-Ref Schoolbook (cyc) | **VerifyHash Circuit (cyc)** | **Measured Speedup (i7-14650HX)** |
| :--- | :---: | :---: | :---: |
| **`GF(2^12)` `vec256_inv`** (`66` AND, `267` total) | `855.7` | **`88.2`** | **`9.70x`** |
| **`GF(2^12)` `vec256_mul`** (`42` AND, `277` total) | `121.0` | **`113.0`** | **`1.07x`** |
| **`GF(2^13)` `vec256_inv`** (`189` AND, `1362` total) | `824.6` | **`549.8`** | **`1.50x`** |
| **`GF(2^13)` `vec256_mul`** (`48` AND, `348` total) | `146.8` | **`143.4`** | **`1.02x`** |

## Constructive Bit-Exact `AD = 1` Goppa Polynomial Multipliers (All 5 Parameter Sets)

Evaluating degree-$(t-1)$ polynomials at $2t-1 \le 255 < 2^m$ distinct points in $\mathbb{F}_{2^m}$ reduces full Goppa polynomial multiplication in $\mathbb{F}_{2^m}[x]$ to $2t-1$ parallel symmetric $\mathbb{F}_{2^m}$ multiplications at `AD = 1`, verified bit-for-bit against schoolbook in `verify_mceliece_avx2.cpp`:

| Classic McEliece Parameter Set | Field | Degree $t$ | Eval Points $2t-1$ | **Verified Symmetric ANDs (`AD = 1`)** | Reduction vs. Schoolbook $t^2 m^2$ |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`mceliece348864`** | $\mathbb{F}_{2^{12}}$ | `64` | `127` | **`5,334`** (`127 × 42`) | `110.6x` fewer |
| **`mceliece460896`** | $\mathbb{F}_{2^{13}}$ | `96` | `191` | **`9,168`** (`191 × 48`) | `169.9x` fewer |
| **`mceliece6960119`** | $\mathbb{F}_{2^{13}}$ | `119` | `237` | **`11,376`** (`237 × 48`) | `210.4x` fewer |
| **`mceliece6688128` / `8192128`** | $\mathbb{F}_{2^{13}}$ | `128` | `255` | **`12,240`** (`255 × 48`) | `226.2x` fewer |

## Independent Verification

```bash
sha256sum -c SHA256SUMS
python3 verify_mceliece_circuits.py
g++ -O3 -march=native -std=c++20 verify_mceliece_avx2.cpp -o verify_mceliece_avx2 && ./verify_mceliece_avx2
```

*(Also compiles portably without SIMD flags via `g++ -O3 -std=c++20 verify_mceliece_avx2.cpp -o verify_mceliece_avx2`.)*

## References

- D. J. Bernstein, T. Chou, T. Lange, I. von Maurich, R. Misoczki, R. Niederhagen, E. Persichetti, C. Peters, P. Schwabe, N. Sendrier, J. Szefer, and W. Wang, *Classic McEliece: Conservative Code-Based Cryptography* (NIST PQC Round 4 Specification, 2022–2025).
- T. Chou, *McBits: Fast Constant-Time Code-Based Cryptography*, CHES 2015, LNCS 9293, 251–272 (2015).
- M. Kannwischer, J. Rijneveld, P. Schwabe, and K. Stoffelen, *PQClean: Clean, Portable, Tested Implementations of Post-Quantum Cryptography* (`PQClean/PQClean`, `mceliece348864/avx2` and `mceliece6688128/avx2`).
- S. Jain, *Smaller Gate Counts for Polynomial-Basis Binary-Field Multipliers*, `Swapnil-jain/gf2m-circuits` (October 2026).
- T. Itoh and S. Tsujii, *A Fast Algorithm for Computing Multiplicative Inverses in $GF(2^m)$ Using Normal Bases*, Info. Comput. **78**(3), 171–177 (1988).
- C. Paar, *Some Remarks on Efficient Inversion in Finite Fields*, IEEE ISIT 1995 / *A New Architecture for a Parallel Finite Field Multiplier with Low Complexity Based on Composite Fields*, IEEE Trans. Computers **45**(7), 856–861 (1996).
- J. Boyar and R. Peralta, *A New Combinational Logic Minimization Technique with Applications to Cryptology*, SEA 2010, LNCS 6049, 178–189 (2010).
- M. Cenk and F. Özbudak, *On multiplication in finite fields*, J. Complexity **26**(2), 172–186 (2010).
- S. Ballet, J. Chaumine, J. Pieltant, M. Rambaud, H. Randriambololona, and R. Rolland, *On the tensor rank of multiplication in finite extensions of finite fields and related issues in algebraic geometry*, Russian Math. Surveys **76**(1), 31–94 (2021).
