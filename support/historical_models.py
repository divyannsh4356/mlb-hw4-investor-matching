"""First-round experiment variants, including the committed reference model."""
from make_vectors import similarity, factors, embed_with_slack, unit, standard, CUTOFF, PROFILE_CLIP
import pandas as pd
import re
import numpy as np

def fit_vectors(data, cutoff, method="profile_peers", through="2026-06-30"):
    held, value, hist = data.snapshot(cutoff)
    fit = (data.listed <= cutoff) & held.any(axis=0)
    x = held[:, fit].astype(float)
    if method == "random":
        rng = np.random.default_rng(401)
        # Separate per-stock random draws from manager draws, independent of feature data.
        return unit(rng.normal(size=(len(x),16))), unit(rng.normal(size=(len(fit),16)))
    breadth = standard(np.log1p(x.sum(axis=1)))
    pop = np.log1p(held.sum(axis=0))
    if method in ("popularity", "breadth"):
        a = np.zeros((len(x),14))
        b = np.zeros((len(fit),14))
        a[:,0] = breadth if method == "breadth" else 1
        b[:,0] = pop if method == "popularity" else 1
        return embed_with_slack(a, b)
    # Preserve relative overweights in uncommon stocks. Compress position dollars
    # within each portfolio before mixing them with presence/absence.
    weighted = np.log1p(value[:,fit] / np.maximum(value.sum(axis=1,keepdims=True), 1) * 100)
    history = sum(h.astype(float) for h, _, _ in hist)
    reports = sum(f.astype(float) for _, _, f in hist)
    avg = history[:,fit] / np.maximum(reports[:,None], 1)
    signal = (.55*x + .25*avg + .20*weighted) / (.08 + x.mean(0))**.35
    residual = signal - signal.mean(0)
    residual -= residual.mean(1,keepdims=True)
    kernel_kind = {"industry":"industry", "text":"text", "sector_hybrid":"industry"}.get(method, "mixed")
    if kernel_kind == "mixed":
        kernel = similarity(data,cutoff,fit,"industry",through) + 10*similarity(data,cutoff,fit,"text",through)
    else:
        kernel = similarity(data, cutoff, fit, kernel_kind, through)
    affinity = (residual @ kernel) / (1 + kernel.sum(0))
    if method in ("profile_blend","profile_peers","profile_joint","profile_shrink"):
        text = similarity(data, cutoff, fit, "text", through)
        industry = similarity(data, cutoff, fit, "industry", through)
        def peer_score(weights):
            return residual @ weights / np.maximum(weights.sum(0), .01)
        affinity = .5*peer_score(text) + .5*peer_score(industry)
        if method != "profile_blend":
            # Past IPO ownership is sparse. Scale each matched issuer's contribution
            # by the number of past IPO comparables rather than the whole universe.
            peers = (data.listed[fit] != "")
            if peers.any():
                w = industry[peers] + text[peers]
                hx = x[:,peers]
                hx = (hx-hx.mean(0)) / (.02+hx.mean(0))**.5
                matched = hx @ w / (4+w.sum(0))
                affinity += matched
    if method == "industry":
        # Average exposure to each industry; no popularity or breadth intercepts.
        # Fit projection on established/training issuers, then apply it to each IPO.
        u, s, _ = factors(affinity[:,fit], 14)
        return embed_with_slack(u*np.sqrt(s), (affinity.T @ u)/np.sqrt(np.maximum(s,1e-9)))
    training = residual
    if method == "svd":
        training = x
    elif method in ("graph", "repurchase") or method.startswith("profile"):
        # Estimate each stock from OTHER stocks. Regularization keeps rare stocks
        # from receiving unstable regression coefficients.
        gram = residual.T @ residual
        inv = np.linalg.inv(gram + np.eye(len(gram))*.5*np.mean(np.diag(gram)))
        neighbours = -inv / np.diag(inv)
        np.fill_diagonal(neighbours, 0.)
        training = residual @ neighbours
        if method == "repurchase":
            training += .6*avg
    k = 11 if method == "profile_deal" else 12
    basis = training
    if method == "profile_joint":
        companion = affinity[:,fit]
        weight = .5*np.linalg.norm(training)/max(np.linalg.norm(companion),1e-8)
        basis = np.column_stack([training,weight*companion])
    if method == "profile_shrink":
        training = .75*training + .25*affinity[:,fit]
        basis = training
    u, s, vt = factors(basis, k)
    coords = (training.T @ u) / np.sqrt(np.maximum(s,1e-9))
    manager = u * np.sqrt(s)
    stock = (affinity.T @ u) / np.sqrt(np.maximum(s,1e-9))
    stock[fit] = coords
    if method == "svd":
        stock[~fit] = 0
    a = np.zeros((len(x),14))
    b = np.zeros((len(fit),14))
    a[:,:k] = manager
    b[:,:k] = stock
    a[:,12] = 1
    b[:,12] = .15 * pop
    if method == "profile_flow" and len(hist) > 1:
        buys = np.zeros(len(fit))
        exposure = np.zeros(len(fit))
        for (h0, _, f0), (h1, _, f1) in zip(hist, hist[1:]):
            eligible = (f0 & f1)[:,None] & ~h0
            buys += (eligible & h1).sum(0)
            exposure += eligible.sum(0)
        b[fit,12] += .3 * np.log((buys[fit]+1)/(exposure[fit]+25))
    a[:,13] = breadth
    b[~fit,13] = .35
    if method.startswith("profile"):
        profile, ipo, size = manager_profile(data, cutoff, value, hist)
        a[:,13] = profile + (.75*ipo if method != "profile" else 0.)
        if method == "profile_deal":
            # A bounded offer-size proxy from the first share count on the cover.
            texts = data.external.text.reindex(data.ids).fillna("")
            counts = np.zeros(len(fit))
            for j in np.flatnonzero((data.listed > cutoff) & (data.listed <= through)):
                m = re.search(r"(?i)\b(\d{1,3}(?:,\d{3})+)\s+(?:shares|american depositary|class [a-c] (?:ordinary |common )?shares)", texts.iloc[j][:14000])
                if m:
                    counts[j] = np.clip(np.log(int(m[1].replace(",",""))/1e7),-2,2)
            a[:,11] = size
            b[:,11] = .15*counts
    return embed_with_slack(a, b)


PROFILE_WEIGHTS = (.40, .35, -.55)
MIN_PRIOR_BUYERS = 5


def manager_profile(self, cutoff, value, hist):
    """Retired IPO-buyer profile (rounds 1-3); kept for reproducing the experiment log."""
    if cutoff == CUTOFF:
        positions = self.dec.total_positions_dec2025.to_numpy()
        dollars = self.dec.total_value_usd_dec2025.to_numpy()
    else:
        current = self.covers[self.covers.publication_date <= cutoff]
        current = current.sort_values(["quarter_end","publication_date"]).drop_duplicates("manager_id", keep="last")
        current = current.set_index("manager_id").reindex(self.managers)
        positions = current.positions.to_numpy(float)
        dollars = current.dollars.to_numpy(float)
    def zlog(x):
        x = np.asarray(x, dtype=float)
        x = np.where(np.isfinite(x) & (x > 0), x, np.nan)
        return np.clip(standard(np.log(np.where(np.isnan(x), np.nanmedian(x), x))), -PROFILE_CLIP, PROFILE_CLIP)
    core_value = value[:,self.listed == ""].sum(1)
    fraction = np.minimum(core_value/np.maximum(dollars,1), 1)
    size = zlog(dollars)
    count_weight, size_weight, fraction_weight = PROFILE_WEIGHTS
    profile = count_weight*zlog(positions) + size_weight*size + fraction_weight*zlog(fraction)
    past_ipo = (self.listed != "") & (self.listed <= cutoff)
    past = sum(h[:,past_ipo].sum(1) for h,_,_ in hist)
    ipo = np.clip(standard(np.log1p(past)), -PROFILE_CLIP, PROFILE_CLIP) if (past > 0).sum() >= MIN_PRIOR_BUYERS else np.zeros(len(value))
    return profile, ipo, size
