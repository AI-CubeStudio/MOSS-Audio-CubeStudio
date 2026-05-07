"""
Streamlit UI 中英文字符串表。

使用方式：``tr(lang, "key")``，其中 ``lang`` 为 ``"zh"`` 或 ``"en"``。
"""

from __future__ import annotations

_MESSAGES: dict[str, dict[str, str]] = {
    "page_title": {
        "zh": "CubeStudio 语音处理器",
        "en": "CubeStudio Audio",
    },
    "app_title": {
        "zh": "CubeStudio 语音处理器",
        "en": "CubeStudio Audio Processor",
    },
    "app_caption": {
        "zh": "任务化音频理解：媒体优先级与旧版一致 — YouTube > 本地上传或路径的 MP4 视频 > 音频。",
        "en": "Task-based audio understanding. Media priority matches the legacy app: YouTube > local/path MP4 video > audio.",
    },
    "lang_label": {"zh": "界面语言", "en": "Language"},
    "sidebar_connection": {"zh": "连接配置", "en": "Connection"},
    "api_base_url": {"zh": "API 根地址", "en": "API base URL"},
    "poll_interval": {"zh": "轮询间隔（秒）", "en": "Poll interval (s)"},
    "sidebar_generation": {"zh": "生成参数", "en": "Generation"},
    "model_id_optional": {"zh": "model_id（可选）", "en": "model_id (optional)"},
    "model_select_label": {"zh": "模型权重", "en": "Model weights"},
    "model_choice_default": {
        "zh": "服务端默认（MOSS_AUDIO_MODEL_ID 或 Hub）",
        "en": "Server default (MOSS_AUDIO_MODEL_ID or Hub)",
    },
    "model_choice_custom": {"zh": "自定义路径或 Hub ID…", "en": "Custom path or Hub ID…"},
    "model_custom_label": {"zh": "自定义 model_id", "en": "Custom model_id"},
    "model_custom_help": {
        "zh": "相对路径以仓库根为准，例如 weights/…；或填 Hugging Face repo id。",
        "en": "Relative paths are resolved from repo root (e.g. weights/…), or use a Hub repo id.",
    },
    "model_no_local_weights": {
        "zh": "未在 weights/ 下发现含 config.json 的目录；请将权重放入 weights/<名称>/ 或使用自定义。",
        "en": "No weights/*/config.json found; place snapshots under weights/<name>/ or use custom.",
    },
    "input_section": {"zh": "输入", "en": "Input"},
    "task_instruction": {"zh": "任务指令", "en": "Task instruction"},
    "task_instruction_help": {
        "zh": "例如：请转写音频并按时间顺序输出关键内容。",
        "en": "e.g. Transcribe the audio and list key points in time order.",
    },
    "task_instruction_default": {
        "zh": "请描述这段音频。",
        "en": "Describe this audio.",
    },
    "youtube_optional": {
        "zh": "YouTube 链接（可选，由 API 下载并推理）",
        "en": "YouTube URL (optional; downloaded and inferred on the API server)",
    },
    "youtube_help": {
        "zh": "填写后优先生效；无需在浏览器端先下载。",
        "en": "If set, takes priority; no need to download in the browser first.",
    },
    "video_upload": {"zh": "上传 MP4 视频（可选）", "en": "Upload MP4 video (optional)"},
    "video_help": {
        "zh": "与旧版一致：仅支持 MP4；API 会抽取音轨。",
        "en": "Same as legacy: MP4 only; the API extracts the audio track.",
    },
    "audio_upload": {"zh": "上传音频文件（可选）", "en": "Upload audio file (optional)"},
    "audio_path_optional": {
        "zh": "本地音频或视频路径（可选）",
        "en": "Local audio or video path (optional)",
    },
    "audio_path_help": {
        "zh": "服务器可读绝对路径；若与上传或 YouTube 同时存在，由后端按优先级解析。",
        "en": "Absolute path readable by the server; if combined with upload/YouTube, the backend resolves priority.",
    },
    "mic_optional": {"zh": "麦克风录音（可选）", "en": "Microphone recording (optional)"},
    "save_chunks": {
        "zh": "save_chunks：导出分片 wav + txt（长音频）",
        "en": "save_chunks: export chunk wav + txt pairs (long audio)",
    },
    "save_chunks_help": {
        "zh": "与旧版一致；单文件导出到 outputs 时间戳目录，结果末尾可附带导出路径。",
        "en": "Same as legacy; single-file exports go under outputs/ with a timestamp; result text may append the export path.",
    },
    "submit_task": {"zh": "提交任务", "en": "Submit task"},
    "refresh_status": {"zh": "立即刷新状态", "en": "Refresh status"},
    "cancel_task": {"zh": "取消任务", "en": "Cancel task"},
    "task_status": {"zh": "任务状态", "en": "Task status"},
    "caption_eta": {
        "zh": "剩余时间为根据已跑分片耗时的估计值，仅供参考。总耗时在排队或运行中由浏览器实时累加显示。",
        "en": "Remaining time is a heuristic from finished chunks, for reference only. Total elapsed ticks in real time in the browser while pending or running.",
    },
    "wall_total": {"zh": "总耗时", "en": "Total time"},
    "wall_total_running": {"zh": "总耗时（累计）", "en": "Total elapsed"},
    "task_result": {"zh": "任务结果", "en": "Task result"},
    "result_text_label": {"zh": "result_text", "en": "result_text"},
    "api_connected": {"zh": "API 已连接", "en": "API connected"},
    "api_failed": {"zh": "API 连接失败", "en": "API connection failed"},
    "no_task_cancel": {"zh": "当前没有可取消的任务。", "en": "No task to cancel."},
    "cancel_accepted": {"zh": "取消请求已受理。", "en": "Cancellation accepted."},
    "cancel_rejected": {"zh": "任务已结束，无法取消。", "en": "Task already finished; cannot cancel."},
    "youtube_invalid": {"zh": "YouTube URL 格式无效。", "en": "Invalid YouTube URL format."},
    "task_submitted": {"zh": "任务已提交，正在后台执行。", "en": "Task submitted; running in the background."},
    # progress_ring
    "ring_eta_done": {"zh": "即将完成", "en": "Almost done"},
    "ring_eta_sec": {"zh": "约 {n} 秒", "en": "~{n} s"},
    "ring_eta_min": {"zh": "约 {n:.1f} 分钟", "en": "~{n:.1f} min"},
    "ring_chunk": {"zh": "进度 {i}/{t} 段", "en": "Chunks {i}/{t}"},
    "ring_media": {"zh": "音频约 {s:.1f}s", "en": "Audio ~{s:.1f}s"},
    "unit_sec": {"zh": "秒", "en": "s"},
    "unit_min": {"zh": "分", "en": "m"},
    "unit_hour": {"zh": "小时", "en": "h"},
    "wall_fmt_submin": {"zh": "{m} 分 {sec:.1f} 秒", "en": "{m}m {sec:.1f}s"},
    "wall_fmt_hours": {"zh": "{h} 小时 {m} 分", "en": "{h}h {m}m"},
    "preset_expander_title": {"zh": "预设场景（一键填入指令）", "en": "Scenario presets (fill instruction)"},
    "preset_select_label": {"zh": "选择场景", "en": "Scenario"},
    "preset_placeholder": {"zh": "— 请选择 —", "en": "— Choose —"},
    "preset_apply_btn": {"zh": "应用到指令框", "en": "Apply to instruction"},
    "preset_pick_first": {"zh": "请先在列表中选择一个具体场景。", "en": "Please pick a scenario from the list."},
    "preset_applied": {"zh": "已写入任务指令（可继续手动修改）。", "en": "Instruction updated — you can still edit it."},
    "show_thinking": {"zh": "保留 Thinking 块", "en": "Keep Thinking blocks"},
    "show_thinking_help": {
        "zh": "开启后不在结果中移除 <think>…（需 Thinking 类权重才可能看到内容）。",
        "en": "If enabled, <think>… blocks are kept (Thinking weights only).",
    },
}


def tr(lang: str, key: str, **kwargs: object) -> str:
    """
    按语言取文案；缺键或缺语言时回退中文。

    :param lang: ``"zh"`` 或 ``"en"``。
    :param key: 消息键。
    :param kwargs: 用于 ``str.format`` 的占位符。
    :return: 本地化字符串。
    """
    row = _MESSAGES.get(key) or {"zh": key, "en": key}
    text = row.get(lang) or row.get("zh") or key
    if kwargs:
        return text.format(**kwargs)
    return text


def browser_tab_title() -> str:
    """浏览器标签双语文案（``set_page_config`` 仅能设一次，用固定双语串）。"""
    return "CubeStudio 语音处理器 | CubeStudio Audio"
