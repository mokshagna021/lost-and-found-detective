from typing import Any, Dict, List, Optional
from app.db.base import DataStore


class FirestoreDataStore(DataStore):
    """Google Cloud Firestore DataStore adapter activated when DATABASE_BACKEND=firestore."""

    def __init__(self, project_id: str = "", service_account_path: str = "") -> None:
        self.project_id = project_id
        self.service_account_path = service_account_path
        self._db = None

    def init(self) -> None:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            if self.service_account_path:
                cred = credentials.Certificate(self.service_account_path)
                firebase_admin.initialize_app(cred, {"projectId": self.project_id} if self.project_id else None)
            else:
                firebase_admin.initialize_app()
        self._db = firestore.client()

    def _client(self):
        if self._db is None:
            self.init()
        return self._db

    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        payload = dict(data)
        self._client().collection(collection).document(doc_id).set(payload)
        return payload

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        snap = self._client().collection(collection).document(doc_id).get()
        return snap.to_dict() if snap.exists else None

    def update(self, collection: str, doc_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        ref = self._client().collection(collection).document(doc_id)
        snap = ref.get()
        if not snap.exists:
            return None
        ref.update(updates)
        updated = ref.get().to_dict()
        return updated

    def delete(self, collection: str, doc_id: str) -> bool:
        ref = self._client().collection(collection).document(doc_id)
        if not ref.get().exists:
            return False
        ref.delete()
        return True

    def list(
        self,
        collection: str,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
        descending: bool = True,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        from firebase_admin import firestore as fb_fs

        query = self._client().collection(collection)
        if filters:
            for k, v in filters.items():
                if v is not None:
                    query = query.where(k, "==", v)
        if order_by:
            direction = fb_fs.Query.DESCENDING if descending else fb_fs.Query.ASCENDING
            query = query.order_by(order_by, direction=direction)
        if limit is not None:
            query = query.limit(limit)
        return [doc.to_dict() for doc in query.stream()]

    def find_one(self, collection: str, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        res = self.list(collection, filters=filters, limit=1)
        return res[0] if res else None
