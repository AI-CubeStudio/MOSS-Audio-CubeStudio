"""
MOSS-Audio 运行时封装。

设计目标：
1. 将模型加载细节与业务逻辑隔离。
2. 为后续模型池、路由策略、多实例管理预留统一入口。
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from functools import lru_cache

from src.hf_inference import MossAudioHFInference, resolve_device


@dataclass(slots=True)
class RuntimeResult:
    """
    单次推理结果。

    :param text: 模型生成文本。
    :param model_id: 实际使用模型。
    :param device: 实际运行设备。
    :param elapsed_seconds: 端到端耗时（秒）。
    """

    text: str
    model_id: str
    device: str
    elapsed_seconds: float


def read_default_model_id() -> str:
    """
    读取默认模型 ID。

    优先读取环境变量，便于在不同环境中无代码切换模型。
    """
    return os.environ.get("MOSS_AUDIO_MODEL_ID", "OpenMOSS-Team/MOSS-Audio")


def read_default_device() -> str:
    """
    读取默认设备。

    若设置了 `MOSS_AUDIO_DEVICE`，则优先使用该值；
    否则自动检测（CUDA > MPS > CPU）。
    """
    manual = os.environ.get("MOSS_AUDIO_DEVICE")
    if manual:
        return manual
    return resolve_device()


@lru_cache(maxsize=4)
def get_runtime(model_id: str, device: str) -> MossAudioHFInference:
    """
    获取缓存化运行时实例。

    使用 LRU 缓存避免频繁重复加载大模型，显著降低请求首字耗时与资源抖动。
    """
    return MossAudioHFInference(
        model_name_or_path=model_id,
        device=device,
        torch_dtype="auto",
        enable_time_marker=True,
    )


def run_single_inference(
    *,
    question: str,
    audio_path: str | None,
    model_id: str | None,
    max_new_tokens: int,
    do_sample: bool,
    temperature: float,
    top_p: float,
    top_k: int,
) -> RuntimeResult:
    """
    执行一次同步推理。

    :raises RuntimeError: 当底层模型加载或推理异常时抛出，交由上层统一处理。
    """
    selected_model = model_id or read_default_model_id()
    selected_device = read_default_device()
    started = time.perf_counter()

    try:
        runtime = get_runtime(selected_model, selected_device)
        text = runtime.generate(
            question=question,
            audio_path=audio_path,
            max_new_tokens=max_new_tokens,
            do_sample=do_sample,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )
    except Exception as exc:  # pragma: no cover - runtime environment dependent
        raise RuntimeError(f"MOSS runtime inference failed: {exc}") from exc

    elapsed = time.perf_counter() - started
    return RuntimeResult(
        text=text,
        model_id=selected_model,
        device=selected_device,
        elapsed_seconds=elapsed,
    )
