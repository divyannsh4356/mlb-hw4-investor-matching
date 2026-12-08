"""Scoring rules. Matrices are manager by stock. Indices follow ascending IDs."""
from itertools import combinations

import numpy as np


def auc(scores, positive):
    """Fraction of ordered positive/negative pairs, with half credit for ties."""
    wins = scores[positive, None] - scores[~positive][None, :]
    if not wins.size:
        return np.nan
    return float(((wins > 0).sum() + 0.5 * (wins == 0).sum()) / wins.size)


def listing_tests(scores, outcomes):
    """outcomes maps stock column to (held, filed) at its first quarter-end."""
    singles, pairs = {}, {}
    for j, (held, filed) in outcomes.items():
        if (held & filed).sum() >= 3 and (~held & filed).any():
            singles[j] = auc(scores[filed, j], held[filed])
    for a, b in combinations(singles, 2):
        ha, fa = outcomes[a]
        hb, fb = outcomes[b]
        common = fa & fb
        i = np.flatnonzero(ha & ~hb & common)
        j = np.flatnonzero(hb & ~ha & common)
        if i.size and j.size:
            correct = scores[i, a, None] + scores[j, b]
            crossed = scores[i, b, None] + scores[j, a]
            pairs[a, b] = float(((correct > crossed) + 0.5 * (correct == crossed)).mean())
    return singles, pairs


def new_holdings(scores, before, after, filed, traded, actions, ties="id"):
    new = after & ~before & filed[:, None]
    popularity = before.sum(axis=0)
    eligible = np.flatnonzero(traded & ~actions & (new.sum(axis=0) >= 3))
    if not eligible.size:
        return {}, {}
    ordered = eligible[np.argsort(popularity[eligible], kind="stable")]
    if ties == "id":
        groups = np.array_split(ordered, 4)
    elif ties == "intact":
        edges = np.quantile(popularity[ordered], [.25, .5, .75])
        bins = np.searchsorted(edges, popularity[ordered], side="left")
        groups = [ordered[bins == k] for k in range(4)]
    else:
        raise ValueError(ties)
    by_manager, by_group = {}, {}
    for i in np.flatnonzero(filed):
        cells = []
        for k, group in enumerate(groups):
            js = group[~before[i, group]]
            if len(js) >= 3 and after[i, js].any() and not after[i, js].all():
                val = auc(scores[i, js], after[i, js])
                cells.append(val)
                by_group[i, k] = val
        if cells:
            by_manager[i] = np.mean(cells)
    return by_manager, by_group

