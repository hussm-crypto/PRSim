"""
app.py
------
Graphical user interface of the Page Replacement Algorithms Simulator.
Run:
    python app.py
"""

import random
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox

from algorithms import ALGORITHMS, run_algorithm, parse_reference_string

# ======================================================================
# Settings you may edit
# ======================================================================
APP_TITLE = "Page Replacement Algorithms Simulator"
COURSE = "Course: Operating Systems"
AUTHOR = ""          # write your name here to show it in the header

DEFAULT_REFS = "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1"   # string shown when the program starts
MAX_FRAMES = 10
MAX_REFS = 60
LABEL_W = 100        # width of the row-label column
CELL_W = 54          # width of each reference column
PLAY_DELAY = 700     # auto-play speed (milliseconds)

COLORS = {
    "bg": "#f1f5f9", "card": "#ffffff", "primary": "#1e3a5f", "accent": "#2563eb",
    "text": "#0f172a", "muted": "#64748b", "border": "#cbd5e1",
    "hit": "#16a34a", "hit_bg": "#dcfce7", "fault": "#dc2626", "fault_bg": "#fee2e2",
    "current": "#f59e0b", "pending": "#cbd5e1",
}
ALGO_COLORS = {"FIFO": "#3b82f6", "LRU": "#10b981", "OPT": "#8b5cf6",
               "LFU": "#f59e0b", "SC": "#ef4444"}


def pick_font_family(root):
    families = set(tkfont.families(root))
    for name in ("Segoe UI", "Tahoma", "Arial", "DejaVu Sans"):
        if name in families:
            return name
    return "TkDefaultFont"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1200x720")
        self.minsize(950, 600)
        self.configure(bg=COLORS["bg"])
        try:
            self.state("zoomed")          # maximise on Windows
        except tk.TclError:
            pass

        f = pick_font_family(self)
        self.F = {"normal": (f, 11), "bold": (f, 11, "bold"), "small": (f, 9),
                  "title": (f, 18, "bold"), "big": (f, 22, "bold"),
                  "h2": (f, 13, "bold"), "cell": (f, 12, "bold"), "mark": (f, 8)}

        # simulation state
        self.result = None       # result of the current algorithm
        self.signature = None    # inputs that produced the result
        self.visible = 0         # number of steps shown
        self.after_id = None     # auto-play timer

        self.refs_var = tk.StringVar(value=DEFAULT_REFS)
        self.frames_var = tk.IntVar(value=3)
        self.algo_var = tk.StringVar(value=ALGORITHMS["FIFO"][0])

        self._setup_style()
        self._build_header()

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)
        self.tab_sim = ttk.Frame(nb)
        self.tab_cmp = ttk.Frame(nb)
        nb.add(self.tab_sim, text="  Simulation  ")
        nb.add(self.tab_cmp, text="  Compare Algorithms  ")
        nb.select(self.tab_sim)

        self._build_sim_tab()
        self._build_cmp_tab()

    # ------------------------------------------------------------------
    # Style and header
    # ------------------------------------------------------------------
    def _setup_style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=self.F["normal"], background=COLORS["bg"], foreground=COLORS["text"])
        s.configure("Card.TFrame", background=COLORS["card"])
        s.configure("Card.TLabel", background=COLORS["card"])
        s.configure("TNotebook", background=COLORS["bg"], tabposition="nw", borderwidth=0)
        s.configure("TNotebook.Tab", font=self.F["bold"], padding=(18, 8))
        s.map("TNotebook.Tab", background=[("selected", COLORS["card"])],
              foreground=[("selected", COLORS["accent"])])
        s.configure("Accent.TButton", font=self.F["bold"], foreground="white",
                    background=COLORS["accent"], padding=(14, 6), borderwidth=0)
        s.map("Accent.TButton", background=[("active", "#1d4ed8")])
        s.configure("TButton", padding=(10, 5))
        s.configure("Treeview", font=self.F["normal"], rowheight=32)
        s.configure("Treeview.Heading", font=self.F["bold"], background=COLORS["primary"],
                    foreground="white")

    def _build_header(self):
        header = tk.Frame(self, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(header, text=APP_TITLE, font=self.F["title"], fg="white",
                 bg=COLORS["primary"]).pack(anchor="w", padx=20, pady=(10, 0))
        sub = COURSE + (f"   |   Prepared by: {AUTHOR}" if AUTHOR else "")
        tk.Label(header, text=sub, fg="#cbd5e1", bg=COLORS["primary"]
                 ).pack(anchor="w", padx=20, pady=(0, 10))

    def _card(self, parent, **pack):
        frame = ttk.Frame(parent, style="Card.TFrame", padding=10)
        frame.pack(**pack)
        return frame

    # ==================================================================
    # Simulation tab
    # ==================================================================
    def _build_sim_tab(self):
        t = self.tab_sim

        # ---------- inputs and buttons ----------
        ctrl = self._card(t, fill="x", pady=(8, 6))
        row1 = ttk.Frame(ctrl, style="Card.TFrame")
        row1.pack(fill="x", pady=(0, 8))
        ttk.Label(row1, text="Reference string:", style="Card.TLabel",
                  font=self.F["bold"]).pack(side="left")
        ttk.Button(row1, text="Random string", command=self.random_example).pack(side="right", padx=3)
        ttk.Spinbox(row1, from_=1, to=MAX_FRAMES, textvariable=self.frames_var, width=4,
                    font=self.F["cell"], justify="center").pack(side="right", padx=(0, 12))
        ttk.Label(row1, text="Frames:", style="Card.TLabel",
                  font=self.F["bold"]).pack(side="right", padx=(12, 6))
        ttk.Entry(row1, textvariable=self.refs_var, font=self.F["cell"],
                  justify="center").pack(side="left", fill="x", expand=True, padx=8)

        row2 = ttk.Frame(ctrl, style="Card.TFrame")
        row2.pack(fill="x")
        ttk.Label(row2, text="Algorithm:", style="Card.TLabel",
                  font=self.F["bold"]).pack(side="left")
        combo = ttk.Combobox(row2, textvariable=self.algo_var, state="readonly", width=32,
                             values=[v[0] for v in ALGORITHMS.values()])
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", lambda e: self.result and self.run_full())

        ttk.Button(row2, text="▶  Run", style="Accent.TButton",
                   command=self.run_full).pack(side="left", padx=(12, 3))
        ttk.Button(row2, text="Next step", command=self.next_step).pack(side="left", padx=3)
        self.play_btn = ttk.Button(row2, text="Auto play", command=self.toggle_play)
        self.play_btn.pack(side="left", padx=3)
        ttk.Button(row2, text="Reset", command=self.reset).pack(side="left", padx=3)


        # ---------- result cards ----------
        cards = ttk.Frame(t)
        cards.pack(fill="x", pady=(0, 6))
        self.stats = {}
        for key, title, color in [("faults", "Page faults", COLORS["fault"]),
                                  ("hits", "Hits", COLORS["hit"]),
                                  ("hit_ratio", "Hit ratio", COLORS["accent"]),
                                  ("fault_ratio", "Fault ratio", COLORS["current"]),
                                  ("progress", "Step", COLORS["primary"])]:
            c = tk.Frame(cards, bg=COLORS["card"], highlightbackground=COLORS["border"],
                         highlightthickness=1)
            c.pack(side="left", fill="x", expand=True, padx=3)
            tk.Frame(c, bg=color, width=6).pack(side="left", fill="y")
            tk.Label(c, text=title, font=self.F["small"], fg=COLORS["muted"],
                     bg=COLORS["card"]).pack(anchor="w", padx=10, pady=(6, 0))
            lbl = tk.Label(c, text="—", font=self.F["big"], fg=color, bg=COLORS["card"])
            lbl.pack(anchor="w", padx=10, pady=(0, 6))
            self.stats[key] = lbl

        # ---------- simulation grid ----------
        grid_card = self._card(t, fill="both", expand=True)
        area = tk.Frame(grid_card, bg=COLORS["card"])
        area.pack(fill="both", expand=True)
        self.label_canvas = tk.Canvas(area, bg=COLORS["card"], highlightthickness=0,
                                      width=LABEL_W + 10)
        self.label_canvas.pack(side="left", fill="y")
        self.canvas = tk.Canvas(area, bg=COLORS["card"], highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        xbar = ttk.Scrollbar(grid_card, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=xbar.set)
        xbar.pack(fill="x")
        self.canvas.bind("<Configure>", lambda e: self.draw_grid())

        # colour legend
        legend = ttk.Frame(grid_card, style="Card.TFrame")
        legend.pack(fill="x", pady=(6, 0))
        for bg, fg, text in [(COLORS["hit_bg"], COLORS["hit"], "Hit"),
                             (COLORS["fault_bg"], COLORS["fault"], "Page fault"),
                             (COLORS["card"], COLORS["current"], "Current step")]:
            tk.Label(legend, width=2, bg=bg, highlightbackground=fg,
                     highlightthickness=2).pack(side="left", padx=(12, 4))
            tk.Label(legend, text=text, font=self.F["small"], bg=COLORS["card"]).pack(side="left")
        tk.Label(legend, text="R = reference bit (Second Chance)   |   × = use count (LFU)",
                 font=self.F["small"], fg=COLORS["muted"], bg=COLORS["card"]).pack(side="right")

    # ------------------------------------------------------------------
    # Simulation logic
    # ------------------------------------------------------------------
    def algo_key(self):
        for key, (label, _) in ALGORITHMS.items():
            if label == self.algo_var.get():
                return key
        return "FIFO"

    def read_inputs(self):
        """Read and validate the inputs. Return (refs, n), or None on error."""
        try:
            refs = parse_reference_string(self.refs_var.get())
        except ValueError as e:
            messagebox.showerror("Input error", str(e))
            return None
        try:
            n = int(self.frames_var.get())
        except (ValueError, tk.TclError):
            messagebox.showerror("Input error", "The number of frames must be an integer.")
            return None
        if len(refs) > MAX_REFS:
            messagebox.showerror("Input error", f"The reference string may hold at most {MAX_REFS} references.")
            return None
        if not 1 <= n <= MAX_FRAMES:
            messagebox.showerror("Input error", f"The number of frames must be between 1 and {MAX_FRAMES}.")
            return None
        return refs, n

    def prepare(self):
        """Run the algorithm when the inputs change. Return False on an input error."""
        data = self.read_inputs()
        if data is None:
            return False
        refs, n = data
        sig = (tuple(refs), n, self.algo_key())
        if sig != self.signature:
            self.result = run_algorithm(self.algo_key(), refs, n)
            self.signature = sig
            self.visible = 0
        return True

    def run_full(self):
        self.stop_play()
        self.signature = None                       # always re-run
        if self.prepare():
            self.visible = len(self.result.steps)
            self.refresh()

    def next_step(self):
        self.stop_play()
        if self.prepare():
            if self.visible >= len(self.result.steps):
                self.visible = 0
            self.visible += 1
            self.refresh()

    def toggle_play(self):
        if self.after_id:
            self.stop_play()
            return
        if not self.prepare():
            return
        if self.visible >= len(self.result.steps):
            self.visible = 0
        self.play_btn.configure(text="Stop")
        self.tick()

    def tick(self):
        if self.visible < len(self.result.steps):
            self.visible += 1
            self.refresh()
            self.after_id = self.after(PLAY_DELAY, self.tick)
        else:
            self.stop_play()

    def stop_play(self):
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.play_btn.configure(text="Auto play")

    def reset(self):
        self.stop_play()
        self.visible = 0
        self.refresh()

    def random_example(self):
        self.refs_var.set(" ".join(str(random.randint(0, 7)) for _ in range(random.randint(12, 20))))
        self.run_full()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def refresh(self):
        self.draw_grid()
        self.update_stats()

    def update_stats(self):
        if self.result is None:
            return
        shown = self.result.steps[:self.visible]
        total = len(shown)
        faults = sum(1 for s in shown if not s.hit)
        hits = total - faults
        self.stats["faults"].configure(text=str(faults))
        self.stats["hits"].configure(text=str(hits))
        self.stats["hit_ratio"].configure(text=f"{hits / total * 100 if total else 0:.1f}%")
        self.stats["fault_ratio"].configure(text=f"{faults / total * 100 if total else 0:.1f}%")
        self.stats["progress"].configure(text=f"{self.visible} / {len(self.result.steps)}")

    def draw_grid(self):
        c, lc = self.canvas, self.label_canvas
        c.delete("all")
        lc.delete("all")
        if self.result is None:
            c.create_text(max(c.winfo_width() // 2 - 50, 300), 120, font=self.F["h2"],
                          fill=COLORS["muted"], text="Enter a reference string, then press Run")
            return

        steps, n = self.result.steps, self.result.frames_count
        rows = n + 3                                   # reference + frames + result + evicted
        CH = max(26, min(44, (c.winfo_height() - 20) // rows))
        y0, left = 10, 4

        # row labels (fixed, do not scroll)
        labels = ["Reference"] + [f"Frame {k + 1}" for k in range(n)] + ["Result", "Evicted"]
        for r, text in enumerate(labels):
            y = y0 + r * CH
            lc.create_rectangle(8, y, 8 + LABEL_W, y + CH, fill="#e2e8f0", outline=COLORS["border"])
            lc.create_text(8 + LABEL_W / 2, y + CH / 2, text=text, font=self.F["bold"],
                           fill=COLORS["primary"])

        def cell(x, r, text, fill, color, font=None):
            y = y0 + r * CH
            c.create_rectangle(x, y, x + CELL_W, y + CH, fill=fill, outline=COLORS["border"])
            if text:
                c.create_text(x + CELL_W / 2, y + CH / 2, text=text, font=font or self.F["cell"],
                              fill=color)

        for j, s in enumerate(steps):
            x = left + j * CELL_W
            shown = j < self.visible
            cell(x, 0, str(s.page), COLORS["primary"] if shown else COLORS["pending"], "white")
            if not shown:
                for r in range(1, rows):
                    cell(x, r, "", "#f8fafc", "")
                continue

            for r in range(n):                         # frames
                val = s.frames[r]
                if r == s.slot:
                    fill = COLORS["hit_bg"] if s.hit else COLORS["fault_bg"]
                    color = COLORS["hit"] if s.hit else COLORS["fault"]
                else:
                    fill, color = COLORS["card"], COLORS["text"]
                cell(x, r + 1, "", fill, color)
                if val is not None:
                    y = y0 + (r + 1) * CH
                    c.create_text(x + CELL_W / 2, y + CH / 2 - (5 if s.marks else 0),
                                  text=str(val), font=self.F["cell"], fill=color)
                    if s.marks:
                        c.create_text(x + CELL_W / 2, y + CH - 8, text=s.marks[r],
                                      font=self.F["mark"], fill=COLORS["muted"])

            cell(x, n + 1, "✓" if s.hit else "✗",
                 COLORS["hit_bg"] if s.hit else COLORS["fault_bg"],
                 COLORS["hit"] if s.hit else COLORS["fault"])
            cell(x, n + 2, "—" if s.victim is None else str(s.victim),
                 COLORS["card"], COLORS["fault"], self.F["bold"])

        if self.visible:                               # outline of the current step
            x = left + (self.visible - 1) * CELL_W
            c.create_rectangle(x + 1, y0 + 1, x + CELL_W - 1, y0 + rows * CH - 1,
                               outline=COLORS["current"], width=3)

        total_w = left + len(steps) * CELL_W + 10
        c.configure(scrollregion=(0, 0, total_w, y0 + rows * CH + 10))
        if self.visible and total_w > c.winfo_width():
            c.xview_moveto(max(0, (left + self.visible * CELL_W - c.winfo_width() * 0.7) / total_w))

    # ==================================================================
    # Comparison tab
    # ==================================================================
    def _build_cmp_tab(self):
        t = self.tab_cmp
        top = self._card(t, fill="x", pady=(8, 6))
        ttk.Button(top, text="Compare all algorithms", style="Accent.TButton",
                   command=self.compare).pack(side="left")
        ttk.Label(top, style="Card.TLabel", foreground=COLORS["muted"],
                  text="Uses the reference string and number of frames entered in the Simulation tab.",
                  ).pack(side="left", padx=12)

        body = ttk.Frame(t)
        body.pack(fill="both", expand=True)

        table_card = self._card(body, side="left", fill="y", padx=(0, 6))
        cols = ("name", "faults", "hits", "hit_ratio", "fault_ratio")
        heads = {"name": "Algorithm", "faults": "Faults", "hits": "Hits",
                 "hit_ratio": "Hit %", "fault_ratio": "Fault %"}
        widths = {"name": 300, "faults": 85, "hits": 80, "hit_ratio": 90, "fault_ratio": 90}
        self.tree = ttk.Treeview(table_card, columns=cols, show="headings", height=6)
        for col in cols:
            self.tree.heading(col, text=heads[col])
            self.tree.column(col, width=widths[col], anchor="center")
        self.tree.column("name", anchor="w")
        self.tree.tag_configure("best", background=COLORS["hit_bg"])
        self.tree.pack(fill="x")
        self.summary = tk.Label(table_card, justify="left", anchor="nw", font=self.F["normal"],
                                bg=COLORS["card"], wraplength=600)
        self.summary.pack(fill="both", expand=True, pady=(12, 0))

        chart_card = self._card(body, side="left", fill="both", expand=True)
        self.chart = tk.Canvas(chart_card, bg=COLORS["card"], highlightthickness=0)
        self.chart.pack(fill="both", expand=True)
        self.chart.bind("<Configure>", lambda e: self.draw_chart())
        self.cmp_results = None

    def compare(self):
        data = self.read_inputs()
        if data is None:
            return
        refs, n = data
        self.cmp_results = {k: run_algorithm(k, refs, n) for k in ALGORITHMS}

        self.tree.delete(*self.tree.get_children())
        best = min(r.faults for r in self.cmp_results.values())
        for k, r in self.cmp_results.items():
            self.tree.insert("", "end", tags=("best",) if r.faults == best else (),
                             values=(ALGORITHMS[k][0], r.faults, r.hits,
                                     f"{r.hit_ratio:.1f}%", f"{r.fault_ratio:.1f}%"))

        practical = {k: r.faults for k, r in self.cmp_results.items() if k != "OPT"}
        best_p, worst_p = min(practical.values()), max(practical.values())
        best_names = " and ".join(k for k, v in practical.items() if v == best_p)
        worst_names = " and ".join(k for k, v in practical.items() if v == worst_p)
        self.summary.configure(text=(
            f"References: {len(refs)}   |   Frames: {n}\n\n"
            f"• OPT made {self.cmp_results['OPT'].faults} faults, the lowest number possible.\n"
            f"• Best practical algorithm: {best_names} with {best_p} faults.\n"
            f"• Most faults: {worst_names} with {worst_p} faults."))
        self.draw_chart()

    def draw_chart(self):
        c = self.chart
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if not self.cmp_results:
            c.create_text(w / 2, h / 2, text="Press \"Compare all algorithms\" to draw the chart",
                          font=self.F["h2"], fill=COLORS["muted"])
            return
        c.create_text(20, 22, text="Page faults per algorithm", anchor="w",
                      font=self.F["h2"], fill=COLORS["primary"])
        pad_l, pad_r, pad_t, pad_b = 40, 30, 60, 60
        max_v = max(r.faults for r in self.cmp_results.values()) or 1
        plot_h = h - pad_t - pad_b
        slot = (w - pad_l - pad_r) / len(self.cmp_results)
        bar_w = min(90, slot * 0.55)
        base = h - pad_b
        for i, (k, r) in enumerate(self.cmp_results.items()):
            cx = pad_l + slot * (i + 0.5)
            y = base - plot_h * r.faults / max_v
            c.create_rectangle(cx - bar_w / 2, y, cx + bar_w / 2, base, fill=ALGO_COLORS[k], outline="")
            c.create_text(cx, y - 12, text=str(r.faults), font=self.F["bold"], fill=COLORS["text"])
            c.create_text(cx, base + 22, text="Second\nChance" if k == "SC" else k,
                          font=self.F["bold"], fill=COLORS["text"])
        c.create_line(pad_l, base, w - pad_r, base, fill=COLORS["text"])


if __name__ == "__main__":
    try:                                   # sharp text on high-DPI Windows screens
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    App().mainloop()
