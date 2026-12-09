import pytest
from app.core.config import get_settings


@pytest.fixture(autouse=True)
def offline_test_env(monkeypatch):
    """Ensure automated unit/integration tests run offline without consuming live Gemini quota."""
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
