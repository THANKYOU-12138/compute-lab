"""v3 vs v2 paired-ballot self-play shard (compute-lab, measurement only).
Usage: ck_v3_match.py <seed> <nballots>
Ballot: random 6-ply opening from the start position; each ballot is played
twice (v3 as black, then v3 as white). Draw: no-capture plies >= 40 or game
plies >= 400. Side to move with no legal move loses.
Prints one line: RESULT W=<w> D=<d> L=<l>  (from v3's perspective).
"""
import importlib.util
import os
import random
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))

def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "ck", fn))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

SEED = int(sys.argv[1])
NB = int(sys.argv[2])
E = load("prog", "eng_v3.py")  # progression code identical in v2/v3

def legal(B, W, K, sd):
    rm = E.mv(B, W, K, sd, True)
    return rm, ["".join(E.SQ[x] for x in ph) for pk, ph in rm]

def apply(B, W, K, sd, nc, pk):
    h = E.hs(B, W, K, sd, nc)
    mm, kk, ps = E.ev3(B, W, K)
    B2, W2, K2, h2, n2, m2, k2, p2 = E.do(B, W, K, sd, pk, h, nc, mm, kk, ps)
    return B2, W2, K2, n2

def make_ballot(rng):
    while True:
        B, W, K, sd, nc = 0xFFF, 0xFFF00000, 0, 0, 0
        ok = True
        for _ in range(6):
            rm, lg = legal(B, W, K, sd)
            if not rm:
                ok = False
                break
            pk, ph = rng.choice(rm)
            B, W, K, nc = apply(B, W, K, sd, nc, pk)
            sd = 1 - sd
        if ok:
            return (B, W, K, sd)

def play_game(ballot, v3_color, tag):
    B, W, K, sd = ballot
    V3 = load("e3" + tag, "eng_v3.py")
    V2 = load("e2" + tag, "eng_v2.py")
    nc, gp = 0, 0
    while True:
        rm, lg = legal(B, W, K, sd)
        if not rm:
            winner = 1 - sd
            return 1 if winner == v3_color else -1
        if nc >= 40 or gp >= 400:
            return 0
        mod = V3 if sd == v3_color else V2
        mvstr = mod.pick(B, W, K, sd, nc, gp, list(lg))
        pk = {s: p for (p, _), s in zip(rm, lg)}[mvstr]
        B, W, K, nc = apply(B, W, K, sd, nc, pk)
        sd = 1 - sd
        gp += 1

def play_ballot(args):
    ballot, idx = args
    r1 = play_game(ballot, 0, f"_b{idx}")
    r2 = play_game(ballot, 1, f"_w{idx}")
    return (r1, r2)

def main():
    rng = random.Random(SEED)
    ballots = [(make_ballot(rng), i) for i in range(NB)]
    with Pool(4) as p:
        results = p.map(play_ballot, ballots)
    W = D = L = 0
    for pair in results:
        for r in pair:
            if r > 0: W += 1
            elif r < 0: L += 1
            else: D += 1
    print(f"RESULT W={W} D={D} L={L}")

if __name__ == "__main__":
    main()
