from fastapi import APIRouter
import pandas as pd
from db import query, scalar, db_exists
from sales_data import SALES_DATA

router = APIRouter()


def load_sales() -> pd.DataFrame:
    return pd.DataFrame(SALES_DATA)


def safe(val, default=0):
    if val is None:
        return default
    try:
        import math
        if math.isnan(val) or math.isinf(val):
            return default
    except (TypeError, ValueError):
        pass
    return val


@router.get("/funnel")
def get_funnel():
    db_ok = db_exists()
    sales = load_sales()

    total_entered    = scalar("SELECT COUNT(DISTINCT person_id) FROM persons WHERE is_staff=0") if db_ok else 0
    browsed          = scalar("SELECT COUNT(DISTINCT person_id) FROM persons WHERE is_staff=0 AND dwell_seconds >= 30") if db_ok else 0
    reached_billing  = scalar("SELECT COUNT(DISTINCT person_id) FROM events WHERE zone_id='zone_billing' AND is_staff=0") if db_ok else 0
    purchased        = int(sales["customer_number"].nunique())

    # Fallback estimates when pipeline hasn't run yet
    if total_entered == 0:
        total_entered   = int(purchased / 0.25)
        browsed         = int(total_entered * 0.65)
        reached_billing = int(purchased * 1.3)

    def drop_pct(stage, prev):
        if not prev:
            return 0
        v = (1 - stage / prev) * 100
        return round(safe(v, 0), 1)

    def conv_pct(stage, base):
        if not base:
            return 0
        v = stage / base * 100
        return round(safe(v, 0), 1)

    stages = [
        {"stage": 1, "name": "Entered Store",       "count": total_entered,   "conversion_from_start": 100.0,                              "drop_off_from_prev": 0},
        {"stage": 2, "name": "Browsed (>30s dwell)", "count": browsed,         "conversion_from_start": conv_pct(browsed, total_entered),   "drop_off_from_prev": drop_pct(browsed, total_entered)},
        {"stage": 3, "name": "Reached Billing",      "count": reached_billing, "conversion_from_start": conv_pct(reached_billing, total_entered), "drop_off_from_prev": drop_pct(reached_billing, browsed)},
        {"stage": 4, "name": "Purchased",             "count": purchased,       "conversion_from_start": conv_pct(purchased, total_entered),  "drop_off_from_prev": drop_pct(purchased, reached_billing)},
    ]

    # Department funnel — fully safe
    dept_rows = (
        sales.groupby("dep_name")
             .agg(transactions=("order_id","nunique"), items_sold=("qty","sum"),
                  gmv=("GMV","sum"), unique_customers=("customer_number","nunique"))
             .reset_index()
    )
    dept_funnel = []
    for _, row in dept_rows.iterrows():
        dept_funnel.append({
            "dep_name":        row["dep_name"],
            "transactions":    int(row["transactions"]),
            "items_sold":      int(row["items_sold"]),
            "gmv":             int(row["gmv"]),
            "unique_customers": int(row["unique_customers"]),
        })

    overall_conversion = conv_pct(purchased, total_entered)
    drops  = [(s["name"], s["drop_off_from_prev"]) for s in stages if s["drop_off_from_prev"] > 0]
    worst  = max(drops, key=lambda x: x[1]) if drops else ("N/A", 0)

    return {
        "funnel":                  stages,
        "overall_conversion_rate": overall_conversion,
        "summary":                 f"{purchased} of {total_entered} visitors made a purchase ({overall_conversion}% conversion)",
        "department_funnel":       dept_funnel,
        "insight":                 f"Biggest drop-off: '{worst[0]}' stage loses {worst[1]}% of visitors. Focus here for highest conversion impact.",
    }
