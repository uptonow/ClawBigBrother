"""Watch ./workspace; emit FILE_WRITE events to Redis stream."""

import asyncio
import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from queue import Empty, Queue

from clawbigbrother.config import get_settings
from clawbigbrother.logging_config import configure_logging, get_logger
from clawbigbrother.models.events import Action, Actor, EventContext, UnifiedEvent
from clawbigbrother.services.event_bus import EventBus

logger = get_logger(__name__)

# Thread-safe queue for watchdog callbacks (run in observer thread)
_file_event_queue: Queue[Path] = Queue()


def _file_hash(path: Path, max_bytes: int = 8192) -> str:
    """Best-effort content hash (first N bytes) for evidence."""
    try:
        with open(path, "rb") as f:
            data = f.read(max_bytes)
        return hashlib.sha256(data).hexdigest()[:32]
    except Exception:
        return ""


async def run_filesystem_watcher() -> None:
    """Watch workspace dir; on file write, publish FILE_WRITE event to stream."""
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent

    configure_logging()
    settings = get_settings()
    watch_path = settings.workspace_watch_path
    if not watch_path.is_absolute():
        watch_path = Path.cwd() / watch_path
    watch_path.mkdir(parents=True, exist_ok=True)

    bus = EventBus()
    await bus.connect()

    class Handler(FileSystemEventHandler):
        def on_modified(self, event):
            if event.is_directory:
                return
            src = getattr(event, "src_path", None)
            if src:
                _file_event_queue.put(Path(src))

        def on_created(self, event):
            if event.is_directory:
                return
            src = getattr(event, "src_path", None)
            if src:
                _file_event_queue.put(Path(src))

    observer = Observer()
    observer.schedule(Handler(), str(watch_path), recursive=True)
    observer.start()
    logger.info("filesystem_watcher_started", path=str(watch_path))

    try:
        while True:
            try:
                path = _file_event_queue.get_nowait()
            except Empty:
                await asyncio.sleep(1.0)
                continue
            if not path.is_file():
                continue
            try:
                rel = path.relative_to(watch_path) if path.is_relative_to(watch_path) else path
                content_hash = _file_hash(path)
                event = UnifiedEvent(
                    event_id=f"evt-{uuid.uuid4().hex[:16]}",
                    ts=datetime.now(timezone.utc),
                    source="filesystem",
                    actor=Actor(),
                    action=Action(
                        type="FILE_WRITE",
                        verb="write",
                        target=str(rel),
                        params={"path": str(path), "content_hash": content_hash},
                    ),
                    context=EventContext(content_hash=content_hash, content_preview=""),
                )
                await bus.publish(event)
                logger.info("file_event_published", path=str(rel), event_id=event.event_id)
            except Exception as e:
                logger.warning("file_event_failed", path=str(path), error=str(e))
    finally:
        observer.stop()
        observer.join()
        await bus.disconnect()
        logger.info("filesystem_watcher_stopped")
