"""Dominance (with Deb's constraint-handling rules) and fast non-dominated sorting."""

import numpy as np


def dominates(f_a, f_b, cv_a=0.0, cv_b=0.0):
    """True if solution a dominates solution b.

    cv is the total constraint violation (0 means feasible). Feasible beats
    infeasible, less violation beats more, and between feasible solutions
    ordinary Pareto dominance applies.
    """
    a_feasible = cv_a <= 0.0
    b_feasible = cv_b <= 0.0
    if a_feasible and not b_feasible:
        return True
    if not a_feasible and b_feasible:
        return False
    if not a_feasible and not b_feasible:
        return cv_a < cv_b
    f_a = np.asarray(f_a)
    f_b = np.asarray(f_b)
    return bool(np.all(f_a <= f_b) and np.any(f_a < f_b))


def fast_non_dominated_sort(F, CV=None):
    """Split the population into Pareto fronts.

    Returns a list of index arrays. fronts[0] is the best (non-dominated) front.
    """
    n = F.shape[0]
    if CV is None:
        CV = np.zeros(n)
    dominated_by = [[] for _ in range(n)]
    domination_count = np.zeros(n, dtype=int)

    for p in range(n):
        for q in range(p + 1, n):
            if dominates(F[p], F[q], CV[p], CV[q]):
                dominated_by[p].append(q)
                domination_count[q] += 1
            elif dominates(F[q], F[p], CV[q], CV[p]):
                dominated_by[q].append(p)
                domination_count[p] += 1

    fronts = []
    current = np.flatnonzero(domination_count == 0)
    while current.size > 0:
        fronts.append(current)
        next_front = []
        for p in current:
            for q in dominated_by[p]:
                domination_count[q] -= 1
                if domination_count[q] == 0:
                    next_front.append(q)
        current = np.array(next_front, dtype=int)
    return fronts
