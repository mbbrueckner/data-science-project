import duckdb
con = duckdb.connect()
con.sql("INSTALL httpfs; LOAD httpfs;")
base = "https://huggingface.co/datasets/piebro/deutsche-bahn-data/resolve/main/monthly_processed_data/data-%s.parquet"
months = [f"{y}-{m:02d}" for y,m in [(2024,m) for m in range(7,13)]+[(2025,m) for m in range(1,13)]+[(2026,m) for m in range(1,11)]]
print("month rows stations min_time max_time")
for mo in months:
    r = con.execute(f"select count(*), count(distinct eva), min(time), max(time) from read_parquet('{base % mo}')").fetchone()
    print(mo, *r, flush=True)
