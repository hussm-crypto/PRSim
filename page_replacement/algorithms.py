"""
algorithms.py
-------------
Implementation of page replacement algorithms:
    FIFO, LRU, OPT, LFU, Second Chance

Each algorithm takes:
    refs     : list of requested page numbers in order (the reference string)
    n_frames : number of frames in memory
and returns a Result object holding every Step, for display in the GUI.

This file does not depend on the GUI, so it can be run and tested alone:
    python algorithms.py
"""

from dataclasses import dataclass, field
from typing import List, Optional

INF = float("inf")


# ----------------------------------------------------------------------
# Data structures
# ----------------------------------------------------------------------
@dataclass
class Step:
    """One simulation step (one page reference)."""
    index: int                      # step number (from 0)
    page: int                       # requested page
    frames: List[Optional[int]]     # frame contents after the step
    hit: bool                       # True = hit, False = page fault
    slot: int                       # frame affected by this step
    victim: Optional[int] = None    # evicted page (if any)
    marks: Optional[List[str]] = None  # extra per-frame info (reference bit / use count)
    note: str = ""                  # explanation of the step


@dataclass
class Result:
    """Result of running an algorithm on a reference string."""
    key: str
    frames_count: int
    steps: List[Step] = field(default_factory=list)

    @property
    def faults(self) -> int:
        return sum(1 for s in self.steps if not s.hit)

    @property
    def hits(self) -> int:
        return len(self.steps) - self.faults

    @property
    def hit_ratio(self) -> float:
        return (self.hits / len(self.steps) * 100) if self.steps else 0.0

    @property
    def fault_ratio(self) -> float:
        return (self.faults / len(self.steps) * 100) if self.steps else 0.0


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _empty_slot(frames):
    """Return the first empty frame, or -1 if memory is full."""
    for i, f in enumerate(frames):
        if f is None:
            return i
    return -1


def _hit_note(p):
    return f"Page {p} is in memory -> hit, no load needed."


def _free_note(p, slot):
    return f"Page {p} is not in memory -> page fault, loaded into empty frame {slot + 1}."


def _replace_note(p, victim, reason):
    return (f"Page {p} is not in memory and memory is full -> page fault, "
            f"page {victim} evicted {reason}.")


# ----------------------------------------------------------------------
# 1) FIFO: first in, first out
# ----------------------------------------------------------------------
def fifo(refs, n_frames):
    frames = [None] * n_frames
    queue = []          # frame numbers in order of their pages' arrival
    result = Result("FIFO", n_frames)

    for i, p in enumerate(refs):
        if p in frames:                                   # hit
            result.steps.append(Step(i, p, frames[:], True, frames.index(p),
                                     note=_hit_note(p)))
            continue

        slot = _empty_slot(frames)
        if slot != -1:                                    # an empty frame exists
            victim, note = None, _free_note(p, slot)
        else:                                             # evict the oldest arrival
            slot = queue.pop(0)
            victim = frames[slot]
            note = _replace_note(p, victim, "because it arrived in memory first")

        frames[slot] = p
        queue.append(slot)
        result.steps.append(Step(i, p, frames[:], False, slot, victim, note=note))
    return result


# ----------------------------------------------------------------------
# 2) LRU: least recently used
# ----------------------------------------------------------------------
def lru(refs, n_frames):
    frames = [None] * n_frames
    last_used = {}      # page -> last step it was used
    result = Result("LRU", n_frames)

    for i, p in enumerate(refs):
        if p in frames:
            last_used[p] = i
            result.steps.append(Step(i, p, frames[:], True, frames.index(p),
                                     note=_hit_note(p) + " (its last-use time was updated)"))
            continue

        slot = _empty_slot(frames)
        if slot != -1:
            victim, note = None, _free_note(p, slot)
        else:
            # page whose last use is oldest
            slot = min(range(n_frames), key=lambda k: last_used[frames[k]])
            victim = frames[slot]
            note = _replace_note(
                p, victim,
                f"because it was used least recently (last used at step {last_used[victim] + 1})")
            del last_used[victim]

        frames[slot] = p
        last_used[p] = i
        result.steps.append(Step(i, p, frames[:], False, slot, victim, note=note))
    return result


# ----------------------------------------------------------------------
# 3) OPT: optimal replacement (looks into the future)
# ----------------------------------------------------------------------
def optimal(refs, n_frames):
    frames = [None] * n_frames
    result = Result("OPT", n_frames)

    def next_use(page, current):
        """Next step at which the page is referenced, or INF if never."""
        for j in range(current + 1, len(refs)):
            if refs[j] == page:
                return j
        return INF

    for i, p in enumerate(refs):
        if p in frames:
            result.steps.append(Step(i, p, frames[:], True, frames.index(p),
                                     note=_hit_note(p)))
            continue

        slot = _empty_slot(frames)
        if slot != -1:
            victim, note = None, _free_note(p, slot)
        else:
            uses = [next_use(f, i) for f in frames]
            slot = max(range(n_frames), key=lambda k: uses[k])   # farthest next use
            victim = frames[slot]
            if uses[slot] == INF:
                reason = "because it is never referenced again"
            else:
                reason = f"because its next reference is the farthest (at step {uses[slot] + 1})"
            note = _replace_note(p, victim, reason)

        frames[slot] = p
        result.steps.append(Step(i, p, frames[:], False, slot, victim, note=note))
    return result


# ----------------------------------------------------------------------
# 4) LFU: least frequently used
#    ties are broken by evicting the oldest arrival (FIFO)
# ----------------------------------------------------------------------
def lfu(refs, n_frames):
    frames = [None] * n_frames
    count = {}          # page -> use count since it was loaded
    loaded_at = {}      # page -> step it was loaded (tie-break)
    result = Result("LFU", n_frames)

    def marks():
        return [f"×{count[f]}" if f is not None else "" for f in frames]

    for i, p in enumerate(refs):
        if p in frames:
            count[p] += 1
            result.steps.append(Step(i, p, frames[:], True, frames.index(p), marks=marks(),
                                     note=_hit_note(p) + f", its use count is now {count[p]}"))
            continue

        slot = _empty_slot(frames)
        if slot != -1:
            victim, note = None, _free_note(p, slot)
        else:
            slot = min(range(n_frames),
                       key=lambda k: (count[frames[k]], loaded_at[frames[k]]))
            victim = frames[slot]
            least = count[victim]
            tie = sum(1 for f in frames if count[f] == least) > 1
            reason = f"because it is least frequently used (count = {least})"
            if tie:
                reason += "; the tie was broken by oldest arrival"
            note = _replace_note(p, victim, reason)
            del count[victim], loaded_at[victim]

        frames[slot] = p
        count[p] = 1
        loaded_at[p] = i
        result.steps.append(Step(i, p, frames[:], False, slot, victim, marks=marks(), note=note))
    return result


# ----------------------------------------------------------------------
# 5) Second Chance (FIFO + reference bit)
#    - loading or using a page sets its reference bit R = 1
#    - on replacement the pointer sweeps the frames circularly:
#      R = 1 is cleared (second chance); R = 0 is replaced.
# ----------------------------------------------------------------------
def second_chance(refs, n_frames, set_bit_on_load=True):
    """Second Chance (Clock). set_bit_on_load=True is the classical textbook variant used by the GUI;
    False loads new pages with R = 0 (used only in the experiments)."""
    frames = [None] * n_frames
    bits = [0] * n_frames
    pointer = 0
    result = Result("SC", n_frames)

    def marks():
        return [f"R={bits[k]}" if frames[k] is not None else "" for k in range(n_frames)]

    for i, p in enumerate(refs):
        if p in frames:
            s = frames.index(p)
            bits[s] = 1
            result.steps.append(Step(i, p, frames[:], True, s, marks=marks(),
                                     note=_hit_note(p) + ", its reference bit is now 1"))
            continue

        slot = _empty_slot(frames)
        if slot != -1:
            victim, note = None, _free_note(p, slot)
            pointer = (slot + 1) % n_frames
        else:
            spared = []
            while bits[pointer] == 1:            # give a second chance
                bits[pointer] = 0
                spared.append(frames[pointer])
                pointer = (pointer + 1) % n_frames
            slot = pointer
            victim = frames[slot]
            reason = "because its reference bit = 0"
            if spared:
                reason += (", after giving pages ("
                           + ", ".join(str(x) for x in spared) + ") a second chance and clearing their bits")
            note = _replace_note(p, victim, reason)
            pointer = (slot + 1) % n_frames

        frames[slot] = p
        bits[slot] = 1 if set_bit_on_load else 0
        result.steps.append(Step(i, p, frames[:], False, slot, victim, marks=marks(), note=note))
    return result


# ----------------------------------------------------------------------
# Algorithm registry (used by the GUI)
# ----------------------------------------------------------------------
ALGORITHMS = {
    "FIFO": ("FIFO — First In, First Out", fifo),
    "LRU":  ("LRU — Least Recently Used", lru),
    "OPT":  ("OPT — Optimal Replacement", optimal),
    "LFU":  ("LFU — Least Frequently Used", lfu),
    "SC":   ("Second Chance (Clock)", second_chance),
}


def run_algorithm(key, refs, n_frames) -> Result:
    return ALGORITHMS[key][1](refs, n_frames)


# ----------------------------------------------------------------------
# Parse the reference string typed by the user
# accepts spaces, commas, semicolons, dashes, tabs or newlines
# ----------------------------------------------------------------------


def parse_reference_string(text):
    cleaned = text
    for sep in [",", ";", "-", "\t", "\n"]:
        cleaned = cleaned.replace(sep, " ")
    parts = cleaned.split()
    if not parts:
        raise ValueError("Please enter a reference string, e.g. 7 0 1 2 0 3")
    refs = []
    for part in parts:
        if not (part.isascii() and part.isdigit()):
            raise ValueError(f"'{part}' is not valid: page numbers must be non-negative integers.")
        refs.append(int(part))
    return refs


# ----------------------------------------------------------------------
# Quick command-line test
# ----------------------------------------------------------------------
if __name__ == "__main__":
    sample = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    print("Reference string:", sample, "| frames: 3\n")
    for key in ALGORITHMS:
        r = run_algorithm(key, sample, 3)
        print(f"{key:5}  faults = {r.faults:2}   hits = {r.hits:2}   hit ratio = {r.hit_ratio:.1f}%")
