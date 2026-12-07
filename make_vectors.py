"""Rebuild the two cosine tables offline. Requires numpy, pandas, and pyarrow."""
import os
for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

from pathlib import Path
import re
from collections import Counter

import numpy as np
import pandas as pd

CUTOFF = "2026-03-02"
ROOT = Path(__file__).resolve().parent
FINAL = "profile_peers"


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def standard(x):
    return (x - np.mean(x, axis=0)) / np.maximum(np.std(x, axis=0), 1e-8)


class Data:
    def __init__(self, root=ROOT):
        self.companies = pd.read_csv(root/"data/companies.csv", dtype=str).fillna("").set_index("stock_id").sort_index()
        self.managers = pd.read_csv(root/"data/manager_info.csv", usecols=["manager_id"]).manager_id.sort_values().to_numpy()
        self.ids = self.companies.index.to_numpy()
        self.listed = self.companies.listing_date.to_numpy(dtype=str)
        h = pd.read_csv(root/"data/holdings.csv")
        f = pd.read_csv(root/"data/filings.csv")
        self.h = h[h.filing_date <= CUTOFF]
        self.f = f[f.filing_date <= CUTOFF]
        external = pd.read_parquet(root/"external.parquet")
        self.external = external[external.stock_id.notna()].set_index("stock_id").fillna("")
        self.covers = external[external.stock_id.isna()].copy()
        self.dec = pd.read_csv(root/"data/manager_info.csv").set_index("manager_id").loc[self.managers]
        assert self.external.index.is_unique and self.external.index.isin(self.ids).all()
        for j, row in self.external.iterrows():
            listed = self.companies.at[j, "listing_date"]
            assert row.publication_date <= CUTOFF or listed > CUTOFF
            if listed:
                assert row.publication_date < listed
            assert row.source.startswith("https://www.sec.gov/Archives/") and row.header_source.startswith("https://www.sec.gov/Archives/")
            assert pd.Timestamp(row.publication_date).date().isoformat() == row.publication_date
        self.shape = (len(self.managers), len(self.ids))
        self.kernels = {}

    def manager_profile(self, cutoff, value, hist):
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
            return np.clip(standard(np.log(np.where(np.isnan(x), np.nanmedian(x), x))), -3, 3)
        core_value = value[:,self.listed == ""].sum(1)
        fraction = np.minimum(core_value/np.maximum(dollars,1), 1)
        size = zlog(dollars)
        profile = .40*zlog(positions) + .35*size - .55*zlog(fraction)
        past_ipo = (self.listed != "") & (self.listed <= cutoff)
        past = sum(h[:,past_ipo].sum(1) for h,_,_ in hist)
        ipo = np.clip(standard(np.log1p(past)), -3, 3) if (past > 0).sum() >= 5 else np.zeros(len(value))
        return profile, ipo, size

    def matrices(self, q, cutoff):
        f = self.f[(self.f.quarter_end == q) & (self.f.filing_date <= cutoff)]
        h = self.h[(self.h.quarter_end == q) & (self.h.filing_date <= cutoff)]
        filed = np.isin(self.managers, f.manager_id)
        pos = (np.searchsorted(self.managers, h.manager_id), np.searchsorted(self.ids, h.stock_id))
        held = np.zeros(self.shape, bool)
        value = np.zeros(self.shape)
        held[pos] = True
        value[pos] = h.value_usd
        assert not held[~filed].any()
        return held, value, filed

    def snapshot(self, cutoff):
        assert cutoff <= CUTOFF
        known = self.f[self.f.filing_date <= cutoff]
        qs = sorted(known.quarter_end.unique())
        hist = [self.matrices(q, cutoff) for q in qs]
        latest = np.zeros(self.shape, bool)
        money = np.zeros(self.shape)
        for held, value, filed in hist:
            latest[filed] = held[filed]
            money[filed] = value[filed]
        return latest, money, hist


def similarity(data, cutoff, fit, kind, through):
    """Each column is transformed separately with only fitted stocks as peers."""
    key = (cutoff, fit.tobytes(), kind, through)
    if key in data.kernels:
        return data.kernels[key]
    features = data.external.reindex(data.ids).fillna("")
    dates = features.publication_date.to_numpy(dtype=str)
    limits = np.where(data.listed > cutoff, data.listed, cutoff)
    hidden = (dates > limits) | ((data.listed > cutoff) & (dates == limits)) | (data.listed > through)
    features.loc[hidden, :] = ""
    sic = features.sic.to_numpy(dtype=str)
    office = features.office.to_numpy(dtype=str)
    def match(values):
        return ((values[fit, None] == values[None, :]) & (values[None, :] != "")).astype(float)
    prefix = np.array([v[:2] for v in sic])
    sector = match(office) + 2 * match(prefix) + 4 * match(sic)
    if kind == "industry":
        return sector
    texts = features.text.to_list()
    # Document frequencies and vocabulary are determined solely by training issuers.
    docs = [Counter(re.findall(r"[a-z]{3,}", t.lower())) for t in texts]
    frequency = Counter()
    for j in np.flatnonzero(fit):
        frequency.update(docs[j].keys())
    vocab = sorted(t for t, n in frequency.items() if 2 <= n <= .75*fit.sum())
    idf = np.array([np.log((fit.sum()+1)/(frequency[t]+1)) for t in vocab])
    matrix = np.array([[np.log1p(doc[t]) for t in vocab] for doc in docs]) * idf
    vec = unit(matrix)
    cos = np.maximum(vec[fit] @ vec.T, 0)
    kernel = cos**3 if kind == "text" else sector + 10*cos**3
    data.kernels[key] = kernel
    return kernel


def factors(x, rank):
    u, s, vt = np.linalg.svd(x, full_matrices=False)
    u, s, vt = u[:, :rank], s[:rank], vt[:rank]
    direction = np.sign(u[np.argmax(abs(u), axis=0), np.arange(len(s))])
    return u*direction, s, vt*direction[:, None]


def embed_with_slack(left, right):
    # Two orthogonal padding directions retain all dot products up to one global scale.
    def pad(x):
        # A fixed radius avoids fitting a scale to later IPOs in a backtest.
        if (np.linalg.norm(x, axis=1) >= 100).any():
            raise ValueError("Vector exceeds the fixed embedding radius")
        x = x / 100
        return x, np.sqrt(np.maximum(0., 1 - (x*x).sum(axis=1)))
    left, a = pad(left)
    right, b = pad(right)
    return np.column_stack([left, a, a*0]), np.column_stack([right, b*0, b])


def fit_vectors(data, cutoff, method=FINAL, through="2026-06-30"):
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
        profile, ipo, size = data.manager_profile(cutoff, value, hist)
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


def main():
    data = Data()
    managers, stocks = fit_vectors(data, CUTOFF, FINAL)
    for vectors, ids, key, name in [(stocks, data.ids, "stock_id", "stocks"),
                                    (managers, data.managers, "manager_id", "managers")]:
        table = pd.DataFrame(vectors, columns=[f"d{i}" for i in range(1,17)])
        table.insert(0, key, ids)
        table.to_csv(ROOT/(name+".csv"), index=False, float_format="%.12g")


if __name__ == "__main__":
    main()

