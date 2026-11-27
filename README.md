# PRSim: workload dependence and Belady's anomaly in classical page replacement

Code and data for the article "Workload Dependence and Belady's Anomaly in Classical Page
Replacement: A Simulation Study" (H. F. Al-Husseini).

## Contents

| Folder | What it holds |
|---|---|
| `page_replacement/` | The simulator: `algorithms.py` (FIFO, LRU, OPT, LFU, Second Chance with `set_bit_on_load=True/False`) and `app.py` (Tkinter interface). Standard library only. |
| `experiments/` | `run_all.py` (workloads, paired tests, sensitivity analysis, anomaly census, inclusion analysis), `crossvalidate.py` (comparison with libCacheSim 0.3.5, Mattson's method and an independent LFU), `common.py` (generators, Wilson interval), `fast.py` (count-only implementations), `make_figure.py` (Figure 2). |
| `results/` | The exact files reported in the article. |

## Running

```bash
pip install -r requirements.txt
python page_replacement/app.py                 # interactive simulator
mkdir out && cd out
python ../experiments/run_all.py               # writes the CSV files (several minutes)
python ../experiments/crossvalidate.py         # writes crossvalidation.json
python ../experiments/make_figure.py           # writes fig_fault_rates_v2.png
```

## Seeds

| Experiment | Seeds |
|---|---|
| Fast implementation vs. engine check | 99 |
| Cross-validation (2,000 strings) | 2026 |
| Seven workloads, 30 strings each | 1000 to 1029 |
| Sensitivity analysis, 30 strings per setting | 5000 to 5029 |
| Small census sets (length 12 / 5 pages, 20 / 6, 30 / 8; uniform and Zipf alpha = 1) | 7, 11, 13 |
| 20-page census (lengths 100, 400, 1,600) | 2027 + length |
| Inclusion analysis (uniform, length 30, 8 pages) | 13 |

## Definitions

* LFU counts uses since loading, discards the count on eviction and breaks ties by earliest load.
* SC sets the reference bit to 1 on load and on hit (libCacheSim Clock, `init_freq=1`);
  SC-0 leaves it at 0 on load (`init_freq=0`).
* A string is anomalous for a policy if F(m+1) > F(m) for some m from 1 to P-1, starting with empty frames.

## License

MIT (see `LICENSE`).
