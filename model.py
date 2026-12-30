"""Step 2: can an alarm learned on some wells work on a well it has never seen?
The same model is tested three ways. Only the last one answers the question."""
import json, sys
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as GB
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold, KFold

SRC = sys.argv[1]
TAGS = ["P-TPT", "T-TPT", "P-MON-CKP", "T-JUS-CKP", "P-JUS-CKGL", "P-ANULAR"]  # filled in most files, seldom frozen
LIMITS = {"P": (0, 1e8), "T": (-20, 200)}   # physical limits: outside them the reading is an error, not a measurement
EVENTS = [0, 1, 2, 5, 6, 7, 8, 9]           # 3 and 4 have no normal period to compare with

m = pd.read_parquet(SRC + "/minutes.parquet")
m = m[m.event.isin(EVENTS)].sort_values(["file", "minute"]).reset_index(drop=True)
bad = {}
for t in TAGS:
    lo, hi = LIMITS[t[0]]
    out = m[t].notna() & ~m[t].between(lo, hi)
    bad[t] = int(out.sum()); m.loc[out, t] = np.nan

X = {}
g = m.groupby("file", sort=False)
for t in TAGS:
    x = m[t].astype("float64")
    past = g[t].transform(lambda s: s.rolling(60, min_periods=10).median().shift(10))    # an hour, ending 10 minutes ago
    first = g[t].transform(lambda s: s.expanding(10).median().where(np.arange(len(s)) < 60).ffill())  # its own first hour
    scale = past.abs().clip(lower=1e-6)
    X[t + " now"] = x
    X[t + " vs last hour"] = (x - past) / scale
    X[t + " vs start"] = (x - first) / first.abs().clip(lower=1e-6)
    X[t + " wobble"] = g[t].transform(lambda s: s.rolling(10, min_periods=5).std()) / scale
X = pd.DataFrame(X).astype("float32")
known = m.label.notna()
X, m = X[known].reset_index(drop=True), m[known].reset_index(drop=True)
y = (m.label > 0).astype(int)
print(len(m), "minutes", m.well.nunique(), "wells", "abnormal share", round(y.mean(), 3), "bad readings", bad)
relative = [c for c in X if not c.endswith("now")]

def oof(cols, folds):
    p = np.zeros(len(y))
    for a, b in folds:
        w = 1 / m.iloc[a].groupby("well")["well"].transform("size")       # each well counts the same
        p[b] = GB(max_iter=150, learning_rate=.08, max_leaf_nodes=15, min_samples_leaf=200, l2_regularization=1, random_state=0)\
            .fit(X.iloc[a][cols], y.iloc[a], sample_weight=w / w.mean()).predict_proba(X.iloc[b][cols])[:, 1]
    return p

def group(key, n=5): return list(GroupKFold(n).split(X, y, m[key]))
runs = {
    "random minutes": (list(X), list(KFold(5, shuffle=True, random_state=0).split(X))),
    "random files": (list(X), list(GroupKFold(5, shuffle=True, random_state=0).split(X, y, m.file))),
    "new wells": (list(X), group("well", 8)),
    "new wells, relative signals only": (relative, group("well", 8)),
}
out, scores = {}, {}
for name, (cols, folds) in runs.items():
    p = scores[name] = oof(cols, folds)
    per_well = [roc_auc_score(y[i], p[i]) for i in m.groupby("well").indices.values() if y[i].nunique() == 2]
    out[name] = dict(auc=round(roc_auc_score(y, p), 3), ap=round(average_precision_score(y, p), 3), median_auc_inside_a_well=round(float(np.median(per_well)), 3))
    print(name, out[name])
rule = X[["P-TPT vs last hour", "T-TPT vs last hour", "P-MON-CKP vs last hour", "T-JUS-CKP vs last hour"]].abs().max(axis=1).fillna(0).values
out["simple limit"] = dict(auc=round(roc_auc_score(y, rule), 3), ap=round(average_precision_score(y, rule), 3))
print("rule", out["simple limit"])

def alarms(p, limit, hold=5):
    """An alarm starts when the score stays above the limit for `hold` minutes. Counts what an operator would see."""
    found = false = 0; delays = []; kinds = {}; days = 0; n = 0
    for f, i in m.groupby("file", sort=False).indices.items():
        lab, on = y.values[i], pd.Series(p[i] >= limit).rolling(hold).sum().values >= hold
        starts = np.flatnonzero(on & ~np.r_[False, on[:-1]])
        days += (lab == 0).sum() / 1440
        false += int((lab[starts] == 0).sum())
        if lab.any():
            n += 1; e = int(m.event.values[i[0]]); first = int(np.argmax(lab)); hit = np.flatnonzero(on & (lab == 1))
            k = kinds.setdefault(e, [0, 0]); k[1] += 1
            if len(hit): found += 1; k[0] += 1; delays.append(int(hit[0] - first))
    return dict(found=found, events=n, false_alarms=false, normal_days=round(days, 1), per_day=round(false / days, 2),
                median_delay_min=float(np.median(delays)) if delays else None, by_event=kinds)
for name, p in [("new wells, relative signals only", scores["new wells, relative signals only"]), ("new wells", scores["new wells"]), ("simple limit", rule)]:
    curve = []
    for qn in (.5, .7, .8, .9, .95, .98, .99, .995):
        lim = np.quantile(p[y.values == 0], qn); curve.append(dict(limit=float(lim), **alarms(p, lim)))
        print(name, qn, {k: v for k, v in curve[-1].items() if k != "by_event"})
    out[name]["curve"] = curve
json.dump(dict(minutes=len(m), wells=int(m.well.nunique()), bad=bad, runs=out), open("results.json", "w"), indent=1)
