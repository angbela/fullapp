"""Benchmark problems with known Pareto fronts.

Schaffer N.1 is the simplest 2-objective case and is used first for validation.
ZDT1 is a standard 30-variable problem with a convex front.
"""

import numpy as np

from problems.base import Problem


class SCH(Problem):
    """Schaffer N.1: f1 = x^2, f2 = (x - 2)^2. Pareto set is x in [0, 2]."""

    def __init__(self):
        super().__init__(n_var=1, n_obj=2, lower=-5.0, upper=5.0)

    def evaluate(self, X):
        x = X[:, 0]
        F = np.column_stack([x**2, (x - 2.0) ** 2])
        return F, None

    @staticmethod
    def pareto_front(n_points=200):
        x = np.linspace(0.0, 2.0, n_points)
        return np.column_stack([x**2, (x - 2.0) ** 2])


class ZDT1(Problem):
    """ZDT1: 30 variables in [0, 1]. Pareto front is f2 = 1 - sqrt(f1)."""

    def __init__(self, n_var=30):
        super().__init__(n_var=n_var, n_obj=2, lower=0.0, upper=1.0)

    def evaluate(self, X):
        f1 = X[:, 0]
        g = 1.0 + 9.0 * X[:, 1:].mean(axis=1)
        f2 = g * (1.0 - np.sqrt(f1 / g))
        return np.column_stack([f1, f2]), None

    @staticmethod
    def pareto_front(n_points=200):
        f1 = np.linspace(0.0, 1.0, n_points)
        return np.column_stack([f1, 1.0 - np.sqrt(f1)])
