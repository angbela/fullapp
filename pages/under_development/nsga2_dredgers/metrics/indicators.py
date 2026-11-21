"""Quality indicators for comparing an obtained front with a reference front."""

import numpy as np


def igd(F, reference):
    """Inverted generational distance: mean distance from each reference point to the front.

    Lower is better. Measures both convergence and coverage.
    """
    diff = reference[:, None, :] - F[None, :, :]
    return float(np.linalg.norm(diff, axis=2).min(axis=1).mean())


def igd_normalised(F, reference):
    """IGD after scaling each objective by the reference front's range.

    Makes objectives with different units (e.g. profit in thousands vs hours) comparable.
    """
    span = reference.max(axis=0) - reference.min(axis=0)
    span = np.where(span > 0, span, 1.0)
    return igd(F / span, reference / span)


def hypervolume_2d(F, ref_point):
    """Hypervolume dominated by a 2-objective front, bounded by ref_point (minimisation).

    Higher is better. Points outside the reference box are ignored.
    """
    ref = np.asarray(ref_point, dtype=float)
    pts = F[np.all(F <= ref, axis=1)]
    if pts.shape[0] == 0:
        return 0.0
    pts = pts[np.argsort(pts[:, 0], kind="stable")]

    # Keep only non-dominated points: sorted by f1 ascending, f2 must strictly decrease.
    keep = []
    best_f2 = np.inf
    for f1, f2 in pts:
        if f2 < best_f2:
            keep.append((f1, f2))
            best_f2 = f2
    keep = np.array(keep)

    next_f1 = np.append(keep[1:, 0], ref[0])
    return float(np.sum((next_f1 - keep[:, 0]) * (ref[1] - keep[:, 1])))
