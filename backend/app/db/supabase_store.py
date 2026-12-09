from typing import Any, Dict, List, Optional
import httpx

from app.db.base import DataStore


PK_BY_COLLECTION = {
    "users": "user_id",
    "lost_items": "lost_item_id",
    "found_items": "found_item_id",
    "matches": "match_id",
    "verifications": "verification_id",
    "notifications": "notification_id",
    "recoveries": "recovery_id",
    "agent_logs": "log_id",
    "investigations": "report_id",
    "flagged_content": "flag_id",
    "password_resets": "email",
}


class SupabaseDataStore(DataStore):
    """PostgREST-backed DataStore talking to Supabase Postgres using the server-side secret/service_role key."""

    def __init__(self, supabase_url: str, service_role_key: str) -> None:
        self.base_url = supabase_url.rstrip("/") + "/rest/v1"
        self.headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        self._client = httpx.Client(timeout=20.0)

    def init(self) -> None:
        # Schema is managed via supabase/migrations/
        pass

    def _pk(self, collection: str) -> str:
        if collection not in PK_BY_COLLECTION:
            raise ValueError(f"Unknown collection: {collection}")
        return PK_BY_COLLECTION[collection]

    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        pk = self._pk(collection)
        payload = dict(data)
        payload[pk] = doc_id
        headers = {**self.headers, "Prefer": "resolution=merge-duplicates,return=representation"}
        resp = self._client.post(f"{self.base_url}/{collection}", headers=headers, json=payload)
        resp.raise_for_status()
        rows = resp.json()
        return rows[0] if rows else payload

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        pk = self._pk(collection)
        resp = self._client.get(
            f"{self.base_url}/{collection}",
            headers=self.headers,
            params={pk: f"eq.{doc_id}", "limit": "1"},
        )
        resp.raise_for_status()
        rows = resp.json()
        return rows[0] if rows else None

    def update(self, collection: str, doc_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        pk = self._pk(collection)
        resp = self._client.patch(
            f"{self.base_url}/{collection}",
            headers=self.headers,
            params={pk: f"eq.{doc_id}"},
            json=updates,
        )
        resp.raise_for_status()
        rows = resp.json()
        return rows[0] if rows else None

    def delete(self, collection: str, doc_id: str) -> bool:
        pk = self._pk(collection)
        resp = self._client.delete(
            f"{self.base_url}/{collection}",
            headers=self.headers,
            params={pk: f"eq.{doc_id}"},
        )
        resp.raise_for_status()
        return len(resp.json()) > 0

    def list(
        self,
        collection: str,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
        descending: bool = True,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        self._pk(collection)
        params: Dict[str, str] = {}
        if filters:
            for k, v in filters.items():
                if v is not None:
                    params[k] = f"eq.{str(v).lower()}" if isinstance(v, bool) else f"eq.{v}"
        if order_by:
            params["order"] = f"{order_by}.{'desc' if descending else 'asc'}"
        if limit is not None:
            params["limit"] = str(limit)
        resp = self._client.get(f"{self.base_url}/{collection}", headers=self.headers, params=params)
        resp.raise_for_status()
        return resp.json()

    def find_one(self, collection: str, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        rows = self.list(collection, filters=filters, limit=1)
        return rows[0] if rows else None
