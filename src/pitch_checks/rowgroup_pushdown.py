import duckdb, time
con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs;")
con.execute("SET enable_http_metadata_cache=true;")
f = "https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/monthly_processed_data/data-2026-05.parquet"
def q(sql, retries=6):
    for i in range(retries):
        try: return con.execute(sql).fetchall()
        except Exception as e:
            if "429" in str(e): print("429 wait", flush=True); time.sleep(110)
            else: raise
    raise SystemExit("gave up")
# row-group stats: is the file sorted by something?
rows = q(f"""select row_group_id, path_in_schema, stats_min, stats_max from parquet_metadata('{f}')
 where path_in_schema in ('eva','time','station_name') and row_group_id in (0,1,2,60,121) order by row_group_id, path_in_schema""")
for r in rows: print("RG", r)
# measure HTTP bytes via logging
con.execute("CALL enable_logging('HTTP')")
def measure(label, sql):
    con.execute("CALL truncate_duckdb_logs()")
    res = q(sql)
    lg = con.execute("select count(*), sum(try_cast(regexp_extract(message, '\"Content-Length\":\\s*\"?(\\d+)', 1) as bigint)) from duckdb_logs where type='HTTP'").fetchall()
    print(label, res[:3], "http_log", lg, flush=True)
measure("count(*) only", f"select count(*) from read_parquet('{f}')")
measure("filter eva (Jena Paradies 8010... example) count", f"select count(*) from read_parquet('{f}') where station_name in ('Jena Paradies','Jena-Göschwitz','Erfurt Hbf','Jena West')")
measure("filter 3 cols + eva", f"select station_name, delay_in_min, time from read_parquet('{f}') where station_name in ('Jena Paradies','Jena-Göschwitz','Erfurt Hbf','Jena West') limit 100000000 offset 0")
