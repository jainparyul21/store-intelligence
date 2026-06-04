# DESIGN.md — Store Intelligence System

**Author:** Paryul Jain  
**Store:** Purplle — Brigade Road, Bangalore  
**Challenge:** Purplle Tech Challenge 2026 — Round 2

---

## System Overview

A three-service containerized pipeline that transforms raw CCTV footage and POS data into real-time business intelligence for a retail store.

```
┌──────────────────────────────────────────────────────────────┐
│                     Docker Compose Network                    │
│                                                              │
│  ┌─────────────┐     ┌──────────────┐     ┌─────────────┐  │
│  │  Pipeline   │────▶│  SQLite DB   │◀────│     API     │  │
│  │  (YOLOv8 +  │     │  (shared     │     │  (FastAPI)  │  │
│  │  ByteTrack) │     │   volume)    │     │             │  │
│  └─────────────┘     └──────────────┘     └──────┬──────┘  │
│                                                   │         │
│                                           ┌───────▼──────┐  │
│                                           │  Dashboard   │  │
│                                           │  (React +    │  │
│                                           │  Nginx)      │  │
│                                           └──────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

---

## Component Architecture

### 1. Detection Pipeline (`/pipeline`)

**Entry point:** `main.py` → scans `/app/footage/` and processes all video files.

**Core flow per video frame:**
```
Frame → YOLOv8 (person detection, class=0)
      → ByteTrack (multi-object tracking, persistent IDs)
      → PersonTracker (stable UUID mapping, re-entry, staff detection)
      → Zone Assignment (point-in-polygon against store zones)
      → Line Crossing (entry/exit via Y-threshold on entrance camera)
      → EventWriter (buffered writes to SQLite)
```

**Key classes:**
- `StorePipeline` — orchestrates detection + tracking per video file
- `PersonTracker` — wraps ByteTrack IDs into stable person UUIDs with state
- `EventWriter` — batched SQLite writes (flush every 50 events)
- `Zone` — dataclass representing a named store region

**Event types generated:**
| Event | Trigger |
|-------|---------|
| `entry` | Person centroid crosses entry line (bottom→top on entrance cam) |
| `exit` | Person centroid crosses exit line OR track goes stale (3s gap) |
| `dwell_start` | Person present in a zone for ≥10 seconds |
| `zone_transition` | Person changes current zone |

**Edge case handling:**
- **Re-entry:** When a person exits and re-enters within 5 minutes, the same `person_id` is preserved and `total_visits` incremented. ByteTrack may assign a new track ID — we bridge via a time-windowed lookup.
- **Staff detection:** Any person who accumulates >3000 frames (~100s at 30fps) with low centroid variance (< 0.0025 normalized) is flagged `is_staff=True` and excluded from all visitor metrics.
- **Occlusion / stale tracks:** Tracks not updated for 3 seconds are evicted — triggering an `exit` event automatically.
- **Group entry:** Each independently tracked bounding box is counted separately. Groups naturally generate multiple `entry` events.
- **Confidence threshold:** YOLOv8 detections below 40% confidence are dropped.

### 2. SQLite Event Store

Chosen over Postgres for zero-setup portability in Docker. Shared via a named volume between `pipeline` and `api` containers.

**Tables:**
- `events` — raw event log (indexed on type, person, timestamp, zone)
- `persons` — aggregated person state (dwell, zones visited, conversion flag)
- `zone_stats` — periodic zone snapshots
- `pipeline_meta` — key/value metadata (start time, source video, etc.)

### 3. API (`/api`)

FastAPI application with 4 route groups:

| Route | Purpose |
|-------|---------|
| `GET /metrics` | Core KPIs: footfall, dwell, conversion rate, GMV, basket size |
| `GET /metrics/hourly` | Time-series data for charts (footfall + sales per hour) |
| `GET /metrics/zones` | Per-zone visitor counts and dwell |
| `GET /funnel` | 4-stage customer journey with drop-off analysis |
| `GET /anomalies` | Rule-based + ML (Isolation Forest) anomaly detection |
| `GET /events` | Paginated raw event log |
| `GET /persons` | Tracked persons list |
| `GET /health` | Health check (required by Docker Compose) |

**Data fusion:** The API joins CCTV-derived visitor counts (from SQLite) with POS transaction data (from `sales.csv`) to compute the conversion rate:

```
Conversion Rate = Unique Buyers (POS) / Unique Visitors (CCTV) × 100
```

**Graceful degradation:** If the pipeline DB doesn't exist yet (pipeline still running), all CCTV-based fields return 0 and the API still serves POS-derived metrics.

### 4. Dashboard (`/dashboard`)

React 18 + Vite + Tailwind + Recharts. Single-page app with 4 tabs:
- **Overview:** KPI cards, hourly footfall/transaction time-series, GMV by department
- **Funnel:** Visual 4-stage conversion funnel with drop-off percentages
- **Anomalies:** Severity-tagged anomaly list (rule-based + ML)
- **Events:** Live scrolling event log

Auto-refreshes every 15–30 seconds via `useApi` hook.

---

## Data Flow Diagram

```
CCTV Videos (/footage/)
      │
      ▼
YOLOv8m person detection (class=0, conf≥0.40)
      │
      ▼
ByteTrack multi-object tracking (persistent track IDs)
      │
      ▼
PersonTracker
  ├─ UUID assignment (new or re-entry)
  ├─ Staff detection (frame count + movement variance)
  ├─ Zone assignment (point-in-polygon)
  └─ Line crossing (entry / exit events)
      │
      ▼
EventWriter → SQLite events + persons tables
      │
      ▼
FastAPI ────────────────────────┐
  ├─ CCTV metrics               │
  └─ POS sales.csv fusion       │
      │                         │
      ▼                         │
React Dashboard ◀───────────────┘
  (polling /metrics, /funnel, /anomalies every 15-30s)
```

---

## Zone Mapping

Store zones are mapped from the Brigade Road layout XLSX to normalized (0–1) polygon coordinates per camera. Each zone belongs to exactly one camera. The entrance camera (CAM_01) contains the entry/exit boundary lines.

| Zone | Department | Camera |
|------|-----------|--------|
| zone_entrance | Entrance | CAM_01 |
| zone_exit | Exit | CAM_01 |
| zone_skin | Skincare | CAM_02 |
| zone_makeup | Makeup | CAM_03 |
| zone_billing | Billing/POS | CAM_04 |
| zone_hair | Hair & Personal Care | CAM_05 |
| zone_fragrance | Fragrance & Bath | CAM_06 |
