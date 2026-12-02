import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Awaitable, Callable, Optional

from quota import QuotaReservation

logger = logging.getLogger(__name__)


@dataclass
class GenerationTask:
    task_id: str
    user_id: int
    params: dict[str, Any]
    reservation: Optional[QuotaReservation] = None
    status: str = "queued"
    position: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    result: Optional[bytes] = None
    images: list[bytes] = field(default_factory=list)
    seed: Optional[int] = None
    cost_anlas: int = 0
    error: Optional[str] = None
    retried: bool = False


@dataclass
class _ProxyJob:
    coro_factory: Callable[[], Awaitable[Any]]
    future: asyncio.Future
    created_at: datetime = field(default_factory=datetime.now)


class GenerationQueue:
    """Unified single-worker FIFO serial queue shared by Web UI and /ai/* proxy."""

    def __init__(
        self,
        nai_client: Any,
        on_log: Optional[Callable] = None,
        on_refund: Optional[Callable[[Optional[QuotaReservation]], Awaitable[None]]] = None,
    ):
        self.nai_client = nai_client
        self.on_log = on_log
        self.on_refund = on_refund
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._tasks: dict[str, GenerationTask] = {}
        self._user_tasks: dict[int, str] = {}
        self._subscribers: dict[str, list[asyncio.Queue]] = {}
        self._worker_task: Optional[asyncio.Task] = None
        self._avg_time: float = 12.0

    @property
    def queue_length(self) -> int:
        return self._queue.qsize()

    @property
    def is_running(self) -> bool:
        return self._worker_task is not None and not self._worker_task.done()

    def start(self) -> None:
        self._worker_task = asyncio.create_task(self._worker())

    async def stop(self) -> None:
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

    def subscribe(self, task_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(task_id, []).append(q)
        return q

    def unsubscribe(self, task_id: str, q: asyncio.Queue) -> None:
        subs = self._subscribers.get(task_id, [])
        if q in subs:
            subs.remove(q)

    async def _notify(self, task_id: str, message: dict[str, Any]) -> None:
        for q in self._subscribers.get(task_id, []):
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                pass

    async def _broadcast_positions(self) -> None:
        pending = [t for t in self._tasks.values() if t.status == "queued"]
        pending.sort(key=lambda t: t.created_at)
        for i, task in enumerate(pending):
            task.position = i + 1
            await self._notify(
                task.task_id,
                {
                    "type": "queue_update",
                    "position": task.position,
                    "estimated_wait": task.position * self._avg_time,
                },
            )

    async def submit(
        self,
        user_id: int,
        params: dict[str, Any],
        reservation: Optional[QuotaReservation] = None,
    ) -> GenerationTask:
        if user_id in self._user_tasks:
            existing = self._tasks.get(self._user_tasks[user_id])
            if existing and existing.status in ("queued", "generating"):
                raise ValueError("You already have a pending generation task")

        task_id = str(uuid.uuid4())
        task = GenerationTask(
            task_id=task_id,
            user_id=user_id,
            params=params,
            reservation=reservation,
            position=self._queue.qsize() + 1,
        )
        self._tasks[task_id] = task
        self._user_tasks[user_id] = task_id

        try:
            self._queue.put_nowait(task)
        except asyncio.QueueFull:
            self._tasks.pop(task_id, None)
            self._user_tasks.pop(user_id, None)
            raise ValueError("Queue is full, please try again later")

        await self._broadcast_positions()
        return task

    async def run_serial(self, coro_factory: Callable[[], Awaitable[Any]]) -> Any:
        """Enqueue a proxy upstream call into the same FIFO serial worker."""
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        job = _ProxyJob(coro_factory=coro_factory, future=fut)
        try:
            self._queue.put_nowait(job)
        except asyncio.QueueFull:
            raise ValueError("Generation queue is full, please try again shortly")
        return await fut

    async def cancel(self, task_id: str, user_id: int) -> bool:
        task = self._tasks.get(task_id)
        if not task or task.user_id != user_id or task.status != "queued":
            return False
        task.status = "cancelled"
        self._user_tasks.pop(user_id, None)
        reservation = task.reservation
        task.reservation = None
        if self.on_refund and reservation:
            await self.on_refund(reservation)
        await self._notify(task.task_id, {"type": "cancelled", "status": "cancelled"})
        await self._broadcast_positions()
        return True

    def get_task(self, task_id: str) -> Optional[GenerationTask]:
        return self._tasks.get(task_id)

    async def _execute_proxy_job(self, job: _ProxyJob) -> None:
        if job.future.cancelled():
            return
        start = asyncio.get_running_loop().time()
        try:
            res = await job.coro_factory()
            if not job.future.done():
                job.future.set_result(res)
        except Exception as exc:
            if not job.future.done():
                job.future.set_exception(exc)
        finally:
            elapsed = asyncio.get_running_loop().time() - start
            if elapsed > 1.0:
                self._avg_time = self._avg_time * 0.85 + elapsed * 0.15

    async def _worker(self) -> None:
        logger.info("Unified generation queue worker started")
        while True:
            item = await self._queue.get()

            if isinstance(item, _ProxyJob):
                try:
                    await self._execute_proxy_job(item)
                finally:
                    self._queue.task_done()
                    await self._broadcast_positions()
                continue

            task: GenerationTask = item
            if task.status == "cancelled":
                self._queue.task_done()
                await self._broadcast_positions()
                continue

            task.status = "generating"
            task.position = 0
            await self._notify(task.task_id, {"type": "status", "status": "generating"})
            await self._broadcast_positions()

            start = asyncio.get_running_loop().time()
            try:
                result = await self.nai_client.generate(**task.params)
                task.status = "completed"
                task.result = result.image_bytes
                task.images = result.images
                task.seed = result.seed
                task.cost_anlas = result.cost_anlas
                task.reservation = None

                await self._notify(
                    task.task_id,
                    {
                        "type": "result",
                        "status": "completed",
                        "seed": result.seed,
                        "cost_anlas": result.cost_anlas,
                    },
                )

                if self.on_log:
                    await self.on_log(task, "completed")

            except Exception as e:
                error_msg = str(e)
                if ("concurrent" in error_msg.lower() or "429" in error_msg) and not task.retried:
                    logger.warning("Transient upstream concurrency error, retrying once in 4s: %s", error_msg)
                    task.retried = True
                    await asyncio.sleep(4)
                    task.status = "queued"
                    await self._queue.put(task)
                    self._queue.task_done()
                    await self._broadcast_positions()
                    continue

                logger.error("Generation failed: %s", error_msg)
                task.status = "failed"
                task.error = error_msg
                reservation = task.reservation
                task.reservation = None
                if self.on_refund and reservation:
                    try:
                        await self.on_refund(reservation)
                    except Exception as re:
                        logger.error("Failed to refund quota for task %s: %s", task.task_id, re)

                await self._notify(
                    task.task_id,
                    {
                        "type": "error",
                        "status": "failed",
                        "error": error_msg,
                    },
                )
                if self.on_log:
                    await self.on_log(task, "failed", error_msg)

            elapsed = asyncio.get_running_loop().time() - start
            self._avg_time = self._avg_time * 0.8 + elapsed * 0.2

            self._user_tasks.pop(task.user_id, None)
            self._queue.task_done()
            await self._broadcast_positions()

            asyncio.get_running_loop().call_later(300, self._cleanup_task, task.task_id)

    def _cleanup_task(self, task_id: str) -> None:
        task = self._tasks.pop(task_id, None)
        if task:
            task.result = None
            task.images = []
        self._subscribers.pop(task_id, None)
