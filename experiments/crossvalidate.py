"""Independent validation: compares the PRSim engine with libCacheSim 0.3.5 (FIFO, LRU, Belady/OPT,
Clock with init_freq=1 and 0), with Mattson's one-pass stack-distance method for LRU, and with a separate
minimal LFU implementation. 2,000 random strings (seed 2026), every frame count 1..P."""
import sys, random, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "page_replacement")); sys.path.insert(0, HERE)
import algorithms as A
import libcachesim as lcs
from fast import lru_all

def run_lcs(make, refs, m, belady=False):
    c = make(m); miss = 0; nxt = [-1] * len(refs)
    if belady:
        last = {}
        for i in range(len(refs) - 1, -1, -1):
            nxt[i] = last.get(refs[i], -1); last[refs[i]] = i
    for i, p in enumerate(refs):
        req = lcs.Request(obj_size=1, obj_id=int(p) + 1, clock_time=i,
                          next_access_vtime=(nxt[i] if nxt[i] >= 0 else 2**62) if belady else -2)
        miss += (not c.get(req))
    return miss

def lfu_ref(refs, m):
    mem = {}; f = 0
    for i, p in enumerate(refs):
        if p in mem: mem[p][0] += 1; continue
        f += 1
        if len(mem) >= m:
            v = min(mem, key=lambda q: (mem[q][0], mem[q][1])); del mem[v]
        mem[p] = [1, i]
    return f

HP = dict(hashpower=8)
rng = random.Random(2026); checks = {}
for _ in range(2000):
    P = rng.randint(3, 12); refs = [rng.randrange(P) for _ in range(rng.randint(10, 60))]
    mat = lru_all(refs, P)
    for m in range(1, P + 1):
        pairs = {"FIFO": (A.fifo(refs, m).faults, run_lcs(lambda k: lcs.FIFO(cache_size=k, **HP), refs, m)),
                 "LRU": (A.lru(refs, m).faults, run_lcs(lambda k: lcs.LRU(cache_size=k, **HP), refs, m)),
                 "LRU-Mattson": (A.lru(refs, m).faults, mat[m]),
                 "OPT": (A.optimal(refs, m).faults, run_lcs(lambda k: lcs.Belady(cache_size=k, **HP), refs, m, True)),
                 "SC(R=1)": (A.second_chance(refs, m).faults, run_lcs(lambda k: lcs.Clock(cache_size=k, init_freq=1, **HP), refs, m)),
                 "SC(R=0)": (A.second_chance(refs, m, False).faults, run_lcs(lambda k: lcs.Clock(cache_size=k, init_freq=0, **HP), refs, m)),
                 "LFU": (A.lfu(refs, m).faults, lfu_ref(refs, m))}
        for k, (a, b) in pairs.items():
            c = checks.setdefault(k, [0, 0]); c[0] += 1; c[1] += (a != b)
print(checks)
json.dump(checks, open("crossvalidation.json", "w"), indent=1)
