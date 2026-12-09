from functools import lru_cache
from app.core.config import get_settings
from app.db.base import DataStore
from app.db.sqlite_store import SQLiteDataStore
from app.db.firestore_store import FirestoreDataStore


@lru_cache
def get_store() -> DataStore:
    settings = get_settings()
    if settings.DATABASE_BACKEND.lower() == "firestore":
        store: DataStore = FirestoreDataStore(
            project_id=settings.FIREBASE_PROJECT_ID,
            service_account_path=settings.FIREBASE_SERVICE_ACCOUNT_PATH,
        )
    else:
        store = SQLiteDataStore(settings.SQLITE_DB_PATH)
    store.init()
    return store
