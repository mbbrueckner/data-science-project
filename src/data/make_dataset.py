"""Extract all EB and STB runs from the DB delay dataset into data/interim/ebstb.

Reads the monthly parquet files remotely with DuckDB (only the needed columns) and writes per month
  data-YYYY-MM.parquet          every stop of every run of Erfurter Bahn (EB) and Sued-Thueringen-Bahn (STB)
  station_lines-YYYY-MM.parquet distinct (station, train_type, line) of ALL operators, for the hub definition
Usage (from the project root): uv run python src/data/make_dataset.py [YYYY-MM ...]
"""
import sys
import time
from pathlib import Path

import duckdb

HF = "https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/monthly_processed_data/data-{}.parquet"
# only these months list ~5,300 stations; before 2025-11 the data has just ~140 large stations
MONTHS = ["2025-11", "2025-12"] + [f"2026-{m:02d}" for m in range(1, 11)]
# STB line 1 is the Saarbahn, not Thuringia
OPERATOR = "train_type in ('EB', 'STB') and not (train_type = 'STB' and line_number = '1')"
OUT = Path("data/interim/ebstb")

# train_line_ride_id repeats across days; the id minus its trailing station number is the real run key
LOAD = """
create or replace temp table m as
select cast(eva as bigint) as eva, station_name, train_type, line_number, train_number, replaced_train_type, replaced_train_number, train_line_station_num as n, delay_in_min, time,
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
    for mo in months:
        out = OUT / f"data-{mo}.parquet"
        if out.exists():
            continue
        t = time.time()
        retry(con, LOAD.format(url=HF.format(mo)))
        sl = OUT / f"station_lines-{mo}.parquet"
        con.execute(f"""copy (select distinct eva, train_type, line_number from m where line_number is not null)
                        to '{sl}' (format parquet, compression zstd)""")
        tmp = out.with_suffix(".tmp")
        con.execute(f"""copy (select * from m where run in (select run from m where {OPERATOR}))
                        to '{tmp}' (format parquet, compression zstd)""")
        tmp.rename(out)
        n = con.execute(f"select count(*) from '{out}'").fetchone()[0]
        print(f"{mo}: {n} rows, {out.stat().st_size / 1e6:.0f} MB, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or MONTHS)
