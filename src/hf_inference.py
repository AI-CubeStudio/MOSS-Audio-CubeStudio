"""HuggingFace inference wrapper for MOSS-Audio."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import torch

from src.audio_io import load_audio
from src.modeling_moss_audio import MossAudioModel
from src.processing_moss_audio import MossAudioProcessor

DEFAULT_MODEL_ID = "OpenMOSS-Team/MOSS-Audio"


def normalize_pretrained_id(model_name_or_path: str) -> str:
    """
    规范化传给 ``from_pretrained`` 的标识符。

    若指向本地目录/文件，则 ``resolve`` 后返回绝对路径。相对路径（如 ``weights/MOSS-Audio-4B-Instruct``）
    会在**当前工作目录**与**本仓库根目录**（``src`` 的上一级）下依次尝试解析，便于 API 从任意 cwd 启动。

    若明显是本地路径但不存在，则抛出可读错误（否则会触发 HF 的 “Repo id must be in the form …” 误导性报错）。
    """
    raw = (model_name_or_path or "").strip()
    if not raw:
        return raw
    expanded = Path(raw).expanduser()
    repo_root = Path(__file__).resolve().parents[1]

    candidates: list[Path] = [expanded]
    if not expanded.is_absolute():
        candidates.append(repo_root / expanded)

    seen: set[str] = set()
    for base in candidates:
        try:
            resolved = base.resolve()
        except OSError:
            resolved = base
        key = str(resolved)
        if key in seen:
            continue
        seen.add(key)
        if resolved.exists():
            return str(resolved)

    # 像本地路径但已失效：绝对路径、显式相对、Windows 盘符路径、仓库内 weights/… 等
    looks_local = expanded.is_absolute() or raw.startswith((".", "/", "~"))
    if os.name == "nt" and len(raw) >= 2 and raw[1] == ":":
        looks_local = True
    if not expanded.is_absolute() and raw.lower().startswith("weights/"):
        looks_local = True
    if looks_local:
        tried = ", ".join(seen) if seen else str(expanded)
        raise ValueError(
            "本地模型路径不存在（已尝试 cwd 与仓库根解析）：\n"
            f"{tried}\n"
            "请确认 ``weights`` 目录下快照完整，或设置环境变量 ``MOSS_AUDIO_MODEL_ID`` 为绝对路径后重启 API。"
        )
    return raw


def read_env_model_id() -> str:
    return os.environ.get("MOSS_AUDIO_MODEL_ID", DEFAULT_MODEL_ID)


def resolve_device() -> str:
    """
    自动选择推理设备：CUDA > MPS（Apple Silicon）> CPU。

    也可通过环境变量 ``MOSS_AUDIO_DEVICE`` 强制指定（在 ``moss_runtime.read_default_device`` 中处理）。
    """
    if torch.cuda.is_available():
        return "cuda:0"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class MossAudioHFInference:
    """Thin wrapper that loads model + processor and exposes a single
    ``generate`` method for both audio-grounded and text-only queries."""

    def __init__(
        self,
        model_name_or_path: str = DEFAULT_MODEL_ID,
        device: str = "cuda:0",
        torch_dtype: str = "auto",
        enable_time_marker: bool = True,
    ):
        self.device = device
        model_id = normalize_pretrained_id(model_name_or_path)
        self.model = MossAudioModel.from_pretrained(
            model_id,
            trust_remote_code=True,
            torch_dtype=torch_dtype,
            device_map=device,
        )
        self.model.eval()
        self.processor = MossAudioProcessor.from_pretrained(
            model_id,
            trust_remote_code=True,
            enable_time_marker=enable_time_marker,
        )

    @torch.no_grad()
    def generate(
        self,
        question: str,
        audio_path: Optional[str] = None,
        max_new_tokens: int = 1024,
        num_beams: int = 1,
        do_sample: bool = True,
        temperature: float = 1.0,
        top_p: float = 1.0,
        top_k: int = 50,
    ) -> str:
        if audio_path is not None:
            raw_audio = load_audio(audio_path, sample_rate=self.processor.config.mel_sr)
            inputs = self.processor(text=question, audios=[raw_audio], return_tensors="pt")
        else:
            inputs = self.processor(text=question, return_tensors="pt")

        inputs = inputs.to(self.model.device)
        if inputs.get("audio_data") is not None:
            inputs["audio_data"] = inputs["audio_data"].to(self.model.dtype)

        audio_input_mask = inputs["input_ids"] == self.processor.audio_token_id
        inputs["audio_input_mask"] = audio_input_mask

        gen_kwargs = dict(
            max_new_tokens=max_new_tokens,
            num_beams=num_beams,
            use_cache=True,
        )
        if do_sample:
            gen_kwargs.update(
                do_sample=True, temperature=temperature, top_p=top_p, top_k=top_k
            )
        else:
            gen_kwargs["do_sample"] = False

        generated_ids = self.model.generate(**inputs, **gen_kwargs)

        input_len = inputs["input_ids"].shape[1]
        return self.processor.decode(
            generated_ids[0, input_len:], skip_special_tokens=True
        )


__all__ = ["MossAudioHFInference", "read_env_model_id", "resolve_device", "normalize_pretrained_id"]
