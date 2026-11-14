import duckdb, time
con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs;")
con.execute("SET enable_http_metadata_cache=true;")
s = "https://unpkg.com/db-stations@5.0.2/data.ndjson"
f = "https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/monthly_processed_data/data-2026-05.parquet"
def q(sql, retries=6):
    for i in range(retries):
        try: return con.execute(sql).fetchall()
        except Exception as e:
            if "429" in str(e): print("429 wait", flush=True); time.sleep(110)
            else: raise
    raise SystemExit("gave up")
print("COLS", q(f"describe select * from read_json_auto('{s}')")[:12])
con.execute(f"create table st as select cast(id as bigint) eva, name, location.latitude lat, location.longitude lon from read_json_auto('{s}')")
print("N stations", q("select count(*) from st"))
# rough Thuringia bbox
con.execute("create table th as select * from st where lat between 50.2 and 51.65 and lon between 9.87 and 12.65")
print("BBOX stations", q("select count(*) from th"))
con.execute(f"create table d as select cast(eva as bigint) eva, station_name, train_line_ride_id, delay_in_min, time from read_parquet('{f}')")
print("TOTAL", q("select count(*), count(distinct eva), count(distinct train_line_ride_id) from d"))
print("IN_BBOX", q("select count(*), count(distinct d.eva), count(distinct train_line_ride_id) from d join th using(eva)"))
print("EVA unmatched to coords", q("select count(distinct eva) from d where eva not in (select eva from st)"))
print("WHOLE_RIDES", q("select count(*), count(distinct eva) from d where train_line_ride_id in (select train_line_ride_id from d join th using(eva))"))
print("TOP_BBOX_STATIONS", q("select d.station_name, count(*) c from d join th using(eva) group by 1 order by c desc limit 12"))
