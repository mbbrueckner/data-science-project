"""Clean the extracted EB/STB runs and build the analysis tables in data/processed.

hubs.parquet      stations with their number of regional lines over all operators (informative; the hub list itself is HUBS)
stops.parquet     one row per stop: delays, canceled flag, position in the run, time features, previous delays
sections.parquet  one row per pair of consecutive stops: delay increase and planned driving time
Usage (from the project root, after src/data/make_dataset.py): uv run python src/features/build_features.py
"""
from pathlib import Path

import duckdb

SRC = Path("data/interim/ebstb")
OUT = Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)
# hubs picked by hand: busy stations with active changing. A line-count rule (3 or 5 lines) marked far too many stops or
# suburb stations on the same trunk as hubs; 5 lines still gave 20 % of all stops.
HUBS = ("Erfurt Hbf", "Gera Hbf", "Leipzig Hbf", "Arnstadt Hbf", "Saalfeld (Saale)")
# long-distance and bus types do not count as lines of a hub; the line number is reduced to its digits (RB 41 = RB41 = 41)
NOT_REGIONAL = "('ICE','IC','EC','ECE','RJ','RJX','NJ','TGV','FLX','EN','THA','Bus','SEV','DZ')"

con = duckdb.connect()
con.execute(f"""copy (
    select cast(eva as bigint) as eva, count(distinct l) as n_lines from (
        select eva, regexp_extract(line_number, '(\\d+)') as l from '{SRC}/station_lines-*.parquet'
        where coalesce(train_type, '') not in {NOT_REGIONAL}) where l <> '' group by 1
) to '{OUT}/hubs.parquet' (format parquet)""")

# delays come from the timestamps: delay_in_min is the departure delay and the arrival delay only at the last stop;
# differences of 600+ minutes are invalid. Rows without plan record are dropped, except replacement trains: they have
# no plan record but real planned times, and a canceled train plus its replacement should not hide a delay.
con.execute(f"""create table s as
select run, n, cast(eva as bigint) as eva, station_name, train_type as operator, replace(line_number, ' ', '') as line,
       arrival_planned_time as apt, departure_planned_time as dpt,
       coalesce(departure_planned_time, arrival_planned_time) as planned,
       case when abs(date_diff('minute', arrival_planned_time, arrival_change_time)) < 600
            then date_diff('minute', arrival_planned_time, arrival_change_time) end as ad,
       case when abs(date_diff('minute', departure_planned_time, departure_change_time)) < 600
            then date_diff('minute', departure_planned_time, departure_change_time) end as dd,
       coalesce(arrival_is_canceled, false) or coalesce(departure_is_canceled, false) as canceled,
       coalesce(is_replacement_train, false) as is_replacement
from '{SRC}/data-*.parquet'
where (has_plan_record or coalesce(is_replacement_train, false)) and train_type in ('EB', 'STB')""")
con.execute(f"""copy (
    select *,
        n - first_n + 1 as pos, last_n - first_n + 1 as run_len,
        case when (n - first_n) * 3 < (last_n - first_n + 1) then 'Anfang'
             when (n - first_n) * 3 < 2 * (last_n - first_n + 1) then 'Mitte' else 'Ende' end as pos_group,
        extract(hour from planned) as hour, isodow(planned) as weekday, isodow(planned) >= 6 as weekend,
        month(planned) as month, weekofyear(planned) as week,
        prev_n = n - 1 as contiguous,
        case when prev_n = n - 1 then prev_dd end as prev_dd1,
        case when prev2_n = n - 2 and prev_n = n - 1 then prev2_dd end as prev_dd2,
        station_name in {HUBS} as is_hub
    from (select *, min(n) over r as first_n, max(n) over r as last_n,
                 lag(n) over o as prev_n, lag(dd) over o as prev_dd, lag(n, 2) over o as prev2_n, lag(dd, 2) over o as prev2_dd
          from s window o as (partition by run order by n), r as (partition by run))
) to '{OUT}/stops.parquet' (format parquet, compression zstd)""")
# a section is only built from two directly consecutive, not canceled stops with known delays
con.execute(f"""copy (
    select run, line, operator, eva_from, eva_to, planned_min, dd_from, ad_to, ad_to - dd_from as inc,
           eva_to in (select eva from '{OUT}/stops.parquet' where is_hub) as to_hub,
           pos_group, hour, weekday, weekend, month, week
    from (select run, line, operator, n, lag(n) over o as pn, lag(eva) over o as eva_from, eva as eva_to,
                 date_diff('minute', lag(dpt) over o, apt) as planned_min, lag(dd) over o as dd_from, ad as ad_to,
                 lag(canceled) over o as pcan, canceled, pos_group, hour, weekday, weekend, month, week
          from '{OUT}/stops.parquet' window o as (partition by run order by n))
    where n = pn + 1 and not canceled and not pcan and ad_to is not null and dd_from is not null and planned_min > 0
) to '{OUT}/sections.parquet' (format parquet, compression zstd)""")

for t in ("hubs", "stops", "sections"):
    print(t, con.execute(f"select count(*) from '{OUT}/{t}.parquet'").fetchone()[0])
print("hubs among EB/STB stations:", con.execute(
    f"select count(distinct eva) from '{OUT}/stops.parquet' where is_hub").fetchone()[0])
