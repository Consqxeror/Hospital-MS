"""Local FastAPI edition. One isolated demo workspace per browser."""
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from prepare import cols, normalize, seed

app = FastAPI(title="Asterwell operations")
sqlite_path = os.getenv("TEST_SQLITE")
ist = timezone(timedelta(hours=5, minutes=30))


def connect():
    if sqlite_path:
        db = sqlite3.connect(sqlite_path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        return db
    import mysql.connector
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        database=os.environ["MYSQL_DATABASE"],
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
        time_zone="+05:30")


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))


def require(ok):
    if not ok:
        raise ValueError("Invalid input or conflicting operation")


def operate(db, sid, data, fresh):
    cursor = db.cursor() if sqlite_path else db.cursor(dictionary=True)

    def run(sql, *params):
        cursor.execute(sql if sqlite_path else sql.replace("?", "%s"), (sid, *params))
        return cursor

    def add(table, *values):
        run(f"INSERT INTO {table} VALUES (?" + ",?" * len(values) + ")", *values)

    def label(key="label"):
        value = data[key].strip()
        require(re.fullmatch(r"[\w .-]{1,50}", value))
        return value

    def amount():
        value = data["amount"]
        require(type(value) is int and 0 < value <= 1000000)
        return value

    today = datetime.now(ist).date()
    if fresh:
        for table, values in normalize(seed()):
            if table == "visits":
                values[3] = today.isoformat() + values[3][10:]
            add(table, *values)

    op = data.get("op")
    key = str(uuid4())[:8]
    target = data.get("id")
    if op == "patient":
        age = data["age"]
        require(type(age) is int and 0 <= age <= 120)
        add("patients", key, label(), age)
    elif op == "doctor":
        add("doctors", key, label(), label("kind"), amount())
    elif op == "book":
        slot = datetime.strptime(data["slot"], "%Y-%m-%dT%H:%M")
        require(slot.date() >= today and 8 <= slot.hour <= 18 and slot.minute % 15 == 0)
        doc = run("SELECT fee FROM doctors WHERE sid=? AND id=?", data["doctor"]).fetchone()
        require(doc)
        add("visits", key, data["patient"], data["doctor"], slot.isoformat(timespec="minutes"), "Scheduled")
        add("charges", key, key, "Consultation", doc["fee"])
    elif op in ("advance", "charge", "pay", "cancel"):
        lock = "" if sqlite_path else " FOR UPDATE"
        visit = run("SELECT status FROM visits WHERE sid=? AND id=?" + lock, target).fetchone()
        require(visit)
        if op == "pay":
            require(label() in ("Cash", "Card", "UPI"))
            invoice = run("SELECT balance FROM ledger WHERE sid=? AND id=?", target).fetchone()
            require(amount() <= invoice["balance"])
            add("payments", key, target, label(), amount())
        elif op == "charge":
            add("charges", key, target, label(), amount())
        elif op == "advance":
            states = ["Scheduled", "Checked in", "In consultation", "Completed"]
            new = states[states.index(visit["status"]) + 1]
            run("UPDATE visits SET status='" + new + "' WHERE sid=? AND id=?", target)
        else:
            require(visit["status"] == "Scheduled")
            require(not run("SELECT id FROM payments WHERE sid=? AND visit=?", target).fetchone())
            run("DELETE FROM visits WHERE sid=? AND id=?", target)
    elif op == "task":
        kind, qty = data["kind"], data["qty"]
        require(kind in ("Wards", "Laboratory", "Pharmacy", "Prescriptions"))
        require(type(qty) is int and 1 <= qty <= 9999)
        add("tasks", key, kind, label(), None if kind == "Pharmacy" else data["patient"], qty)
    elif op == "adjust":
        delta = data["qty"]
        require(type(delta) is int and delta in (-1, 1))
        require(run(f"UPDATE tasks SET qty=qty+({delta}) WHERE sid=? AND id=? AND qty+({delta})>=0", target).rowcount)
    else:
        require(op in (None, "", "reset"))
    result = {}
    for table in [*cols, "ledger"]:
        order = " ORDER BY slot" if table == "ledger" else ""
        result[table] = [dict(r) for r in run(f"SELECT * FROM {table} WHERE sid=?" + order).fetchall()]
        for item in result[table]:
            del item["sid"]
    return result


@app.post("/api")
def api(request: Request, data: dict):
    if request.headers.get("origin") != str(request.base_url).rstrip("/"):
        return JSONResponse("Origin mismatch", 403)
    sid = request.cookies.get("aw_session", "")
    fresh = not re.fullmatch("[0-9a-f]{32}", sid) or data.get("op") == "reset"
    if fresh:
        sid = uuid4().hex
    with closing(connect()) as db:
        try:
            result = operate(db, sid, data, fresh)
            db.commit()
        except Exception as exc:
            db.rollback()
            if isinstance(exc, (ValueError, TypeError, KeyError, IndexError, AttributeError, sqlite3.IntegrityError)) or getattr(exc, "errno", None) in (1062, 1452):
                return JSONResponse("Check input, booking slot or remaining balance.", 409)
            raise
    from fastapi.encoders import jsonable_encoder
    response = JSONResponse(jsonable_encoder(result), headers={"Cache-Control": "no-store"})
    if fresh:
        response.set_cookie("aw_session", sid, max_age=604800, httponly=True,
                            secure=request.url.scheme == "https", samesite="strict")
    return response
