# Dev version of the tiny-checkers engine (readable). The shipped main.py is a
# compacted/packed form of this same code.
import json
import os
import sys
import urllib.error
import urllib.request
from random import Random

# ---------------- geometry ----------------
# square s: rank r = s>>2 (0 = rank1, Black's home), file f = ((s&3)<<1)|(r&1)
DR = (1, 1, -1, -1)
DF = (-1, 1, -1, 1)
ST = []
JM = []
for s in range(32):
    r = s >> 2
    f = ((s & 3) << 1) | (r & 1)
    st = []
    jm = []
    for d in range(4):
        r1 = r + DR[d]
        f1 = f + DF[d]
        if 0 <= r1 < 8 and 0 <= f1 < 8:
            st.append(r1 * 4 + (f1 >> 1))
            r2 = r1 + DR[d]
            f2 = f1 + DF[d]
            jm.append(r2 * 4 + (f2 >> 1) if 0 <= r2 < 8 and 0 <= f2 < 8 else -1)
        else:
            st.append(-1)
            jm.append(-1)
    ST.append(st)
    JM.append(jm)
NAME = ["abcdefgh"[((s & 3) << 1) | ((s >> 2) & 1)] + str((s >> 2) + 1) for s in range(32)]

# ---------------- zobrist ----------------
_rnd = Random(987123)
Z = [[_rnd.getrandbits(64) for _ in range(32)] for _ in range(4)]
ZS = _rnd.getrandbits(64)
ZN = [_rnd.getrandbits(64) for _ in range(41)]

# ---------------- evaluation tables ----------------
ADV = (0, 0, 2, 4, 7, 11, 16, 0)
MP = [0] * 32
KP = [0] * 32
for s in range(32):
    r = s >> 2
    f = ((s & 3) << 1) | (r & 1)
    v = ADV[r]
    if 2 <= r <= 5 and 2 <= f <= 5:
        v += 3
    if f == 0 or f == 7:
        v -= 1
    if r == 0:
        v += 8 if f in (2, 6) else (4 if f == 4 else 0)
    MP[s] = v
    c = min(f, 7 - f) + min(r, 7 - r)
    KP[s] = 4 * c - 8

MATE = 100000
MAXPLY = 100


def evaluate(B, W, K):
    """Score from Black's perspective (no tempo; tempo is added by the
    search at the leaf for the side to move)."""
    mm, kk, ps = parts(B, W, K)
    return combine(mm, kk, ps, B.bit_count() + W.bit_count()) + MOB_W * mobility(B, W, K)


# ---------------- move generation ----------------
# packed move: from | to<<5 | crown<<10 | caps<<11  (caps = bitmask of captured squares)

def _caps(sq, king, dirs, occ, them, cmask, taken, start, out, path):
    # continuation jumps from sq; `taken` != 0 on entry except for first call
    anyj = False
    for d in dirs:
        land = JM[sq][d]
        if land < 0 or (occ >> land) & 1:
            continue
        mid = ST[sq][d]
        if not (them >> mid) & 1:
            continue
        anyj = True
        t = taken | (1 << mid)
        np_ = path + [land] if path is not None else None
        if not king and (cmask >> land) & 1:
            pk = start | (land << 5) | (1 << 10) | (t << 11)
            out.append(pk if path is None else (pk, np_))
        else:
            _caps(land, king, dirs, occ & ~(1 << mid), them & ~(1 << mid), cmask, t, start, out, np_)
    if not anyj and taken:
        pk = start | (sq << 5) | (taken << 11)
        out.append(pk if path is None else (pk, path))


DIRS_K = (0, 1, 2, 3)
DIRS_B = (0, 1)
DIRS_W = (2, 3)


def gen(B, W, K, side, paths=False):
    """All legal moves. Captures only when one exists. Returns packed ints,
    or (packed, path) pairs when paths=True."""
    us = B if side == 0 else W
    them = W if side == 0 else B
    occ = B | W
    mdirs = DIRS_B if side == 0 else DIRS_W
    cmask = 0xF0000000 if side == 0 else 15
    out = []
    u = us
    while u:
        lsb = u & -u
        sq = lsb.bit_length() - 1
        u ^= lsb
        king = (K >> sq) & 1
        dirs = DIRS_K if king else mdirs
        occ0 = occ & ~lsb
        # first-level jump scan, inlined
        for d in dirs:
            land = JM[sq][d]
            if land < 0 or (occ0 >> land) & 1:
                continue
            mid = ST[sq][d]
            if not (them >> mid) & 1:
                continue
            t = 1 << mid
            np_ = [sq, land] if paths else None
            if not king and (cmask >> land) & 1:
                pk = sq | (land << 5) | (1 << 10) | (t << 11)
                out.append(pk if not paths else (pk, np_))
            else:
                _caps(land, king, dirs, occ0 & ~t, them & ~t, cmask, t, sq, out, np_)
    if out:
        return out
    u = us
    while u:
        lsb = u & -u
        sq = lsb.bit_length() - 1
        u ^= lsb
        king = (K >> sq) & 1
        for d in (DIRS_K if king else mdirs):
            t = ST[sq][d]
            if t >= 0 and not (occ >> t) & 1:
                cr = 1 if (not king and (cmask >> t) & 1) else 0
                pk = sq | (t << 5) | (cr << 10)
                out.append(pk if not paths else (pk, [sq, t]))
    return out


def parts(B, W, K):
    """(mm, kk, ps): men-material diff (man=100), king-count diff, PST diff,
    all Black minus White. evaluate() == combine(parts, piece count)."""
    mm = 0
    kk = 0
    ps = 0
    m = B
    while m:
        lsb = m & -m
        sq = lsb.bit_length() - 1
        m ^= lsb
        if (K >> sq) & 1:
            kk += 1
            ps += KP[sq]
        else:
            mm += 100
            ps += MP[sq]
    m = W
    while m:
        lsb = m & -m
        sq = lsb.bit_length() - 1
        m ^= lsb
        if (K >> sq) & 1:
            kk -= 1
            ps -= KP[31 - sq]
        else:
            mm -= 100
            ps -= MP[31 - sq]
    return mm, kk, ps


def combine(mm, kk, ps, n):
    kv = 160 + (24 - n) * 5
    mat = mm + kv * kk
    t = mat * (24 - n)
    trade = t // 96 if t >= 0 else -((-t) // 96)
    return mat + ps + trade


MOB_W = 4
TEMPO = 5


def mobility(B, W, K):
    """Pseudo-legal step-count differential (Black minus White)."""
    occ = B | W
    tot = 0
    for us, dirs0, sgn in ((B, DIRS_B, 1), (W, DIRS_W, -1)):
        u = us
        c = 0
        while u:
            lsb = u & -u
            sq = lsb.bit_length() - 1
            u ^= lsb
            for d in (DIRS_K if (K >> sq) & 1 else dirs0):
                t = ST[sq][d]
                if t >= 0 and not (occ >> t) & 1:
                    c += 1
        tot += sgn * c
    return tot


def apply_h(B, W, K, side, m, h, ncp, mm=None, kk=None, ps=None):
    """Apply packed move m; returns (B, W, K, hash, new_ncp, mm, kk, ps)."""
    if mm is None:
        mm, kk, ps = parts(B, W, K)
    frm = m & 31
    to = (m >> 5) & 31
    crown = (m >> 10) & 1
    caps = m >> 11
    fb = 1 << frm
    tb = 1 << to
    wking = (K >> frm) & 1
    pi = side * 2 + wking
    h ^= Z[pi][frm]
    sign = 1 if side == 0 else -1
    mfrm = frm if side == 0 else 31 - frm
    mto = to if side == 0 else 31 - to
    if wking:
        ps -= sign * KP[mfrm]
    else:
        ps -= sign * MP[mfrm]
    oi = (1 - side) * 2
    osign = -sign
    c = caps
    while c:
        lsb = c & -c
        sq = lsb.bit_length() - 1
        c ^= lsb
        ck = (K >> sq) & 1
        h ^= Z[oi + ck][sq]
        msq = sq if side == 1 else 31 - sq
        if ck:
            kk -= osign
            ps -= osign * KP[msq]
        else:
            mm -= osign * 100
            ps -= osign * MP[msq]
    if side == 0:
        B = (B ^ fb) | tb
        W &= ~caps
    else:
        W = (W ^ fb) | tb
        B &= ~caps
    K &= ~caps
    if K & fb:
        K = (K ^ fb) | tb
        h ^= Z[pi][to]
        ps += sign * KP[mto]
    elif crown:
        K |= tb
        h ^= Z[side * 2 + 1][to]
        kk += sign
        mm -= sign * 100
        ps += sign * KP[mto]
    else:
        h ^= Z[pi][to]
        ps += sign * MP[mto]
    nncp = 0 if caps else ncp + 1
    h ^= ZS ^ ZN[ncp] ^ ZN[nncp]
    return B, W, K, h, nncp, mm, kk, ps


def hash_of(B, W, K, side, ncp):
    h = ZN[ncp]
    for mask, base in ((B, 0), (W, 2)):
        m = mask
        while m:
            lsb = m & -m
            sq = lsb.bit_length() - 1
            m ^= lsb
            h ^= Z[base + ((K >> sq) & 1)][sq]
    if side == 1:
        h ^= ZS
    return h


def probe(B, W, K, side):
    """2 = a capture exists, 1 = only quiet moves exist, 0 = no legal move.
    Early-exit scan; builds no move list."""
    us = B if side == 0 else W
    them = W if side == 0 else B
    occ = B | W
    mdirs = (0, 1) if side == 0 else (2, 3)
    anyq = False
    u = us
    while u:
        lsb = u & -u
        sq = lsb.bit_length() - 1
        u ^= lsb
        dirs = (0, 1, 2, 3) if (K >> sq) & 1 else mdirs
        for d in dirs:
            la = JM[sq][d]
            if la >= 0 and not (occ >> la) & 1 and (them >> ST[sq][d]) & 1:
                return 2
            t = ST[sq][d]
            if t >= 0 and not (occ >> t) & 1:
                anyq = True
    return 1 if anyq else 0


# ---------------- search ----------------
TT = {}
killers = []
hist = []
nodes = 0
LIMIT = 12000  # v2: raised from 7000 (budget scan, see TUNING.md)


class Abort(Exception):
    pass


def negamax(B, W, K, side, ncp, gp, depth, alpha, beta, ply, h, mm, kk, ps, _gen=gen, _apply=apply_h, _TT=TT, _probe=probe):
    global nodes
    nodes += 1
    if nodes > LIMIT:
        raise Abort
    if ncp >= 40:
        return 0
    if depth <= 0 or ply >= MAXPLY:
        pr = _probe(B, W, K, side)
        if pr == 0:
            return -MATE + ply
        if gp >= 400:
            return 0
        if pr == 1 or ply >= MAXPLY:
            v = combine(mm, kk, ps, B.bit_count() + W.bit_count()) + MOB_W * mobility(B, W, K)
            return (v if side == 0 else -v) + TEMPO
        # pr == 2: captures exist; search them at depth 0 below
    moves = _gen(B, W, K, side)
    if not moves:
        return -MATE + ply
    if gp >= 400:
        return 0
    if depth < 0:
        depth = 0
    ent = _TT.get(h)
    ttm = -1
    if ent is not None:
        ed, ef, ev, em = ent
        ttm = em
        if ed >= depth:
            s = ev - ply if ev > MATE - MAXPLY else (ev + ply if ev < -MATE + MAXPLY else ev)
            if ef == 0 or (ef == 1 and s >= beta) or (ef == 2 and s <= alpha):
                return s
    # ordering (unified: TT > captures by take value > crown > killers > history)
    kl = killers[ply]
    scored = []
    for i, m in enumerate(moves):
        caps = m >> 11
        if m == ttm:
            s = 1 << 40
        elif caps:
            s = (1 << 39) + ((caps.bit_count() * 4 + (caps & K).bit_count()) << 8) + ((m >> 10) & 1)
        elif (m >> 10) & 1:
            s = 1 << 38
        elif m == kl[0]:
            s = 1 << 37
        elif m == kl[1]:
            s = (1 << 37) - 1
        else:
            s = hist[side * 1024 + (m & 31) * 32 + ((m >> 5) & 31)]
        scored.append((-s, i, m))
    scored.sort()
    alpha0 = alpha
    best = -MATE - 1
    bestm = scored[0][2]
    for i, (_, _, m) in enumerate(scored):
        nB, nW, nK, nh, nncp, nmm, nkk, nps = _apply(B, W, K, side, m, h, ncp, mm, kk, ps)
        if i == 0:
            v = -negamax(nB, nW, nK, 1 - side, nncp, gp + 1, depth - 1, -beta, -alpha, ply + 1, nh, nmm, nkk, nps)
        else:
            v = -negamax(nB, nW, nK, 1 - side, nncp, gp + 1, depth - 1, -alpha - 1, -alpha, ply + 1, nh, nmm, nkk, nps)
            if alpha < v < beta:
                v = -negamax(nB, nW, nK, 1 - side, nncp, gp + 1, depth - 1, -beta, -alpha, ply + 1, nh, nmm, nkk, nps)
        if v > best:
            best = v
            bestm = m
        if v > alpha:
            alpha = v
        if alpha >= beta:
            if (m >> 11) == 0:
                if kl[0] != m:
                    kl[1] = kl[0]
                    kl[0] = m
                hist[side * 1024 + (m & 31) * 32 + ((m >> 5) & 31)] += depth * depth
            break
    flag = 2 if best <= alpha0 else (1 if best >= beta else 0)
    sv = best + ply if best > MATE - MAXPLY else (best - ply if best < -MATE + MAXPLY else best)
    _TT[h] = (depth, flag, sv, bestm)
    return best


def choose(B, W, K, side, ncp, gp, legal):
    global nodes, killers, hist
    rm = gen(B, W, K, side, paths=True)
    lset = set(legal)
    cand = []
    for pack, path in rm:
        s = "".join(NAME[x] for x in path)
        if s in lset:
            cand.append((pack, s))
    if not cand:
        return legal[0]
    if len(cand) == 1:
        return cand[0][1]
    if len(TT) > 600000:
        TT.clear()
    killers = [[0, 0] for _ in range(MAXPLY + 2)]
    hist = [0] * 2048
    h = hash_of(B, W, K, side, ncp)
    mm, kk, ps = parts(B, W, K)
    str_of = dict(cand)
    order = [p for p, _ in cand]
    best = cand[0]
    depth = 1
    nodes = 0
    last = 0
    while depth <= 40:
        if depth > 1 and nodes + last * 2.2 > LIMIT:
            break
        before = nodes
        try:
            alpha = -MATE - 1
            beta = MATE + 1
            bpack = order[0]
            vals = []
            for i, p in enumerate(order):
                nB, nW, nK, nh, nncp, nmm, nkk, nps = apply_h(B, W, K, side, p, h, ncp, mm, kk, ps)
                if i == 0:
                    v = -negamax(nB, nW, nK, 1 - side, nncp, gp + 1, depth - 1, -beta, -alpha, 1, nh, nmm, nkk, nps)
                else:
                    v = -negamax(nB, nW, nK, 1 - side, nncp, gp + 1, depth - 1, -alpha - 1, -alpha, 1, nh, nmm, nkk, nps)
                    if alpha < v < beta:
                        v = -negamax(nB, nW, nK, 1 - side, nncp, gp + 1, depth - 1, -beta, -alpha, 1, nh, nmm, nkk, nps)
                vals.append((v, p))
                if v > alpha:
                    alpha = v
                    bpack = p
            vals.sort(key=lambda t: -t[0])
            order = [p for _, p in vals]
            best = (bpack, str_of[bpack])
            last = nodes - before
        except Abort:
            break
        depth += 1
    return best[1]


# ---------------- env driver ----------------
U = os.environ.get("MAKEFUN_ENV_URL", "")
OP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(path, body):
    req = urllib.request.Request(U + path, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    try:
        with OP.open(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"status": "http_error", "code": e.code}
    except Exception:
        return {"status": "http_error", "code": 0}


def parse_position(position):
    parts = position.split()
    board = parts[0]
    B = W = K = 0
    for i, ch in enumerate(board):
        if ch == "b":
            B |= 1 << i
        elif ch == "B":
            B |= 1 << i
            K |= 1 << i
        elif ch == "w":
            W |= 1 << i
        elif ch == "W":
            W |= 1 << i
            K |= 1 << i
    side = 0 if parts[1] == "b" else 1
    ncp = int(parts[2])
    return B, W, K, side, ncp


def main():
    while True:
        g = post("/game", {})
        if g.get("status") == "done":
            break
        if g.get("status") == "http_error":
            break
        while g.get("status") == "your_move":
            B, W, K, side, ncp = parse_position(g["position"])
            mv = choose(B, W, K, side, ncp, g.get("plies", 0), g["legal_moves"])
            g2 = post("/move", {"game": g["game"], "move": mv})
            if g2.get("status") == "http_error":
                g2 = post("/move", {"game": g["game"], "move": g["legal_moves"][0]})
                if g2.get("status") == "http_error":
                    break
            g = g2


if __name__ == "__main__":
    main()
