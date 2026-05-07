"""
V2 Streamlit UI 入口。

与旧版 ``app.py`` 对齐的输入能力：
- YouTube 链接、本地音频路径、上传音频、上传 MP4 视频（由 API 抽音）；
- 可选麦克风录音（需 Streamlit 版本支持 ``st.audio_input``）；
- ``save_chunks``：长音频分片导出（与 ``app.py`` 一致）。

运行方式：
    streamlit run v2/apps/streamlit_app.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Streamlit 可能从任意 cwd 启动；须把仓库根（含顶层包 ``v2`` 的目录）加入 sys.path。
_REPO_ROOT = Path(__file__).resolve().parents[2]
_root_str = str(_REPO_ROOT)
if _root_str not in sys.path:
    sys.path.insert(0, _root_str)

import streamlit as st

from v2.apps.ui_client.api_client import ApiClient
from v2.apps.ui_client.i18n import browser_tab_title, tr
from v2.apps.ui_client.local_models import discover_weight_dirs
from v2.apps.ui_client.presets import PRESETS, preset_by_id, preset_hint, preset_label, preset_prompt
from v2.apps.ui_client.progress_ring import (
    format_wall_duration,
    render_live_elapsed_wall_seconds,
    render_task_progress_ring,
)
from v2.apps.ui_client.state import ensure_session_defaults, save_uploaded_audio
from v2.infra.media.youtube import is_youtube_url


def build_client(base_url: str) -> ApiClient:
    """构造 API 客户端。"""
    return ApiClient(base_url=base_url, timeout_seconds=120.0)


def render_status_banner(client: ApiClient, lang: str) -> None:
    """渲染 API 健康状态提示。"""
    try:
        health = client.health()
        st.success(f"{tr(lang, 'api_connected')}：{health.get('service')} ({health.get('status')})")
    except RuntimeError as exc:
        st.error(f"{tr(lang, 'api_failed')}：{exc}")


def submit_task(client: ApiClient, payload: dict[str, object]) -> None:
    """提交任务并写入会话状态。"""
    response = client.submit_task(payload)
    st.session_state["task_id"] = response["task_id"]
    st.session_state["task_status"] = response["status"]
    st.session_state["task_result_text"] = ""
    st.session_state["task_error"] = ""
    st.session_state["task_progress"] = None
    st.session_state["task_stage"] = None
    st.session_state["task_eta_seconds"] = None
    st.session_state["task_chunk_index"] = None
    st.session_state["task_chunk_total"] = None
    st.session_state["task_media_duration_seconds"] = None
    st.session_state["task_elapsed_wall_seconds"] = 0.0
    st.session_state["task_ui_wall_started_at"] = time.time()


def poll_once(client: ApiClient) -> None:
    """轮询一次任务状态并更新会话。"""
    task_id = st.session_state.get("task_id", "")
    if not task_id:
        return
    detail = client.get_task(task_id)
    st.session_state["task_status"] = detail.get("status", "unknown")
    st.session_state["task_result_text"] = detail.get("result_text") or ""
    st.session_state["task_error"] = detail.get("error_message") or ""
    st.session_state["task_progress"] = detail.get("progress")
    st.session_state["task_stage"] = detail.get("stage")
    st.session_state["task_eta_seconds"] = detail.get("eta_seconds")
    st.session_state["task_chunk_index"] = detail.get("chunk_index")
    st.session_state["task_chunk_total"] = detail.get("chunk_total")
    st.session_state["task_media_duration_seconds"] = detail.get("media_duration_seconds")
    st.session_state["task_elapsed_wall_seconds"] = float(detail.get("elapsed_wall_seconds") or 0.0)


def cancel_current_task(client: ApiClient, lang: str) -> None:
    """取消当前任务。"""
    task_id = st.session_state.get("task_id", "")
    if not task_id:
        st.warning(tr(lang, "no_task_cancel"))
        return
    result = client.cancel_task(task_id)
    st.session_state["task_status"] = result.get("status", "cancelled")
    if result.get("accepted"):
        st.info(tr(lang, "cancel_accepted"))
    else:
        st.warning(tr(lang, "cancel_rejected"))


def auto_poll_if_needed(client: ApiClient, poll_interval_seconds: float) -> None:
    """
    根据任务状态执行自动轮询。

    使用 ``st.rerun()`` 实现页面级“软刷新”，让用户无需手动点按钮。
    """
    status = st.session_state.get("task_status", "idle")
    if status not in {"pending", "running"}:
        return
    time.sleep(poll_interval_seconds)
    try:
        poll_once(client)
    except RuntimeError as exc:
        st.session_state["task_error"] = str(exc)
        st.session_state["task_status"] = "failed"
    st.rerun()


def main() -> None:
    """Streamlit 页面主函数。"""
    ensure_session_defaults()
    st.set_page_config(page_title=browser_tab_title(), page_icon="🎧", layout="wide")

    # 预设场景建议的 max_new_tokens：必须在带 key 的 slider 实例化之前写入，否则触发 StreamlitAPIException。
    if "_pending_v2_max" in st.session_state:
        st.session_state["v2_max_new_tokens"] = int(st.session_state.pop("_pending_v2_max"))

    with st.sidebar:
        st.radio(
            "Language / 界面语言",
            ("zh", "en"),
            index=0 if st.session_state.get("ui_lang", "zh") == "zh" else 1,
            format_func=lambda x: "中文" if x == "zh" else "English",
            horizontal=True,
            key="ui_lang",
        )
        lang = str(st.session_state.get("ui_lang", "zh"))
        st.subheader(tr(lang, "sidebar_connection"))
        api_base_url = st.text_input(tr(lang, "api_base_url"), value="http://127.0.0.1:18080")
        poll_interval = st.slider(tr(lang, "poll_interval"), 0.5, 3.0, 1.0, 0.5)
        st.divider()
        st.subheader(tr(lang, "sidebar_generation"))
        max_new_tokens = st.slider("max_new_tokens", 64, 4096, 1024, 64, key="v2_max_new_tokens")
        st.checkbox(
            tr(lang, "show_thinking"),
            value=False,
            key="show_thinking_ui",
            help=tr(lang, "show_thinking_help"),
        )
        do_sample = st.checkbox("do_sample", value=True)
        temperature = st.slider("temperature", 0.0, 2.0, 1.0, 0.1)
        top_p = st.slider("top_p", 0.0, 1.0, 1.0, 0.05)
        top_k = st.slider("top_k", 1, 200, 50, 1)
        _local_weights = discover_weight_dirs(_REPO_ROOT)
        _weight_opts: list[tuple[str, str]] = [("", tr(lang, "model_choice_default"))]
        _weight_opts.extend(_local_weights)
        _weight_opts.append(("__custom__", tr(lang, "model_choice_custom")))
        _w_labels = [x[1] for x in _weight_opts]
        _w_vals = [x[0] for x in _weight_opts]
        _w_ix = st.selectbox(
            tr(lang, "model_select_label"),
            list(range(len(_weight_opts))),
            format_func=lambda i: _w_labels[i],
            key="v2_model_choice_ix",
        )
        _chosen = _w_vals[int(_w_ix)]
        if _chosen == "__custom__":
            model_id = st.text_input(
                tr(lang, "model_custom_label"),
                key="v2_model_custom_path",
                help=tr(lang, "model_custom_help"),
            )
        else:
            model_id = _chosen
        if not _local_weights:
            st.caption(tr(lang, "model_no_local_weights"))

    client = build_client(api_base_url)
    render_status_banner(client, lang)

    if st.session_state.get("question_input") is None:
        st.session_state["question_input"] = tr(lang, "task_instruction_default")

    st.title(tr(lang, "app_title"))
    st.caption(tr(lang, "app_caption"))

    left, right = st.columns([2, 1], gap="large")
    with left:
        st.subheader(tr(lang, "input_section"))
        with st.expander(tr(lang, "preset_expander_title"), expanded=False):
            _opts: list[tuple[str, str]] = [("", tr(lang, "preset_placeholder"))]
            _opts.extend((p.preset_id, preset_label(p, lang)) for p in PRESETS)
            _labels = [x[1] for x in _opts]
            _ids = [x[0] for x in _opts]
            _sel = st.selectbox(
                tr(lang, "preset_select_label"),
                range(len(_opts)),
                format_func=lambda i: _labels[i],
                key="preset_dropdown_idx",
            )
            _pid = _ids[int(_sel)]
            if _pid:
                _pr = preset_by_id(_pid)
                if _pr is not None:
                    st.caption(preset_hint(_pr, lang))
            if st.button(tr(lang, "preset_apply_btn"), type="secondary", use_container_width=True):
                if not _pid:
                    st.warning(tr(lang, "preset_pick_first"))
                else:
                    _pr = preset_by_id(_pid)
                    if _pr is not None:
                        st.session_state["question_input"] = preset_prompt(_pr, lang)
                        if _pr.suggested_max_tokens is not None:
                            st.session_state["_pending_v2_max"] = min(
                                int(_pr.suggested_max_tokens), 4096
                            )
                        st.success(tr(lang, "preset_applied"))
                        st.rerun()

        question = st.text_area(
            tr(lang, "task_instruction"),
            key="question_input",
            help=tr(lang, "task_instruction_help"),
        )

        youtube_url = st.text_input(
            tr(lang, "youtube_optional"),
            value="",
            help=tr(lang, "youtube_help"),
        )

        video_file = st.file_uploader(
            tr(lang, "video_upload"),
            type=["mp4"],
            accept_multiple_files=False,
            help=tr(lang, "video_help"),
        )

        uploaded_audio = st.file_uploader(
            tr(lang, "audio_upload"),
            type=["wav", "mp3", "flac", "m4a", "aac", "webm"],
            accept_multiple_files=False,
        )

        audio_path_input = st.text_input(
            tr(lang, "audio_path_optional"),
            value=st.session_state.get("last_uploaded_path", ""),
            help=tr(lang, "audio_path_help"),
        )

        mic_recording = None
        if hasattr(st, "audio_input"):
            mic_recording = st.audio_input(tr(lang, "mic_optional"))

        save_chunks = st.checkbox(
            tr(lang, "save_chunks"),
            value=False,
            help=tr(lang, "save_chunks_help"),
        )

        submit_clicked = st.button(tr(lang, "submit_task"), type="primary", use_container_width=True)
        poll_clicked = st.button(tr(lang, "refresh_status"), use_container_width=True)
        cancel_clicked = st.button(tr(lang, "cancel_task"), use_container_width=True)

    with right:
        st.subheader(tr(lang, "task_status"))
        st.write(f"task_id: `{st.session_state.get('task_id', '')}`")
        st.write(f"status: `{st.session_state.get('task_status', 'idle')}`")
        if st.session_state.get("task_error"):
            st.error(st.session_state["task_error"])
        tid = st.session_state.get("task_id", "")
        tst = st.session_state.get("task_status", "idle")
        if tid and tst not in {"idle", ""}:
            st.caption(tr(lang, "caption_eta"))
            api_elapsed = float(st.session_state.get("task_elapsed_wall_seconds") or 0.0)
            tst_str = str(tst)
            if tst_str in {"pending", "running"}:
                anchor = st.session_state.get("task_ui_wall_started_at")
                if anchor is not None:
                    display_elapsed = max(api_elapsed, time.time() - float(anchor))
                else:
                    display_elapsed = api_elapsed
            else:
                display_elapsed = api_elapsed

            render_task_progress_ring(
                progress=st.session_state.get("task_progress"),
                status=tst_str,
                stage=st.session_state.get("task_stage"),
                eta_seconds=st.session_state.get("task_eta_seconds"),
                chunk_index=st.session_state.get("task_chunk_index"),
                chunk_total=st.session_state.get("task_chunk_total"),
                media_duration_seconds=st.session_state.get("task_media_duration_seconds"),
                lang=lang,
            )
            wall_label = (
                tr(lang, "wall_total")
                if tst_str in {"succeeded", "failed", "cancelled"}
                else tr(lang, "wall_total_running")
            )
            if tst_str in {"pending", "running"}:
                render_live_elapsed_wall_seconds(
                    initial_elapsed_seconds=display_elapsed,
                    label=wall_label,
                    lang=lang,
                )
            else:
                _sep = ": " if lang == "en" else "："
                st.markdown(
                    f"<p style='text-align:center;margin:2px 0 12px 0;font-size:15px;"
                    f"font-weight:700;color:#0f172a'>{wall_label}{_sep}"
                    f"{format_wall_duration(display_elapsed, lang)}</p>",
                    unsafe_allow_html=True,
                )

    if submit_clicked:
        try:
            yt = youtube_url.strip() or None
            if yt is not None and not is_youtube_url(yt):
                st.error(tr(lang, "youtube_invalid"))
                return

            video_path: str | None = None
            if video_file is not None:
                video_path = save_uploaded_audio(video_file)
                st.session_state["last_uploaded_path"] = video_path

            audio_path: str | None = audio_path_input.strip() or None
            if uploaded_audio is not None:
                audio_path = save_uploaded_audio(uploaded_audio)
                st.session_state["last_uploaded_path"] = audio_path
            if mic_recording is not None:
                audio_path = save_uploaded_audio(mic_recording)
                st.session_state["last_uploaded_path"] = audio_path

            payload: dict[str, object] = {
                "question": str(question).strip(),
                "max_new_tokens": int(st.session_state.get("v2_max_new_tokens", max_new_tokens)),
                "do_sample": do_sample,
                "temperature": temperature,
                "top_p": top_p,
                "top_k": top_k,
                "save_chunks": save_chunks,
                "show_thinking": bool(st.session_state.get("show_thinking_ui", False)),
            }
            if yt:
                payload["youtube_url"] = yt
            if video_path:
                payload["video_path"] = video_path
            if audio_path:
                payload["audio_path"] = audio_path
            mid = model_id.strip()
            if mid:
                payload["model_id"] = mid

            submit_task(client, payload)
            st.success(tr(lang, "task_submitted"))
            st.rerun()
        except RuntimeError as exc:
            st.error(str(exc))

    if poll_clicked:
        try:
            poll_once(client)
            st.rerun()
        except RuntimeError as exc:
            st.error(str(exc))

    if cancel_clicked:
        try:
            cancel_current_task(client, lang)
            st.rerun()
        except RuntimeError as exc:
            st.error(str(exc))

    st.subheader(tr(lang, "task_result"))
    st.text_area(
        tr(lang, "result_text_label"),
        value=st.session_state.get("task_result_text", ""),
        height=280,
    )

    auto_poll_if_needed(client, poll_interval_seconds=poll_interval)


if __name__ == "__main__":
    main()
