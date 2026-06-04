from fastapi import APIRouter
from fastapi.responses import JSONResponse
import pandas as pd
import json
import os
from db import query, scalar, db_exists
from sales_data import SALES_DATA

router = APIRouter()


def load_sales() -> pd.DataFrame:
    df = pd.DataFrame(SALES_DATA)
    df["order_hour"] = pd.to_datetime(df["order_time"], format="%H:%M:%S").dt.hour
    return df


def safe(val, default=0):
    """Convert NaN/None/inf to a safe JSON-serializable value."""
    if val is None:
        return default
    try:
        import math
        if math.isnan(val) or math.isinf(val):
            return default
    except (TypeError, ValueError):
        pass
    return val


@router.get("/metrics")
def get_metrics():
    db_ok = db_exists()
    sales = load_sales()

    total_entries   = scalar("SELECT COUNT(*) FROM events WHERE event_type='entry' AND is_staff=0") if db_ok else 0
    unique_visitors = scalar("SELECT COUNT(DISTINCT person_id) FROM persons WHERE is_staff=0") if db_ok else 0
    total_exits     = scalar("SELECT COUNT(*) FROM events WHERE event_type='exit' AND is_staff=0") if db_ok else 0
    avg_dwell_raw   = scalar("SELECT AVG(dwell_seconds) FROM persons WHERE is_staff=0 AND dwell_seconds > 0") if db_ok else 0
    staff_count     = scalar("SELECT COUNT(DISTINCT person_id) FROM persons WHERE is_staff=1") if db_ok else 0
    avg_dwell       = safe(avg_dwell_raw, 0)

    total_transactions = int(sales["order_id"].nunique())
    unique_customers   = int(sales["customer_number"].nunique())
    total_gmv          = int(sales["GMV"].sum())
    total_items        = int(sales["qty"].sum())

    basket_series = sales.groupby("order_id")["total_amount"].sum()
    avg_basket = round(safe(basket_series.mean(), 0), 2)

    conversion_rate = round((unique_customers / unique_visitors * 100), 2) if unique_visitors > 0 else 0

    hourly_transactions = {
        str(int(k)): int(v)
        for k, v in sales.groupby("order_hour")["order_id"].nunique().items()
    }

    top_depts = {
        k: int(v)
        for k, v in sales.groupby("dep_name")["GMV"].sum()
                        .sort_values(ascending=False).items()
    }

    top_brands = {
        k: int(v)
        for k, v in sales.groupby("brand_name")["GMV"].sum()
                        .sort_values(ascending=False).head(10).items()
    }

    return {
        "store": "Brigade Road, Bangalore",
        "date": "2026-04-10",
        "footfall": {
            "total_entries":       total_entries,
            "unique_visitors":     unique_visitors,
            "total_exits":         total_exits,
            "currently_in_store":  max(0, total_entries - total_exits),
            "staff_on_floor":      staff_count,
        },
        "dwell": {
            "avg_dwell_seconds": round(avg_dwell, 1),
            "avg_dwell_minutes": round(avg_dwell / 60, 2),
        },
        "sales": {
            "total_transactions":    total_transactions,
            "unique_buyers":         unique_customers,
            "total_gmv_inr":         total_gmv,
            "total_items_sold":      total_items,
            "avg_basket_value_inr":  avg_basket,
        },
        "conversion": {
            "rate_percent": conversion_rate,
            "visitors":     unique_visitors,
            "buyers":       unique_customers,
            "label":        f"{unique_customers} of {unique_visitors} visitors converted",
        },
        "top_departments":    top_depts,
        "top_brands":         top_brands,
        "hourly_transactions": hourly_transactions,
    }


@router.get("/metrics/hourly")
def get_hourly_breakdown():
    sales = load_sales()
    db_ok = db_exists()
    hours = list(range(10, 22))

    hourly_sales = {}
    hourly_gmv   = {}
    for h, grp in sales.groupby("order_hour"):
        hourly_sales[int(h)] = int(grp["order_id"].nunique())
        hourly_gmv[int(h)]   = int(grp["GMV"].sum())

    hourly_entries = {}
    if db_ok:
        rows = query("""
            SELECT CAST(strftime('%H', timestamp) AS INTEGER) as hour, COUNT(*) as cnt
            FROM events WHERE event_type='entry' AND is_staff=0 GROUP BY hour
        """)
        hourly_entries = {r["hour"]: r["cnt"] for r in rows}

    result = []
    for h in hours:
        entries = hourly_entries.get(h, 0)
        txns    = hourly_sales.get(h, 0)
        gmv     = hourly_gmv.get(h, 0)
        result.append({
            "hour":            h,
            "hour_label":      f"{h:02d}:00",
            "footfall":        entries,
            "transactions":    txns,
            "gmv_inr":         gmv,
            "conversion_rate": round(txns / entries * 100, 1) if entries > 0 else 0,
        })
    return {"hourly": result}


@router.get("/metrics/zones")
def get_zone_metrics():
    if not db_exists():
        return {"zones": []}
    rows = query("""
        SELECT zone_id, zone_name,
               COUNT(DISTINCT person_id) as visitors,
               COUNT(*) as events
        FROM events
        WHERE event_type IN ('dwell_start','zone_transition')
          AND is_staff=0 AND zone_id IS NOT NULL
        GROUP BY zone_id, zone_name ORDER BY visitors DESC
    """)
    return {"zones": rows}
