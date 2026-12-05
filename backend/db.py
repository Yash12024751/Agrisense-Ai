"""SQLite prediction history."""
import json
import sqlite3
import time

import pandas as pd

from backend.config import DB_PATH


def _conn():
    DB_PATH.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS predictions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, kind TEXT, summary TEXT,
        inputs TEXT, result TEXT)""")
    return con


def add_prediction(kind: str, inputs: dict, result: dict, summary: str) -> None:
    with _conn() as con:
        con.execute("INSERT INTO predictions(ts, kind, summary, inputs, result) VALUES (?,?,?,?,?)",
                    (time.strftime("%Y-%m-%d %H:%M:%S"), kind, summary,
                     json.dumps(inputs, default=str), json.dumps(result, default=str)))


def get_history(kind: str = None, limit: int = 500) -> pd.DataFrame:
    q, args = "SELECT id, ts, kind, summary, inputs, result FROM predictions", []
    if kind and kind != "all":
        q += " WHERE kind=?"
        args.append(kind)
    q += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    with _conn() as con:
        return pd.read_sql_query(q, con, params=args)


def count() -> int:
    with _conn() as con:
        return con.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]


def clear_history() -> None:
    with _conn() as con:
        con.execute("DELETE FROM predictions")
