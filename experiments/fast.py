"""Count-only versions of FIFO, Second Chance (both variants), LFU and LRU for the large anomaly census.
They are checked against the step-trace engine before use (see run_all.py)."""
from collections import deque

def fifo(refs, m):
    q = deque(); s = set(); f = 0
    for p in refs:
        if p in s: continue
        f += 1
        if len(q) >= m: s.discard(q.popleft())
        q.append(p); s.add(p)
    return f

def sc(refs, m, set_bit_on_load=True):
    frames = [None] * m; bits = [0] * m; pos = {}; ptr = 0; used = 0; f = 0
    for p in refs:
        k = pos.get(p)
        if k is not None:
            bits[k] = 1; continue
        f += 1
        if used < m:
            k = used; used += 1; ptr = (k + 1) % m
        else:
            while bits[ptr] == 1:
                bits[ptr] = 0; ptr = (ptr + 1) % m
            k = ptr; del pos[frames[k]]; ptr = (k + 1) % m
        frames[k] = p; pos[p] = k; bits[k] = 1 if set_bit_on_load else 0
    return f

def lfu(refs, m):
    mem = {}; f = 0
    for i, p in enumerate(refs):
        e = mem.get(p)
        if e is not None:
            e[0] += 1; continue
        f += 1
        if len(mem) >= m:
            v = min(mem, key=lambda q: (mem[q][0], mem[q][1])); del mem[v]
        mem[p] = [1, i]
    return f

def lru_all(refs, P):
    """Faults for every m = 1..P in one pass (stack distances)."""
    stack = []; hist = [0] * (P + 2)
    for p in refs:
        if p in stack:
            d = stack.index(p) + 1; stack.remove(p); hist[d] += 1
        else:
            hist[P + 1] += 1
        stack.insert(0, p)
    L = len(refs); out = {}; hits = 0
    for m in range(1, P + 1):
        hits += hist[m]; out[m] = L - hits
    return out

FAST = {"FIFO": fifo, "SC": sc, "SC0": lambda r, m: sc(r, m, False), "LFU": lfu}
