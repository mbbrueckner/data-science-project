"""RQ2 / H2: are the stops with the highest rate of late arrivals the stops where the delay grows most?

Per stop: rate = share of arrivals with >= 6 min delay (first stops of a run have no arrival and drop out; canceled stops
are excluded). Growth = mean delay increase (and share of increases >= 3 min) of the sections that END at the stop.
H2: the rank orders differ, Spearman rho < 0.5. Spearman's p-value only tests rho = 0, so rho is reported with a bootstrap
95 % interval over the stops; H2 is supported if the interval lies below 0.5.
The comparison is made overall and within the position groups of the run (Anfang/Mitte/Ende of the stop in its run).

Usage (from the project root, after src/features/build_features.py):
uv run python src/analysis/rq2.py | tee reports/rq2_output.txt
"""
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = Path("reports/figures")
FIG.mkdir(parents=True, exist_ok=True)
MIN_ARRIVALS = 500  # per stop (per stop and position group: MIN_ARRIVALS_GROUP)
MIN_ARRIVALS_GROUP = 200
LATE = 6
rng = np.random.default_rng(0)

con = duckdb.connect()
con.execute(f"""create table a as select eva, any_value(station_name) as name, pos_group, operator,
    count(*) as n, avg((ad >= {LATE})::int) as rate from '{'data/processed'}/stops.parquet'
    where ad is not null and not canceled group by eva, pos_group, operator""")
con.execute("""create table g as select eva_to as eva, pos_group, operator, count(*) as k, avg(inc) as inc, avg((inc >= 3)::int) as up3
    from 'data/processed/sections.parquet' group by all""")


def per_stop(by, min_n):
    """One row per stop (and group): late-arrival rate from all arrivals, growth from the sections ending there."""
    cols = ["eva"] + by
    q = f"""select a.eva, any_value(a.name) as name, sum(a.n) as n, sum(a.rate * a.n) / sum(a.n) as rate,
        sum(g.inc * g.k) / sum(g.k) as inc, sum(g.up3 * g.k) / sum(g.k) as up3
        {', ' + ', '.join('a.' + b for b in by) if by else ''}
        from a join g using (eva, pos_group, operator) group by a.eva{', ' + ', '.join('a.' + b for b in by) if by else ''}
        having sum(a.n) >= {min_n} and sum(g.k) >= {min_n // 2}"""
    return con.execute(q).df()


def rho(d, x, y, boot=2000):
    r = spearmanr(d[x], d[y]).statistic
    bs = [spearmanr(*d[[x, y]].iloc[rng.integers(0, len(d), len(d))].T.values).statistic for _ in range(boot)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return r, lo, hi


print(f"stops with >= {MIN_ARRIVALS} arrivals: ", end="")
s = per_stop([], MIN_ARRIVALS)
print(len(s))
print("\n== rate of late arrivals per stop (stops with >= 500 arrivals), top 12")
print(s.sort_values("rate", ascending=False).head(12)[["name", "n", "rate", "inc", "up3"]].round(3).to_string(index=False))
print("\n== growth per stop (mean increase of sections ending there), top 12")
print(s.sort_values("inc", ascending=False).head(12)[["name", "n", "rate", "inc", "up3"]].round(3).to_string(index=False))
top = lambda c: set(s.nlargest(20, c).eva)
print(f"\noverlap of the top 20 by rate with the top 20 by mean increase: {len(top('rate') & top('inc'))}, "
      f"by share of increases >= 3 min: {len(top('rate') & top('up3'))}")

print("\n== H2: Spearman rho between rate of late arrivals and growth, with bootstrap 95 % interval")
rows = []
for label, d in [("all stops", s)] + [(f"position {p}", per_stop(["pos_group"], MIN_ARRIVALS_GROUP).query("pos_group == @p")) for p in ("Anfang", "Mitte", "Ende")] \
        + [(f"operator {o}", per_stop(["operator"], MIN_ARRIVALS_GROUP).query("operator == @o")) for o in ("EB", "STB")]:
    for y in ("inc", "up3"):
        r, lo, hi = rho(d, "rate", y)
        rows.append({"group": label, "growth measure": "mean increase" if y == "inc" else "share >= 3 min", "stops": len(d),
                     "rho": r, "ci_low": lo, "ci_high": hi, "H2 (ci_high < 0.5)": hi < 0.5})
print(pd.DataFrame(rows).round(3).to_string(index=False))

print("\n== late-arrival rate by position in the run (all arrivals)")
print(con.execute("select pos_group, sum(n) as arrivals, round(100 * sum(rate * n) / sum(n), 2) as pct_late from a group by 1 order by 1").df().to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].scatter(s.inc, 100 * s.rate, s=np.sqrt(s.n) / 5, alpha=0.5, color="#3b6ea5")
ax[0].set(xlabel="mittlerer Zuwachs der Abschnitte zum Halt (Min)", ylabel="verspätete Ankünfte (%)", title="Halte: Quote gegen Zuwachs")
t = s.nlargest(15, "rate").iloc[::-1]
ax[1].barh(t.name, 100 * t.rate, color="#c0392b")
ax[1].set(xlabel="verspätete Ankünfte (%)", title="Höchste Quote (≥ 500 Ankünfte)")
fig.tight_layout()
fig.savefig(FIG / "rq2_rate_vs_growth.png", dpi=150)
