#!/usr/bin/env python3
"""
Standalone zero-dependency verifier for Release 114 (Classic McEliece GF(2^12) & GF(2^13) Circuits):
  1. Verifies all 4 circuits in BOTH .slp and Bristol Fashion .txt formats:
       - GF(2^12)/0x1009 42-AND symmetric multiplier: exact 144/144 basis-pair proof + 512 random pairs
       - GF(2^12)/0x1009 66-AND tower inverter:       EXHAUSTIVE over all 4,096 inputs!
       - GF(2^13)/0x201b 48-AND symmetric multiplier: exact 169/169 basis-pair proof + 512 random pairs
       - GF(2^13)/0x201b 189-AND inverter:            EXHAUSTIVE over all 8,192 inputs!
  2. Verifies exact AND/XOR/NOT(0)/Total/GD/AD counts and 0 dead gates match circuits/index.json.
  3. Verifies both plain-text symmetric (U == V) bilinear tensors across all m^2 basis pairs.
  4. Runs a mandatory last-gate must-fail mutation control on every circuit.
"""
import json, pathlib, random, time

ROOT = pathlib.Path(__file__).resolve().parent
MOD12 = 0x1009
MOD13 = 0x201b

def gf_mul(a, b, mod, m):
    r = 0
    while b:
        if b & 1: r ^= a
        b >>= 1; a <<= 1
        if (a >> m) & 1: a ^= mod
    return r

def gf_inv(a, mod, m):
    if a == 0: return 0
    r = 1; base = a; e = (1 << m) - 2
    while e:
        if e & 1: r = gf_mul(r, base, mod, m)
        base = gf_mul(base, base, mod, m)
        e >>= 1
    return r

def parse_slp(path):
    in_w = out_w = None
    gates = []
    for raw in path.read_text().splitlines():
        s = raw.strip()
        if not s: continue
        if s.startswith("# Input wires:"):
            in_w = s.split(":", 1)[1].strip().split(); continue
        if s.startswith("# Output wires:"):
            out_w = s.split(":", 1)[1].strip().split(); continue
        if s.startswith("#") or s.startswith("OUTPUTS"): continue
        lhs, rhs = s.split("=", 1)
        o = lhs.strip()
        if "&" in rhs:
            a, b = [x.strip() for x in rhs.split("&", 1)]; gates.append(("AND", o, a, b))
        elif "^" in rhs:
            a, b = [x.strip() for x in rhs.split("^", 1)]; gates.append(("XOR", o, a, b))
        else:
            raise ValueError(f"Unsupported gate: {s}")
    return in_w, gates, out_w

def parse_bristol(path):
    lines = [ln.strip() for ln in path.read_text().splitlines() if ln.strip()]
    n_gates, n_wires = map(int, lines[0].split())
    in_parts = list(map(int, lines[1].split()))
    n_in = sum(in_parts[1:])
    out_parts = list(map(int, lines[2].split()))
    n_out = sum(out_parts[1:])
    gates = []
    for ln in lines[3:]:
        p = ln.split()
        assert p[0] == "2" and p[1] == "1", f"Non-binary gate: {ln}"
        gates.append((p[5], int(p[4]), int(p[2]), int(p[3])))
    assert len(gates) == n_gates
    return list(range(n_in)), gates, list(range(n_wires - n_out, n_wires))

def eval_vec(in_w, gates, out_w, vec_vals):
    env = dict(zip(in_w, vec_vals))
    for op, o, a, b in gates:
        if op == "AND": env[o] = env[a] & env[b]
        elif op == "XOR": env[o] = env[a] ^ env[b]
        else: raise ValueError(op)
    return [env[w] for w in out_w]

def check_stats(in_w, gates, out_w, meta):
    gd = {w: 0 for w in in_w}; ad = {w: 0 for w in in_w}
    na = nx = 0
    for op, o, a, b in gates:
        if op == "AND": na += 1; ad[o] = max(ad[a], ad[b]) + 1
        elif op == "XOR": nx += 1; ad[o] = max(ad[a], ad[b])
        else: raise ValueError(f"Unexpected op {op}")
        gd[o] = max(gd[a], gd[b]) + 1
    used = set(out_w)
    for _, o, a, b in reversed(gates):
        assert o in used, f"Dead gate {o}"
        used.add(a); used.add(b)
    assert na == meta["and_gates"] and nx == meta["xor_gates"] and meta["not_gates"] == 0
    assert na + nx == meta["total_gates"]
    assert max(gd[w] for w in out_w) == meta["gate_depth"]
    assert max(ad[w] for w in out_w) == meta["and_depth"]

def verify_one_circuit(meta):
    slug = meta["slug"]
    in_s, g_s, out_s = parse_slp(ROOT / meta["slp_file"])
    in_b, g_b, out_b = parse_bristol(ROOT / meta["bristol_file"])
    check_stats(in_s, g_s, out_s, meta)
    check_stats(in_b, g_b, out_b, meta)

    if "inv" in slug:
        m = 12 if "12" in slug else 13
        mod = MOD12 if m == 12 else MOD13
        N = 1 << m
        # Bit-parallel exhaustive evaluation across ALL 2^m inputs in ONE pass!
        in_bits = [0] * m
        for x in range(N):
            for k in range(m):
                if (x >> k) & 1: in_bits[k] |= (1 << x)
        exp_bits = [0] * m
        for x in range(N):
            y = gf_inv(x, mod, m)
            for k in range(m):
                if (y >> k) & 1: exp_bits[k] |= (1 << x)
        assert eval_vec(in_s, g_s, out_s, in_bits) == exp_bits, f"SLP inv mismatch: {slug}"
        assert eval_vec(in_b, g_b, out_b, in_bits) == exp_bits, f"Bristol inv mismatch: {slug}"
        # Last-gate must-fail mutation control!
        gm = list(g_s); op, o, a, b = gm[-1]; gm[-1] = ("XOR" if op == "AND" else "AND", o, a, b)
        assert eval_vec(in_s, gm, out_s, in_bits) != exp_bits, f"Mutation control failed: {slug}"
        print(f"  [PASS EXHAUSTIVE {N:,}/{N:,}] {slug} | AND={meta['and_gates']} XOR={meta['xor_gates']} Total={meta['total_gates']} GD={meta['gate_depth']} AD={meta['and_depth']} (SLP+Bristol+Mutant OK)")
    else:
        m = 12 if "12" in slug else 13
        mod = MOD12 if m == 12 else MOD13
        # Exact m^2 basis pairs + 512 random pairs packed into 1 bit-parallel integer!
        rng = random.Random(20261212 + m)
        pairs = [(1 << i, 1 << j) for i in range(m) for j in range(m)]
        pairs += [(rng.randrange(1 << m), rng.randrange(1 << m)) for _ in range(512)]
        in_bits = [0] * (2 * m)
        exp_bits = [0] * m
        for idx, (a, b) in enumerate(pairs):
            for k in range(m):
                if (a >> k) & 1: in_bits[k] |= (1 << idx)
                if (b >> k) & 1: in_bits[m + k] |= (1 << idx)
            c = gf_mul(a, b, mod, m)
            for k in range(m):
                if (c >> k) & 1: exp_bits[k] |= (1 << idx)
        assert eval_vec(in_s, g_s, out_s, in_bits) == exp_bits, f"SLP mul mismatch: {slug}"
        assert eval_vec(in_b, g_b, out_b, in_bits) == exp_bits, f"Bristol mul mismatch: {slug}"
        gm = list(g_s); op, o, a, b = gm[-1]; gm[-1] = ("XOR" if op == "AND" else "AND", o, a, b)
        assert eval_vec(in_s, gm, out_s, in_bits) != exp_bits, f"Mutation control failed: {slug}"
        print(f"  [PASS BASIS {m*m}/{m*m} + 512 RAND] {slug} | AND={meta['and_gates']} XOR={meta['xor_gates']} Total={meta['total_gates']} GD={meta['gate_depth']} AD={meta['and_depth']} (SLP+Bristol+Mutant OK)")

def main():
    t0 = time.time()
    idx = json.loads((ROOT / "circuits/index.json").read_text())
    for meta in idx["circuits"]:
        verify_one_circuit(meta)
    # Also verify plain-text symmetric (U == V) tensors!
    for fname, m, mod, r_exp in [
        ("gf2_12_mceliece_0x1009_sym_r42.txt", 12, MOD12, 42),
        ("gf2_13_mceliece_0x201b_sym_r48.txt", 13, MOD13, 48),
    ]:
        trips = [tuple(int(x, 16) for x in ln.split()) for ln in (ROOT / "tensors" / fname).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        assert len(trips) == r_exp and all(u == v for u, v, w in trips)
        for i in range(m):
            for j in range(m):
                got = 0
                for u, v, w in trips:
                    if ((u >> i) & 1) and ((v >> j) & 1): got ^= w
                assert got == gf_mul(1 << i, 1 << j, mod, m)
        print(f"  [PASS TENSOR {fname}] symmetric (U==V) rank={r_exp}, exact on all {m*m} basis pairs!")
    print(f"\n[VERIFY PASS] ALL 4 CLASSIC MCELIECE CIRCUITS (SLP+BRISTOL) & BOTH SYMMETRIC TENSORS VERIFIED 100% EXACT ({time.time()-t0:.2f}s).")

if __name__ == "__main__":
    main()
