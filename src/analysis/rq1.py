"""RQ1 / H1: is the delay increase larger on sections that end at a hub than on all other sections?

Increase = arrival delay at the end stop minus departure delay at the start stop (minutes). Hub = see HUBS in
src/features/build_features.py. Sections of different planned length are not comparable (longer ones have more room to
gain or lose), so the comparison is made within classes of equal planned driving time.
Test: one-sided Mann-Whitney U (hub > other) per class; effect size: common-language effect size (CLES), the chance that a
random hub section grows more than a random other section (ties count half; 0.5 = no difference).

Usage (from the project root, after src/features/build_features.py):
uv run python src/analysis/rq1.py | tee reports/rq1_output.txt
"""
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = Path("reports/figures")
FIG.mkdir(parents=True, exist_ok=True)
MIN_PER_GROUP = 200  # smaller hub/other groups are not tested
BINS = [(1, 1), (2, 2), (3, 3), (4, 5), (6, 8), (9, 13), (14, 999)]  # planned minutes

df = duckdb.sql("select inc, planned_min, dd_from, ad_to, to_hub, operator, eva_to from 'data/processed/sections.parquet'").df()
df["cls"] = pd.cut(df.planned_min, [b[0] - 1 for b in BINS] + [BINS[-1][1]],
                   labels=[f"{a}" if a == b else f"{a}-{b}" if b < 999 else f"{a}+" for a, b in BINS])


def compare(g):
    """Mann-Whitney U, CLES and simple descriptives for hub vs other sections in g."""
    h, o = g.loc[g.to_hub, "inc"], g.loc[~g.to_hub, "inc"]
    if min(len(h), len(o)) < MIN_PER_GROUP:
        return pd.Series({"n_hub": len(h), "n_other": len(o)})
    u = mannwhitneyu(h, o, alternative="greater", method="asymptotic")
    return pd.Series({
        "n_hub": len(h), "n_other": len(o),
        "mean_hub": h.mean(), "mean_other": o.mean(), "diff": h.mean() - o.mean(),
        "ge3_hub_%": 100 * (h >= 3).mean(), "ge3_other_%": 100 * (o >= 3).mean(),
        "cles": u.statistic / (len(h) * len(o)), "p": u.pvalue})


def table(groups):
    """compare() for every (key, frame) pair as one table."""
    return pd.DataFrame({k: compare(g) for k, g in groups}).T


pd.set_option("display.width", 200)
fmt = lambda d: d.to_string(float_format=lambda v: f"{v:.3g}" if abs(v) < 0.001 else f"{v:.3f}")

print(f"sections: {len(df)}, ending at a hub: {df.to_hub.sum()} ({100 * df.to_hub.mean():.1f} %)")
print("\n== raw comparison (not controlled for planned time)")
print(fmt(compare(df).to_frame().T))
print("\n== planned driving time: hub sections are longer, so the raw comparison is biased")
print(df.groupby("to_hub").planned_min.describe().round(2).to_string())

print("\n== H1 within classes of equal planned driving time (minutes)")
by_cls = table(df.groupby("cls", observed=True))
print(fmt(by_cls))

# standardised difference: mean difference per class, weighted with the hub class shares
ok = by_cls.dropna(subset=["diff"])
w = ok.n_hub / ok.n_hub.sum()
print(f"\nstandardised mean difference (hub - other, weighted by hub class shares): {(w * ok['diff']).sum():.3f} min")
print(f"standardised difference of the share with increase >= 3 min: {(w * (ok['ge3_hub_%'] - ok['ge3_other_%'])).sum():.2f} percentage points")

print("\n== robustness: per operator (within classes: only classes with enough sections)")
for op, g in df.groupby("operator"):
    r = table(g.groupby("cls", observed=True)).dropna(subset=["diff"])
    ww = r.n_hub / r.n_hub.sum()
    print(f"{op}: hub sections {int(g.to_hub.sum())}, standardised diff {(ww * r['diff']).sum():.3f} min, "
          f"share>=3: {(ww * (r['ge3_hub_%'] - r['ge3_other_%'])).sum():.2f} pp, classes tested {len(r)}")

print("\n== robustness: per hub (hub station vs all non-hub sections of the same class, standardised)")
names = duckdb.sql("select distinct eva, station_name from 'data/processed/stops.parquet' where is_hub").df().set_index("eva").station_name
for eva, g in df[df.to_hub].groupby("eva_to"):
    d = pd.concat([g, df[~df.to_hub]])
    r = table(d.groupby("cls", observed=True)).dropna(subset=["diff"])
    ww = r.n_hub / r.n_hub.sum()
    print(f"{names[eva]}: sections {len(g)}, standardised diff {(ww * r['diff']).sum():.3f} min, "
          f"share>=3: {(ww * (r['ge3_hub_%'] - r['ge3_other_%'])).sum():.2f} pp, classes tested {len(r)}")

# exploratory: the mean can hide that hub sections have both more large increases and more large catch-ups (buffer)
d = df[df.planned_min > 1].copy()  # class 1 min has too few hub sections
w = d[d.to_hub].groupby("cls", observed=True).size()
w = w / w.sum()
print("\n== explorative: both tails, standardised over the planned-time classes (hub vs other)")
for name, col in [("increase >= 3 min", d.inc >= 3), ("decrease >= 3 min", d.inc <= -3), ("delay shrinks (< 0)", d.inc < 0),
                  ("delay grows (> 0)", d.inc > 0), ("unchanged (= 0)", d.inc == 0), ("arrives >= 6 min late", d.ad_to >= 6)]:
    m = col.groupby([d.cls, d.to_hub], observed=True).mean().unstack()
    print(f"{name:24s} hub {100 * (m[True] * w).sum():5.2f} %  other {100 * (m[False] * w).sum():5.2f} %  "
          f"diff {100 * ((m[True] - m[False]) * w).sum():+.2f} pp")
print("\n== explorative: by delay at the start stop (catching up needs a delay to catch up)")
d["incoming"] = pd.cut(d.dd_from, [-99, 0, 2, 5, 999], labels=["<=0", "1-2", "3-5", "6+"])
t = d.groupby(["incoming", "to_hub"], observed=True).agg(n=("inc", "size"), mean=("inc", "mean"),
        up3=("inc", lambda v: 100 * (v >= 3).mean()), down3=("inc", lambda v: 100 * (v <= -3).mean())).round(2)
print(t.to_string())

fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), sharex=True)
x = np.arange(len(ok))
for a, (hub, oth, lab) in zip(ax, [("mean_hub", "mean_other", "mittlerer Zuwachs (Min)"),
                                   ("ge3_hub_%", "ge3_other_%", "Anteil Zuwachs ≥ 3 Min (%)")]):
    a.bar(x - 0.2, ok[hub], 0.4, label="endet am Knoten", color="#c0392b")
    a.bar(x + 0.2, ok[oth], 0.4, label="andere Abschnitte", color="#3b6ea5")
    a.set(xticks=x, xticklabels=ok.index, xlabel="geplante Fahrzeit (Min)", ylabel=lab)
ax[0].legend()
fig.tight_layout()
fig.savefig(FIG / "rq1_hub_sections.png", dpi=150)
