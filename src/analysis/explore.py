"""Exploration of the cleaned EB/STB tables: data overview and quality checks for the report.

Usage (from the project root, after src/features/build_features.py):
uv run python src/analysis/explore.py | tee reports/exploration_output.txt
"""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = Path("reports/figures")
FIG.mkdir(parents=True, exist_ok=True)
P = "data/processed"
LATE = 6  # minutes, "verspätet" threshold from the pitch

con = duckdb.connect()
con.execute(f"create view s as select * from '{P}/stops.parquet'")


def show(title, sql):
    print(f"\n== {title}")
    df = con.execute(sql).df()
    print(df.to_string(index=False))
    return df


show("overview per operator", """select operator, count(*) stops, count(distinct run) runs, count(distinct line) lines,
    count(distinct eva) stations, min(planned)::date first_day, max(planned)::date last_day from s group by 1 order by 1""")
show("lines", """select operator, line, count(*) stops, count(distinct run) runs, count(distinct eva) stations,
    round(avg(run_len), 1) mean_stops_per_run from s group by all order by 1, 3 desc""")
show("stops per month (December only starts on the 14th)", "select strftime(planned, '%Y-%m') as ym, count(*) stops, count(distinct run) runs from s group by 1 order by 1")

# an hour counts as missing when no stop is planned in it, although the hour is within the period and the weekday is the same
# shortcut: a quiet night hour can be empty by timetable; so only hours 5-23 are checked
show("empty hours per month (hours 5-23 without any stop; the author reports missing hours in the source data)", """
with h as (select distinct date_trunc('hour', planned) t from s),
     g as (select unnest(generate_series(timestamp '2025-12-14', timestamp '2026-10-31 23:00', interval 1 hour)) t)
select strftime(t, '%Y-%m') as ym, count(*) filter (where h.t is null) empty_hours, count(*) as n_hours
from g left join h using (t) where hour(g.t) between 5 and 23 group by 1 order by 1""")

show("quality of the delay columns", f"""select count(*) stops, count(*) filter (where canceled) canceled,
    count(*) filter (where ad is null and apt is not null and not canceled) arr_delay_missing,
    count(*) filter (where dd is null and dpt is not null and not canceled) dep_delay_missing,
    count(*) filter (where is_replacement) replacement,
    round(100.0 * count(*) filter (where canceled) / count(*), 2) pct_canceled,
    round(100.0 * count(*) filter (where coalesce(ad, dd) >= {LATE}) / count(*) filter (where not canceled), 2) pct_late
    from s""")
show("delay distribution (departure delay, minutes)", """select min(dd) min, quantile_cont(dd, 0.01) p01, quantile_cont(dd, 0.5) median,
    quantile_cont(dd, 0.9) p90, quantile_cont(dd, 0.99) p99, max(dd) max,
    round(avg((dd < 0)::int), 3) share_early, round(avg((dd = 0)::int), 3) share_zero from s where dd is not null and not canceled""")
show("late or canceled stops per operator (RQ3 quota: >= 6 min or canceled)", f"""select operator, count(*) stops,
    round(100.0 * avg((canceled or coalesce(ad, dd) >= {LATE})::int), 2) pct_late_or_canceled from s group by 1 order by 1""")
show("per month: late-or-canceled quota and stops in suspect hours (source gaps, see build_features.py)", f"""select strftime(planned, '%Y-%m') as ym,
    count(*) stops, count(*) filter (where suspect_hour) stops_suspect,
    round(100.0 * avg((canceled or coalesce(ad, dd) >= {LATE})::int), 2) pct_late_or_canceled,
    round(100.0 * avg((canceled or coalesce(ad, dd) >= {LATE})::int) filter (where not suspect_hour), 2) pct_without_suspect
    from s group by 1 order by 1""")
show("replacement trains and replaced originals", """select count(distinct run) filter (where is_replacement) replacement_runs,
    count(distinct run) filter (where is_replaced) replaced_runs,
    count(*) filter (where is_replaced) replaced_stops, count(*) filter (where is_replaced and canceled) replaced_stops_canceled,
    count(*) filter (where canceled) canceled_stops from s""")
show("runs: length and gaps in the stop numbering", """select count(*) runs, round(avg(run_len), 1) mean_len, min(run_len) min_len, max(run_len) max_len,
    count(*) filter (where gaps) runs_with_gaps, round(100.0 * count(*) filter (where gaps) / count(*), 2) pct_gaps from (
    select run, any_value(run_len) run_len, bool_or(not contiguous and pos > 1) gaps from s group by 1)""")
show("sections", f"""select count(*) sections, round(avg(inc), 3) mean_inc, median(inc) median_inc,
    round(avg((inc > 0)::int), 3) share_grow, round(avg((inc < 0)::int), 3) share_shrink, round(avg((inc >= 3)::int), 3) share_ge3,
    round(avg(planned_min), 1) mean_planned_min, quantile_cont(planned_min, 0.99) p99_planned_min from '{P}/sections.parquet'""")
show("hubs", "select station_name, count(*) stops, round(100.0 * avg((canceled or coalesce(ad, dd) >= 6)::int), 2) pct_late_or_canceled from s where is_hub group by 1 order by 2 desc")
show("stations with most stops", "select station_name, count(*) stops from s group by 1 order by 2 desc limit 10")

d = con.execute("select dd from s where dd is not null and not canceled and dd between -10 and 30").df()
h = con.execute("select hour, count(*) n from s group by 1 order by 1").df()
fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
ax[0].hist(d.dd, bins=range(-10, 31), color="#3b6ea5")
ax[0].set_yscale("log")
ax[0].set(xlabel="Abfahrtsverspätung (Min)", ylabel="Halte (log)", title="Verteilung der Verspätung")
ax[1].bar(h.hour, h.n, color="#3b6ea5")
ax[1].set(xlabel="geplante Stunde", ylabel="Halte", title="Halte nach Tageszeit")
fig.tight_layout()
fig.savefig(FIG / "explore_overview.png", dpi=150)
