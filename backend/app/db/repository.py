from functools import lru_cache
from app.core.config import get_settings
from app.db.base import DataStore
from app.db.sqlite_store import SQLiteDataStore
from app.db.firestore_store import FirestoreDataStore
from app.db.supabase_store import SupabaseDataStore


@lru_cache
def get_store() -> DataStore:
    settings = get_settings()
    backend = settings.DATABASE_BACKEND.lower()
    if backend == "supabase" and settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
        store: DataStore = SupabaseDataStore(
            supabase_url=settings.SUPABASE_URL,
            service_role_key=settings.SUPABASE_SERVICE_ROLE_KEY,
        )
    elif backend == "firestore":
        store = FirestoreDataStore(
            project_id=settings.FIREBASE_PROJECT_ID,
            service_account_path=settings.FIREBASE_SERVICE_ACCOUNT_PATH,
        )
    else:
        store = SQLiteDataStore(settings.SQLITE_DB_PATH)
    store.init()
    return store
