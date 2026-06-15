
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import sqlite3
from pathlib import Path
from datetime import date

app = FastAPI(title="ענן 9900 — מיקומים")
DB = Path(__file__).parent / "locations.db"

MEMBERS = [
    {"name": "יוסי רם",        "team": "קודקוד"},
    {"name": "דניאל פישר",      "team": "קודקוד"},
    {"name": "אוריאל גלברג",    "team": "קודקוד"},
    {"name": "אלחנן סטון",      "team": "קודקוד"},
    {"name": "יצחק דמן",        "team": "קודקוד"},
    {"name": "ישראל הורן",      "team": "קודקוד"},
    {"name": "יוסי בן חיים",    "team": "קודקוד"},
    {"name": "דוב צוקר",        "team": "קודקוד"},
    {"name": "יונתן בן עמי",    "team": "קודקוד"},
    {"name": "סמדר",            "team": "DevOps"},
    {"name": "יצחק",            "team": "DevOps"},
    {"name": "אלעזר מיירס",     "team": "DevOps"},
    {"name": "ישראל ירבלום",    "team": "DevOps"},
    {"name": "גל חאזי",         "team": "רוחבי"},
    {"name": "עדן זיסו",        "team": "רוחבי"},
    {"name": "יוסף דהן",        "team": "רוחבי"},
]

# day_key → Hebrew name (the 7 days we track)
DAY_KEYS = ["thu", "fri", "sat", "sun", "mon", "tue", "wed"]
DAY_HE   = {"thu":"חמישי","fri":"שישי","sat":"שבת","sun":"ראשון","mon":"שני","tue":"שלישי","wed":"רביעי"}


def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        # locations table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS locations (
                request_id INTEGER NOT NULL,
                member     TEXT NOT NULL,
                day_key    TEXT NOT NULL,
                location   TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (request_id, member, day_key)
            )
        """)
        # requests table – manager creates these
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                label      TEXT NOT NULL,
                days_json  TEXT NOT NULL,   -- JSON list of {key, date_iso, he}
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        # known cities for autocomplete
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cities (
                name TEXT PRIMARY KEY
            )
        """)
        # seed with common cities
        for city in ["בסיס - רעננה","בסיס - הקריה","רעננה","קריה","תל אביב","ירושלים","בית שמש","נתניה",
                     "אשדוד","באר שבע","חיפה","ביתר עילית","רכסים","פתח תקווה",
                     "בני ברק","גדרה","ראשון לציון","רמת גן","הוד השרון","כפר סבא"]:
            conn.execute("INSERT OR IGNORE INTO cities(name) VALUES(?)", (city,))
        conn.commit()


init_db()


# ── Models ──────────────────────────────────────────────────────────────────

class CreateRequest(BaseModel):
    label: str                  # free text label, e.g. "שבוע 24"
    days: list[dict]            # [{key, date_iso, he}, ...]

class LocationSubmission(BaseModel):
    request_id: int
    member: str
    days: dict[str, str]        # {day_key: location}

class AddCity(BaseModel):
    name: str


# ── API: requests (manager) ──────────────────────────────────────────────────

@app.get("/api/requests")
def list_requests():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, label, days_json, created_at FROM requests ORDER BY id DESC"
        ).fetchall()
    return [{"id": r["id"], "label": r["label"],
             "days": __import__('json').loads(r["days_json"]),
             "created_at": r["created_at"]} for r in rows]


@app.post("/api/requests")
def create_request(req: CreateRequest):
    import json
    if not req.days:
        raise HTTPException(400, "No days provided")
    for d in req.days:
        if "key" not in d or "date_iso" not in d or "he" not in d:
            raise HTTPException(400, "Invalid day format")
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO requests(label, days_json) VALUES(?,?)",
            (req.label.strip(), json.dumps(req.days, ensure_ascii=False))
        )
        conn.commit()
        return {"id": cur.lastrowid}


@app.delete("/api/requests/{req_id}")
def delete_request(req_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM locations WHERE request_id=?", (req_id,))
        conn.execute("DELETE FROM requests WHERE id=?", (req_id,))
        conn.commit()
    return {"ok": True}


# ── API: locations ───────────────────────────────────────────────────────────

@app.get("/api/requests/{req_id}/locations")
def get_locations(req_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT member, day_key, location FROM locations WHERE request_id=?",
            (req_id,)
        ).fetchall()
    result: dict = {}
    for row in rows:
        if row["member"] not in result:
            result[row["member"]] = {}
        result[row["member"]][row["day_key"]] = row["location"]
    return result


@app.post("/api/locations")
def save_locations(sub: LocationSubmission):
    member_names = [m["name"] for m in MEMBERS]
    if sub.member not in member_names:
        raise HTTPException(400, "Unknown member")
    # verify request exists
    with get_conn() as conn:
        req = conn.execute("SELECT id FROM requests WHERE id=?", (sub.request_id,)).fetchone()
        if not req:
            raise HTTPException(404, "Request not found")
        for day_key, location in sub.days.items():
            conn.execute(
                """INSERT INTO locations (request_id, member, day_key, location)
                   VALUES (?,?,?,?)
                   ON CONFLICT(request_id,member,day_key)
                   DO UPDATE SET location=excluded.location""",
                (sub.request_id, sub.member, day_key, location.strip())
            )
        conn.commit()
    return {"ok": True}


@app.delete("/api/requests/{req_id}/locations/{member}")
def clear_member(req_id: int, member: str):
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM locations WHERE request_id=? AND member=?",
            (req_id, member)
        )
        conn.commit()
    return {"ok": True}


# ── API: members ─────────────────────────────────────────────────────────────

@app.get("/api/members")
def get_members():
    return MEMBERS


# ── API: cities ──────────────────────────────────────────────────────────────

@app.get("/api/cities")
def get_cities():
    with get_conn() as conn:
        rows = conn.execute("SELECT name FROM cities ORDER BY name").fetchall()
    return [r["name"] for r in rows]


@app.post("/api/cities")
def add_city(body: AddCity):
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Empty name")
    with get_conn() as conn:
        conn.execute("INSERT OR IGNORE INTO cities(name) VALUES(?)", (name,))
        conn.commit()
    return {"ok": True}


# ── Serve frontend ───────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def root():
    return FileResponse(Path(__file__).parent / "static" / "index.html")

app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
