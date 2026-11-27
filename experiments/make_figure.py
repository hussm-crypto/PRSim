"""Redraws Figure 2 (fig_fault_rates_v2.png) from workloads_summary.csv in the current folder."""
import matplotlib.pyplot as plt
import pandas as pd

W = pd.read_csv("workloads_summary.csv")
cols = {"FIFO": "#3b82f6", "LRU": "#059669", "OPT": "#111111", "LFU": "#d97706", "SC": "#a855f7"}
names = {"FIFO": "FIFO", "LRU": "LRU", "OPT": "OPT", "LFU": "LFU", "SC": "Second Chance"}
mk = {"FIFO": "o", "LRU": "s", "OPT": "D", "LFU": "^", "SC": "v"}
wls = [("Uniform random", "Uniform random"), ("Phased locality", "Phased locality"),
       ("Cyclic loop", "Cyclic loop (8 pages)"), ("Zipf a=1.0", "Zipf, α = 1.0")]

fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.0), sharey=True, sharex=True)
for i, (ax, (w, title)) in enumerate(zip(axes.flat, wls)):
    s = W[(W.workload == w) & (W.frames >= 2)]
    for k in ["FIFO", "LRU", "LFU", "SC", "OPT"]:
        d = s[s.policy == k]
        ax.errorbar(d.frames, d["mean"], yerr=d.ci95, color=cols[k], marker=mk[k], ms=3,
                    lw=1.0 if k == "OPT" else 1.2, ls="--" if k == "OPT" else "-", label=names[k])
    ax.set_title(title, loc="left")
    ax.set_xticks([2, 4, 6, 8, 10, 12])
    ax.set_ylim(0, 1.04)
    ax.text(-0.15, 1.05, "abcd"[i], transform=ax.transAxes, weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
for ax in axes[1]:
    ax.set_xlabel("Number of frames")
for ax in axes[:, 0]:
    ax.set_ylabel("Page-fault rate")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=5, frameon=False)
fig.subplots_adjust(wspace=0.08, hspace=0.32, bottom=0.16)
fig.savefig("fig_fault_rates_v2.png", dpi=300)
