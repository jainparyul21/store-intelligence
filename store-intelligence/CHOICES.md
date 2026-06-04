# CHOICES.md — Engineering Decisions & Trade-offs

**Author:** Paryul Jain  
**Challenge:** Purplle Tech Challenge 2026 — Round 2

---

## Model Selection: YOLOv8m

**Chosen:** `yolov8m` (medium variant)  
**Alternatives considered:** YOLOv8n (nano), YOLOv8x (xlarge), DETR, Faster R-CNN

**Why YOLOv8m:**
- Best accuracy/speed balance for RTX 3050 class GPUs — nano under-detects in crowded scenes, xlarge too slow for real-time
- Native ByteTrack integration via `ultralytics` library (single API call, no custom glue code)
- Pre-trained on COCO with strong person class (class 0) performance in retail environments
- Production-proven: runs reliably on the target hardware

**Trade-off:** Slightly lower accuracy than YOLOv8x on small/partially occluded persons, but 3× faster (~45fps vs ~15fps on RTX 3050). For store intelligence, recall matters more than precision — a missed entry is worse than a false detection.

---

## Tracking: ByteTrack

**Chosen:** ByteTrack (via ultralytics `tracker="bytetrack.yaml"`)  
**Alternatives:** DeepSORT, StrongSORT, SORT, BoT-SORT

**Why ByteTrack:**
- Handles low-confidence detections better than SORT — crucial for occlusion (e.g., person behind display rack)
- No re-ID model needed (unlike DeepSORT) — simpler deployment, no appearance embedding overhead
- Better ID consistency through crowd scenes (e.g., group of shoppers entering together)
- Native in ultralytics — zero additional dependencies

**Trade-off:** Without appearance embeddings (like DeepSORT), re-identification after total occlusion is weaker. Compensated by the 5-minute re-entry window in `PersonTracker` — if a track ID is re-assigned to the same physical person, we bridge the gap.

---

## Database: SQLite

**Chosen:** SQLite (shared Docker volume)  
**Alternatives:** PostgreSQL, Redis + PostgreSQL, InfluxDB (time-series)

**Why SQLite:**
- Zero-infrastructure: no separate DB container, no connection pooling, no credentials
- `docker compose up` works without any setup — directly satisfies the acceptance gate requirement
- More than sufficient for single-store, single-day event volumes (~10K–100K events)
- Indexed on `event_type`, `person_id`, `timestamp`, `zone_id` — all queries stay under 20ms

**Trade-off:** Not suitable for multi-store, multi-day, or concurrent write-heavy workloads. For a production deployment across 50+ stores, I'd migrate to TimescaleDB (Postgres extension for time-series) with a message queue (Kafka or RabbitMQ) between pipeline and DB.

---

## Entry/Exit Detection: Line Crossing vs. Zone-Based

**Chosen:** Y-axis line crossing (threshold-based) on entrance camera  
**Alternatives:** Dedicated entry/exit zones, door state detection, IoT sensors

**Why line crossing:**
- Simpler and more reliable than polygon zones at the entrance (narrow choke point)
- Directional: moving bottom-to-top = entering, top-to-bottom = exiting — gives clean binary signals
- Robust to loitering near entrance (person must actually cross the line)

**Entry line:** `y = 0.65` (65% down the frame)  
**Exit line:** `y = 0.35` (35% down the frame — separated to avoid double-counting)

**Trade-off:** Camera calibration matters. If the camera angle changes, thresholds need recalibration. A production system would add a calibration UI.

---

## Staff Detection: Heuristic vs. Model

**Chosen:** Rule-based heuristic (frame count + centroid variance)  
**Alternatives:** Appearance classification (uniform detection), separate staff tracking zone, manual whitelist

**Why heuristic:**
- No labeled training data available for this store
- Staff genuinely behave differently: stay long, move less (behind counter), return daily
- Two-signal approach is robust: a customer can stay long (high frame count) but will move around (high variance). Staff have BOTH high count AND low movement.

**Thresholds:**
- `STAFF_FRAME_THRESHOLD = 3000` (~100s at 30fps)
- `STAFF_MOVEMENT_THRESHOLD = 0.0025` (normalized variance)

**Trade-off:** Roaming staff (e.g., floor walkers) may be miscounted as visitors for the first ~100s. Acceptable for daily analytics — doesn't materially affect conversion rate calculation.

---

## Anomaly Detection: Rule-Based + Isolation Forest

**Chosen:** Hybrid — deterministic rules + unsupervised ML  
**Alternatives:** Pure statistical (Z-score), LSTM-based forecasting, threshold alerts only

**Why hybrid:**
- Rules catch known, well-defined anomalies instantly (crowd spike, high return rate) with zero training data needed
- Isolation Forest catches unknown patterns in hourly GMV/transaction vectors — things we haven't explicitly programmed
- Isolation Forest is appropriate here: unsupervised, works on small datasets (10–24 hourly points), no tuning needed beyond `contamination` parameter

**Isolation Forest features:** `[hourly_gmv, hourly_transactions, hourly_items_sold]`  
**Contamination:** 0.15 (expect ~15% of hours to be anomalous — conservative)

**Trade-off:** With only one day of data (101 transactions), the ML signal is directional, not definitive. In a production system, I'd train on 90+ days of historical hourly data per store.

---

## API Framework: FastAPI

**Chosen:** FastAPI  
**Alternatives:** Flask, Django REST Framework, Express (Node)

**Why FastAPI:**
- Automatic OpenAPI docs at `/docs` — evaluators can verify all endpoints interactively
- Pydantic validation built-in — clean request/response schemas
- Async-ready — future-proof for WebSocket live updates
- Python ecosystem alignment with the pipeline (shared pandas, sklearn)

---

## Frontend: React + Recharts + Tailwind

**Chosen:** Vite + React 18 + Recharts + Tailwind CSS  
**Alternatives:** Next.js, Grafana, Metabase, plain HTML

**Why this stack:**
- Vite builds produce a static bundle served via Nginx — no Node runtime in production container
- Recharts is pure React — no additional canvas/SVG complexity
- Tailwind: utility-first, dark theme trivial, no CSS file bloat
- Full control over layout and UX — Grafana/Metabase would look generic

**Trade-off:** More code than a Grafana dashboard, but the result is a purpose-built UI that demonstrates product thinking, not just data visualization.

---

## Processing Optimization: Frame Skipping

**Chosen:** `skip_frames=2` (process every 3rd frame)  
**Alternatives:** Process every frame, adaptive frame skipping, keyframe-only

**Why every 3rd frame:**
- At 30fps, people move ~5cm per frame. Skipping 2 frames (10fps effective) loses <15cm of movement — imperceptible for entry/exit detection
- 3× speedup — allows near-real-time processing on GPU
- ByteTrack interpolates positions between processed frames

**Trade-off:** Very fast movements (running, sudden direction changes) may have slightly less accurate tracking. Acceptable for retail environment where people walk at normal pace.

---

## What I Would Do Differently in Production

1. **Message queue (Kafka/RabbitMQ):** Decouple pipeline from API — pipeline publishes events, API consumes. Prevents DB lock contention.
2. **TimescaleDB:** Replace SQLite for multi-store, multi-day time-series queries with automatic partitioning.
3. **Re-ID model:** Add appearance embeddings (OSNet or BoT-SORT's CMC) for better cross-camera person tracking.
4. **Camera calibration UI:** Web interface to set entry/exit lines and zone polygons per camera without code changes.
5. **WebSocket push:** Replace polling in dashboard with server-sent events for true real-time updates.
6. **Prometheus + Grafana:** Add `/metrics` in Prometheus format for infrastructure observability alongside business metrics.
