"""Main NSGA-II loop: elitist (mu + lambda) survival with non-dominated sorting and crowding."""

from dataclasses import dataclass, field

import numpy as np

from nsga2.crowding import crowding_distance
from nsga2.dominance import fast_non_dominated_sort
from nsga2.operators import polynomial_mutation, sbx_crossover, tournament_select


@dataclass
class Result:
    X: np.ndarray
    F: np.ndarray
    CV: np.ndarray
    pareto_X: np.ndarray
    pareto_F: np.ndarray
    n_evals: int
    history: list = field(default_factory=list)


def _evaluate(problem, X):
    F, G = problem.evaluate(X)
    if problem.n_constr and G is not None:
        CV = np.maximum(G, 0.0).sum(axis=1)
    else:
        CV = np.zeros(X.shape[0])
    return F, CV


def _rank_and_crowding(F, CV):
    n = F.shape[0]
    rank = np.empty(n, dtype=int)
    crowd = np.empty(n)
    fronts = fast_non_dominated_sort(F, CV)
    for r, idx in enumerate(fronts):
        rank[idx] = r
        crowd[idx] = crowding_distance(F[idx])
    return rank, crowd, fronts


def _nsga_select(F, CV, k):
    """Indices of the k best solutions by non-dominated rank, then crowding distance."""
    chosen = []
    for idx in fast_non_dominated_sort(F, CV):
        if len(chosen) + len(idx) <= k:
            chosen.extend(idx)
        else:
            # Last front only partially fits: keep the least crowded solutions.
            d = crowding_distance(F[idx])
            order = np.argsort(-d, kind="stable")
            chosen.extend(idx[order[: k - len(chosen)]])
            break
    return np.asarray(chosen, dtype=int)


def run_nsga2(
    problem,
    pop_size=100,
    n_gen=200,
    prob_cross=0.9,
    eta_c=20.0,
    prob_mut=None,
    eta_m=20.0,
    seed=None,
    record_history=False,
    callback=None,
    elite_ratio=None,
):
    """Run NSGA-II on a Problem. Returns a Result.

    elite_ratio=None keeps the standard (mu + lambda) survival over parents and offspring.
    A value in [0, 1) instead keeps that share of the next generation from the best parents
    and fills the rest with the best offspring (0 = offspring only).

    history (if record_history) holds the objective values of the first front at
    the start of each generation, which is useful for animating convergence.
    callback(gen, X, F, CV) is called at the start of each generation (gen starts at 0)
    and once more after the last one with gen == n_gen (the final population).
    """
    if pop_size % 2 != 0:
        raise ValueError("pop_size must be even")

    rng = np.random.default_rng(seed)
    lower, upper = problem.lower, problem.upper

    X = rng.uniform(lower, upper, (pop_size, problem.n_var))
    F, CV = _evaluate(problem, X)
    n_evals = pop_size
    history = []

    for gen in range(n_gen):
        rank, crowd, _ = _rank_and_crowding(F, CV)
        if record_history:
            history.append(F[rank == 0].copy())
        if callback is not None:
            callback(gen, X, F, CV)

        parents = tournament_select(rank, crowd, pop_size, rng)
        c1, c2 = sbx_crossover(
            X[parents[0::2]], X[parents[1::2]], lower, upper, rng, eta=eta_c, prob_cross=prob_cross
        )
        X_off = polynomial_mutation(np.vstack([c1, c2]), lower, upper, rng, eta=eta_m, prob=prob_mut)
        F_off, CV_off = _evaluate(problem, X_off)
        n_evals += X_off.shape[0]

        if elite_ratio is None:
            X_all = np.vstack([X, X_off])
            F_all = np.vstack([F, F_off])
            CV_all = np.concatenate([CV, CV_off])
            chosen = _nsga_select(F_all, CV_all, pop_size)
            X, F, CV = X_all[chosen], F_all[chosen], CV_all[chosen]
        else:
            # Elites come from the best parents; the rest come from offspring only.
            n_elite = int(round(elite_ratio * pop_size))
            elite_idx = _nsga_select(F, CV, n_elite)
            off_idx = _nsga_select(F_off, CV_off, pop_size - n_elite)
            X = np.vstack([X[elite_idx], X_off[off_idx]])
            F = np.vstack([F[elite_idx], F_off[off_idx]])
            CV = np.concatenate([CV[elite_idx], CV_off[off_idx]])

    if callback is not None:
        callback(n_gen, X, F, CV)

    rank, _, _ = _rank_and_crowding(F, CV)
    pareto = (rank == 0) & (CV <= 0.0)
    return Result(
        X=X,
        F=F,
        CV=CV,
        pareto_X=X[pareto],
        pareto_F=F[pareto],
        n_evals=n_evals,
        history=history,
    )
