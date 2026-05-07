"""
任务路由（第一阶段：内存态）。
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from v2.apps.api.deps import (
    batch_service,
    export_service,
    logger,
    metrics,
    task_executor,
    task_service,
)
from v2.core.schemas.request import BatchSubmitRequest, InferenceRequest
from v2.core.schemas.response import (
    BatchSubmitResponse,
    TaskCancelResponse,
    TaskDetailResponse,
    TaskExportResponse,
    TaskRetryResponse,
    TaskSubmitResponse,
)
from v2.infra.observability.logger import log_event

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskSubmitResponse)
def submit_task(request: InferenceRequest) -> TaskSubmitResponse:
    """
    提交任务并异步执行。

    说明：
    - 接口会立即返回 `task_id`；
    - 实际推理由后台 worker 执行；
    - 前端可轮询 `GET /tasks/{task_id}` 获取进度和结果。
    """
    submit = task_service.submit(request)
    task_executor.submit(submit.task_id, request)
    log_event(logger, "task.accepted", task_id=submit.task_id, type="single")
    return submit


@router.post("/batch", response_model=BatchSubmitResponse)
def submit_batch_tasks(request: BatchSubmitRequest) -> BatchSubmitResponse:
    """
    提交批处理任务（第一版）。

    说明：
    - 该接口会扫描目录并拆分为多个单任务；
    - 每个子任务都会进入同一个后台队列执行。
    """
    try:
        requests = batch_service.split_to_requests(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    task_ids: list[str] = []
    for item in requests:
        submit = task_service.submit(item)
        task_executor.submit(submit.task_id, item)
        task_ids.append(submit.task_id)

    metrics.inc("tasks_batch_requests_total")
    log_event(logger, "task.accepted", type="batch", submitted_count=len(task_ids))
    return batch_service.to_submit_response(task_ids=task_ids, scanned_count=len(requests))


@router.get("/{task_id}", response_model=TaskDetailResponse)
def get_task(task_id: str) -> TaskDetailResponse:
    """查询任务详情。"""
    detail = task_service.get(task_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return detail


@router.post("/{task_id}/cancel", response_model=TaskCancelResponse)
def cancel_task(task_id: str) -> TaskCancelResponse:
    """取消任务。"""
    try:
        return task_service.cancel(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc


@router.post("/{task_id}/retry", response_model=TaskRetryResponse)
def retry_task(task_id: str) -> TaskRetryResponse:
    """重试失败或已取消任务。"""
    try:
        retry_response, retry_request = task_service.retry(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    task_executor.submit(retry_response.new_task_id, retry_request)
    metrics.inc("tasks_retried_total")
    log_event(
        logger,
        "task.retried",
        source_task_id=retry_response.source_task_id,
        new_task_id=retry_response.new_task_id,
    )
    return retry_response


@router.post("/{task_id}/export", response_model=TaskExportResponse)
def export_task(task_id: str, format: str = "json") -> TaskExportResponse:
    """导出任务结果到本地文件。"""
    detail = task_service.get(task_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        result = export_service.export_task(detail=detail, fmt=format)
        metrics.inc("tasks_exported_total")
        log_event(logger, "task.exported", task_id=task_id, format=format, output_path=result.output_path)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
