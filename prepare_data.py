"""Shrink the big trip CSVs into small summary files for the dashboard.
Run:  python prepare_data.py "D:\\path\\to\\csv_folder"
"""
import sys, pathlib, duckdb

src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out = pathlib.Path(__file__).parent / "data"; out.mkdir(exist_ok=True)
con = duckdb.connect(str(out / "_work.duckdb"))
con.execute("SET preserve_insertion_order=false")
money = ["fare_amount","extra","mta_tax","tip_amount","tolls_amount","improvement_surcharge","total_amount","congestion_surcharge"]
codes = ["VendorID","RatecodeID","payment_type","trip_type"]

con.execute("DROP TABLE IF EXISTS trips")
for i, year in enumerate(range(2017, 2021)):
    f = (src / f"{year}_taxi_trips.csv").as_posix().replace("'", "''")
    print("Reading", year, "...", flush=True)
    read = f"read_csv('{f}', header=true, all_varchar=true)"
    have = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {read}").fetchall()}
    num = lambda c: f"COALESCE(TRY_CAST({c} AS DOUBLE),0)" if c in have else "0.0::DOUBLE"
    cols = ",".join([f"{num(c)} AS {c}" for c in money] + [f"CAST({num(c)} AS INT) AS {c}" for c in codes])
    q = f"""
    WITH t AS (
      SELECT TRY_CAST(lpep_pickup_datetime AS TIMESTAMP) pu, TRY_CAST(lpep_dropoff_datetime AS TIMESTAMP) dr,
             CAST(TRY_CAST(PULocationID AS DOUBLE) AS INT) pu_id, CAST(TRY_CAST(DOLocationID AS DOUBLE) AS INT) do_id,
             TRY_CAST(passenger_count AS DOUBLE) pax, {num('trip_distance')} dist, {cols}
      FROM {read}),
    u AS (SELECT *, COALESCE(ROUND(date_diff('second', pu, dr)/60.0, 1),0) dur FROM t WHERE year(pu)={year})
    SELECT {year} AS year, month(pu) AS month, CAST(pu AS DATE) AS date, isodow(pu) AS weekday, hour(pu) AS hour,
      pu_id, do_id, pax, dist, dur, {",".join(money + codes)},
      CASE WHEN total_amount<0 OR fare_amount<0 THEN 'Negative amount'
           WHEN dur<=0 OR dur>180 THEN 'Invalid duration'
           WHEN dist<=0 THEN 'Zero distance'
           WHEN dist>100 OR fare_amount>500 OR total_amount>1000 THEN 'Extreme value'
           ELSE 'Valid' END AS flag,
      CASE WHEN dist<=1 THEN '0-1 mi' WHEN dist<=3 THEN '1-3 mi' WHEN dist<=5 THEN '3-5 mi'
           WHEN dist<=10 THEN '5-10 mi' ELSE '10+ mi' END AS band
    FROM u"""
    con.execute(("CREATE TABLE trips AS " if i == 0 else "INSERT INTO trips ") + q)

valid = "FILTER (WHERE flag='Valid')"
measures = f"""count(*) trips, sum(total_amount) revenue, sum(fare_amount) fare, sum(tip_amount) tips,
 sum(tolls_amount) tolls, sum(extra) extras, sum(mta_tax) mta, sum(improvement_surcharge) improvement,
 sum(congestion_surcharge) congestion, count(*) {valid} valid_trips, sum(dist) {valid} valid_dist,
 sum(dur) {valid} valid_dur, sum(fare_amount) {valid} valid_fare, sum(pax) pax, count(pax) pax_n"""
cubes = {
  "time":  "year, month, pu_id",
  "hourly": "year, weekday, hour, pu_id",
  "mix":   "year, month, pu_id, VendorID, RatecodeID, payment_type, trip_type, flag, band",
  "flows": "year, pu_id, do_id",
  "daily": "year, date, pu_id",
}
for name, keys in cubes.items():
    cols = measures if name in ("time", "hourly", "mix") else "count(*) trips"
    path = (out / f"{name}.parquet").as_posix()
    con.execute(f"COPY (SELECT {keys}, {cols} FROM trips GROUP BY {keys}) TO '{path}' (FORMAT parquet, COMPRESSION zstd)")
    print(f"  {name}.parquet  {(out / f'{name}.parquet').stat().st_size/1e6:.1f} MB")
n, rev = con.execute("SELECT count(*), sum(total_amount) FROM trips").fetchone()
con.close(); (out / "_work.duckdb").unlink()
print(f"Done. Trips: {n:,}   Revenue: ${rev:,.2f}")
