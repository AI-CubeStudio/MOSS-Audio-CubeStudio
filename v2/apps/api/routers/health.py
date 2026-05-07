"""
健康检查路由。
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from v2.apps.api.deps import metrics
from v2.core.schemas.response import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """返回服务健康状态。"""
    return HealthResponse(
        service="moss-audio-cubestudio-v2",
        status="ok",
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/metrics")
def get_metrics() -> dict[str, int]:
    """返回当前内存指标快照。"""
    return metrics.snapshot()
