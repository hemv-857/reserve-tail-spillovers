"""Independent check of the rolling episode tests (Table S3). Shares no code with src/.

Own date alignment, exact linear-programming quantile regression (HiGHS), GFEVD, Newey-West errors and Holm
correction. The hit-based index is computed twice: with zero residuals (observations fitted exactly) not counted
as hits, as defined in the paper (hit_strict), and counted as hits (hit_incl).

    python verification/independent_check.py     # writes results/tables/verification_episodes.csv (a few minutes)

Needs the raw files in data/raw/auto (python run_all.py data).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.optimize import linprog
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "auto"
SPECS = [("Main", 200, 5, 1), ("Window 150", 150, 5, 1), ("Window 250", 250, 5, 1), ("Step 2", 200, 2, 1),
         ("Lag order 2", 200, 5, 2)]
COLS = {"uncentred": ("unc", 0.0), "centred": ("cen", 0.0), "hit_strict": ("hit", -1e-7), "hit_incl": ("hit", 1e-7)}


def ser(raw, n):
    d = pd.read_csv(f'{raw}/{n}.csv')
    return (pd.to_datetime(d['date']).values.astype('datetime64[D]'), d['value'].values.astype(float))


def align(raw, end='2026-12-09'):
    nd, nv = ser(raw, 'nifty')
    k = (nd >= np.datetime64('2007-01-01')) & (nd <= np.datetime64(end))
    cal = nd[k]
    L = {'nifty': nv[k]}
    for n in ['vix', 'us10y', 'usd', 'brent', 'inr']:
        d, v = ser(raw, n)
        i = np.searchsorted(d, cal, side='left') - 1
        x = np.where(i >= 0, v[np.maximum(i, 0)], np.nan)
        age = (cal - d[np.maximum(i, 0)]).astype(int)
        x[(i < 0) | (age > 7)] = np.nan
        L[n] = x
    d, v = ser(raw, 'india_vix')
    i = np.searchsorted(d, cal, side='right') - 1
    x = np.where(i >= 0, v[np.maximum(i, 0)], np.nan)
    age = (cal - d[np.maximum(i, 0)]).astype(int)
    x[(i < 0) | (age > 7)] = np.nan
    L['india_vix'] = x
    df = pd.DataFrame(L, index=pd.DatetimeIndex(cal))
    c = pd.DataFrame(index=df.index)
    c['vix'] = df.vix.diff()
    c['us10y'] = 100 * df.us10y.diff()
    for n in ['usd', 'brent', 'inr']:
        c[n] = 100 * np.log(df[n]).diff()
    c['nifty'] = -100 * np.log(df.nifty).diff()
    c['india_vix'] = df.india_vix.diff()
    return (c[c.index >= '2010-01-01'], df)


def qr(y, X, t):
    r = linprog(-y, A_eq=X.T, b_eq=(1 - t) * X.sum(0), bounds=(0, 1), method='highs-ds')
    assert r.status == 0, r.message
    return -r.eqlin.marginals


def var(y, p, t):
    T, K = y.shape
    X = np.hstack([np.ones((T - p, 1))] + [y[p - l:T - l] for l in range(1, p + 1)])
    Y = y[p:]
    B = np.column_stack([qr(Y[:, i], X, t) for i in range(K)])
    E = Y - X @ B
    return ([B[1 + l * K:1 + (l + 1) * K].T for l in range(p)], E)


def fevd(Ph, S, H):
    K = len(S)
    A = [np.eye(K)]
    for h in range(1, H):
        A.append(sum((Ph[l] @ A[h - 1 - l] for l in range(min(h, len(Ph))))))
    th = np.empty((K, K))
    for i in range(K):
        den = sum((a[i] @ S @ a[i] for a in A))
        for j in range(K):
            th[i, j] = sum(((a[i] @ S[:, j]) ** 2 for a in A)) / S[j, j] / den
    return th / th.sum(1, keepdims=True)


def sig(E, m, eps=0.0):
    n = len(E)
    if m == 'unc':
        return E.T @ E / n
    C = np.cov(E.T, bias=True)
    if m == 'cen':
        return C
    if m == 'off':
        mm = E.mean(0)
        return np.diag(np.diag(C)) + np.outer(mm, mm)
    h = (E < eps).astype(float)
    s = h.std(0)
    Rm = np.eye(E.shape[1])
    for i in range(len(s)):
        for j in range(len(s)):
            if i != j and s[i] > 0 and (s[j] > 0):
                Rm[i, j] = np.mean((h[:, i] - h[:, i].mean()) * (h[:, j] - h[:, j].mean())) / s[i] / s[j]
    d = np.sqrt(np.diag(C))
    return Rm * np.outer(d, d)


def s2t(th, g, i):
    return 100 * th[np.ix_(i, g)].sum(1).mean()
EP = [('taper', '2013-05-22', '2013-09-30'), ('em18', '2018-04-01', '2018-12-31'), ('covid', '2020-02-20', '2020-04-30'), ('fed22', '2022-02-24', '2022-10-31'), ('westasia', '2026-02-28', '2026-12-09')]


def epi(dates, x, L):
    X = np.column_stack([np.ones(len(x))] + [((dates >= a) & (dates <= b)).astype(float) for _, a, b in EP])
    XX = np.linalg.inv(X.T @ X)
    b = XX @ X.T @ x
    u = (x - X @ b)[:, None] * X
    M = u.T @ u
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]
        M = M + (1 - l / (L + 1)) * (G + G.T)
    se = np.sqrt(np.diag(XX @ M @ XX))
    p = 2 * norm.sf(abs(b / se))[1:]
    o = np.argsort(p)
    a = np.empty(5)
    r = 0
    for k, i in enumerate(o):
        r = max(r, (5 - k) * p[i])
        a[i] = min(1, r)
    return (b[0], b[1:], se[1:], a)


def window(y, p):
    Ph, E = var(y, p, 0.95)
    return {k: s2t(fevd(Ph, sig(E, m, eps), 10), [0, 1, 2, 3], [4, 5]) for k, (m, eps) in COLS.items()}


def main():
    c, _ = align(RAW)
    d = c[["vix", "us10y", "usd", "brent", "inr", "nifty"]].dropna()
    y = ((d - d.mean()) / d.std()).to_numpy()
    rows = []
    for name, W, step, p in SPECS:
        ends = list(range(W, len(y) + 1, step))
        if ends[-1] != len(y):
            ends.append(len(y))
        r = pd.DataFrame(Parallel(n_jobs=-2, batch_size=8)(delayed(window)(y[t - W:t], p) for t in ends))
        dates = d.index[[t - 1 for t in ends]]
        for k in COLS:
            base, b, se, holm = epi(dates, r[k].to_numpy(), round(W / step))
            rows += [{"spec": name, "index": k, "episode": e[0], "baseline": base, "diff": b[i], "se_hac": se[i],
                      "p_holm": holm[i]} for i, e in enumerate(EP)]
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "results" / "tables" / "verification_episodes.csv", index=False, float_format="%.6g")
    out["cell"] = out["diff"].map("{:+.1f}".format) + out["p_holm"].map(lambda v: "*" if v < 0.05 else "")
    print(out.pivot_table(index=["index", "spec"], columns="episode", values="cell", aggfunc="first").to_string())


if __name__ == "__main__":
    main()
