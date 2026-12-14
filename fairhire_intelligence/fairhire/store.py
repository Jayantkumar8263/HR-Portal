from __future__ import annotations
import sqlite3,json
from pathlib import Path
from datetime import datetime,timezone
def connect(db_path="reports/fairhire_history.sqlite3"):
    p=Path(db_path); p.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(p); con.execute("""CREATE TABLE IF NOT EXISTS audits(
      id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
      dataset_hash TEXT NOT NULL, rows_count INTEGER NOT NULL,
      protected_col TEXT NOT NULL, summary_json TEXT NOT NULL)""")
    con.commit(); return con
def save_audit(dataset_hash,rows_count,protected_col,summary,db_path="reports/fairhire_history.sqlite3"):
    con=connect(db_path)
    cur=con.execute("INSERT INTO audits(created_at,dataset_hash,rows_count,protected_col,summary_json) VALUES(?,?,?,?,?)",
      (datetime.now(timezone.utc).isoformat(),dataset_hash,int(rows_count),protected_col,json.dumps(summary,default=str)))
    con.commit(); audit_id=cur.lastrowid; con.close(); return audit_id
def list_audits(db_path="reports/fairhire_history.sqlite3",limit=50):
    con=connect(db_path); rows=con.execute("SELECT id,created_at,dataset_hash,rows_count,protected_col,summary_json FROM audits ORDER BY id DESC LIMIT ?",(int(limit),)).fetchall(); con.close()
    return [{"id":r[0],"created_at":r[1],"dataset_hash":r[2],"rows":r[3],"protected_col":r[4],"summary":json.loads(r[5])} for r in rows]
