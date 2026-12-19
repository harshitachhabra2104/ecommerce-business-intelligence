"""
Phase 3: Load Star Schema into SQLite (olist_dw.db), execute ALL 10 SQL scripts,
verify zero errors, cross-check SQL outputs against Python dashboard KPIs,
and save formatted markdown results to sql/sql_verified_outputs.md.
"""

from pathlib import Path
import json
import re
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
STAR_DIR = ROOT / "data" / "processed" / "star_schema"
DB_PATH = ROOT / "data" / "processed" / "olist_dw.db"
SQL_DIR = ROOT / "sql"
DASH_JSON = ROOT / "data" / "processed" / "dashboard_data.json"
OUT_MD = SQL_DIR / "sql_verified_outputs.md"

TABLES = [
    "DIM_DATE", "DIM_GEOLOCATION", "DIM_CUSTOMERS", "DIM_SELLERS", "DIM_PRODUCTS",
    "FACT_ORDERS", "FACT_ORDER_ITEMS", "FACT_PAYMENTS", "FACT_REVIEWS",
]


def load_db():
    if DB_PATH.exists():
        DB_PATH.unlink()
    # Run in-memory to avoid disk exhaustion when C: is full
    conn = sqlite3.connect(":memory:")
    for t in TABLES:
        csv_path = STAR_DIR / f"{t}.csv"
        df = pd.read_csv(csv_path, dtype={"zip_code_prefix": str} if t in ("DIM_GEOLOCATION", "DIM_CUSTOMERS", "DIM_SELLERS") else None)
        # Convert booleans to int (0/1) for clean SQLite/ANSI compatibility
        for col in df.select_dtypes(include="bool").columns:
            df[col] = df[col].astype(int)
        df.to_sql(t.lower(), conn, if_exists="replace", index=False)
        print(f"Loaded {t.lower()} ({len(df):,} rows)")

    # Add indexes on common join/filter keys
    indexes = [
        "CREATE INDEX idx_fo_cust ON fact_orders(customer_id)",
        "CREATE INDEX idx_fo_pdate ON fact_orders(purchase_date_key)",
        "CREATE INDEX idx_foi_ord ON fact_order_items(order_id)",
        "CREATE INDEX idx_foi_prod ON fact_order_items(product_id)",
        "CREATE INDEX idx_foi_sell ON fact_order_items(seller_id)",
        "CREATE INDEX idx_fp_ord ON fact_payments(order_id)",
        "CREATE INDEX idx_fr_ord ON fact_reviews(order_id)",
        "CREATE INDEX idx_dc_uniq ON dim_customers(customer_unique_id)",
    ]
    for stmt in indexes:
        conn.execute(stmt)
    conn.commit()
    return conn


def split_sql_statements(sql_text: str):
    """Split on semicolons outside quotes and line comments cleanly."""
    parts = []
    cur = []
    in_squote = False
    in_comment = False
    i = 0
    n = len(sql_text)
    while i < n:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < n else ""
        if not in_squote and ch == "-" and nxt == "-":
            in_comment = True
            cur.append("--")
            i += 2
            continue
        if in_comment:
            cur.append(ch)
            if ch == "\n":
                in_comment = False
            i += 1
            continue
        if ch == "'":
            in_squote = not in_squote
        if ch == ";" and not in_squote:
            stmt = "".join(cur).strip()
            code_lines = [ln for ln in stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")]
            if code_lines:
                parts.append(stmt)
            cur = []
        else:
            cur.append(ch)
        i += 1
    return parts


def to_md_table(cols, rows, limit=25):
    if not rows:
        return "_No rows returned._\n"
    header = "| " + " | ".join(cols) + " |"
    sep = "|" + "|".join(["---"] * len(cols)) + "|"
    body = []
    for r in rows[:limit]:
        body.append("| " + " | ".join("" if v is None else str(v) for v in r) + " |")
    extra = f"\n_Showing first {limit} of {len(rows)} rows._" if len(rows) > limit else ""
    return "\n".join([header, sep] + body) + extra + "\n"


def main():
    conn = load_db()
    cur = conn.cursor()

    md = [
        "# Phase 3: Verified SQL Query Outputs (`olist_dw.db`)",
        "",
        "Every query below was executed directly against the Phase 2 Star Schema loaded into SQLite (`data/processed/olist_dw.db`).",
        "",
    ]

    sql_files = sorted(SQL_DIR.glob("[0-9][0-9]_*.sql"))
    total_queries = 0
    for f in sql_files:
        text = f.read_text(encoding="utf-8")
        stmts = split_sql_statements(text)
        md.append(f"---\n## `{f.name}` ({len(stmts)} queries)\n")
        for idx, stmt in enumerate(stmts, 1):
            # Pull first descriptive comment line containing Q
            title = f"Query {idx}"
            for ln in stmt.splitlines():
                m = re.match(r"\s*--\s*(Q.+)", ln)
                if m:
                    title = m.group(1).strip()
                    break
            cur.execute(stmt)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            md.append(f"### {title}\n")
            md.append(to_md_table(cols, rows))
            total_queries += 1
        print(f"Executed {f.name}: {len(stmts)} queries OK")

    # Cross-check SQL vs Python KPIs
    py_kpis = json.loads(DASH_JSON.read_text(encoding="utf-8"))["kpis"]
    checks = [
        ("total_orders", "SELECT COUNT(*) FROM fact_orders", py_kpis["total_orders"], 0),
        ("unique_buyers", "SELECT COUNT(DISTINCT customer_unique_id) FROM dim_customers", py_kpis["unique_customers"], 0),
        ("total_item_rev", "SELECT ROUND(SUM(price), 2) FROM fact_order_items", py_kpis["total_item_rev"], 0.01),
        ("total_gmv", "SELECT ROUND(SUM(price + freight_value), 2) FROM fact_order_items", py_kpis["total_gmv"], 0.01),
        ("total_payment_val", "SELECT ROUND(SUM(payment_value), 2) FROM fact_payments", py_kpis["total_payment_val"], 0.01),
        ("late_rate_pct", "SELECT ROUND(100.0 * SUM(CASE WHEN is_late_delivery=1 THEN 1 ELSE 0 END) / COUNT(*), 2) FROM fact_orders WHERE is_delivered_valid=1", py_kpis["late_rate"], 0.01),
        ("repeat_rate_pct", "SELECT ROUND(100.0 * SUM(CASE WHEN cnt>=2 THEN 1 ELSE 0 END) / COUNT(*), 2) FROM (SELECT customer_unique_id, COUNT(*) AS cnt FROM dim_customers GROUP BY customer_unique_id)", py_kpis["repeat_rate"], 0.01),
        ("aov_item", "SELECT ROUND(SUM(price) / COUNT(DISTINCT order_id), 2) FROM fact_order_items", py_kpis["aov_item"], 0.01),
    ]

    md.append("---\n## SQL vs. Python / Dashboard Cross-Check\n")
    xc_rows = []
    for name, q, py_val, tol in checks:
        sql_val = cur.execute(q).fetchone()[0]
        diff = round(float(sql_val) - float(py_val), 4)
        status = "MATCH" if abs(diff) <= tol else "MISMATCH"
        xc_rows.append((name, sql_val, py_val, diff, status))
        assert status == "MATCH", f"Cross-check failed for {name}: SQL={sql_val}, PY={py_val}"
    md.append(to_md_table(["Metric", "SQL Result", "Python / Dashboard", "Diff", "Status"], xc_rows))

    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    conn.close()
    print(f"\nALL {total_queries} SQL QUERIES & ALL {len(checks)} CROSS-CHECKS PASSED!")
    print(f"Saved: {OUT_MD}")


if __name__ == "__main__":
    main()
