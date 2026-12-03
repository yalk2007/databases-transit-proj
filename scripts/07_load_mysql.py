"""Load every CSV in clean/ into the MySQL database built by create_database_publictransit.sql.

Run from the top folder of the repo:

    pip install pandas sqlalchemy pymysql
    python scripts/07_load_mysql.py

It asks for your MySQL root password (or set MYSQL_PWD), runs the DDL file
(which drops and rebuilds the publictransit database), loads the tables
parents-first, turns blank cells into NULL, and prints a row-count check.

Options: --user root  --host 127.0.0.1  --port 3306  --no-ddl (load into existing, empty tables)
"""
import argparse, getpass, os, sys
from pathlib import Path

import pandas as pd
from sqlalchemy import MetaData, Table, create_engine, func, select, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "clean"
DDL = ROOT / "create_database_publictransit.sql"
DB = "publictransit"

# parents before children, so every foreign key finds its row
LOAD_ORDER = [
    "transit_mode", "neighborhood", "census_tract", "tract_demographic",
    "fare_schedule", "route", "route_ridership", "station", "route_station",
    "bike_usage", "collision",
]
TEXT_COLS = {"tract_id": str}  # keep leading zeros / 11-digit ids as text


def engine_for(args, password, database=None):
    url = URL.create("mysql+pymysql", username=args.user, password=password,
                     host=args.host, port=args.port, database=database)
    return create_engine(url, connect_args={"local_infile": False})


def run_ddl(args, password):
    statements, buf = [], []
    for line in DDL.read_text().splitlines():
        if line.strip().startswith("--"):
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            statements.append("\n".join(buf).strip().rstrip(";"))
            buf = []
    with engine_for(args, password).begin() as conn:
        for s in statements:
            if s:
                conn.execute(text(s))
    print(f"Rebuilt database '{DB}' from {DDL.name} ({len(statements)} statements)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--user", default="root")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=3306)
    p.add_argument("--no-ddl", action="store_true", help="skip rebuilding; tables must already exist and be empty")
    args = p.parse_args()

    password = os.environ.get("MYSQL_PWD") or getpass.getpass(f"MySQL password for {args.user}: ")
    if not args.no_ddl:
        run_ddl(args, password)

    eng = engine_for(args, password, DB)
    meta = MetaData()
    results = []
    for name in LOAD_ORDER:
        path = CLEAN / f"{name}.csv"
        df = pd.read_csv(path, dtype=TEXT_COLS)
        table = Table(name, meta, autoload_with=eng)
        with eng.connect() as conn:
            if conn.execute(select(func.count()).select_from(table)).scalar():
                sys.exit(f"Table {name} already has rows. Rerun without --no-ddl to start fresh.")
        extra = [c for c in df.columns if c not in table.columns]
        if extra:
            print(f"  {name}: skipping CSV columns not in the table: {', '.join(extra)}")
            df = df.drop(columns=extra)
        df = df.astype(object).where(pd.notna(df), None)  # blank cells -> NULL
        if len(df):
            with eng.begin() as conn:
                rows = df.to_dict("records")
                for i in range(0, len(rows), 2000):
                    conn.execute(table.insert(), rows[i:i + 2000])
        with eng.connect() as conn:
            n_db = conn.execute(select(func.count()).select_from(table)).scalar()
        results.append((name, len(df), n_db))
        print(f"  loaded {name}: {n_db:,} rows")

    print("\nRow-count check")
    print(f"{'table':<20}{'csv':>10}{'mysql':>10}  ")
    ok = True
    for name, n_csv, n_db in results:
        flag = "OK" if n_csv == n_db else "MISMATCH"
        ok &= n_csv == n_db
        print(f"{name:<20}{n_csv:>10,}{n_db:>10,}  {flag}")
    print("\nAll tables loaded." if ok else "\nSome tables don't match - see above.")


if __name__ == "__main__":
    main()
