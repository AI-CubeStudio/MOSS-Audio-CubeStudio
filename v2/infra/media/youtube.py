"""
YouTube 下载适配模块（V2）。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


YOUTUBE_URL_RE = re.compile(r"^https?://(www\.)?(youtube\.com|youtu\.be)/", re.IGNORECASE)


def is_youtube_url(value: str | None) -> bool:
    """判断字符串是否为 YouTube URL。"""
    return bool(value and YOUTUBE_URL_RE.match(value.strip()))


def download_youtube_audio(
    *,
    youtube_url: str,
    output_dir: str,
    timeout_seconds: int = 600,
) -> str:
    """
    下载 YouTube 音频并返回文件路径。

    :raises ValueError: URL 不合法时抛出。
    :raises RuntimeError: 下载失败或无产物时抛出。
    """
    if not is_youtube_url(youtube_url):
        raise ValueError("无效的 YouTube URL。")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    template = str(output_path / "youtube.%(ext)s")
    command = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--newline",
        "--no-playlist",
        "-f",
        "bestaudio",
        "-o",
        template,
        youtube_url.strip(),
    ]

    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("YouTube 下载超时，请稍后重试或更换链接。") from exc

    if result.returncode != 0:
        detail = (result.stdout or "").strip()
        raise RuntimeError(f"YouTube 下载失败：{detail}")

    for candidate in sorted(output_path.glob("youtube.*")):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError("YouTube 下载完成但未找到音频文件。")
