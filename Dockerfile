# משתמשים באימג' רשמי וקל משקל של פייתון
FROM python:3.11-slim

# הגדרת תיקיית העבודה בתוך המיכל
WORKDIR /app

# העתקת קובץ הדרישות והתקנת החבילות
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# העתקת כל שאר קבצי הפרויקט לתוך התיקייה /app
# (כולל server.py ותיקיית static אם קיימת)
COPY . .

# חשיפת הפורט שבו השרת ירוץ
EXPOSE 8000

# פקודת ההרצה של FastAPI באמצעות uvicorn
CMD ["uvicorn", "server.py:app", "--host", "0.0.0.0", "--port", "8000"]