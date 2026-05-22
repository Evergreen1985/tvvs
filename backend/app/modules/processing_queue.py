"""
Async processing queue for bulk OCR / validation cases.

Architecture:
  - A single asyncio.Queue holds (case_id,) tuples.
  - N worker coroutines (default: 4) drain the queue concurrently.
  - Workers call _process_case in a thread-pool executor so CPU-bound
    work (EasyOCR, YOLOv8) does not block the event loop.
  - A singleton ProcessingQueue object is created at module import time
    and started during application lifespan.

Usage:
    from app.modules.processing_queue import queue_manager
    await queue_manager.enqueue(case_id)
    status = queue_manager.status()
"""

import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger("tvvs.queue")

_WORKER_COUNT = 4          # concurrent workers
_EXECUTOR_MAX = 8          # thread-pool ceiling (CPU-bound work)


@dataclass
class QueueStats:
    queued: int = 0
    in_flight: int = 0
    completed: int = 0
    failed: int = 0
    started_at: Optional[datetime] = None
    last_completed_at: Optional[datetime] = None


class ProcessingQueue:
    """Singleton async queue that processes validation cases with N workers."""

    def __init__(self, worker_count: int = _WORKER_COUNT):
        self._q: asyncio.Queue = asyncio.Queue()
        self._worker_count = worker_count
        self._executor = ThreadPoolExecutor(max_workers=_EXECUTOR_MAX, thread_name_prefix="tvvs-ocr")
        self._stats = QueueStats()
        self._workers: list[asyncio.Task] = []
        self._running = False

    # ── Lifecycle ────────────────────────────────────────────────────────────

    def start(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
        """Start worker tasks.  Call once from the application lifespan."""
        if self._running:
            return
        self._running = True
        self._stats.started_at = datetime.now(timezone.utc)
        for i in range(self._worker_count):
            task = asyncio.ensure_future(self._worker(i))
            self._workers.append(task)
        logger.info("ProcessingQueue started with %d workers", self._worker_count)

    def stop(self) -> None:
        """Cancel all worker tasks (called on app shutdown)."""
        self._running = False
        for t in self._workers:
            t.cancel()
        self._workers.clear()
        self._executor.shutdown(wait=False)

    # ── Public API ───────────────────────────────────────────────────────────

    async def enqueue(self, case_id: str) -> None:
        """Add a case to the processing queue."""
        await self._q.put(case_id)
        self._stats.queued += 1
        logger.debug("Enqueued case %s (queue depth: %d)", case_id, self._q.qsize())

    def enqueue_sync(self, case_id: str) -> None:
        """Thread-safe enqueue from a synchronous context."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.run_coroutine_threadsafe(self.enqueue(case_id), loop)
            else:
                loop.run_until_complete(self.enqueue(case_id))
        except RuntimeError:
            # No event loop — put directly (testing context)
            self._q.put_nowait(case_id)
            self._stats.queued += 1

    def status(self) -> dict:
        """Return current queue statistics as a dict."""
        return {
            "running": self._running,
            "workers": self._worker_count,
            "queue_depth": self._q.qsize(),
            "in_flight": self._stats.in_flight,
            "total_queued": self._stats.queued,
            "total_completed": self._stats.completed,
            "total_failed": self._stats.failed,
            "started_at": self._stats.started_at.isoformat() if self._stats.started_at else None,
            "last_completed_at": self._stats.last_completed_at.isoformat() if self._stats.last_completed_at else None,
        }

    # ── Internal worker ──────────────────────────────────────────────────────

    async def _worker(self, worker_id: int) -> None:
        logger.info("Worker %d started", worker_id)
        loop = asyncio.get_event_loop()
        while self._running:
            try:
                case_id = await asyncio.wait_for(self._q.get(), timeout=2.0)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

            self._stats.in_flight += 1
            t0 = time.monotonic()
            try:
                # Run the CPU-bound _process_case in a thread
                await loop.run_in_executor(
                    self._executor,
                    _run_process_case_sync,
                    case_id,
                )
                self._stats.completed += 1
                self._stats.last_completed_at = datetime.now(timezone.utc)
                elapsed = time.monotonic() - t0
                logger.debug("Worker %d: case %s done in %.1fs", worker_id, case_id, elapsed)
            except Exception as exc:
                self._stats.failed += 1
                logger.error("Worker %d: case %s failed: %s", worker_id, case_id, exc)
            finally:
                self._stats.in_flight -= 1
                self._q.task_done()


def _run_process_case_sync(case_id: str) -> None:
    """Bridge: calls the existing synchronous _process_case inside a thread."""
    from app.api.validation import _process_case
    _process_case(case_id, None)


# Module-level singleton — imported by main.py and api/validation.py
queue_manager = ProcessingQueue()
