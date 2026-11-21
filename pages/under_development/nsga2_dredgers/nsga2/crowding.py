"""Crowding distance: density estimate used to keep the front spread out."""

import numpy as np


def crowding_distance(F):
    """Crowding distance for each row of F (a single front, shape (n, m))."""
    n, m = F.shape
    distance = np.zeros(n)
    if n <= 2:
        distance[:] = np.inf
        return distance

    for j in range(m):
        order = np.argsort(F[:, j], kind="stable")
        distance[order[0]] = np.inf
        distance[order[-1]] = np.inf
        span = F[order[-1], j] - F[order[0], j]
        if span == 0.0:
            continue
        distance[order[1:-1]] += (F[order[2:], j] - F[order[:-2], j]) / span
    return distance
