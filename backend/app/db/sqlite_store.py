import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.db.base import DataStore


COLLECTIONS = [
    "users",
    "lost_items",
    "found_items",
    "matches",
    "verifications",
    "notifications",
    "recoveries",
    "agent_logs",
    "investigations",
    "flagged_content",
    "password_resets",
]


class SQLiteDataStore(DataStore):
    """Thread-safe persistent SQLite JSON-document store mirroring Firestore semantics."""

    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.RLock()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self) -> None:
        with self._lock, self._connect() as conn:
            for col in COLLECTIONS:
                conn.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {col} (
                        id TEXT PRIMARY KEY,
                        data TEXT NOT NULL,
                        created_at TEXT
                    )
                    """
                )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_lost_created ON lost_items(created_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_found_created ON found_items(created_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_notif_created ON notifications(created_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_logs_created ON agent_logs(created_at)"
            )
            conn.commit()

    def _validate_col(self, collection: str) -> str:
        if collection not in COLLECTIONS:
            raise ValueError(f"Unknown collection: {collection}")
        return collection

    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        col = self._validate_col(collection)
        payload = dict(data)
        created_at = str(payload.get("created_at") or payload.get("timestamp") or "")
        with self._lock, self._connect() as conn:
            conn.execute(
                f"INSERT OR REPLACE INTO {col} (id, data, created_at) VALUES (?, ?, ?)",
                (doc_id, json.dumps(payload), created_at),
            )
            conn.commit()
        return payload

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        col = self._validate_col(collection)
        with self._lock, self._connect() as conn:
            row = conn.execute(f"SELECT data FROM {col} WHERE id = ?", (doc_id,)).fetchone()
            if not row:
                return None
            return json.loads(row["data"])

    def update(self, collection: str, doc_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        col = self._validate_col(collection)
        with self._lock, self._connect() as conn:
            row = conn.execute(f"SELECT data FROM {col} WHERE id = ?", (doc_id,)).fetchone()
            if not row:
                return None
            doc = json.loads(row["data"])
            doc.update(updates)
            created_at = str(doc.get("created_at") or doc.get("timestamp") or "")
            conn.execute(
                f"UPDATE {col} SET data = ?, created_at = ? WHERE id = ?",
                (json.dumps(doc), created_at, doc_id),
            )
            conn.commit()
            return doc

    def delete(self, collection: str, doc_id: str) -> bool:
        col = self._validate_col(collection)
        with self._lock, self._connect() as conn:
            cur = conn.execute(f"DELETE FROM {col} WHERE id = ?", (doc_id,))
            conn.commit()
            return cur.rowcount > 0

    def list(
        self,
        collection: str,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
        descending: bool = True,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        col = self._validate_col(collection)
        with self._lock, self._connect() as conn:
            rows = conn.execute(f"SELECT data FROM {col}").fetchall()
        docs = [json.loads(r["data"]) for r in rows]
        if filters:
            docs = [
                d
                for d in docs
                if all(d.get(k) == v for k, v in filters.items() if v is not None)
            ]
        if order_by:
            docs.sort(key=lambda d: d.get(order_by) or "", reverse=descending)
        if limit is not None:
            docs = docs[:limit]
        return docs

    def find_one(self, collection: str, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        results = self.list(collection, filters=filters, limit=1)
        return results[0] if results else None
