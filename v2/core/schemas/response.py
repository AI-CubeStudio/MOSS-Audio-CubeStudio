"""
V2 API 响应协议定义。
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """健康检查响应。"""

    service: str = Field(description="服务名称")
    status: str = Field(description="服务状态")
    timestamp: datetime = Field(description="服务器时间")


class InferenceResponse(BaseModel):
    """
    同步推理响应。

    :param text: 推理结果文本。
    :param model_id: 实际使用的模型标识。
    :param device: 实际运行设备。
    :param elapsed_seconds: 推理耗时（秒）。
    :param chunk_export_dir: 若启用 ``save_chunks``，为导出目录路径；否则为 ``None``。
    """

    text: str
    model_id: str
    device: str
    elapsed_seconds: float
    chunk_export_dir: str | None = Field(
        default=None,
        description="分片 wav+txt 导出目录（与旧版一致时存在）",
    )
    media_duration_seconds: float | None = Field(
        default=None,
        description="预处理后整段音频时长（秒），便于批处理摘要",
    )
    chunk_count: int | None = Field(default=None, description="实际参与推理的分片数量")


class TaskSubmitResponse(BaseModel):
    """任务提交响应。"""

    task_id: str
    status: str


class BatchSubmitResponse(BaseModel):
    """批处理任务提交响应。"""

    submitted_count: int
    task_ids: list[str]
    skipped_count: int = 0


class BatchRunSyncResponse(BaseModel):
    """同步批处理完成响应（与 ``app.py`` 批处理结果摘要类似）。"""

    processed_count: int
    summary_lines: list[str]
    log_lines: list[str]


class TaskCancelResponse(BaseModel):
    """任务取消响应。"""

    task_id: str
    status: str
    accepted: bool = Field(description="是否已接受取消请求")


class TaskRetryResponse(BaseModel):
    """任务重试响应。"""

    source_task_id: str
    new_task_id: str
    status: str


class TaskExportResponse(BaseModel):
    """任务导出响应。"""

    task_id: str
    format: str
    output_path: str


class TaskDetailResponse(BaseModel):
    """
    任务详情响应。

    该协议同时支持成功任务与失败任务：
    - 成功时 `result_text` 非空；
    - 失败时 `error_message` 非空。

    进度字段（``pending`` / ``running`` 时有意义）：
    - ``progress``：``0~1``；``None`` 表示尚未上报或不确定，前端可用旋转环占位；
    - ``eta_seconds``：基于分片均耗的滑动估计，非承诺完成时间。
    """

    task_id: str
    status: str
    question: str
    audio_path: str | None
    model_id: str
    result_text: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    progress: float | None = Field(default=None, description="归一化进度 0~1，None 表示不确定")
    stage: str | None = Field(default=None, description="当前阶段文案")
    eta_seconds: float | None = Field(default=None, description="预估剩余秒数（启发式）")
    chunk_index: int | None = Field(default=None, description="已完成分片序号 1-based")
    chunk_total: int | None = Field(default=None, description="分片总数")
    media_duration_seconds: float | None = Field(default=None, description="媒体时长（秒）")
    elapsed_wall_seconds: float = Field(
        default=0.0,
        description="自任务创建起的墙钟累计秒数；运行中随轮询增长，结束后为总耗时",
    )
