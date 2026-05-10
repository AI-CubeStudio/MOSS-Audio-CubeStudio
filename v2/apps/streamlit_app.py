"""
V2 Streamlit UI 入口。

与旧版 ``app.py`` 对齐的输入能力：
- YouTube 链接、本地音频路径、上传音频、上传 MP4 视频（由 API 抽音）；
- 可选麦克风录音（需 Streamlit 版本支持 ``st.audio_input``）；
- ``save_chunks``：长音频分片导出（与 ``app.py`` 一致）。

运行方式（请在仓库根目录执行，以加载 ``.streamlit/config.toml`` 中的 ``maxUploadSize``）：
    streamlit run v2/apps/streamlit_app.py
"""

from __future__ import annotations

import contextlib
import html
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from typing import Any

# Streamlit 可能从任意 cwd 启动；须把仓库根（含顶层包 ``v2`` 的目录）加入 sys.path。
_REPO_ROOT = Path(__file__).resolve().parents[2]
# 侧栏「界面与 API 流程图」矢量图（与 v2/apps/ui_client/assets/diagrams/cubestudio_ui_flow.mmd 同源）
_UI_FLOW_DIAGRAM_SVG = _REPO_ROOT / "v2/apps/ui_client/assets/diagrams/cubestudio_ui_flow.svg"
_root_str = str(_REPO_ROOT)
if _root_str not in sys.path:
    sys.path.insert(0, _root_str)

import streamlit as st

from v2.apps.ui_client.api_client import ApiClient
from v2.apps.ui_client.i18n import browser_tab_title, tr
from v2.apps.ui_client.local_models import discover_weight_dirs
from v2.apps.ui_client.presets import (
    PRESETS,
    preset_by_id,
    preset_hint,
    preset_label,
    preset_prompt,
    preset_scene_detail,
)
from v2.apps.ui_client.progress_ring import (
    format_wall_duration,
    render_live_elapsed_wall_seconds,
    render_task_progress_ring,
)
from v2.apps.ui_client.state import ensure_session_defaults, save_uploaded_audio
from v2.apps.ui_client.streamlit_layout import (
    bordered_section,
    inject_commercial_shell_css,
    render_api_health_pill,
    render_page_heading,
    section_kicker,
)
from v2.infra.media.youtube import is_youtube_url


def build_client(base_url: str) -> ApiClient:
    """构造 API 客户端。"""
    return ApiClient(base_url=base_url, timeout_seconds=120.0)


def _ui_short_line(text: str, *, max_chars: int = 40) -> str:
    """
    窄控件（侧栏下拉等）展示用：过长时截断，完整文案由下方 ``st.caption`` 展示。

    :param text: 原始标签。
    :param max_chars: 最大字符数（含省略号占位）。
    """
    s = (text or "").strip()
    if len(s) <= max_chars:
        return s
    keep = max(8, max_chars - 1)
    return s[:keep] + "…"


def _inject_streamlit_file_uploader_ux_css() -> None:
    """
    缓解 Streamlit 错误态文件条：整行被包在 BaseWeb Tooltip 内，悬停气泡易盖住右上移除键。

    提高删除按钮所在容器的层叠；无法从 Python 修改 Tooltip 的 placement，故与 ``maxUploadSize``、文案提示配合。
    """
    st.markdown(
        """
<style>
section[data-testid="stFileUploader"] [data-testid="stFileChipDeleteBtn"] {
  position: relative !important;
  z-index: 2147483000 !important;
}
section[data-testid="stFileUploader"] [data-testid="stFileChipDeleteBtn"] button {
  position: relative !important;
  z-index: 2147483647 !important;
}
</style>
        """,
        unsafe_allow_html=True,
    )


def call_export_api(
    client: ApiClient,
    task_id: str,
    fmt: str,
    *,
    bilingual: bool = False,
    translate_to: str = "en",
) -> dict[str, Any]:
    """
    调用任务导出接口。

    兼容旧进程未加载到带 ``export_task`` 的 ``ApiClient`` 源码时，回退为 ``_request``。
    """
    fn = getattr(client, "export_task", None)
    if callable(fn):
        try:
            return fn(task_id, fmt, bilingual=bilingual, translate_to=translate_to)
        except TypeError:
            return fn(task_id, fmt)
    params: dict[str, str] = {"format": fmt, "translate_to": (translate_to or "en").strip().lower()}
    if bilingual:
        params["bilingual"] = "true"
    q = urlencode(params)
    timeout = 600.0 if bilingual else None
    return client._request("POST", f"/tasks/{task_id}/export?{q}", timeout=timeout)


def submit_task(client: ApiClient, payload: dict[str, object]) -> None:
    """提交任务并写入会话状态。"""
    response = client.submit_task(payload)
    st.session_state["last_export_path"] = ""
    st.session_state["last_export_msg"] = ""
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
    """Streamlit 页面主函数：侧栏连接、布局、模型与解码；主区任务工作台与状态面板。"""
    ensure_session_defaults()
    st.set_page_config(page_title=browser_tab_title(), page_icon="🎧", layout="wide")
    inject_commercial_shell_css()
    _inject_streamlit_file_uploader_ux_css()

    if "_pending_v2_max" in st.session_state:
        st.session_state["v2_max_new_tokens"] = int(st.session_state.pop("_pending_v2_max"))

    _boot_lang = str(st.session_state.get("ui_lang", "zh"))
    with st.sidebar:
        # 完整产品名（无 Logo）：侧栏居中，样式见 ``.cs-sidebar-brand-title``
        _sb_lang = str(st.session_state.get("ui_lang", _boot_lang))
        _bt_l, _bt_m, _bt_r = st.columns([0.06, 0.88, 0.06])
        with _bt_m:
            st.markdown(
                f'<p class="cs-sidebar-brand-title">{html.escape(tr(_sb_lang, "sidebar_brand_title"))}</p>',
                unsafe_allow_html=True,
            )
        st.radio(
            tr(_boot_lang, "lang_label"),
            ("zh", "en"),
            index=0 if st.session_state.get("ui_lang", "zh") == "zh" else 1,
            format_func=lambda x: "中文" if x == "zh" else "English",
            horizontal=True,
            key="ui_lang",
        )
        lang = str(st.session_state.get("ui_lang", "zh"))
        st.caption(tr(lang, "sidebar_brand_sub"))
        if _UI_FLOW_DIAGRAM_SVG.is_file():
            with st.expander(tr(lang, "ui_workflow_diagram_title"), expanded=False):
                st.caption(tr(lang, "ui_workflow_diagram_help"))
                # SVG 必须走「文件路径」交给 st.image：传 bytes 时内部用 PIL 识别格式，会报 UnidentifiedImageError。
                _flow_path = str(_UI_FLOW_DIAGRAM_SVG)
                try:
                    st.image(_flow_path, width="stretch")
                except TypeError:
                    st.image(_flow_path, use_container_width=True)
        st.subheader(tr(lang, "sidebar_connection"))
        api_base_url = st.text_input(tr(lang, "api_base_url"), value="http://127.0.0.1:18080")
        poll_interval = st.slider(tr(lang, "poll_interval"), 0.5, 3.0, 1.0, 0.5, help=tr(lang, "poll_interval_help"))
        st.divider()
        st.subheader(tr(lang, "sidebar_layout"))
        st.slider(
            tr(lang, "ui_main_width_label"),
            min_value=62,
            max_value=92,
            key="ui_main_panel_weight",
            help=tr(lang, "ui_main_width_help"),
        )
        st.number_input(
            tr(lang, "ui_right_scroll_px_label"),
            min_value=360,
            max_value=880,
            step=20,
            key="ui_right_scroll_px",
            help=tr(lang, "ui_right_scroll_px_help"),
        )
        st.divider()
        st.subheader(tr(lang, "model_select_label"))
        _local_weights = discover_weight_dirs(_REPO_ROOT)
        _weight_opts: list[tuple[str, str]] = [("", tr(lang, "model_choice_default"))]
        _weight_opts.extend(_local_weights)
        _weight_opts.append(("__custom__", tr(lang, "model_choice_custom")))
        _w_labels = [x[1] for x in _weight_opts]
        _w_vals = [x[0] for x in _weight_opts]
        _w_ix = st.selectbox(
            tr(lang, "model_select_label"),
            list(range(len(_weight_opts))),
            format_func=lambda i: _ui_short_line(_w_labels[int(i)], max_chars=44),
            key="v2_model_choice_ix",
            label_visibility="collapsed",
        )
        _chosen = _w_vals[int(_w_ix)]
        st.caption(_w_labels[int(_w_ix)])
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

        st.divider()
        with st.expander(tr(lang, "section_decode"), expanded=False):
            st.caption(tr(lang, "section_decode_hint"))
            st.slider(
                tr(lang, "v2_max_new_tokens_label"),
                min_value=64,
                max_value=4096,
                step=64,
                key="v2_max_new_tokens",
                help=tr(lang, "v2_max_new_tokens_help"),
            )
            st.checkbox(
                tr(lang, "v2_decoding_stochastic_label"),
                key="v2_do_sample",
                help=tr(lang, "v2_decoding_stochastic_help"),
            )
            st.slider(
                tr(lang, "v2_temperature_label"),
                min_value=0.0,
                max_value=2.0,
                step=0.1,
                key="v2_temperature",
                help=tr(lang, "v2_temperature_help"),
            )
            st.slider(
                tr(lang, "v2_top_p_label"),
                min_value=0.0,
                max_value=1.0,
                step=0.05,
                key="v2_top_p",
                help=tr(lang, "v2_top_p_help"),
            )
            st.slider(
                tr(lang, "v2_top_k_label"),
                min_value=1,
                max_value=200,
                step=1,
                key="v2_top_k",
                help=tr(lang, "v2_top_k_help"),
            )
            st.number_input(
                tr(lang, "v2_repetition_penalty_label"),
                min_value=1.0,
                max_value=1.5,
                step=0.02,
                format="%.2f",
                key="v2_rp",
                help=tr(lang, "v2_repetition_penalty_help"),
            )
            st.checkbox(
                tr(lang, "show_thinking"),
                key="show_thinking_ui",
                help=tr(lang, "show_thinking_help"),
            )
            st.checkbox(
                tr(lang, "v2_collapse_asr_label"),
                key="v2_collapse_asr",
                help=tr(lang, "v2_collapse_asr_help"),
            )

    client = build_client(api_base_url)

    if st.session_state.get("question_input") is None:
        st.session_state["question_input"] = tr(lang, "task_instruction_default")

    try:
        _hc1, _hc2 = st.columns([3.2, 1.0], gap="medium", vertical_alignment="center")
    except TypeError:
        _hc1, _hc2 = st.columns([3.2, 1.0], gap="medium")
    with _hc1:
        render_page_heading(lang=lang, title_key="app_title", tagline_key="app_tagline")
    with _hc2:
        render_api_health_pill(client, lang=lang)

    # 主区 vs 状态列宽度：侧栏滑条可调（session 默认约 78:22，右侧更紧凑）
    _mw = int(st.session_state.get("ui_main_panel_weight", 78))
    _mw = max(62, min(92, _mw))
    # st.columns 的 vertical_alignment 仅支持 top/center/bottom/distribute，无 stretch。
    # 双列「等高」由列内 st.container(height="stretch") 负责（见下方 work_l / work_r）。
    try:
        work_l, work_r = st.columns(
            [_mw, 100 - _mw], gap="medium", vertical_alignment="top"
        )
    except TypeError:
        work_l, work_r = st.columns([_mw, 100 - _mw], gap="large")
    # 左列定高内滚动；与标题行、返回结果块一并计入视口，数值过大时主列会出现右侧竖条
    _vpx = int(st.session_state.get("ui_right_scroll_px", 520))
    _vpx = max(360, min(880, _vpx))
    with work_l:
        try:
            _left_scroll = st.container(height="stretch", border=False)
        except TypeError:
            try:
                _left_scroll = st.container(height=_vpx, border=False)
            except TypeError:
                _left_scroll = st.container()
        with _left_scroll:
            with bordered_section():
                section_kicker(tr(lang, "section_instruction"))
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
                            _detail = preset_scene_detail(_pr, lang).strip()
                            if _detail:
                                st.info(_detail)
                    if st.button(tr(lang, "preset_apply_btn"), type="secondary", width="stretch"):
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
                                if _pr.suggested_do_sample is not None:
                                    st.session_state["v2_do_sample"] = bool(_pr.suggested_do_sample)
                                st.success(tr(lang, "preset_applied"))
                                st.rerun()

                question = st.text_area(
                    tr(lang, "task_instruction"),
                    key="question_input",
                    help=tr(lang, "task_instruction_help"),
                    height=96,
                )

            with bordered_section():
                section_kicker(tr(lang, "section_media"))
                youtube_url = st.text_input(
                    tr(lang, "youtube_optional"),
                    value="",
                    help=tr(lang, "youtube_help"),
                )
                # 纵向排列上传区，避免双列时说明文字与控件挤叠、遮挡
                st.caption(tr(lang, "video_upload_note"))
                video_file = st.file_uploader(
                    tr(lang, "video_upload"),
                    type=None,
                    accept_multiple_files=False,
                )
                if video_file is not None and Path(video_file.name).suffix.lower() != ".mp4":
                    st.warning(tr(lang, "video_slot_non_mp4_hint"))
                if hasattr(st, "space"):
                    st.space("small")
                else:
                    st.markdown(
                        "<div style='height:0.6rem'></div>", unsafe_allow_html=True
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

            with bordered_section():
                section_kicker(tr(lang, "section_actions"))
                try:
                    _btn_row = st.container(
                        horizontal=True, horizontal_alignment="distribute"
                    )
                except TypeError:
                    try:
                        _btn_row = st.container(horizontal=True)
                    except TypeError:
                        _btn_row = None
                if _btn_row is not None:
                    with _btn_row:
                        submit_clicked = st.button(
                            tr(lang, "submit_task"),
                            type="primary",
                            width="stretch",
                        )
                        poll_clicked = st.button(
                            tr(lang, "refresh_status"), width="stretch"
                        )
                        cancel_clicked = st.button(
                            tr(lang, "cancel_task"), width="stretch"
                        )
                else:
                    submit_clicked = st.button(
                        tr(lang, "submit_task"),
                        type="primary",
                        width="stretch",
                    )
                    poll_clicked = st.button(
                        tr(lang, "refresh_status"), width="stretch"
                    )
                    cancel_clicked = st.button(
                        tr(lang, "cancel_task"), width="stretch"
                    )

    with work_r:
        try:
            _right_wrap = st.container(height="stretch", border=False)
        except TypeError:
            _right_wrap = contextlib.nullcontext()
        with _right_wrap:
            with bordered_section():
                section_kicker(tr(lang, "section_monitor"))
                _tid = html.escape(str(st.session_state.get("task_id", "") or "—"))
                _tst = html.escape(str(st.session_state.get("task_status", "idle")))
                st.markdown(
                    f"<p style='margin:0 0 0.35rem 0;font-size:0.85rem;color:var(--text-color);opacity:0.75'>"
                    f"{html.escape(tr(lang, 'field_task_id'))}</p>"
                    f"<pre class='cs-mono-wrap' style='margin:0 0 0.75rem 0;font-size:0.9rem'>{_tid}</pre>"
                    f"<p style='margin:0 0 0.35rem 0;font-size:0.85rem;color:var(--text-color);opacity:0.75'>"
                    f"{html.escape(tr(lang, 'field_task_status'))}</p>"
                    f"<pre class='cs-mono-wrap' style='margin:0;font-size:0.9rem'>{_tst}</pre>",
                    unsafe_allow_html=True,
                )
                if st.session_state.get("task_error"):
                    st.error(st.session_state["task_error"])
                tid = st.session_state.get("task_id", "")
                tst = st.session_state.get("task_status", "idle")
                if not tid and str(tst) in {"", "idle"} and not st.session_state.get("task_error"):
                    st.caption(tr(lang, "monitor_idle_hint"))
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
                            f"font-weight:700;color:var(--text-color)'>{wall_label}{_sep}"
                            f"{format_wall_duration(display_elapsed, lang)}</p>",
                            unsafe_allow_html=True,
                        )

                if tid and str(tst) == "succeeded":
                    st.divider()
                    st.subheader(tr(lang, "export_section"))
                    st.caption(tr(lang, "export_only_succeeded"))
                    _fmt_opts = ("json", "txt", "csv", "srt", "vtt")
                    _fmt_ix = st.selectbox(
                        tr(lang, "export_format_label"),
                        list(range(len(_fmt_opts))),
                        format_func=lambda i: str(_fmt_opts[i]).upper(),
                        key="v2_export_format_ix",
                    )
                    _exp_fmt = _fmt_opts[int(_fmt_ix)]
                    _bilingual = False
                    _translate_to = "en"
                    if _exp_fmt in {"srt", "vtt"}:
                        _bilingual = st.checkbox(
                            tr(lang, "export_bilingual"),
                            value=False,
                            help=tr(lang, "export_bilingual_help"),
                            key="v2_export_bilingual",
                        )
                        if _bilingual:
                            _translate_to = st.selectbox(
                                tr(lang, "export_translate_to"),
                                options=["en", "zh"],
                                format_func=lambda x: tr(lang, f"export_lang_{x}"),
                                key="v2_export_translate_to",
                            )
                    if st.button(tr(lang, "export_btn"), width="stretch", key="v2_export_btn"):
                        try:
                            ex = call_export_api(
                                client,
                                tid,
                                _exp_fmt,
                                bilingual=_bilingual,
                                translate_to=_translate_to,
                            )
                            outp = str(ex.get("output_path") or "")
                            st.session_state["last_export_path"] = outp
                            st.session_state["last_export_msg"] = f"{tr(lang, 'export_ok')} `{outp}`"
                        except RuntimeError as exc:
                            st.session_state["last_export_path"] = ""
                            st.session_state["last_export_msg"] = f"{tr(lang, 'export_fail')} {exc}"
                        st.rerun()
                    if st.session_state.get("last_export_msg"):
                        st.info(st.session_state["last_export_msg"])
                    _lp = str(st.session_state.get("last_export_path") or "")
                    if _lp:
                        _pp = Path(_lp)
                        if _pp.is_file():
                            st.download_button(
                                label=tr(lang, "export_download"),
                                data=_pp.read_bytes(),
                                file_name=_pp.name,
                                mime="application/octet-stream",
                                key="v2_export_download",
                            )
                            if _pp.suffix.lower() in {".srt", ".vtt"}:
                                _side = _pp.with_suffix(".segments.json")
                                if _side.is_file():
                                    st.caption(f"`{_side}`")

    # 竖向占位：与 streamlit_layout 中 ``.cs-main-flex-spacer`` 配合，在双列与「返回结果」之间留出与主区其它外框相近的间距
    st.markdown(
        '<div class="cs-main-flex-spacer" aria-hidden="true"></div>',
        unsafe_allow_html=True,
    )

    # 返回结果：列比例与 work_l / work_r 相同，且 gap / vertical_alignment 一致，保证带边框卡片外缘与主工作台左列对齐
    try:
        _result_l, _result_r = st.columns(
            [_mw, 100 - _mw], gap="medium", vertical_alignment="top"
        )
    except TypeError:
        _result_l, _result_r = st.columns([_mw, 100 - _mw], gap="large")
    with _result_l:
        with bordered_section():
            st.subheader(tr(lang, "result_heading"))
            # 在假定常见视口高度下，为左列定高与标题区留出余量，使结果框尽量大、贴近底部
            _result_h = max(280, min(620, int(1040 - _vpx - 160)))
            st.text_area(
                tr(lang, "result_heading"),
                value=st.session_state.get("task_result_text", ""),
                height=_result_h,
                label_visibility="collapsed",
                key="task_result_text_display",
            )
    with _result_r:
        st.empty()

    if submit_clicked:
        try:
            yt = youtube_url.strip() or None
            if yt is not None and not is_youtube_url(yt):
                st.error(tr(lang, "youtube_invalid"))
                return

            video_path: str | None = None
            if video_file is not None:
                if Path(video_file.name).suffix.lower() != ".mp4":
                    st.error(tr(lang, "video_submit_mp4_only"))
                    return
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
                "max_new_tokens": int(st.session_state.get("v2_max_new_tokens", 1024)),
                "do_sample": bool(st.session_state.get("v2_do_sample", True)),
                "temperature": float(st.session_state.get("v2_temperature", 1.0)),
                "top_p": float(st.session_state.get("v2_top_p", 1.0)),
                "top_k": int(st.session_state.get("v2_top_k", 50)),
                "save_chunks": save_chunks,
                "show_thinking": bool(st.session_state.get("show_thinking_ui", False)),
                "collapse_asr_stutter": bool(st.session_state.get("v2_collapse_asr", True)),
            }
            _rp = float(st.session_state.get("v2_rp", 1.0))
            if _rp > 1.0 + 1e-9:
                payload["repetition_penalty"] = _rp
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

    auto_poll_if_needed(client, poll_interval_seconds=poll_interval)


if __name__ == "__main__":
    main()
