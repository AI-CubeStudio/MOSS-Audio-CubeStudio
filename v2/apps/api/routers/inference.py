"""
同步推理路由。
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from v2.apps.api.deps import inference_service
from v2.core.schemas.request import InferenceRequest
from v2.core.schemas.response import InferenceResponse

router = APIRouter(prefix="/inference", tags=["inference"])


@router.post("/sync", response_model=InferenceResponse)
def run_sync_inference(request: InferenceRequest) -> InferenceResponse:
    """
    执行一次同步推理。

    说明：
    - 该接口会阻塞到推理完成，适用于单次交互式调用；
    - 批处理和长耗时场景建议走任务接口。
    """
    try:
        return inference_service.run_sync(request)
    except Exception as exc:  # pragma: no cover - runtime environment dependent
        raise HTTPException(status_code=500, detail=f"Inference failed: {exc}") from exc
