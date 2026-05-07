"""
音视频预处理工具集（V2）。

当前模块聚焦三个能力：
1. 输入路径校验（存在性与基础格式判断）；
2. 媒体统一预处理（抽音、单声道、采样率统一）；
3. 长音频切块（便于后续批处理或分段推理）。
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


SUPPORTED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".m4a", ".aac", ".webm"}
SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}


@dataclass(slots=True)
class PreparedAudio:
    """
    预处理输出结构。

    :param normalized_audio_path: 统一后的 wav 文件路径。
    :param duration_seconds: 音频总时长。
    :param chunk_paths: 切块后路径列表；若未切块则仅包含 normalized 文件本身。
    """

    normalized_audio_path: str
    duration_seconds: float
    chunk_paths: list[str]


def validate_media_input(media_path: str) -> Path:
    """
    校验输入媒体路径合法性。

    :returns: 规范化后的 Path 对象。
    :raises ValueError: 路径为空、不存在或扩展名不支持时抛出。
    """
    if not media_path or not media_path.strip():
        raise ValueError("媒体路径不能为空。")

    path = Path(media_path).expanduser().resolve()
    if not path.exists() or not path.is_file():
        raise ValueError(f"媒体文件不存在：{path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_AUDIO_EXTENSIONS | SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError(
            f"不支持的媒体格式：{suffix}，支持音频={sorted(SUPPORTED_AUDIO_EXTENSIONS)}，"
            f"视频={sorted(SUPPORTED_VIDEO_EXTENSIONS)}"
        )
    return path


def run_ffmpeg_normalize(
    *,
    input_path: str,
    output_wav_path: str,
    sample_rate: int = 16000,
) -> None:
    """
    使用 ffmpeg 将输入媒体统一转为 mono wav。

    :raises RuntimeError: ffmpeg 执行失败时抛出。
    """
    command = [
        "ffmpeg",
        "-y",
        "-i",
        input_path,
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        output_wav_path,
    ]
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        detail = (result.stdout or "").strip()
        raise RuntimeError(f"ffmpeg 预处理失败：{detail}")


def probe_duration_seconds(media_path: str) -> float:
    """
    使用 ffprobe 获取媒体时长（秒）。

    :raises RuntimeError: ffprobe 执行失败或输出不可解析时抛出。
    """
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        media_path,
    ]
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe 时长探测失败：{result.stderr.strip()}")
    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError("ffprobe 返回时长不可解析。") from exc


def split_audio_chunks(
    *,
    audio_path: str,
    output_dir: str,
    chunk_seconds: int = 60,
    sample_rate: int = 16000,
) -> list[str]:
    """
    将长音频按固定时长切块。

    :returns: chunk 文件路径列表（按文件名排序）。
    :raises RuntimeError: 切块失败或无产物时抛出。
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    chunk_pattern = str(Path(output_dir) / "chunk_%03d.wav")
    command = [
        "ffmpeg",
        "-y",
        "-i",
        audio_path,
        "-f",
        "segment",
        "-segment_time",
        str(chunk_seconds),
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        chunk_pattern,
    ]
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        detail = (result.stdout or "").strip()
        raise RuntimeError(f"ffmpeg 切块失败：{detail}")

    chunks = sorted(str(path) for path in Path(output_dir).glob("chunk_*.wav"))
    if not chunks:
        raise RuntimeError("切块完成但未生成任何 chunk 文件。")
    return chunks


def prepare_audio_source(
    *,
    media_path: str,
    work_dir: str,
    sample_rate: int = 16000,
    inline_seconds_limit: int = 120,
    chunk_seconds: int = 60,
) -> PreparedAudio:
    """
    执行完整预处理流程并返回结构化结果。

    流程：
    1. 输入校验；
    2. 媒体标准化（抽音、重采样）；
    3. 根据时长决定是否切块。
    """
    validated = validate_media_input(media_path)
    Path(work_dir).mkdir(parents=True, exist_ok=True)
    normalized_audio_path = str(Path(work_dir) / "prepared.wav")

    run_ffmpeg_normalize(
        input_path=str(validated),
        output_wav_path=normalized_audio_path,
        sample_rate=sample_rate,
    )
    duration_seconds = probe_duration_seconds(normalized_audio_path)

    if duration_seconds <= inline_seconds_limit:
        return PreparedAudio(
            normalized_audio_path=normalized_audio_path,
            duration_seconds=duration_seconds,
            chunk_paths=[normalized_audio_path],
        )

    chunk_dir = str(Path(work_dir) / "chunks")
    chunk_paths = split_audio_chunks(
        audio_path=normalized_audio_path,
        output_dir=chunk_dir,
        chunk_seconds=chunk_seconds,
        sample_rate=sample_rate,
    )
    return PreparedAudio(
        normalized_audio_path=normalized_audio_path,
        duration_seconds=duration_seconds,
        chunk_paths=chunk_paths,
    )
