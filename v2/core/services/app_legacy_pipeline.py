"""
与旧版 ``app.py`` 对齐的媒体与推理编排逻辑。

说明：
- 常量与行为尽量与 ``app.py`` 保持一致（分片阈值、时长、扩展名、合并格式等）；
- 供 ``InferenceService`` 与批处理同步入口复用，避免在路由层堆叠过程式代码。
"""

from __future__ import annotations

import re
import shutil
import tempfile
import time
from pathlib import Path

from v2.infra.media.preprocess import (
    prepare_audio_source,
    validate_media_input,
)
from v2.infra.media.youtube import download_youtube_audio, is_youtube_url

# ---------------------------------------------------------------------------
# 与 app.py 对齐的常量
# ---------------------------------------------------------------------------

CHUNK_SECONDS = 60
INLINE_SECONDS_LIMIT = 120
TARGET_SAMPLE_RATE = 16000

APP_MEDIA_EXTENSIONS = {
    ".aac",
    ".flac",
    ".m4a",
    ".mov",
    ".mp3",
    ".mp4",
    ".wav",
    ".webm",
}

YOUTUBE_URL_RE = re.compile(r"^https?://(www\.)?(youtube\.com|youtu\.be)/", re.IGNORECASE)


def repo_root() -> Path:
    """本仓库根目录（含 ``v2/``、``src/``、``weights/`` 等）：自本文件向上四级。"""
    # app_legacy_pipeline.py -> services -> core -> v2 -> repo
    return Path(__file__).resolve().parent.parent.parent.parent


def outputs_dir() -> Path:
    """与 ``app.py`` 一致的 ``outputs`` 目录。"""
    d = repo_root() / "outputs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def sanitize_name(value: str) -> str:
    """与 ``app.py`` 相同的输出目录名清洗逻辑。"""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip())
    return cleaned.strip("-._") or "output"


def resolve_media_path(
    audio_path: str | None,
    video_path: str | None,
    youtube_url: str | None,
) -> str | None:
    """
    解析媒体来源：YouTube > 视频 > 音频（与 ``app.py`` 一致）。
    """
    if youtube_url and youtube_url.strip():
        return youtube_url.strip()
    if video_path and video_path.strip():
        return video_path.strip()
    if audio_path and audio_path.strip():
        return audio_path.strip()
    return None


def combine_answers(chunk_answers: list[str]) -> str:
    """多段推理结果合并为与 ``app.py`` 相同的展示格式。"""
    if len(chunk_answers) == 1:
        return chunk_answers[0]
    return "\n\n".join(
        f"Chunk {index + 1}:\n{answer}" for index, answer in enumerate(chunk_answers)
    )


def ensure_output_dir(source_label: str) -> Path:
    """单文件模式：在 ``outputs/`` 下创建带时间戳的子目录（与 ``app.py`` 一致）。"""
    import time as time_mod

    timestamp = time_mod.strftime("%Y%m%d-%H%M%S")
    output_dir = outputs_dir() / f"{sanitize_name(source_label)}-{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def export_chunk_outputs(chunk_paths: list[str], chunk_answers: list[str], output_dir: Path) -> None:
    """
    导出训练用分片对：``001.wav`` + ``001.txt``（与 ``app.py`` 一致）。
    """
    for index, (chunk_path, chunk_answer) in enumerate(zip(chunk_paths, chunk_answers), start=1):
        chunk_name = f"{index:03d}"
        chunk_target = output_dir / f"{chunk_name}.wav"
        shutil.copyfile(chunk_path, chunk_target)
        (output_dir / f"{chunk_name}.txt").write_text(chunk_answer, encoding="utf-8")


def prepare_media_like_app(media_path: str, work_dir: str):
    """
    准备音频：YouTube 先下载，再标准化与分片（对齐 ``prepare_audio_source`` 流程）。

    :returns: ``(PreparedAudio, source_label)``，``source_label`` 用于输出目录命名。
    """
    if is_youtube_url(media_path):
        local_path = download_youtube_audio(
            youtube_url=media_path,
            output_dir=str(Path(work_dir) / "youtube_dl"),
            timeout_seconds=600,
        )
        label = Path(local_path).stem
        prepared = prepare_audio_source(
            media_path=local_path,
            work_dir=work_dir,
            sample_rate=TARGET_SAMPLE_RATE,
            inline_seconds_limit=INLINE_SECONDS_LIMIT,
            chunk_seconds=CHUNK_SECONDS,
        )
        return prepared, label

    validated = validate_media_input(media_path)
    label = validated.name
    prepared = prepare_audio_source(
        media_path=str(validated),
        work_dir=work_dir,
        sample_rate=TARGET_SAMPLE_RATE,
        inline_seconds_limit=INLINE_SECONDS_LIMIT,
        chunk_seconds=CHUNK_SECONDS,
    )
    return prepared, label


def iter_media_files_top_level(folder_path: str) -> list[Path]:
    """
    与 ``app.py`` 的 ``iter_media_files`` 一致：仅扫描目录**第一层**文件。
    """
    folder = Path(folder_path).expanduser().resolve()
    if not folder.exists() or not folder.is_dir():
        raise ValueError(f"批处理目录不存在或不是目录：{folder}")
    files = [
        path
        for path in sorted(folder.iterdir())
        if path.is_file() and path.suffix.lower() in APP_MEDIA_EXTENSIONS
    ]
    if not files:
        raise ValueError("该目录下没有找到支持的音频或视频文件。")
    return files


def iter_media_files_recursive(folder_path: str, max_files: int) -> list[Path]:
    """递归扫描（保留给需要深层目录的场景）。"""
    folder = Path(folder_path).expanduser().resolve()
    if not folder.exists() or not folder.is_dir():
        raise ValueError(f"批处理目录不存在或不是目录：{folder}")
    allowed = APP_MEDIA_EXTENSIONS
    files: list[Path] = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() in allowed:
            files.append(path)
        if len(files) >= max_files:
            break
    if not files:
        raise ValueError("该目录下没有找到支持的音频或视频文件。")
    return files
