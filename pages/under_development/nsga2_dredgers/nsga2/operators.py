"""Variation and selection operators: SBX crossover, polynomial mutation, binary tournament."""

import numpy as np


def sbx_crossover(p1, p2, lower, upper, rng, eta=20.0, prob_cross=0.9, prob_var=0.5):
    """Simulated binary crossover on arrays of parent pairs, shape (n_pairs, n_var)."""
    n_pairs, n_var = p1.shape
    do_cross = rng.random(n_pairs) < prob_cross
    do_var = (rng.random((n_pairs, n_var)) < prob_var) & do_cross[:, None]

    y1 = np.minimum(p1, p2)
    y2 = np.maximum(p1, p2)
    diff = y2 - y1
    valid = do_var & (diff > 1e-14)
    safe_diff = np.where(valid, diff, 1.0)
    u = rng.random((n_pairs, n_var))
    exponent = 1.0 / (eta + 1.0)

    beta = 1.0 + 2.0 * (y1 - lower) / safe_diff
    alpha = 2.0 - beta ** (-(eta + 1.0))
    betaq_lo = np.where(u <= 1.0 / alpha, (u * alpha) ** exponent, (1.0 / (2.0 - u * alpha)) ** exponent)
    c1 = 0.5 * ((y1 + y2) - betaq_lo * diff)

    beta = 1.0 + 2.0 * (upper - y2) / safe_diff
    alpha = 2.0 - beta ** (-(eta + 1.0))
    betaq_hi = np.where(u <= 1.0 / alpha, (u * alpha) ** exponent, (1.0 / (2.0 - u * alpha)) ** exponent)
    c2 = 0.5 * ((y1 + y2) + betaq_hi * diff)

    c1 = np.clip(c1, lower, upper)
    c2 = np.clip(c2, lower, upper)

    swap = rng.random((n_pairs, n_var)) < 0.5
    child1 = np.where(valid, np.where(swap, c2, c1), p1)
    child2 = np.where(valid, np.where(swap, c1, c2), p2)
    return child1, child2


def polynomial_mutation(X, lower, upper, rng, eta=20.0, prob=None):
    """Polynomial mutation applied in place-free fashion; returns a new array."""
    n, n_var = X.shape
    if prob is None:
        prob = 1.0 / n_var
    mask = rng.random((n, n_var)) < prob
    u = rng.random((n, n_var))
    span = upper - lower
    d1 = (X - lower) / span
    d2 = (upper - X) / span
    mut_pow = 1.0 / (eta + 1.0)

    low_branch = u < 0.5
    xy = np.where(low_branch, 1.0 - d1, 1.0 - d2)
    val = np.where(
        low_branch,
        2.0 * u + (1.0 - 2.0 * u) * xy ** (eta + 1.0),
        2.0 * (1.0 - u) + 2.0 * (u - 0.5) * xy ** (eta + 1.0),
    )
    deltaq = np.where(low_branch, val**mut_pow - 1.0, 1.0 - val**mut_pow)
    Y = X + mask * deltaq * span
    return np.clip(Y, lower, upper)


def tournament_select(rank, crowding, n_select, rng):
    """Binary tournament: lower rank wins, ties broken by larger crowding distance."""
    n = rank.shape[0]
    a = rng.integers(0, n, n_select)
    b = rng.integers(0, n, n_select)
    a_better = (rank[a] < rank[b]) | ((rank[a] == rank[b]) & (crowding[a] >= crowding[b]))
    return np.where(a_better, a, b)
