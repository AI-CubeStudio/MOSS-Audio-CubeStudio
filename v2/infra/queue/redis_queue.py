"""
Redis 队列执行器（可选后端）。

说明：
- 通过环境变量 `V2_QUEUE_BACKEND=redis` 启用；
- 依赖 `redis` Python 包；
- 采用 BRPOP + 线程轮询模型，作为轻量替代方案。
"""

from __future__ import annotations

import json
import threading
from logging import Logger
from typing import Any

from v2.core.schemas.request import InferenceRequest
from v2.core.services.inference_progress import InferenceProgress
from v2.core.services.inference_service import InferenceService
from v2.core.services.task_service import TaskService
from v2.infra.observability.logger import log_event


class RedisTaskExecutor:
    """基于 Redis list 的任务执行器。"""

    def __init__(
        self,
        *,
        task_service: TaskService,
        inference_service: InferenceService,
        redis_url: str,
        queue_key: str = "v2:tasks",
        metrics: Any | None = None,
        logger: Logger | None = None,
        worker_name: str = "v2-redis-worker",
    ):
        try:
            import redis
        except ImportError as exc:  # pragma: no cover - dependency dependent
            raise RuntimeError("Redis backend requires `redis` package.") from exc

        self._redis = redis.Redis.from_url(redis_url)
        self._queue_key = queue_key
        self._task_service = task_service
        self._inference_service = inference_service
        self._metrics = metrics
        self._logger = logger
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._run_loop, daemon=True, name=worker_name)
        self._started = False

    def start(self) -> None:
        """启动 worker（幂等）。"""
        if self._started:
            return
        self._worker.start()
        self._started = True

    def submit(self, task_id: str, request: InferenceRequest) -> None:
        """将任务压入 Redis 队列。"""
        payload = {
            "task_id": task_id,
            "request": request.model_dump(),
        }
        self._redis.lpush(self._queue_key, json.dumps(payload, ensure_ascii=False))
        if self._metrics is not None:
            self._metrics.inc("tasks_submitted_total")
        if self._logger is not None:
            log_event(self._logger, "task.submitted", task_id=task_id, backend="redis")

    def shutdown(self) -> None:
        """结束 worker。"""
        self._stop_event.set()

    def _run_loop(self) -> None:
        """阻塞消费 Redis 队列并执行任务。"""
        while not self._stop_event.is_set():
            item = self._redis.brpop(self._queue_key, timeout=1)
            if item is None:
                continue
            _, payload_raw = item
            payload = json.loads(payload_raw.decode("utf-8"))
            task_id = str(payload["task_id"])
            request = InferenceRequest(**payload["request"])

            detail = self._task_service.get(task_id)
            if detail is None or detail.status == "cancelled":
                continue

            try:
                self._task_service.mark_running(task_id)
                if self._metrics is not None:
                    self._metrics.inc("tasks_running_total")
                def _hook(snapshot: InferenceProgress) -> None:
                    self._task_service.update_progress(
                        task_id,
                        progress=snapshot.progress,
                        stage=snapshot.stage,
                        eta_seconds=snapshot.eta_seconds,
                        chunk_index=snapshot.chunk_index,
                        chunk_total=snapshot.chunk_total,
                        media_duration_seconds=snapshot.media_duration_seconds,
                    )

                result = self._inference_service.run_sync(request, progress_hook=_hook)
                out_text = result.text
                if result.chunk_export_dir:
                    out_text = f"{out_text}\n\n[分片导出目录]\n{result.chunk_export_dir}"
                self._task_service.mark_succeeded(task_id, out_text)
                if self._metrics is not None:
                    self._metrics.inc("tasks_succeeded_total")
                if self._logger is not None:
                    log_event(self._logger, "task.succeeded", task_id=task_id, backend="redis")
            except Exception as exc:  # pragma: no cover - runtime dependent
                self._task_service.mark_failed(task_id, str(exc))
                if self._metrics is not None:
                    self._metrics.inc("tasks_failed_total")
                if self._logger is not None:
                    log_event(self._logger, "task.failed", task_id=task_id, backend="redis", error=str(exc))
