"""
推理过程进度快照（供异步任务 UI / API 轮询展示）。

说明：
- ``progress`` 为 0~1 的确定性进度；单段短任务也会给出粗粒度阶段值；
- ``eta_seconds`` 为基于已消耗分片耗时的滑动估计，非严格上界，仅供参考。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class InferenceProgress:
    """
    单次进度回调载荷。

    :param progress: 归一化进度，范围 ``[0.0, 1.0]``。
    :param stage: 当前阶段短文案（中文），便于直接展示。
    :param eta_seconds: 预估剩余秒数；未知阶段可为 ``None``。
    :param chunk_index: 当前已完成分片序号（1-based）；非分片流程为 ``None``。
    :param chunk_total: 分片总数；非分片流程为 ``None``。
    :param media_duration_seconds: 预处理后整段音频时长（秒），若已测得。
    """

    progress: float
    stage: str
    eta_seconds: float | None = None
    chunk_index: int | None = None
    chunk_total: int | None = None
    media_duration_seconds: float | None = None
