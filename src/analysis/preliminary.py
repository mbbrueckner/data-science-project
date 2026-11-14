"""Preliminary analysis of RQ1-RQ3 on the extracted region data (data/interim).

Usage (from the project root, after src/data/make_dataset.py):
uv run --no-project --with duckdb --with pandas --with matplotlib python src/analysis/preliminary.py
"""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = Path("reports/figures")
FIG.mkdir(parents=True, exist_ok=True)
LATE = 6  # minutes, "verspätet" threshold from the pitch
KNOTEN = ("Halle (Saale) Hbf", "Erfurt Hbf", "Leipzig Hbf")
FERN = ("ICE", "IC", "EC", "ECE", "RJ", "RJX", "NJ", "TGV", "FLX", "EN", "THA")
MIN_STOPS = 3000  # per station and year, for station rates

con = duckdb.connect()
con.execute("create table region as select * from 'data/interim/region_stations.csv'")
# delay_in_min is the departure delay (arrival delay at the last stop); |delay| >= 600 are invalid outliers
con.execute("""create table s as
select run, n, eva, station_name, train_type,
       coalesce(departure_planned_time, arrival_planned_time) as planned,
       arrival_planned_time as apt, departure_planned_time as dpt,
       case when abs(delay_in_min) < 600 then delay_in_min end as delay,
       case when abs(date_diff('minute', arrival_planned_time, arrival_change_time)) < 600
            then date_diff('minute', arrival_planned_time, arrival_change_time) end as ad,
       case when abs(date_diff('minute', departure_planned_time, departure_change_time)) < 600
            then date_diff('minute', departure_planned_time, departure_change_time) end as dd,
       coalesce(arrival_is_canceled, false) or coalesce(departure_is_canceled, false) as canceled,
       eva in (select eva from region) as in_region
from 'data/interim/data-*.parquet'
where lower(coalesce(train_type, '')) not in ('bus', 'sev')""")
con.execute("""create table w as select *,
       lag(n) over o as pn, lag(dd) over o as pdd, lag(canceled) over o as pcan, lag(dpt) over o as pdpt,
       (n - min(n) over r)::double / nullif(max(n) over r - min(n) over r, 0) as relpos
from s window o as (partition by run order by n), r as (partition by run)""")


def show(title, sql):
    print(f"\n== {title}")
    df = con.execute(sql).df()
    print(df.to_string(index=False))
    return df


show("data", "select count(*) stops, count(distinct run) runs, count(*) filter (where in_region) stops_in_region, "
             "count(distinct eva) filter (where in_region) region_stations from s")

# ---- RQ1: where does delay grow? drive = departure delay at n -> arrival delay at n+1; dwell = arrival -> departure at n
con.execute("""create table drive as select eva, station_name, ad - pdd as inc, date_diff('minute', pdpt, apt) as planned
    from w where n = pn + 1 and not canceled and not pcan and ad is not null and pdd is not null and in_region""")
con.execute("""create table dwell as select eva, station_name, dd - ad as inc, date_diff('minute', apt, dpt) as planned
    from s where ad is not null and dd is not null and not canceled and in_region""")
grp = f"case when station_name in {KNOTEN} then 'Knoten (Halle/Erfurt/Leipzig)' else 'andere' end"
q = "select {g} as grp, count(*) n, round(avg(inc), 2) mean_inc, median(inc) median_inc, " \
    "round(avg((inc > 0)::int), 3) share_grow, round(avg((inc < 0)::int), 3) share_shrink, round(avg((inc >= 3)::int), 3) share_ge3, round(avg(planned), 1) mean_planned_min from {t} group by 1 order by 1"
drive_g = show("RQ1 drive increment, segments ARRIVING at ...", q.format(g=grp, t="drive"))
dwell_g = show("RQ1 dwell increment AT ...", q.format(g=grp, t="dwell"))
show("RQ1 drive increment by planned drive time (min)", "select least(planned, 10) planned_min, count(*) n, round(avg(inc), 2) mean_inc, "
     "round(avg((inc > 0)::int), 3) share_grow from drive where planned >= 0 group by 1 order by 1")
bins = "case when planned <= 3 then '1-3' when planned <= 6 then '4-6' when planned <= 10 then '7-10' when planned <= 20 then '11-20' else '>20' end"
show("RQ1 drive increment, Knoten vs andere at equal planned drive time", f"select {bins} planned_min, {grp} grp, count(*) n, round(avg(inc), 2) mean_inc, "
     "round(avg((inc >= 3)::int), 3) share_ge3 from drive where planned >= 1 group by 1, 2 order by 1, 2")
show("RQ1 dwell increment, Knoten vs andere at equal planned dwell", f"select case when planned <= 1 then '<=1' when planned <= 3 then '2-3' when planned <= 10 then '4-10' else '>10' end planned_min, {grp} grp, "
     "count(*) n, round(avg(inc), 2) mean_inc, round(avg((inc >= 3)::int), 3) share_ge3 from dwell where planned >= 0 group by 1, 2 order by 1, 2")
show("RQ1 top 12 stations by drive+dwell increment (>= 3000 stops)", f"""
    select d.station_name, d.n drive_n, d.mean drive_inc, w2.mean dwell_inc, round(d.mean + coalesce(w2.mean, 0), 2) total_inc
    from (select eva, any_value(station_name) station_name, count(*) n, round(avg(inc), 2) mean from drive group by eva having count(*) >= {MIN_STOPS}) d
    left join (select eva, round(avg(inc), 2) mean from dwell group by eva) w2 using (eva) order by total_inc desc limit 12""")

# ---- RQ2: station rate of late stops, controlled for position in the run
con.execute(f"""create table st as select eva, any_value(station_name) name, count(*) stops,
    avg((delay >= {LATE})::int) late, avg(relpos) relpos
    from w where in_region and not canceled and delay is not null group by eva having count(*) >= {MIN_STOPS}""")
con.execute("""create table inc as select eva, avg(inc) total_inc from (
    select eva, inc from drive union all select eva, inc from dwell) group by eva""")
st = show("RQ2 top 15 stations by late rate", "select name, stops, round(late, 3) late_rate, round(relpos, 2) mean_relpos from st order by late desc limit 15")
show("RQ2 bottom 5", "select name, stops, round(late, 3) late_rate, round(relpos, 2) mean_relpos from st order by late limit 5")
show("RQ2 overall late rate in region", f"select count(*) stops, round(avg((delay >= {LATE})::int), 4) late_rate from w where in_region and not canceled and delay is not null")
show("RQ2 stations / Spearman: late rate vs mean relpos | vs mean increment", """
    select count(*) stations, round(corr(r_late, r_pos), 2) spearman_late_relpos, round(corr(r_late, r_inc), 2) spearman_late_inc from (
      select rank() over (order by late) r_late, rank() over (order by relpos) r_pos, rank() over (order by total_inc) r_inc
      from st join inc using (eva) where relpos is not null)""")
show("RQ2 overlap: top 20 by late rate vs top 20 by increment", """
    select count(*) overlap from (select eva from st order by late desc limit 20) a
    join (select eva from st join inc using (eva) order by total_inc desc limit 20) b using (eva)""")

show("RQ2 check: late rate and share of exactly 0 delay by train type (top 14 by stops)", f"""
    select train_type, count(*) stops, round(avg((delay >= {LATE})::int), 3) late_rate, round(avg((delay = 0)::int), 3) share_zero
    from w where in_region and not canceled and delay is not null group by 1 order by 2 desc limit 14""")
show("RQ2 check: train types at the 5 lowest-rate stations", """
    select name, train_type, count(*) stops from (select name, eva from st order by late limit 5) s5
    join w using (eva) where w.in_region group by 1, 2 order by 1, 3 desc""")
show("RQ2 check: delay distribution at the 5 lowest-rate stations vs all region (non-cancelled)", """
    select case when name is null then 'ALL region' else name end station, count(*) stops, round(avg((delay = 0)::int), 3) share_zero,
           round(avg((delay between 1 and 5)::int), 3) share_1_5, round(avg((delay < 0)::int), 3) share_neg, round(avg((delay >= 6)::int), 3) share_late
    from (select name, delay from (select name, eva from st order by late limit 5) s5 join w using (eva) where w.in_region and not w.canceled and w.delay is not null
          union all select null, delay from w where in_region and not canceled and delay is not null) group by name order by 1""")
show("RQ2 check: train types at the 8 highest-rate stations", """
    select name, train_type, count(*) stops from (select name, eva from st order by late desc limit 8) s5
    join w using (eva) where w.in_region group by 1, 2 order by 1, 3 desc""")

# ---- RQ3: when is the rate of disturbed stops (late or cancelled) highest?
fern = f"coalesce(train_type in {FERN}, false)"
con.execute(f"""create table g as select dayofweek(planned) in (0, 6) as weekend, planned, hour(planned) as h, month(planned) as mo, strftime(planned, '%Y-%m') as ym,
    {fern} as fern, train_type = 'S' as sbahn,
    (canceled or delay >= {LATE})::int as bad
    from s where in_region and planned is not null and (canceled or delay is not null)""")
SEG = {"Wochenende vs Werktag": "case when weekend then 'Wochenende' else 'Werktag' end",
       "tagsüber (6-18) vs abends/nachts": "case when h between 6 and 17 then 'tagsüber' else 'abends/nachts' end",
       "Winter (Dez-Feb) vs Sommer (Jun-Aug)": "case when mo in (12, 1, 2) then 'Winter' when mo in (6, 7, 8) then 'Sommer' end"}
for name, expr in SEG.items():
    show(f"RQ3 {name}", f"select {expr} grp, case when fern then 'Fern' else 'Regional/Rest' end verkehr, count(*) n, "
                        f"round(avg(bad), 4) bad_rate from g where {expr} is not null group by 1, 2 order by 2, 1")
    show(f"RQ3 {name} (all traffic)", f"select {expr} grp, count(*) n, round(avg(bad), 4) bad_rate from g where {expr} is not null group by 1 order by 1")
show("RQ3 composition: weekend vs weekday", "select weekend, round(avg(fern::int), 3) share_fern, round(avg(sbahn::int), 3) share_sbahn, count(*) n from g group by 1")
hourly = con.execute("select h, weekend, avg(bad) r, count(*) n from g group by 1, 2 order by 2, 1").df()
monthly = con.execute("select ym as d, avg(bad) r from g where ym between '2025-11' and '2026-10' group by ym order by ym").df()
show("RQ3 by hour (all, weekday/weekend)", "select h, round(avg(bad) filter (where not weekend), 4) werktag, round(avg(bad) filter (where weekend), 4) wochenende from g group by 1 order by 1")
show("RQ3 by month", "select ym, round(avg(bad), 4) bad_rate, count(*) n from g where ym between '2025-11' and '2026-10' group by ym order by ym")

# ---- figures
fig, ax = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
for a, df, t in zip(ax, (drive_g, dwell_g), ("Streckenabschnitt (Ankunft an ...)", "Halt (an ...)")):
    a.bar(df["grp"], df["mean_inc"], color=["#4c72b0" if "Knoten" in g else "#999999" for g in df["grp"]])
    a.set_title(t); a.tick_params(axis="x", labelrotation=15)
ax[0].set_ylabel("mittlerer Verspätungszuwachs [min]")
fig.suptitle("RQ1, nicht für geplante Fahrt-/Haltezeit kontrolliert (siehe Tabellen)", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "rq1_increment_knoten.png", dpi=130); plt.close(fig)

fig, ax = plt.subplots(figsize=(6, 5))
top = st.head(15)[::-1]
ax.barh(top["name"], top["late_rate"] * 100, color="#4c72b0")
ax.set_xlabel(f"Anteil Halte mit Verspätung ≥ {LATE} min [%]"); ax.set_title(f"RQ2: 15 Stationen mit höchster Quote (≥ {MIN_STOPS} Halte)")
fig.tight_layout(); fig.savefig(FIG / "rq2_top_stations.png", dpi=130); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
for we, label in ((False, "Werktag"), (True, "Wochenende")):
    d = hourly[hourly["weekend"] == we]
    ax[0].plot(d["h"], d["r"] * 100, marker="o", label=label)
ax[0].set_xlabel("Stunde (geplant)"); ax[0].set_ylabel("gestörte Halte [%]"); ax[0].legend(); ax[0].set_title("RQ3: Tageszeit")
ax[1].plot(range(len(monthly)), monthly["r"] * 100, marker="o")
ax[1].set_xticks(range(len(monthly)), [d[:7] for d in monthly["d"]], rotation=45); ax[1].set_title("RQ3: Monat")
fig.tight_layout(); fig.savefig(FIG / "rq3_time_patterns.png", dpi=130); plt.close(fig)
print(f"\nfigures written to {FIG}")
