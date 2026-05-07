"""
本仓库 ``weights/`` 下本地权重发现（供 Streamlit 下拉选择）。

``model_id`` 发往 API 时使用相对仓库根的路径（如 ``weights/MOSS-Audio-4B-Instruct``），
由 ``src.hf_inference.normalize_pretrained_id`` 解析为绝对路径。
"""

from __future__ import annotations

from pathlib import Path


def discover_weight_dirs(repo_root: Path) -> list[tuple[str, str]]:
    """
    扫描 ``repo_root/weights/*/`` 下含 ``config.json`` 的子目录。

    :param repo_root: 仓库根目录（含 ``weights``、``src``、``v2`` 等）。
    :return: ``(model_id, 展示名)`` 列表，``model_id`` 为相对路径 ``weights/<name>``。
    """
    weights = repo_root / "weights"
    if not weights.is_dir():
        return []
    out: list[tuple[str, str]] = []
    for p in sorted(weights.iterdir()):
        if p.is_dir() and (p / "config.json").is_file():
            out.append((f"weights/{p.name}", p.name))
    return out
