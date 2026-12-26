"""SQLite persistence. Connections are per operation; parameters are bound."""
from __future__ import annotations
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

class Store:
    def __init__(self,path:str):
        self.path=path
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL)")
    def connect(self):
        conn=sqlite3.connect(self.path,timeout=5)
        conn.execute("PRAGMA busy_timeout=5000")
        return conn
    def save(self,result:dict)->dict:
        run={"id":uuid.uuid4().hex,"created_at":datetime.now(timezone.utc).isoformat(),**result}
        with self.connect() as conn:
            conn.execute("INSERT INTO runs VALUES (?, ?, ?)",(run["id"],run["created_at"],json.dumps(run)))
        return run
    def get(self,run_id:str)->dict|None:
        with self.connect() as conn:
            row=conn.execute("SELECT payload FROM runs WHERE id=?",(run_id,)).fetchone()
        return json.loads(row[0]) if row else None
    def list(self,limit:int=50)->list[dict]:
        with self.connect() as conn:
            rows=conn.execute("SELECT payload FROM runs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
        return [{k:v for k,v in json.loads(row[0]).items() if k!="results"} for row in rows]
