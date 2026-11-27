"""Shared helpers for the PRSim experiments (workload generators and reference implementations)."""
import sys, random, math
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "page_replacement"))
import algorithms as A

P_DEFAULT = 20

def faults(key, refs, m):
    if key == "FIFO": return A.fifo(refs, m).faults
    if key == "LRU": return A.lru(refs, m).faults
    if key == "OPT": return A.optimal(refs, m).faults
    if key == "LFU": return A.lfu(refs, m).faults
    if key == "SC": return A.second_chance(refs, m).faults
    if key == "SC0": return A.second_chance(refs, m, set_bit_on_load=False).faults
    raise KeyError(key)

# ---------------- workload generators ----------------
def uniform(rng, L=1000, P=P_DEFAULT):
    return [rng.randrange(P) for _ in range(L)]

def phased(rng, L=1000, P=P_DEFAULT, ws=5, phase=100, p_in=0.9):
    out = []
    while len(out) < L:
        base = rng.sample(range(P), ws)
        for _ in range(phase):
            out.append(rng.choice(base) if rng.random() < p_in else rng.randrange(P))
    return out[:L]

def loop(rng, L=1000, P=P_DEFAULT, length=8, noise=0.05):
    return [(i % length) if rng.random() > noise else rng.randrange(P) for i in range(L)]

def zipf(rng, L=1000, P=P_DEFAULT, alpha=1.0):
    w = [1.0 / (k + 1) ** alpha for k in range(P)]
    perm = list(range(P)); rng.shuffle(perm)          # random page identities
    return [perm[i] for i in rng.choices(range(P), weights=w, k=L)]

def wilson(k, n, z=1.959963984540054):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))
