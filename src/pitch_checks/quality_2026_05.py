import duckdb, time
con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs;")
con.execute("SET enable_http_metadata_cache=true;")
b = "https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/monthly_processed_data/data-%s.parquet"
f = b % "2026-05"; fo = b % "2024-07"
def q(sql, retries=6):
    for i in range(retries):
        try: return con.execute(sql).fetchall()
        except Exception as e:
            if "429" in str(e): print("429 wait", flush=True); time.sleep(110)
            else: raise
    raise SystemExit("gave up")
print("COLSIZE_MB", q(f"select path_in_schema, round(sum(total_compressed_size)/1e6,1) from parquet_metadata('{f}') group by 1 order by 2 desc"))
print("FILESIZE_MB", q(f"select round(sum(total_compressed_size)/1e6,1) from parquet_metadata('{f}')"))
print("DELAY_TAILS", q(f"select count(*) filter (where abs(delay_in_min)>=600), count(*) filter (where delay_in_min<0), count(*) filter (where delay_in_min>=6), count(delay_in_min), count(*) filter (where abs(delay_in_min)>=1000) from read_parquet('{f}')"))
print("NULLDELAY_vs_planrecord", q(f"select has_plan_record, delay_in_min is null, count(*) from read_parquet('{f}') group by 1,2 order by 1,2"))
print("DUP_ID", q(f"select count(*), count(distinct id) from read_parquet('{f}')"))
print("RIDES", q(f"select count(distinct train_line_ride_id) from read_parquet('{f}')"))
print("BUS_TRAM", q(f"select train_type, count(*) from read_parquet('{f}') where lower(train_type) in ('bus','str','tram','stb','sev','ast','rt') or lower(train_type) like '%bus%' group by 1 order by 2 desc"))
print("LINE_LIKE_BUS", q(f"select count(*) filter (where train_type='Bus'), count(*) filter (where line_number is not null and try_cast(line_number as int) is not null) from read_parquet('{f}')"))
print("OLD_STATIONS_2024-07", q(f"select station_name, eva, count(*) c from read_parquet('{fo}') group by 1,2 order by 3 desc"))
