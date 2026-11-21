"""Problem interface used by the NSGA-II core.

To plug in a new objective function (for example a dredging model), subclass
Problem and implement `evaluate`. Constraints follow the convention g(x) <= 0
means feasible.
"""

from abc import ABC, abstractmethod

import numpy as np


class Problem(ABC):
    def __init__(self, n_var, n_obj, lower, upper, n_constr=0):
        self.n_var = n_var
        self.n_obj = n_obj
        self.n_constr = n_constr
        self.lower = np.broadcast_to(np.asarray(lower, dtype=float), (n_var,)).copy()
        self.upper = np.broadcast_to(np.asarray(upper, dtype=float), (n_var,)).copy()

    @abstractmethod
    def evaluate(self, X):
        """Evaluate a batch.

        X: array of shape (n, n_var).
        Returns (F, G): F of shape (n, n_obj) to be minimised, and G of shape
        (n, n_constr) with g <= 0 meaning feasible (G may be None if n_constr == 0).
        """
