import json
import logging
import time
from typing import Any, Dict, List, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class GeminiClientError(Exception):
    """Raised when live Gemini API fails after configured retries."""


class GeminiClient:
    """Centralized Google Gemini API wrapper with JSON parsing, retries, timeouts, and embeddings."""

    def __init__(self) -> None:
        self._client = None

    @property
    def settings(self):
        return get_settings()

    @property
    def is_configured(self) -> bool:
        return self.settings.has_gemini_key

    def _get_client(self):
        if not self.is_configured:
            raise GeminiClientError("GEMINI_API_KEY is not configured.")
        if self._client is None:
            from google import genai
            from google.genai import types

            self._client = genai.Client(
                api_key=self.settings.GEMINI_API_KEY,
                http_options=types.HttpOptions(timeout=self.settings.GEMINI_TIMEOUT_SECONDS * 1000),
            )
        return self._client

    def generate_structured_json(
        self,
        prompt: str,
        image_bytes_list: Optional[List[bytes]] = None,
        system_instruction: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Call Gemini model requesting structured JSON with retry and rate-limit handling."""
        from google.genai import types

        client = self._get_client()
        contents: List[Any] = [prompt]
        if image_bytes_list:
            for img_bytes in image_bytes_list[:3]:
                contents.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
            system_instruction=system_instruction,
        )

        last_err: Optional[Exception] = None
        for attempt in range(self.settings.GEMINI_MAX_RETRIES + 1):
            try:
                response = client.models.generate_content(
                    model=self.settings.GEMINI_MODEL,
                    contents=contents,
                    config=config,
                )
                raw_text = (response.text or "").strip()
                if raw_text.startswith("```"):
                    raw_text = raw_text.strip("`").lstrip("json").strip()
                parsed = json.loads(raw_text)
                if not isinstance(parsed, dict):
                    raise ValueError("Expected JSON object from Gemini.")
                return parsed
            except Exception as exc:
                last_err = exc
                err_str = str(exc).lower()
                is_rate_limit = "429" in err_str or "quota" in err_str or "rate" in err_str
                logger.warning("Gemini attempt %s failed: %s", attempt + 1, exc)
                if attempt < self.settings.GEMINI_MAX_RETRIES:
                    time.sleep(1.5 * (attempt + 1) if is_rate_limit else 0.7 * (attempt + 1))

        raise GeminiClientError(f"Gemini request failed: {last_err}")

    def embed_text(self, text: str) -> Optional[List[float]]:
        """Generate semantic embedding vector via Gemini Embedding API, or None if unavailable."""
        if not self.is_configured or not text.strip():
            return None
        try:
            client = self._get_client()
            result = client.models.embed_content(
                model=self.settings.GEMINI_EMBEDDING_MODEL,
                contents=text[:4000],
            )
            if result and getattr(result, "embeddings", None):
                return list(result.embeddings[0].values)
        except Exception as exc:
            logger.warning("Gemini embedding fallback triggered: %s", exc)
        return None


gemini_client = GeminiClient()
