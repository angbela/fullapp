"""Workshop production problem: how many chairs and tables to make in a day.

Decision variables
    chairs, tables  (units per day, continuous; each in [0, max_units])

Objectives (both minimised)
    f1 = -profit          maximise profit
    f2 = labour hours     minimise labour used

Constraint
    machine hours <= machine_limit   (feasible when g = machine_hours - limit <= 0)
"""

import numpy as np

from problems.base import Problem


class Workshop(Problem):
    def __init__(
        self,
        profit_chair=30.0,
        profit_table=50.0,
        labour_chair=2.0,
        labour_table=4.0,
        machine_chair=3.0,
        machine_table=2.0,
        machine_limit=240.0,
        max_units=120.0,
    ):
        super().__init__(n_var=2, n_obj=2, lower=0.0, upper=max_units, n_constr=1)
        self.profit_chair = profit_chair
        self.profit_table = profit_table
        self.labour_chair = labour_chair
        self.labour_table = labour_table
        self.machine_chair = machine_chair
        self.machine_table = machine_table
        self.machine_limit = machine_limit

    def evaluate(self, X):
        chairs, tables = X[:, 0], X[:, 1]
        profit = self.profit_chair * chairs + self.profit_table * tables
        labour = self.labour_chair * chairs + self.labour_table * tables
        machine = self.machine_chair * chairs + self.machine_table * tables

        F = np.column_stack([-profit, labour])
        G = (machine - self.machine_limit)[:, None]
        return F, G

    def reference_front(self, step=0.5):
        """Approximate true Pareto front on a fine grid, as (profit, labour) pairs.

        Used only for measuring how close the algorithm gets (IGD). Returned in the
        same sign convention as evaluate(): column 0 is -profit.
        """
        grid = np.arange(0.0, self.upper[0] + step / 2, step)
        c, t = np.meshgrid(grid, grid, indexing="ij")
        X = np.column_stack([c.ravel(), t.ravel()])
        F, G = self.evaluate(X)
        feasible = G[:, 0] <= 1e-9
        F = F[feasible]
        # Keep non-dominated points. Sorted by labour, a point survives only if its
        # -profit is strictly below every point with lower-or-equal labour before it.
        order = np.lexsort((F[:, 0], F[:, 1]))
        F = F[order]
        prev_best = np.concatenate([[np.inf], np.minimum.accumulate(F[:, 0])[:-1]])
        keep = F[:, 0] < prev_best - 1e-12
        return F[keep]
