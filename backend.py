import hmac
import os
import sqlite3
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI()
folder = Path(__file__).parent
app.mount("/static", StaticFiles(directory=folder / "static"), name="static")
DATABASE_URL = os.getenv("DATABASE_URL")  # set online, empty on your computer


def query(sql, values=()):
    if DATABASE_URL:  # online database (Postgres)
        import psycopg
        conn = psycopg.connect(DATABASE_URL)
        sql = sql.replace("?", "%s")
    else:  # a file on your computer (SQLite)
        conn = sqlite3.connect(folder / "complaints.db")
    try:
        cursor = conn.execute(sql, values)
        rows = cursor.fetchall() if cursor.description else []
        conn.commit()
        return rows
    finally:
        conn.close()


id_type = "SERIAL PRIMARY KEY" if DATABASE_URL else "INTEGER PRIMARY KEY AUTOINCREMENT"
query(f"CREATE TABLE IF NOT EXISTS complaints (id {id_type}, name TEXT, issue TEXT, status TEXT)")


class Entry(BaseModel):
    name: str
    issue: str


def to_record(row):
    number, name, issue, status = row
    return {"reference": f"CMP-{number:03d}", "name": name, "issue": issue, "status": status}


def find(reference):
    for row in query("SELECT id, name, issue, status FROM complaints"):
        record = to_record(row)
        if record["reference"] == reference.strip().upper():
            return row[0], record
    return None


def check_staff(password):
    real = os.getenv("ADMIN_PASSWORD")
    if not real or not hmac.compare_digest(password.encode(), real.encode()):
        raise HTTPException(status_code=401, detail="Wrong staff password")


@app.get("/")
def home():
    return FileResponse(folder / "index.html")


@app.post("/complaints")
def submit(entry: Entry):
    if not entry.name.strip() or not entry.issue.strip():
        return {"message": "Complete all fields."}
    rows = query("INSERT INTO complaints (name, issue, status) VALUES (?, ?, ?) RETURNING id",
                 (entry.name, entry.issue, "Open"))
    return {"message": f"Complaint recorded. Reference: CMP-{rows[0][0]:03d}"}


@app.get("/complaints")  # staff only
def all_complaints(x_password: str = Header("")):
    check_staff(x_password)
    return [to_record(r) for r in query("SELECT id, name, issue, status FROM complaints ORDER BY id")]


@app.get("/complaints/{reference}")
def search(reference: str):
    found = find(reference)
    if found is None:
        return {"message": "Unknown reference."}
    record = found[1]
    return {"message": f"{record['reference']}: {record['issue']} ({record['status']})"}


@app.post("/complaints/{reference}/resolve")  # staff only
def resolve(reference: str, x_password: str = Header("")):
    check_staff(x_password)
    found = find(reference)
    if found is None:
        return {"message": "Unknown reference."}
    query("UPDATE complaints SET status = ? WHERE id = ?", ("Resolved", found[0]))
    return {"message": f"{found[1]['reference']} is now Resolved."}