"""
Streamlit 页面状态管理工具。
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st


UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "runtime_uploads"


def ensure_session_defaults() -> None:
    """初始化会话默认状态，避免首次访问时键不存在。"""
    defaults: dict[str, object] = {
        "task_id": "",
        "task_status": "idle",
        "task_result_text": "",
        "task_error": "",
        "last_uploaded_path": "",
        "task_progress": None,
        "task_stage": None,
        "task_eta_seconds": None,
        "task_chunk_index": None,
        "task_chunk_total": None,
        "task_media_duration_seconds": None,
        "task_elapsed_wall_seconds": 0.0,
        "ui_lang": "zh",
        "question_input": None,
        "v2_max_new_tokens": 1024,
        "show_thinking_ui": False,
        "v2_model_custom_path": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def save_uploaded_audio(uploaded_file) -> str:
    """
    将上传文件写入本地运行目录并返回路径。

    说明：
    - V2 API 当前接受的是“本地可读路径”；
    - Streamlit 与 API 在同机部署时可直接复用该路径。
    """
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    target = UPLOAD_ROOT / uploaded_file.name
    target.write_bytes(uploaded_file.getbuffer())
    return str(target)
