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
# Fixed design choices; the experiment log records the alternatives actually tested.
PROFILE_WEIGHTS = (.40, .35, -.55)
MIN_PRIOR_BUYERS = 5
PROFILE_CLIP = 3
PORTFOLIO_SCALE = 100
RARITY_FLOOR = .08
RARITY_POWER = .35
TEXT_POWER = 3
PEER_SHRINKAGE = 4
RADIUS = 100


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
        rest = external[external.stock_id.isna()]
        # Manager rows: 13F cover totals, and full-13F positions in securities that listed
        # through a first 424B4 prospectus (dated by the 13F filing date).
        self.ipo_positions = rest[rest.table == "ipo_position"].copy()
        self.positions = rest[rest.table == "position"].copy()
        self.covers = rest[rest.cusip.isna()].copy()
        for p in (self.ipo_positions, self.positions):
            assert (p.publication_date <= CUTOFF).all() and (p.publication_date > p.quarter_end).all()
            assert p.source.str.startswith("https://www.sec.gov/Archives/").all()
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

    def ipo_history(self, cutoff):
        """Standardized log count of distinct securities each manager held within
        IPO_MONTHS of their IPO, across its full 13F reports filed by the cutoff."""
        q = self.ipo_positions[self.ipo_positions.publication_date <= cutoff]
        start = pd.to_datetime(q.quarter_end) - pd.DateOffset(months=IPO_MONTHS)
        recent = (q.ipo_date <= q.quarter_end) & (pd.to_datetime(q.ipo_date) > start)
        n = q[recent].groupby("manager_id").cusip.nunique().reindex(self.managers).fillna(0).to_numpy(float)
        return np.clip(standard(np.log1p(n)), -PROFILE_CLIP, PROFILE_CLIP)

    def other_holdings(self, cutoff):
        """Centered presence matrix of securities outside the 197, from each manager's latest
        full 13F report filed by the cutoff; securities with fewer than OTHER_MIN holders dropped."""
        q = self.positions[self.positions.publication_date <= cutoff]
        q = q[q.quarter_end == q.groupby("manager_id").quarter_end.transform("max")]
        m = pd.crosstab(q.manager_id, q.cusip).clip(upper=1).reindex(self.managers).fillna(0)
        m = m.loc[:, m.sum(axis=0) >= OTHER_MIN].to_numpy(float)
        m = m/(RARITY_FLOOR+m.mean(0))**RARITY_POWER
        m -= m.mean(0)
        m -= m.mean(1, keepdims=True)
        return m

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
    features = data.external[["publication_date","sic","office","text"]].reindex(data.ids).fillna("")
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
    kernel = cos**TEXT_POWER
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
        if (np.linalg.norm(x, axis=1) >= RADIUS).any():
            raise ValueError("Vector exceeds the fixed embedding radius")
        x = x / RADIUS
        return x, np.sqrt(np.maximum(0., 1 - (x*x).sum(axis=1)))
    left, a = pad(left)
    right, b = pad(right)
    return np.column_stack([left, a, a*0]), np.column_stack([right, b*0, b])


# Numerical weights were fixed in the original design. Their sensitivity is
# measured separately in experiments.md; none is fitted on future IPOs.
SIGNAL_WEIGHTS = (.55, .25, .20)
RIDGE_MULTIPLIER = .5
RANK = 12
COLD_RANK = 8
HISTORY = .75
IPO_MONTHS = 24
OTHER_WEIGHT = .5
OTHER_MIN = 5
FOREIGN_MIN_PEERS = 3
POPULARITY = .15
PAST_IPO = .75
PROPENSITY = .35


def ownership(held, value, hist, fit, weights):
    x = held[:,fit].astype(float)
    weighted = np.log1p(value[:,fit] / np.maximum(value.sum(axis=1,keepdims=True),1)*PORTFOLIO_SCALE)
    frequency = sum(h.astype(float) for h,_,_ in hist)[:,fit]
    frequency /= np.maximum(sum(f.astype(float) for _,_,f in hist)[:,None],1)
    a,b,c = weights
    signal = (a*x+b*frequency+c*weighted)/(RARITY_FLOOR+x.mean(0))**RARITY_POWER
    residual = signal-signal.mean(0)
    residual -= residual.mean(1,keepdims=True)
    return residual


def graph_scores(residual, ridge):
    gram = residual.T @ residual
    inv = np.linalg.inv(gram + np.eye(len(gram))*ridge*np.mean(np.diag(gram)))
    coef = -inv/np.diag(inv)
    np.fill_diagonal(coef,0.)
    return residual @ coef


def peer_affinity(residual, x, peers, text, industry):
    def average(weights):
        return residual @ weights/np.maximum(weights.sum(0),.01)
    affinity = .5*average(text)+.5*average(industry)
    if peers.any():
        weights = industry[peers]+text[peers]
        hx = x[:,peers]
        hx = (hx-hx.mean(0))/(.02+hx.mean(0))**.5
        affinity += hx @ weights/(PEER_SHRINKAGE+weights.sum(0))
    return affinity


def tables(training, affinity, fit, rank, popularity, propensity, cold_weight, basis=None):
    u,s,_ = factors(training if basis is None else basis,rank)
    scale = np.sqrt(np.maximum(s,1e-9))
    stock = (affinity.T @ u)/scale
    stock[fit] = (training.T @ u)/scale
    a = np.zeros((len(training),14))
    b = np.zeros((len(fit),14))
    a[:,:rank] = u*np.sqrt(s)
    b[:,:rank] = stock
    a[:,12], b[:,12] = 1,popularity
    a[:,13], b[~fit,13] = propensity,cold_weight
    return embed_with_slack(a,b)


def fit_vectors(data, cutoff, method=FINAL, through="2026-06-30"):
    held,value,hist = data.snapshot(cutoff)
    fit = (data.listed <= cutoff) & held.any(0)
    residual = ownership(held,value,hist,fit,SIGNAL_WEIGHTS)
    training = graph_scores(residual,RIDGE_MULTIPLIER)
    text = similarity(data,cutoff,fit,"text",through)
    sector = similarity(data,cutoff,fit,"industry",through)
    peers = data.listed[fit]!=""
    affinity = peer_affinity(residual,held[:,fit].astype(float),peers,text,sector)
    affinity += foreign_adjustment(data,cutoff,through,fit,peers,residual)
    # IPO appetite: recent-IPO holdings across each manager's full 13F reports.
    propensity = HISTORY*data.ipo_history(cutoff)
    # The shared directions are fitted to the 197 stocks plus the rest of each portfolio,
    # with the other holdings scaled to OTHER_WEIGHT of the supplied stocks' total norm.
    other = data.other_holdings(cutoff)
    other *= OTHER_WEIGHT*np.linalg.norm(training)/max(np.linalg.norm(other),1e-9)
    managers,stocks = tables(training,affinity,fit,RANK,POPULARITY*np.log1p(held.sum(0)),propensity,PROPENSITY,
                             basis=np.column_stack([training,other]))
    # Stocks without owners keep only the leading COLD_RANK directions; their
    # peer-based estimates of the weaker directions were noisy in the backtests.
    stocks[~fit,COLD_RANK:RANK] = 0
    stocks[~fit,-1] = np.sqrt(1-(stocks[~fit,:14]**2).sum(1))
    return managers,stocks


def foreign_adjustment(data, cutoff, through, fit, peers, residual):
    """Investor tilt from earlier owned IPOs with the same foreign/domestic form.

    Foreign means an F-form prospectus or American depositary shares, read from the
    dated filing. Applied only when at least FOREIGN_MIN_PEERS earlier IPOs match.
    """
    f = data.external.reindex(data.ids)
    dates = f.publication_date.fillna("").to_numpy(str)
    future = data.listed > cutoff
    visible = (data.listed <= through) & np.where(future, dates < data.listed, dates <= cutoff)
    foreign = f.form.fillna("").str.startswith("F-") | f.text.fillna("").str.contains("American depositary shares", case=False)
    label = np.where(visible, np.where(foreign, "foreign", "domestic"), "")
    match = ((label[fit,None] == label[None,:]) & (label[None,:] != ""))[peers].astype(float)
    if not match.size:
        return 0.
    mass = match.sum(0)
    return np.where(mass >= FOREIGN_MIN_PEERS, residual[:,peers] @ match/(PEER_SHRINKAGE+mass), 0)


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

