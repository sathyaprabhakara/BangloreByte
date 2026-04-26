import json
import logging
from typing import Any, Optional

import redis

from app.config import get_settings

logger = logging.getLogger(__name__)


class QueryCache:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: Optional[redis.Redis] = None

        try:
            self._client = redis.from_url(self.settings.redis_url, decode_responses=True)
            self._client.ping()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis unavailable, falling back to no-cache mode: %s", exc)
            self._client = None

    def get(self, key: str) -> Optional[dict[str, Any]]:
        if not self._client:
            return None
        payload = self._client.get(key)
        return json.loads(payload) if payload else None

    def set(self, key: str, value: dict[str, Any]) -> None:
        if not self._client:
            return
        self._client.setex(
            key,
            self.settings.cache_ttl_seconds,
            json.dumps(value),
        )
