"""Redis Streams event bus: publish and consume unified events."""

import json
from typing import TYPE_CHECKING, Any, AsyncIterator, Optional

if TYPE_CHECKING:
    from redis.asyncio import Redis

import redis.asyncio as redis
from clawbigbrother.config import get_settings
from clawbigbrother.logging_config import get_logger
from clawbigbrother.models.events import UnifiedEvent

logger = get_logger(__name__)

STREAM_KEY = "clawbb.events"
CONSUMER_GROUP = "clawbb-workers"
CONSUMER_NAME = "worker-1"


class EventBus:
    """Publish events to Redis Streams; consume with consumer group."""

    def __init__(self) -> None:
        self._client: Optional["Redis"] = None
        self._settings = get_settings()

    async def connect(self) -> None:
        """Connect to Redis. Idempotent."""
        if self._client is not None:
            return
        self._client = redis.from_url(
            self._settings.redis_url,
            decode_responses=False,
        )
        try:
            await self._client.ping()
            logger.info("redis_connected", url=self._settings.redis_url)
        except Exception as e:  # noqa: BLE001
            logger.error("redis_connect_failed", error=str(e))
            raise

    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.info("redis_disconnected")

    def _get_client(self) -> "Redis":
        if self._client is None:
            raise RuntimeError("EventBus not connected; call connect() first")
        return self._client

    async def publish(self, event: UnifiedEvent) -> str:
        """Publish event to stream; return message id."""
        client = self._get_client()
        stream = self._settings.redis_stream_events
        payload = event.model_dump(mode="json")
        body: dict[str, str] = {}
        for k, v in payload.items():
            if v is None:
                body[k] = ""
            elif isinstance(v, (dict, list)):
                body[k] = json.dumps(v)
            else:
                body[k] = str(v)
        msg_id = await client.xadd(stream, body, maxlen=100_000, approximate=True)
        logger.info("event_published", event_id=event.event_id, stream=stream, msg_id=msg_id)
        return str(msg_id)

    async def ensure_consumer_group(self) -> None:
        """Create consumer group if it does not exist."""
        client = self._get_client()
        stream = self._settings.redis_stream_events
        group = self._settings.redis_stream_consumer_group
        try:
            await client.xgroup_create(stream, group, id="0", mkstream=True)
            logger.info("consumer_group_created", stream=stream, group=group)
        except redis.ResponseError as e:
            if "BUSYGROUP" in str(e):
                pass  # already exists
            else:
                raise

    async def consume_events(
        self,
        block_ms: int = 5000,
        count: int = 10,
    ) -> AsyncIterator[tuple[str, UnifiedEvent]]:
        """Read events from stream (consumer group). Yields (message_id, event)."""
        client = self._get_client()
        stream = self._settings.redis_stream_events
        group = self._settings.redis_stream_consumer_group
        await self.ensure_consumer_group()
        while True:
            try:
                messages = await client.xreadgroup(
                    groupname=group,
                    consumername=CONSUMER_NAME,
                    streams={stream: ">"},
                    count=count,
                    block=block_ms,
                )
            except redis.ConnectionError as e:
                logger.warning("redis_read_error", error=str(e))
                await self.connect()
                continue
            for stream_name, stream_messages in messages:
                for msg_id, raw in stream_messages:
                    try:
                        event = self._parse_message(raw)
                        if event:
                            yield (msg_id.decode() if isinstance(msg_id, bytes) else msg_id, event)
                    except Exception as e:  # noqa: BLE001
                        logger.exception("event_parse_error", msg_id=msg_id, error=str(e))
                    await client.xack(stream, group, msg_id)

    def _parse_message(self, raw: dict[bytes, bytes]) -> Optional[UnifiedEvent]:
        """Parse stream message back to UnifiedEvent."""
        decoded: dict[str, Any] = {}
        for k, v in raw.items():
            key = k.decode() if isinstance(k, bytes) else k
            val = v.decode() if isinstance(v, bytes) else v
            if key == "ts" and isinstance(val, str):
                from datetime import datetime
                decoded[key] = datetime.fromisoformat(val.replace("Z", "+00:00"))
            elif key in ("actor", "action", "context") and isinstance(val, str):
                import json
                decoded[key] = json.loads(val)
            else:
                decoded[key] = val
        return UnifiedEvent.model_validate(decoded)
