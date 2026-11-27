"""All experiments of the paper. Run from any folder; CSV files are written to the current folder.
Seeds: fast-implementation check 99; workload strings 1000 + i (i = 0..29); sensitivity strings 5000 + i;
small census sets 7, 11, 13 (uniform and Zipf); 20-page census 2027 + length; inclusion analysis 13."""
import sys, os, random, json, itertools, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "page_replacement"))
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
import common as C, fast as F
import algorithms as A

POL = ["FIFO", "LRU", "OPT", "LFU", "SC"]
L, P, SEEDS, MS = 1000, 20, 30, list(range(1, 13))
t0 = time.time()

# ---- 0. check the count-only implementations against the engine ----
rng = random.Random(99); bad = 0; n = 0
for _ in range(500):
    Pp = rng.randint(3, 10); refs = [rng.randrange(Pp) for _ in range(rng.randint(10, 80))]
    la = F.lru_all(refs, Pp)
    for m in range(1, Pp + 1):
        for k in F.FAST:
            n += 1; bad += F.FAST[k](refs, m) != C.faults(k, refs, m)
        n += 1; bad += la[m] != A.lru(refs, m).faults
print("fast-implementation check:", bad, "mismatches of", n)

# ---- 1. workloads incl. Zipf ----
WL = {"Uniform random": lambda r: C.uniform(r, L, P),
      "Phased locality": lambda r: C.phased(r, L, P),
      "Cyclic loop": lambda r: C.loop(r, L, P),
      "Zipf a=0.6": lambda r: C.zipf(r, L, P, 0.6),
      "Zipf a=0.8": lambda r: C.zipf(r, L, P, 0.8),
      "Zipf a=1.0": lambda r: C.zipf(r, L, P, 1.0),
      "Zipf a=1.2": lambda r: C.zipf(r, L, P, 1.2)}
rows = []
for w, gen in WL.items():
    for s in range(SEEDS):
        refs = gen(random.Random(1000 + s))
        for m in MS:
            for k in POL:
                rows.append((w, s, m, k, C.faults(k, refs, m) / L))
raw = pd.DataFrame(rows, columns=["workload", "seed", "frames", "policy", "fault_rate"])
raw.to_csv("workloads_raw.csv", index=False)
summ = raw.groupby(["workload", "frames", "policy"]).fault_rate.agg(["mean", "std"]).reset_index()
summ["ci95"] = 2.045 * summ["std"] / np.sqrt(SEEDS)
summ.to_csv("workloads_summary.csv", index=False)
print("workloads done", round(time.time() - t0))

# ---- 2. paired tests: best practical vs runner-up (Wilcoxon signed-rank, Holm) ----
tests = []
for w in WL:
    for m in [5, 8] if w != "Cyclic loop" else [5, 7]:
        d = raw[(raw.workload == w) & (raw.frames == m) & (raw.policy != "OPT")]
        piv = d.pivot(index="seed", columns="policy", values="fault_rate")
        order = piv.mean().sort_values().index.tolist()
        a, b = order[0], order[1]
        diff = piv[b] - piv[a]
        if (diff == 0).all():
            p = 1.0
        else:
            p = wilcoxon(piv[a], piv[b], zero_method="wilcox").pvalue
        tests.append(dict(workload=w, frames=m, best=a, runner_up=b, mean_best=piv[a].mean(),
                          mean_runner=piv[b].mean(), median_diff=diff.median(), p_raw=p))
T = pd.DataFrame(tests).sort_values("p_raw").reset_index(drop=True)
k = len(T); adj = []; run = 0
for i, p in enumerate(T.p_raw):                       # Holm step-down
    run = max(run, min(1.0, (k - i) * p)); adj.append(run)
T["p_holm"] = adj
T.to_csv("paired_tests.csv", index=False)
print(T[["workload", "frames", "best", "runner_up", "mean_best", "mean_runner", "p_holm"]].round(4).to_string())

# ---- 3. sensitivity analysis (one factor at a time) ----
sens = []
def add_sens(fam, param, val, gen, mlist):
    for s in range(SEEDS):
        refs = gen(random.Random(5000 + s))
        for m in mlist:
            for kk in POL:
                sens.append((fam, param, val, s, m, kk, C.faults(kk, refs, m) / L))
for ws in [3, 5, 8]:   add_sens("Phased", "working-set size", ws, lambda r, ws=ws: C.phased(r, L, P, ws=ws), [5, 8])
for ph in [50, 200]:   add_sens("Phased", "phase length", ph, lambda r, ph=ph: C.phased(r, L, P, phase=ph), [5, 8])
for pi in [0.8, 0.95]: add_sens("Phased", "share inside set", pi, lambda r, pi=pi: C.phased(r, L, P, p_in=pi), [5, 8])
for ln in [6, 10, 12]: add_sens("Loop", "loop length", ln, lambda r, ln=ln: C.loop(r, L, P, length=ln), [ln - 1])
for nz in [0.0, 0.10]: add_sens("Loop", "noise", nz, lambda r, nz=nz: C.loop(r, L, P, noise=nz), [7])
S = pd.DataFrame(sens, columns=["family", "param", "value", "seed", "frames", "policy", "fault_rate"])
S.to_csv("sensitivity_raw.csv", index=False)
Ssum = S.groupby(["family", "param", "value", "frames", "policy"]).fault_rate.mean().unstack("policy").reset_index()
Ssum.to_csv("sensitivity_summary.csv", index=False)
print("sensitivity done", round(time.time() - t0))

# ---- 4. anomaly census with Wilson intervals, two SC variants, uniform and Zipf ----
def census(N, length, pages, seed, dist):
    r = random.Random(seed); cnt = {kk: 0 for kk in ["FIFO", "LRU", "LFU", "SC", "SC0"]}
    for _ in range(N):
        refs = ([r.randrange(pages) for _ in range(length)] if dist == "uniform"
                else C.zipf(r, length, pages, 1.0))
        la = F.lru_all(refs, pages)
        if any(la[m + 1] > la[m] for m in range(1, pages)): cnt["LRU"] += 1
        for kk in ["FIFO", "LFU", "SC", "SC0"]:
            f = [F.FAST[kk](refs, m) for m in range(1, pages + 1)]
            if any(f[i + 1] > f[i] for i in range(len(f) - 1)): cnt[kk] += 1
    return cnt
cen = []
for dist in ["uniform", "zipf"]:
    for (length, pages, seed) in [(12, 5, 7), (20, 6, 11), (30, 8, 13)]:
        c = census(10000, length, pages, seed, dist)
        for kk, v in c.items():
            lo, hi = C.wilson(v, 10000)
            cen.append(dict(design="small", dist=dist, length=length, pages=pages, N=10000, policy=kk,
                            count=v, rate=v / 10000, lo=lo, hi=hi))
# McMaster-scale design (20 pages, longer strings), uniform, cold start
for length in [100, 400, 1600]:
    c = census(1000, length, 20, 2027 + length, "uniform")
    for kk, v in c.items():
        lo, hi = C.wilson(v, 1000)
        cen.append(dict(design="20 pages", dist="uniform", length=length, pages=20, N=1000, policy=kk,
                        count=v, rate=v / 1000, lo=lo, hi=hi))
CEN = pd.DataFrame(cen); CEN.to_csv("anomaly_census.csv", index=False)
print(CEN.pivot_table(index=["design", "dist", "length", "pages"], columns="policy", values="count").to_string())
print("census done", round(time.time() - t0))

# ---- 5. step-level inclusion analysis (uniform, length 30, 8 pages) ----
def resident_sets(steps):
    return [set(x for x in s.frames if x is not None) for s in steps]
r = random.Random(13); inc = {kk: dict(viol_pairs=0, pairs=0, strings_viol=0, anom=0, anom_and_viol=0)
                              for kk in ["FIFO", "LRU", "SC", "SC0", "LFU"]}
fn = {"FIFO": A.fifo, "LRU": A.lru, "LFU": A.lfu, "SC": A.second_chance,
      "SC0": lambda refs, m: A.second_chance(refs, m, False)}
for _ in range(10000):
    refs = [r.randrange(8) for _ in range(30)]
    for kk, f in fn.items():
        res = [f(refs, m) for m in range(1, 9)]
        sets = [resident_sets(x.steps) for x in res]
        viol = False
        for m in range(7):
            for t in range(30):
                inc[kk]["pairs"] += 1
                if not sets[m][t] <= sets[m + 1][t]:
                    inc[kk]["viol_pairs"] += 1; viol = True
        fl = [x.faults for x in res]
        an = any(fl[i + 1] > fl[i] for i in range(7))
        inc[kk]["strings_viol"] += viol; inc[kk]["anom"] += an; inc[kk]["anom_and_viol"] += an and viol
INC = pd.DataFrame(inc).T
INC["viol_rate"] = INC.viol_pairs / INC.pairs
INC["p_anom_given_viol"] = INC.anom / INC.strings_viol.replace(0, np.nan)
INC.to_csv("inclusion_analysis.csv")
print(INC.to_string())
print("all done", round(time.time() - t0), "s")
