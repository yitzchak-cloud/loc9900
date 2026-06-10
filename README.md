# כס״ל ושליטה — ענן 9900

מערכת דיווח מיקום שבועי לצוות.

## הרצה

```bash
pip install fastapi uvicorn
cd loc9900
uvicorn server:app --host 0.0.0.0 --port 8000
```

פתח דפדפן בכתובת: http://localhost:8000

## הרצה בפנים (ברשת הפנימית)
```bash
uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```
כל אחד בצוות פותח http://<IP-של-המחשב>:8000

## קבצים
- `server.py` — FastAPI backend, SQLite DB
- `static/index.html` — ממשק משתמש מלא
- `locations.db` — נוצר אוטומטית בהרצה ראשונה

## API
| Method | Path | תיאור |
|--------|------|-------|
| GET | /api/members | רשימת חברי הצוות |
| GET | /api/week/{week_key} | כל המיקומים לשבוע |
| POST | /api/week | שמירת מיקומי חבר |
| DELETE | /api/week/{week_key}/{member} | מחיקת מיקומי חבר |

## הוספת שמות
ערוך את `MEMBERS` ב-`server.py`.
