"""
与旧版 ``app.py`` 批处理对齐的同步 HTTP 入口。
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from v2.apps.api.deps import inference_service
from v2.core.schemas.request import BatchRunSyncRequest
from v2.core.schemas.response import BatchRunSyncResponse
from v2.core.services.legacy_batch_run import run_batch_sync_like_app

router = APIRouter(prefix="/batch", tags=["batch"])


@router.post("/run-sync", response_model=BatchRunSyncResponse)
def batch_run_sync(body: BatchRunSyncRequest) -> BatchRunSyncResponse:
    """
    同步执行目录批处理（可能耗时较长，请适当调大客户端超时）。

    行为与 ``app.py`` 的 ``batch_process_stream`` 一致：同目录写 ``.txt``，可选 ``_chunks``。
    """
    try:
        return run_batch_sync_like_app(inference_service, body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - runtime dependent
        raise HTTPException(status_code=500, detail=str(exc)) from exc
