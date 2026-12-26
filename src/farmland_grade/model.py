"""The sums, in three steps. The test in scripts/evaluate.py uses these same functions.

1. A table: of surveyed land with this grade on the new map and this one on the old map, what share was 3a or better?
2. Nearby surveys: did they find more or less best land than the table says? The answer is moved that way, less so where surveys are few.
3. Whole sites: the 150 surveys most like this one, in expected share and in size, and what they found.
"""

from __future__ import annotations

import numpy as np

REACH = 6_000
"""Metres. How much a survey counts falls by 63% over this distance."""

PULL = 0.3
"""Draws the nearby surveys' say towards nothing where there are few of them."""

THIN = 2_000
"""Squares of 50 m (500 ha). A pair of grades with less surveyed land than this leans on the new map's grade alone."""

CELL = 500
"""Metres. The nearby surveys' say is worked out once for each square of this size."""

ALIKE = 150
"""Surveys that a site is compared with."""

LITTLE, HALF = 0.1, 0.5
LOW, HIGH = 0.01, 0.99


def nearby(xy, middle, more, weight, reach: float = REACH, pull: float = PULL) -> np.ndarray:
    """How much more best land the surveys round each point found than the table said. Surveys beyond five times ``reach`` do not count."""
    cell, back = np.unique((np.asarray(xy, float) // CELL).astype(np.int64), axis=0, return_inverse=True)
    at = cell * float(CELL) + CELL / 2
    far = np.hypot(at[:, None, 0] - middle[None, :, 0], at[:, None, 1] - middle[None, :, 1])
    w = np.where(far <= 5 * reach, weight * np.exp(-far / reach), 0)
    return ((w @ more) / (w.sum(1) + pull))[np.ravel(back)]


def alike(share: float, hectares: float, shares, sizes, many: int = ALIKE) -> np.ndarray:
    """Row numbers of the surveys most like a site: a tenth in expected share counts as much as a doubling in size."""
    far = np.hypot((np.asarray(shares) - share) / 0.1, np.log2(np.asarray(sizes) / hectares))
    return np.argsort(far, kind="stable")[:many]


def outcome(found) -> dict:
    """What those surveys found: the middle eight tenths, and how many found little, half or more."""
    f = np.asarray(found, float)
    low, mid, high = np.quantile(f, [0.1, 0.5, 0.9])
    return {"low": float(low), "middle": float(mid), "high": float(high), "little": float((f < LITTLE).mean()), "half": float((f >= HALF).mean())}
