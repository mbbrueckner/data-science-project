"""RQ3: when is the share of late (>= 6 min) or canceled stops highest?

H3a weekend (Sa, So) higher than weekdays (Mo-Fr); H3b daytime (6-18 h planned) higher than evening/night (18-6 h);
H3c winter (Dec-Feb) higher than summer (Jun-Aug).
Test: chi-square on the 2x2 table per comparison. With millions of stops almost every difference is significant, so the effect is
judged by the difference in percentage points (pitch: at least 1 pp counts) and phi. The stops of one run are not independent,
so the p-values are too optimistic. Because the groups differ in operator and hour of day, the difference is also shown
standardised within operator and hour (weights = stops of the first group), which is the fairer comparison.
Stops in suspect hours (gaps of the source data) are excluded. December starts on the 14th (see memory/README).

Usage (from the project root, after src/features/build_features.py):
uv run python src/analysis/rq3.py | tee reports/rq3_output.txt
"""
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = Path("reports/figures")
FIG.mkdir(parents=True, exist_ok=True)
LATE = 6
MIN_PP = 1.0  # minimum difference in percentage points that counts as a difference (pitch)

# density = stops per station and hour (EB/STB only: other operators are not in the extracted data), counted before filtering
d = duckdb.sql(f"""select * from (
    select operator, hour::int as hour, weekday, weekend, month, week, planned::date as day, suspect_hour,
    count(*) over (partition by eva, date_trunc('hour', planned)) as density,
    (canceled or coalesce(ad, dd) >= {LATE}) as bad, ad, dd, canceled
    from 'data/processed/stops.parquet') where not suspect_hour and (canceled or coalesce(ad, dd) is not null)""").df()
d["dens"] = pd.cut(d.density, [0, 1, 2, 3, 5, 8, 999], labels=["1", "2", "3", "4-5", "6-8", "9+"]).astype(str)
d["day_part"] = np.where(d.hour.between(6, 17), "Tag 6-18", "Abend/Nacht 18-6")
d["season"] = np.select([d.month.isin([12, 1, 2]), d.month.isin([6, 7, 8])], ["Winter", "Sommer"], "")
print(f"stops: {len(d)}, late or canceled: {100 * d.bad.mean():.2f} %")


def test(label, col, a, b, strata):
    """Compare group a (expected higher) with group b: crude rates, chi-square, phi, standardised difference."""
    x = d[d[col].isin([a, b])]
    ct = pd.crosstab(x[col] == a, x.bad)
    chi2, p, _, _ = chi2_contingency(ct, correction=False)
    ra, rb = x[x[col] == a].bad.mean(), x[x[col] == b].bad.mean()
    m = x.groupby(strata + [col]).bad.agg(["mean", "size"]).unstack(col).dropna()
    m = m[(m[("size", a)] >= 100) & (m[("size", b)] >= 100)]
    w = m[("size", a)] / m[("size", a)].sum()
    std = 100 * (w * (m[("mean", a)] - m[("mean", b)])).sum()
    crude = 100 * (ra - rb)
    verdict = "supported" if std >= MIN_PP else ("opposite direction" if std <= -MIN_PP else "not supported (< 1 pp)")
    print(f"\n== {label}: {a} vs {b}")
    print(f"{a}: {100 * ra:.2f} % of {int(ct.loc[True].sum())} stops | {b}: {100 * rb:.2f} % of {int(ct.loc[False].sum())} stops")
    print(f"crude difference {crude:+.2f} pp, chi2 = {chi2:.0f}, p = {p:.2g}, phi = {np.sqrt(chi2 / len(x)):.3f}")
    print(f"standardised within {' x '.join(strata)} ({len(m)} strata): {std:+.2f} pp  -> {verdict}")
    for op, g in x.groupby("operator"):
        ga, gb = g[g[col] == a].bad.mean(), g[g[col] == b].bad.mean()
        print(f"  {op}: {100 * ga:.2f} % vs {100 * gb:.2f} % ({100 * (ga - gb):+.2f} pp)")
    return std


test("H3a weekday", "weekend", True, False, ["operator", "hour"])
test("H3b time of day", "day_part", "Tag 6-18", "Abend/Nacht 18-6", ["operator", "weekend"])
test("H3c season", "season", "Winter", "Sommer", ["operator", "hour"])

print("\n\n######## with train density (stops per station and hour) as additional stratum ########")
t = d.groupby(["dens", "weekend"]).bad.agg(["mean", "size"]).unstack()
t.columns = ["Werktag %", "Wochenende %", "n Werktag", "n Wochenende"]
t[["Werktag %", "Wochenende %"]] *= 100
print("\nrate by density class and weekend (and number of stops):")
print(t.round(2).to_string())
print(f"\nmean density per stop: weekday {d[~d.weekend].density.mean():.2f}, weekend {d[d.weekend].density.mean():.2f}")
print(f"rate by density (all): " + ", ".join(f"{k}: {100 * v:.2f} %" for k, v in d.groupby("dens").bad.mean().items()))
test("H3a weekday, density controlled", "weekend", True, False, ["operator", "hour", "dens"])
test("H3b time of day, density controlled", "day_part", "Tag 6-18", "Abend/Nacht 18-6", ["operator", "weekend", "dens"])
test("H3c season, density controlled", "season", "Winter", "Sommer", ["operator", "hour", "dens"])

print("\n== rate by month (late or canceled, %)")
mo = d.groupby("month").bad.agg(["mean", "size"])
print((100 * mo["mean"]).round(2).to_frame("pct").join(mo["size"].rename("stops")).to_string())
print("\n== rate by hour of day, weekdays vs weekend (%)")
hr = d.groupby(["hour", "weekend"]).bad.mean().unstack().mul(100).round(2)
hr.columns = ["Werktag", "Wochenende"]
print(hr.to_string())

fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
for c in hr.columns:
    ax[0].plot(hr.index, hr[c], marker="o", ms=3, label=c)
ax[0].set(xlabel="geplante Stunde", ylabel="verspätet (≥ 6 Min) oder ausgefallen (%)", title="Tagesverlauf")
ax[0].legend()
ax[1].bar(mo.index.astype(str), 100 * mo["mean"], color="#3b6ea5")
ax[1].set(xlabel="Monat", title="Monatsverlauf (Dez. ab 14.12.)")
fig.tight_layout()
fig.savefig(FIG / "rq3_time_patterns.png", dpi=150)
