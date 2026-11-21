"""Dredging fleet problem: which dredgers to use and how to split the volume between them.

Chromosome (6 real genes, up to 3 dredger slots)
    t1, t2, t3   dredger type per slot, floored to 0..5 (A..F)
    w1, w2, w3   weights in [0, 1], converted to whole percentages that sum to 100

    A repeated type means identical dredgers, e.g. (A, A, B) is two A's and one B.
    A slot with 0% is not used.

Objectives (both minimised)
    f1 = operational duration (days)   = max over used dredgers of volume_share / productivity
    f2 = total cost (IDR)              = sum over used dredgers of days * IDR per day

There are no constraints: the percentages always sum to 100 by construction.
"""

from itertools import product

import numpy as np

from problems.base import Problem

# (code, IDR per day, productivity m3/day)
DREDGERS = [
    ("A", 430_758_394, 1133.76),
    ("B", 641_369_691, 2059.44),
    ("C", 815_026_198, 2758.56),
    ("D", 989_412_604, 3480.24),
    ("E", 1_134_342_045, 4037.04),
    ("F", 128_588_862, 1291.68),
]

MAX_DREDGERS = 3
TOTAL_PCT = 100


def _shares_to_percent(w):
    """Convert non-negative weights (n, k) to integer percentages summing to 100 per row.

    Largest-remainder rounding: floor every share, then give the leftover points to the
    largest fractional parts. A row of all zeros becomes 100% on the first slot.
    """
    w = np.array(w, dtype=float, copy=True)
    total = w.sum(axis=1)
    empty = total <= 1e-12
    w[empty] = 0.0
    w[empty, 0] = 1.0
    total = w.sum(axis=1)

    raw = TOTAL_PCT * w / total[:, None]
    base = np.floor(raw)
    leftover = (TOTAL_PCT - base.sum(axis=1)).astype(int)
    order = np.argsort(-(raw - base), axis=1, kind="stable")
    rows = np.arange(w.shape[0])
    for k in range(w.shape[1]):
        base[rows, order[:, k]] += (k < leftover)
    return base.astype(int)


class Dredging(Problem):
    def __init__(self, volume, dredgers=None):
        self.dredgers = list(DREDGERS if dredgers is None else dredgers)
        self.volume = float(volume)
        n_types = len(self.dredgers)
        self.codes = [d[0] for d in self.dredgers]
        self.rate = np.array([d[1] for d in self.dredgers], dtype=float)
        self.prod = np.array([d[2] for d in self.dredgers], dtype=float)

        lower = [0.0] * MAX_DREDGERS + [0.0] * MAX_DREDGERS
        upper = [float(n_types)] * MAX_DREDGERS + [1.0] * MAX_DREDGERS
        super().__init__(n_var=2 * MAX_DREDGERS, n_obj=2, lower=lower, upper=upper, n_constr=0)

    def decode(self, X):
        """Return (types, pct) integer arrays of shape (n, MAX_DREDGERS)."""
        types = np.minimum(np.floor(X[:, :MAX_DREDGERS]).astype(int), len(self.dredgers) - 1)
        pct = _shares_to_percent(X[:, MAX_DREDGERS:])
        return types, pct

    def objectives(self, types, pct):
        """Objectives for integer designs: arrays of dredger type and percentage, shape (n, 3)."""
        prod = self.prod[types]
        rate = self.rate[types]
        days = np.where(pct > 0, self.volume * pct / TOTAL_PCT / prod, 0.0)
        duration = days.max(axis=1)
        cost = (days * rate).sum(axis=1)
        return np.column_stack([duration, cost])

    def evaluate(self, X):
        types, pct = self.decode(X)
        return self.objectives(types, pct), None

    def plan_label(self, types_row, pct_row):
        """Readable plan such as 'A 33% + B 33% + C 34%', ordered by dredger code."""
        parts = sorted(
            (self.codes[t], p) for t, p in zip(types_row, pct_row) if p > 0
        )
        return " + ".join(f"{code} {p}%" for code, p in parts)

    def reference_front(self):
        """Exact true Pareto front, as (duration, cost) rows.

        The design space is discrete and small enough to enumerate: every dredger
        type triple times every whole-percent split of 100 into three parts.
        """
        n_types = len(self.dredgers)
        type_triples = np.array(list(product(range(n_types), repeat=MAX_DREDGERS)))
        splits = [
            (a, b, TOTAL_PCT - a - b)
            for a in range(TOTAL_PCT + 1)
            for b in range(TOTAL_PCT + 1 - a)
        ]
        splits = np.array(splits)

        types = np.repeat(type_triples, len(splits), axis=0)
        pct = np.tile(splits, (len(type_triples), 1))
        F = self.objectives(types, pct)

        # Two-objective non-dominated sweep: sorted by duration then cost, a point
        # survives only if its cost is strictly below every cost seen before it.
        order = np.lexsort((F[:, 1], F[:, 0]))
        F = F[order]
        prev_best = np.concatenate([[np.inf], np.minimum.accumulate(F[:, 1])[:-1]])
        return F[F[:, 1] < prev_best]
