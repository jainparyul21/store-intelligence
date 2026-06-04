from fastapi import APIRouter
import pandas as pd
import math
from datetime import datetime
from db import query, scalar, db_exists
from sales_data import SALES_DATA

router = APIRouter()


def load_sales() -> pd.DataFrame:
    df = pd.DataFrame(SALES_DATA)
    df["order_hour"] = pd.to_datetime(df["order_time"], format="%H:%M:%S").dt.hour
    return df


def safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        if math.isnan(val) or math.isinf(val):
            return default
    except (TypeError, ValueError):
        pass
    return float(val)


@router.get("/anomalies")
def get_anomalies():
    db_ok    = db_exists()
    sales    = load_sales()
    anomalies = []

    # 1. Crowd spike
    if db_ok:
        for s in query("""
            SELECT strftime('%H:%M', timestamp) as minute, COUNT(*) as cnt
            FROM events WHERE event_type='entry' AND is_staff=0
            GROUP BY minute HAVING cnt >= 5 ORDER BY cnt DESC LIMIT 5
        """):
            anomalies.append({
                "type": "crowd_spike",
                "severity": "high" if s["cnt"] >= 10 else "medium",
                "timestamp": s["minute"],
                "value": int(s["cnt"]),
                "message": f"Crowd spike: {s['cnt']} entries in 1 minute at {s['minute']}",
            })

    # 2. Return rate
    returns   = sales[sales["invoice_type"] == "return"] if "invoice_type" in sales.columns else pd.DataFrame()
    total_txns = sales["order_id"].nunique()
    if not returns.empty and total_txns > 0:
        rate = len(returns) / total_txns
        if rate > 0.20:
            anomalies.append({
                "type": "high_return_rate", "severity": "medium", "timestamp": "2026-04-10",
                "value": round(rate * 100, 1),
                "message": f"Return rate {rate*100:.1f}% exceeds 20% threshold",
            })

    # 3. Low revenue hours
    hourly = (
        sales.groupby("order_hour")
             .agg(gmv=("GMV","sum"), txns=("order_id","nunique"))
             .reset_index()
    )
    if len(hourly) > 3:
        mean_gmv = safe_float(hourly["gmv"].mean())
        std_gmv  = safe_float(hourly["gmv"].std(), 1)
        for _, row in hourly.iterrows():
            if int(row["txns"]) > 0 and float(row["gmv"]) < mean_gmv - 2 * std_gmv:
                anomalies.append({
                    "type": "low_revenue_hour", "severity": "medium",
                    "timestamp": f"{int(row['order_hour']):02d}:00",
                    "value": int(row["gmv"]),
                    "message": f"Hour {int(row['order_hour'])}:00 — {int(row['txns'])} txns but unusually low GMV ₹{int(row['gmv'])}",
                })

    # 4. Extended dwell
    if db_ok:
        for p in query("SELECT person_id, dwell_seconds FROM persons WHERE is_staff=0 AND dwell_seconds > 3600"):
            anomalies.append({
                "type": "extended_dwell", "severity": "low",
                "timestamp": datetime.now().strftime("%H:%M"),
                "value": round(p["dwell_seconds"] / 60, 1),
                "message": f"Person {p['person_id'][:8]} in store for {p['dwell_seconds']/60:.0f} minutes",
            })

    # 5. Staff coverage gaps
    for sp, grp in sales.groupby("salesperson_name"):
        if pd.isna(sp):
            continue
        active_hours = set(int(h) for h in grp["order_hour"].tolist())
        gaps = sorted(set(range(12, 22)) - active_hours)
        if len(gaps) > 3:
            anomalies.append({
                "type": "staff_coverage_gap", "severity": "low", "timestamp": "2026-04-10",
                "value": len(gaps),
                "message": f"'{sp}' inactive for {len(gaps)} hours: {gaps[:3]}...",
            })

    # 6. ML — Isolation Forest
    ml_anomalies = []
    try:
        from sklearn.ensemble import IsolationForest
        if len(hourly) >= 5:
            X = hourly[["gmv", "txns"]].fillna(0).values
            clf   = IsolationForest(contamination=0.15, random_state=42)
            preds = clf.fit_predict(X)
            scores = clf.score_samples(X)
            for i, (pred, score) in enumerate(zip(preds, scores)):
                if pred == -1:
                    row   = hourly.iloc[i]
                    score = safe_float(score)
                    ml_anomalies.append({
                        "type": "ml_anomaly", "severity": "medium",
                        "timestamp": f"{int(row['order_hour']):02d}:00",
                        "value": round(score, 3),
                        "anomaly_score": round(score, 3),
                        "message": f"Hour {int(row['order_hour'])}:00 flagged by Isolation Forest (score={score:.3f}) — GMV=₹{int(row['gmv'])}, txns={int(row['txns'])}",
                    })
    except Exception:
        pass

    all_anomalies = anomalies + ml_anomalies
    return {
        "total":    len(all_anomalies),
        "high":     sum(1 for a in all_anomalies if a["severity"] == "high"),
        "medium":   sum(1 for a in all_anomalies if a["severity"] == "medium"),
        "low":      sum(1 for a in all_anomalies if a["severity"] == "low"),
        "anomalies": sorted(all_anomalies, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["severity"], 3)),
        "analysis_timestamp": datetime.now().isoformat(),
    }
