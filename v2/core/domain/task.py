"""
任务领域模型定义。

该模块集中定义 V2 中任务相关的数据结构，确保 API 层、服务层、后续持久化层
对“任务状态与结果格式”有统一语义。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class TaskStatus(str, Enum):
    """任务状态枚举。"""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


def utcnow() -> datetime:
    """返回带时区信息的 UTC 当前时间。"""
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class InferenceTask:
    """
    推理任务实体。

    :param task_id: 任务唯一标识。
    :param status: 当前任务状态。
    :param question: 用户输入问题或指令。
    :param audio_path: 音频文件路径，可为空（纯文本问答场景）。
    :param model_id: 模型标识或本地路径。
    :param params: 推理参数（温度、top_p、top_k 等）。
    :param result_text: 推理结果文本。
    :param error_message: 失败原因。
    :param created_at: 创建时间（UTC）。
    :param updated_at: 最近更新时间（UTC）。
    :param progress: 归一化进度 ``0~1``；未开始时可为 ``None``（由 UI 视为不确定）。
    :param stage: 当前阶段说明文案。
    :param eta_seconds: 预估剩余秒数（启发式，可为 ``None``）。
    :param chunk_index: 已完成分片序号（1-based），非分片任务为 ``None``。
    :param chunk_total: 分片总数，非分片任务为 ``None``。
    :param media_duration_seconds: 媒体时长（秒），预处理完成后写入。
    """

    task_id: str
    status: TaskStatus
    question: str
    audio_path: str | None
    model_id: str
    params: dict[str, Any] = field(default_factory=dict)
    result_text: str | None = None
    error_message: str | None = None
    progress: float | None = None
    stage: str | None = None
    eta_seconds: float | None = None
    chunk_index: int | None = None
    chunk_total: int | None = None
    media_duration_seconds: float | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def touch(self) -> None:
        """更新任务的 `updated_at` 时间戳。"""
        self.updated_at = utcnow()
