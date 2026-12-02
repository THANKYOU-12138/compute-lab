"""Paired-ballot self-play shard runner (compute-lab, measurement only).
Usage: ck_match.py <mobA> <limA> <mobB> <limB> <seed> <nballots> <shard> <nshards> [ply]
A = reference, B = measured side. Ballot generation and game rules replicate
the mainline match2.py exactly. Engine: jobs/ck/eng.py (tiny-checkers dev
engine; all variants differ only in MOB_W / LIMIT, set per module instance).
Prints aggregate W/D/L for B plus per-ballot pair scores.
"""
import importlib.util
import os
import random
import sys
import time
from multiprocessing import Pool


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ENG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ck", "eng.py")
MOBA, LIMA, MOBB, LIMB, SEED, NB, SHARD, NSH = [int(x) for x in sys.argv[1:9]]
PLY = int(sys.argv[9]) if len(sys.argv) > 9 else 6
A = load("engA", ENG)
A.MOB_W = MOBA
A.LIMIT = LIMA
Bv = load("engB", ENG)
Bv.MOB_W = MOBB
Bv.LIMIT = LIMB


def legal_strings(E, B, W, K, side):
    return ["".join(E.NAME[x] for x in path) for _, path in E.gen(B, W, K, side, paths=True)]


def play(mod_black, mod_white, B, W, K):
    side = 0
    ncp = 0
    gp = 0
    while True:
        ms = A.gen(B, W, K, side)
        if not ms:
            return -1 if side == 0 else 1
        if ncp >= 40 or gp >= 400:
            return 0
        mod = mod_black if side == 0 else mod_white
        legal = legal_strings(mod, B, W, K, side)
        mv = mod.choose(B, W, K, side, ncp, gp, legal)
        pack = None
        for p, path in A.gen(B, W, K, side, paths=True):
            if "".join(A.NAME[x] for x in path) == mv:
                pack = p
                break
        assert pack is not None, f"engine move {mv} not generated"
        B, W, K, _, ncp, _, _, _ = A.apply_h(B, W, K, side, pack, 0, ncp)
        side = 1 - side
        gp += 1


def ballots():
    rng = random.Random(SEED)
    out = []
    tries = 0
    while len(out) < NB and tries < NB * 20:
        tries += 1
        B, W, K = 0xFFF, 0xFFF00000, 0
        side = 0
        ok = True
        for _ in range(PLY):
            ms = A.gen(B, W, K, side)
            if not ms:
                ok = False
                break
            m = rng.choice(ms)
            B, W, K, _, _, _, _, _ = A.apply_h(B, W, K, side, m, 0, 0)
            side = 1 - side
        if ok:
            out.append((B, W, K))
    return out


def play_ballot(bw):
    B, W, K = bw
    r1 = play(Bv, A, B, W, K)   # B as Black: B scores 1 if r1 == 1
    r2 = play(A, Bv, B, W, K)   # B as White: B scores 1 if r2 == -1
    s1 = 1.0 if r1 == 1 else 0.5 if r1 == 0 else 0.0
    s2 = 1.0 if r2 == -1 else 0.5 if r2 == 0 else 0.0
    return (s1, s2)


if __name__ == "__main__":
    t0 = time.time()
    bl = ballots()
    mine = [b for i, b in enumerate(bl) if i % NSH == SHARD]
    print(f"match A(mob={MOBA},lim={LIMA}) B(mob={MOBB},lim={LIMB}) seed={SEED} shard {SHARD}/{NSH}: {len(mine)} ballots", flush=True)
    with Pool(4) as p:
        res = p.map(play_ballot, mine)
    W = sum(1 for s1, s2 in res for s in (s1, s2) if s == 1.0)
    D = sum(1 for s1, s2 in res for s in (s1, s2) if s == 0.5)
    L = sum(1 for s1, s2 in res for s in (s1, s2) if s == 0.0)
    sc = sum(s1 + s2 for s1, s2 in res)
    pairs = " ".join(f"{s1 + s2:g}" for s1, s2 in res)
    print(f"RESULT games={2 * len(mine)} W={W} D={D} L={L} score={sc} frac={sc / (2 * len(mine)):.4f} elapsed={time.time() - t0:.0f}s")
    print(f"PAIRS {pairs}")
