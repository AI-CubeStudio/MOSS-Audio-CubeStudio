"""
API 依赖注入模块。

当前阶段使用模块级单例，便于快速搭建；
后续可替换为容器化依赖注入方案。
"""

from __future__ import annotations

import os
from pathlib import Path

from v2.core.services.batch_service import BatchService
from v2.core.services.export_service import ExportService
from v2.core.services.inference_service import InferenceService
from v2.core.services.task_service import TaskService
from v2.infra.observability.logger import build_logger, log_event
from v2.infra.observability.metrics import InMemoryMetrics
from v2.infra.queue.in_memory_queue import InMemoryTaskExecutor
from v2.infra.queue.redis_queue import RedisTaskExecutor

logger = build_logger("v2-api")
metrics = InMemoryMetrics()

inference_service = InferenceService()
task_service = TaskService(
    persistence_path=str(Path("v2/runtime_data/tasks.json").resolve()),
    sqlite_path=str(Path("v2/runtime_data/tasks.db").resolve()),
)
batch_service = BatchService()
export_service = ExportService()
queue_backend = os.environ.get("V2_QUEUE_BACKEND", "memory").strip().lower()

if queue_backend == "redis":
    redis_url = os.environ.get("V2_REDIS_URL", "redis://127.0.0.1:6379/0")
    try:
        task_executor = RedisTaskExecutor(
            task_service=task_service,
            inference_service=inference_service,
            redis_url=redis_url,
            metrics=metrics,
            logger=logger,
        )
        log_event(logger, "queue.backend", backend="redis", redis_url=redis_url)
    except RuntimeError:
        task_executor = InMemoryTaskExecutor(
            task_service=task_service,
            inference_service=inference_service,
            metrics=metrics,
            logger=logger,
        )
        log_event(logger, "queue.backend.fallback", requested="redis", actual="memory")
else:
    task_executor = InMemoryTaskExecutor(
        task_service=task_service,
        inference_service=inference_service,
        metrics=metrics,
        logger=logger,
    )
    log_event(logger, "queue.backend", backend="memory")

task_executor.start()
