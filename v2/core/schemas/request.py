"""
V2 API 请求协议定义。
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class InferenceRequest(BaseModel):
    """
    同步推理请求体。

    :param question: 文本指令，例如“请转写并给出时间戳”。
    :param audio_path: 可访问的本地音频路径。
    :param video_path: 可选本地视频路径（与旧版 ``app.py`` 一致，当前仅接受 ``.mp4``）。
    :param youtube_url: 可选 YouTube 链接；与 ``audio_path`` / ``video_path`` 同时存在时优先级为 YouTube > 视频 > 音频。
    :param save_chunks: 是否在推理后导出 ``001.wav`` + ``001.txt`` 分片对（与旧版一致）。
    :param batch_source_file: 批处理模式下源媒体完整路径；若与 ``save_chunks`` 同时设置，则分片导出到 ``<同目录>/<stem>_chunks/``。
    :param model_id: 模型标识或本地权重路径，为空时使用运行时默认值。
    :param max_new_tokens: 最大生成 token 数。
    :param do_sample: 是否启用采样解码。
    :param temperature: 采样温度。
    :param top_p: nucleus 采样阈值。
    :param top_k: top-k 采样阈值。
    :param show_thinking: 若为 ``True``，保留模型输出中的 ``<think>`` 块（便于调试 Thinking 权重）；默认 ``False`` 会剥离该块。
    """

    question: str = Field(min_length=1, description="文本问题或任务指令")
    audio_path: str | None = Field(default=None, description="音频文件路径")
    video_path: str | None = Field(default=None, description="视频文件路径（.mp4）")
    youtube_url: str | None = Field(default=None, description="YouTube 链接")
    save_chunks: bool = Field(default=False, description="是否导出训练用分片 wav+txt")
    batch_source_file: str | None = Field(
        default=None,
        description="批处理源文件路径，用于分片导出目录命名",
    )
    model_id: str | None = Field(default=None, description="模型标识或路径")
    max_new_tokens: int = Field(default=1024, ge=1, le=4096)
    do_sample: bool = Field(default=True)
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    top_k: int = Field(default=50, ge=1, le=200)
    show_thinking: bool = Field(
        default=False,
        description="是否保留思维块原文（仅影响返回文本清洗）",
    )


class BatchSubmitRequest(BaseModel):
    """
    批处理任务提交请求。

    :param input_dir: 待扫描目录。
    :param recursive: ``False`` 时仅扫描第一层文件（与 ``app.py`` 的 ``iter_media_files`` 一致）；``True`` 时递归子目录。
    :param save_chunks: 是否与单文件模式一致，为每个媒体写出 ``<stem>_chunks`` 分片目录。
    :param question: 每个文件统一使用的指令。
    :param model_id: 模型标识或路径，为空时使用默认值。
    :param max_files: 本次最多提交文件数，防止误操作一次提交过大规模任务。
    :param max_new_tokens: 最大生成 token 数。
    :param do_sample: 是否启用采样解码。
    :param temperature: 采样温度。
    :param top_p: nucleus 采样阈值。
    :param top_k: top-k 采样阈值。
    """

    input_dir: str = Field(min_length=1, description="批处理输入目录")
    question: str = Field(min_length=1, description="统一任务指令")
    recursive: bool = Field(
        default=False,
        description="是否递归扫描子目录；默认 False 与旧版 Gradio 行为一致",
    )
    save_chunks: bool = Field(default=False, description="是否为每个文件导出分片训练对")
    model_id: str | None = Field(default=None, description="模型标识或路径")
    max_files: int = Field(default=100, ge=1, le=5000)
    max_new_tokens: int = Field(default=1024, ge=1, le=4096)
    do_sample: bool = Field(default=True)
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    top_k: int = Field(default=50, ge=1, le=200)
    show_thinking: bool = Field(default=False, description="批内单任务是否保留思维块")


class BatchRunSyncRequest(BaseModel):
    """
    同步批处理请求（与 ``app.py`` 的 ``batch_process_stream`` 行为对齐）。

    说明：该接口可能长时间阻塞，适合中小批量；大批量请仍用异步 ``/tasks/batch``。
    """

    input_dir: str = Field(min_length=1, description="批处理目录")
    question: str = Field(min_length=1, description="统一指令")
    recursive: bool = Field(default=False, description="是否递归扫描")
    save_chunks: bool = Field(default=False, description="是否写出分片目录")
    model_id: str | None = None
    max_files: int = Field(default=500, ge=1, le=5000)
    max_new_tokens: int = Field(default=1024, ge=1, le=4096)
    do_sample: bool = Field(default=True)
    temperature: float = Field(default=1.0, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    top_k: int = Field(default=50, ge=1, le=200)
    show_thinking: bool = Field(default=False, description="批内单任务是否保留思维块")
