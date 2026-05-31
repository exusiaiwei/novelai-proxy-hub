import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


@dataclass
class GenerationTask:
    task_id: str
    user_id: int
    params: dict
    status: str = "queued"
    position: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    result: Optional[bytes] = None
    seed: Optional[int] = None
    cost_anlas: int = 0
    error: Optional[str] = None


class GenerationQueue:
    def __init__(self, nai_client: Any, on_log: Optional[Callable] = None):
        self.nai_client = nai_client
        self.on_log = on_log
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._tasks: dict[str, GenerationTask] = {}
        self._user_tasks: dict[int, str] = {}
        self._subscribers: dict[str, list[asyncio.Queue]] = {}
        self._worker_task: Optional[asyncio.Task] = None
        self._avg_time: float = 12.0

    @property
    def queue_length(self) -> int:
        return self._queue.qsize()

    def start(self):
        self._worker_task = asyncio.create_task(self._worker())

    async def stop(self):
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

    def unsubscribe(self, task_id: str, q: asyncio.Queue):
        subs = self._subscribers.get(task_id, [])
        if q in subs:
            subs.remove(q)

    async def _notify(self, task_id: str, message: dict):
        for q in self._subscribers.get(task_id, []):
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                pass

    async def _broadcast_positions(self):
        position = 1
        pending = []
        for tid, task in self._tasks.items():
            if task.status == "queued":
                pending.append(task)

        pending.sort(key=lambda t: t.created_at)
        for i, task in enumerate(pending):
            task.position = i + 1
            await self._notify(task.task_id, {
                "type": "queue_update",
                "position": task.position,
                "estimated_wait": task.position * self._avg_time,
            })

    async def submit(self, user_id: int, params: dict) -> GenerationTask:
        if user_id in self._user_tasks:
            existing = self._tasks.get(self._user_tasks[user_id])
            if existing and existing.status in ("queued", "generating"):
                raise ValueError("You already have a pending task")

        task_id = str(uuid.uuid4())
        task = GenerationTask(
            task_id=task_id,
            user_id=user_id,
            params=params,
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

    def cancel(self, task_id: str, user_id: int) -> bool:
        task = self._tasks.get(task_id)
        if not task or task.user_id != user_id:
            return False
        if task.status != "queued":
            return False
        task.status = "cancelled"
        self._user_tasks.pop(user_id, None)
        return True

    def get_task(self, task_id: str) -> Optional[GenerationTask]:
        return self._tasks.get(task_id)

    async def _worker(self):
        logger.info("Generation queue worker started")
        while True:
            task = await self._queue.get()
            if task.status == "cancelled":
                self._queue.task_done()
                await self._broadcast_positions()
                continue

            task.status = "generating"
            task.position = 0
            await self._notify(task.task_id, {"type": "status", "status": "generating"})
            await self._broadcast_positions()

            start = asyncio.get_event_loop().time()
            try:
                result = await self.nai_client.generate(**task.params)
                task.status = "completed"
                task.result = result.image_bytes
                task.seed = result.seed
                task.cost_anlas = result.cost_anlas

                await self._notify(task.task_id, {
                    "type": "result",
                    "status": "completed",
                    "seed": result.seed,
                    "cost_anlas": result.cost_anlas,
                })

                if self.on_log:
                    await self.on_log(task, "completed")

            except Exception as e:
                error_msg = str(e)
                if "concurrent" in error_msg.lower():
                    logger.warning("Concurrent generation error, retrying in 5s")
                    await asyncio.sleep(5)
                    task.status = "queued"
                    await self._queue.put(task)
                    self._queue.task_done()
                    continue

                logger.error("Generation failed: %s", error_msg)
                task.status = "failed"
                task.error = error_msg
                await self._notify(task.task_id, {
                    "type": "error",
                    "status": "failed",
                    "error": error_msg,
                })
                if self.on_log:
                    await self.on_log(task, "failed", error_msg)

            elapsed = asyncio.get_event_loop().time() - start
            self._avg_time = self._avg_time * 0.8 + elapsed * 0.2

            self._user_tasks.pop(task.user_id, None)
            self._queue.task_done()
            await self._broadcast_positions()

            asyncio.get_event_loop().call_later(
                300, self._cleanup_task, task.task_id
            )

    def _cleanup_task(self, task_id: str):
        task = self._tasks.pop(task_id, None)
        if task:
            task.result = None
        self._subscribers.pop(task_id, None)
