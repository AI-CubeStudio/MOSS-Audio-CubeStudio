"""
内存队列执行器（第一阶段异步实现）。

设计目的：
1. 在不引入外部依赖（如 Redis/Celery）的前提下，先打通真正异步链路。
2. 对上层暴露稳定接口，后续可平滑替换为 Redis 队列实现。
"""

from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from logging import Logger
from typing import Any

from v2.core.schemas.request import InferenceRequest
from v2.core.services.inference_progress import InferenceProgress
from v2.core.services.inference_service import InferenceService
from v2.core.services.task_service import TaskService
from v2.infra.observability.logger import log_event


@dataclass(slots=True)
class QueueJob:
    """
    队列任务单元。

    :param task_id: 任务 ID。
    :param request: 推理请求参数快照。
    """

    task_id: str
    request: InferenceRequest


class InMemoryTaskExecutor:
    """
    简单后台执行器。

    注意：
    - 当前进程级实现不具备跨进程容灾能力；
    - 适合 V2 第一阶段验证异步状态流转；
    - 生产环境建议替换为 Redis 队列 + 独立 worker。
    """

    def __init__(
        self,
        *,
        task_service: TaskService,
        inference_service: InferenceService,
        metrics: Any | None = None,
        logger: Logger | None = None,
        worker_name: str = "v2-task-worker",
    ):
        self._task_service = task_service
        self._inference_service = inference_service
        self._metrics = metrics
        self._logger = logger
        self._queue: queue.Queue[QueueJob] = queue.Queue()
        self._worker = threading.Thread(
            target=self._run_loop,
            name=worker_name,
            daemon=True,
        )
        self._stop_event = threading.Event()
        self._started = False

    def start(self) -> None:
        """启动后台 worker（幂等）。"""
        if self._started:
            return
        self._worker.start()
        self._started = True

    def submit(self, task_id: str, request: InferenceRequest) -> None:
        """将任务压入队列等待执行。"""
        self._queue.put(QueueJob(task_id=task_id, request=request))
        if self._metrics is not None:
            self._metrics.inc("tasks_submitted_total")
        if self._logger is not None:
            log_event(self._logger, "task.submitted", task_id=task_id)

    def shutdown(self) -> None:
        """请求 worker 结束循环。"""
        self._stop_event.set()

    def _run_loop(self) -> None:
        """后台循环：取任务 -> 执行 -> 更新状态。"""
        while not self._stop_event.is_set():
            try:
                job = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue

            # 如果任务已在排队期间被取消，直接跳过执行。
            detail = self._task_service.get(job.task_id)
            if detail is None or detail.status == "cancelled":
                self._queue.task_done()
                continue

            try:
                self._task_service.mark_running(job.task_id)
                if self._metrics is not None:
                    self._metrics.inc("tasks_running_total")
                if self._logger is not None:
                    log_event(self._logger, "task.running", task_id=job.task_id)
                def _hook(snapshot: InferenceProgress) -> None:
                    self._task_service.update_progress(
                        job.task_id,
                        progress=snapshot.progress,
                        stage=snapshot.stage,
                        eta_seconds=snapshot.eta_seconds,
                        chunk_index=snapshot.chunk_index,
                        chunk_total=snapshot.chunk_total,
                        media_duration_seconds=snapshot.media_duration_seconds,
                    )

                result = self._inference_service.run_sync(job.request, progress_hook=_hook)
                out_text = result.text
                if result.chunk_export_dir:
                    out_text = f"{out_text}\n\n[分片导出目录]\n{result.chunk_export_dir}"
                self._task_service.mark_succeeded(job.task_id, out_text)
                if self._metrics is not None:
                    self._metrics.inc("tasks_succeeded_total")
                if self._logger is not None:
                    log_event(self._logger, "task.succeeded", task_id=job.task_id)
            except Exception as exc:  # pragma: no cover - runtime environment dependent
                self._task_service.mark_failed(job.task_id, str(exc))
                if self._metrics is not None:
                    self._metrics.inc("tasks_failed_total")
                if self._logger is not None:
                    log_event(self._logger, "task.failed", task_id=job.task_id, error=str(exc))
            finally:
                self._queue.task_done()
