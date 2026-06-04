from fastapi import APIRouter, Query
from typing import Optional
from db import query, scalar, db_exists

router = APIRouter()


@router.get("/events")
def get_events(
    event_type: Optional[str] = None,
    person_id: Optional[str] = None,
    zone_id: Optional[str] = None,
    limit: int = Query(100, le=1000),
    offset: int = 0,
):
    if not db_exists():
        return {"events": [], "total": 0}

    filters = ["1=1"]
    params = []
    if event_type:
        filters.append("event_type = ?")
        params.append(event_type)
    if person_id:
        filters.append("person_id = ?")
        params.append(person_id)
    if zone_id:
        filters.append("zone_id = ?")
        params.append(zone_id)

    where = " AND ".join(filters)
    total = scalar(f"SELECT COUNT(*) FROM events WHERE {where}", params)
    rows = query(
        f"SELECT * FROM events WHERE {where} ORDER BY timestamp DESC LIMIT ? OFFSET ?",
        params + [limit, offset],
    )
    return {"events": rows, "total": total, "limit": limit, "offset": offset}


@router.get("/persons")
def get_persons(
    is_staff: Optional[int] = None,
    limit: int = Query(50, le=500),
):
    if not db_exists():
        return {"persons": [], "total": 0}

    filters = ["1=1"]
    params = []
    if is_staff is not None:
        filters.append("is_staff = ?")
        params.append(is_staff)

    where = " AND ".join(filters)
    total = scalar(f"SELECT COUNT(*) FROM persons WHERE {where}", params)
    rows = query(
        f"SELECT * FROM persons WHERE {where} ORDER BY first_seen DESC LIMIT ?",
        params + [limit],
    )
    return {"persons": rows, "total": total}
