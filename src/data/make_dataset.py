"""Extract all runs touching the region from the DB delay dataset into data/interim.

Reads the monthly parquet files remotely with DuckDB (only the needed columns), keeps every
stop of every run that touches a region station, and writes one small parquet per month.
Usage (from the project root): uv run --with duckdb python src/data/make_dataset.py [YYYY-MM ...]
"""
import sys
import time
from pathlib import Path

import duckdb

HF = "https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/monthly_processed_data/data-{}.parquet"
STATIONS = "https://unpkg.com/db-stations@5.0.2/data.ndjson"
# only these months list ~5,300 stations; before 2025-11 the data has just ~140 large stations
MONTHS = ["2025-11", "2025-12"] + [f"2026-{m:02d}" for m in range(1, 11)]
# shortcut: a bounding box also catches Leipzig, Halle, Göttingen and Hof; use a Thüringen polygon once the region is final
LAT, LON = (50.2, 51.65), (9.87, 12.65)
OUT = Path("data/interim")

# train_line_ride_id repeats across days; the id minus its trailing station number is the real run key
LOAD = """
create or replace temp table m as
select cast(eva as bigint) as eva, station_name, train_type, train_line_station_num as n, delay_in_min, time,
       arrival_planned_time, arrival_change_time, departure_planned_time, departure_change_time,
       arrival_is_canceled, departure_is_canceled, is_replacement_train, is_additional_stop, has_plan_record,
       hash(regexp_replace(id, '-\\d+$', '')) as run
from read_parquet('{url}')
"""


def retry(con, sql, tries=8):
    for _ in range(tries):
        try:
            return con.execute(sql)
        except duckdb.Error as e:
            if "429" not in str(e):
                raise
            print("rate limited by Hugging Face, waiting 120 s", flush=True)
            time.sleep(120)
    raise SystemExit("gave up after repeated 429s")


def main(months):
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; SET enable_http_metadata_cache=true;")
    con.execute(f"""create table region as
        select cast(id as bigint) as eva, name, location.latitude as lat, location.longitude as lon
        from read_json_auto('{STATIONS}')
        where location.latitude between {LAT[0]} and {LAT[1]} and location.longitude between {LON[0]} and {LON[1]}""")
    con.execute(f"copy region to '{OUT}/region_stations.csv' (header)")
    print("region stations:", con.execute("select count(*) from region").fetchone()[0], flush=True)
    for mo in months:
        out = OUT / f"data-{mo}.parquet"
        if out.exists():
            continue
        t = time.time()
        retry(con, LOAD.format(url=HF.format(mo)))
        tmp = out.with_suffix(".tmp")
        con.execute(f"""copy (select * from m where run in (select run from m where eva in (select eva from region)))
                        to '{tmp}' (format parquet, compression zstd)""")
        tmp.rename(out)
        n = con.execute(f"select count(*) from '{out}'").fetchone()[0]
        print(f"{mo}: {n} rows, {out.stat().st_size / 1e6:.0f} MB, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or MONTHS)
