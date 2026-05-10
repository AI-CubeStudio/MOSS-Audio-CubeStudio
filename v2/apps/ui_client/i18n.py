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
    # 主区大标题（完整产品名见侧栏 ``sidebar_brand_title``）
    "app_title": {
        "zh": "语音识别",
        "en": "Speech recognition",
    },
    "sidebar_brand_title": {
        "zh": "CubeStudio 语音处理器",
        "en": "CubeStudio Audio Processor",
    },
    "app_caption": {
        "zh": "任务化音频理解：媒体优先级与旧版一致 — YouTube > 本地上传或路径的 MP4 视频 > 音频。",
        "en": "Task-based audio understanding. Media priority matches the legacy app: YouTube > local/path MP4 video > audio.",
    },
    "app_tagline": {
        "zh": "YouTube / 音视频 / 路径 → 异步任务 · 导出 SRT / VTT",
        "en": "YouTube, uploads, or paths → async jobs · export SRT / VTT",
    },
    "sidebar_brand_sub": {
        "zh": "侧栏：连接、布局、模型与解码 · 主区：任务与状态",
        "en": "Sidebar: connection, layout, model & decoding · Main: workbench & status",
    },
    "ui_workflow_diagram_title": {
        "zh": "界面与 API 流程图",
        "en": "UI & API workflow",
    },
    "ui_workflow_diagram_help": {
        "zh": "与 ``cubestudio_ui_flow.mmd`` 同源；可用 pretty-mermaid 换主题后重渲 SVG（见本目录 README）。",
        "en": "Same source as ``cubestudio_ui_flow.mmd``; re-render the SVG with pretty-mermaid themes (see README in this folder).",
    },
    "sidebar_layout": {"zh": "主区布局", "en": "Main layout"},
    "ui_main_width_label": {
        "zh": "主工作区宽度（%）",
        "en": "Main work area width (%)",
    },
    "ui_main_width_help": {
        "zh": "相对整行主内容区的占比；越大左侧表单越宽、右侧状态列越窄。可按屏幕与习惯微调。",
        "en": "Share of the main row for the left workbench; higher = wider form, narrower status column.",
    },
    "ui_right_scroll_px_label": {
        "zh": "主区双列视口高度（像素）",
        "en": "Main two-column viewport height (px)",
    },
    "ui_right_scroll_px_help": {
        "zh": "左列（任务表单）固定视口高度，超出时在左列内滚动。调大时底部「返回结果」文本框也会略增高；若主区右侧出现整列竖条，请适当调小本值。",
        "en": "Fixed-height left workbench; overflow scrolls inside the column. Raising this also grows the “Returned output” text area slightly; if a full-height scrollbar appears on the main pane, lower this value.",
    },
    "monitor_idle_hint": {
        "zh": "尚无进行中的任务：填写左侧指令与媒体后提交即可；状态与导出将出现在此处。",
        "en": "No active task yet — submit from the left; status and export will appear here.",
    },
    "section_instruction": {"zh": "任务指令", "en": "Instruction"},
    "section_media": {"zh": "媒体来源", "en": "Media sources"},
    "section_decode": {"zh": "解码与后处理", "en": "Decoding & post-process"},
    "section_decode_hint": {
        "zh": "展开后设置采样、长度、重复惩罚等；日常使用可保持默认折叠。",
        "en": "Sampling, length, repetition penalty, etc. Keep collapsed for defaults.",
    },
    "section_actions": {"zh": "提交与轮询", "en": "Submit & refresh"},
    "section_monitor": {"zh": "运行状态", "en": "Run status"},
    "field_task_id": {"zh": "任务 ID", "en": "Task ID"},
    "field_task_status": {"zh": "状态", "en": "Status"},
    "section_result": {"zh": "输出结果", "en": "Output"},
    "api_pill_fail": {"zh": "API 不可用", "en": "API unavailable"},
    "lang_label": {"zh": "界面语言", "en": "Language"},
    "sidebar_connection": {"zh": "连接配置", "en": "Connection"},
    "api_base_url": {"zh": "API 根地址", "en": "API base URL"},
    "poll_interval": {"zh": "轮询间隔（秒）", "en": "Poll interval (s)"},
    "poll_interval_help": {
        "zh": "任务提交后轮询任务状态的间隔；成功后可适当增大以降低请求频率。",
        "en": "How often to poll task status after submit; you can increase it once stable.",
    },
    "sidebar_generation": {"zh": "生成参数", "en": "Generation"},
    "v2_decoding_stochastic_label": {
        "zh": "随机采样生成",
        "en": "Stochastic decoding",
    },
    "v2_decoding_stochastic_help": {
        "zh": "勾选：按温度等进行随机采样，表达更灵活，但易出现幻觉或复读。不勾选：解码更确定，输出更稳、更可复现，适合带时间戳的实录与字幕。",
        "en": "On: sample with temperature/top-p — more variety, higher hallucination/repetition risk. Off: near-deterministic decoding — stabler, repeatable; better for timestamped transcripts and subtitles.",
    },
    "v2_max_new_tokens_label": {"zh": "最大生成长度（max_new_tokens）", "en": "Max new tokens"},
    "v2_max_new_tokens_help": {
        "zh": "单次生成最多新增的 token 数上限。**建议**：实录/字幕 1536–2048；短答 512–1024；过长易拖慢且增加尾部失控风险。",
        "en": "Cap on new tokens per generation. **Suggested**: transcripts/subtitles 1536–2048; short answers 512–1024; very high values slow decoding and raise tail-degeneration risk.",
    },
    "v2_collapse_asr_label": {"zh": "折叠 ASR 机械复读（事后）", "en": "Collapse ASR stutter (post-process)"},
    "v2_collapse_asr_help": {
        "zh": "开启后合并结果会折叠：句内逗号近重复、英文 slash 尾、**密集时间戳周期复读**等。**建议**：转写任务保持开启；需保留模型原文做调试时可关。",
        "en": "Post-process merged text: comma stutter, English slash tails, **dense timestamp loops**, etc. **Suggested**: on for transcription; off only when you need raw model output.",
    },
    "v2_temperature_label": {"zh": "温度（temperature）", "en": "Temperature"},
    "v2_temperature_help": {
        "zh": "仅在「随机采样生成」开启时生效。越高输出越随机。**建议**：采样转写 0.5–0.9；创意描述可 1.0 左右。",
        "en": "Only used when stochastic decoding is on. Higher = more random. **Suggested**: sampled transcription 0.5–0.9; creative tasks ~1.0.",
    },
    "v2_top_p_label": {"zh": "Top-P（nucleus）", "en": "Top-p (nucleus)"},
    "v2_top_p_help": {
        "zh": "仅在随机采样时生效；从概率质量核中抽样。**建议**：转写 0.9–1.0；需收窄多样性时可略降。",
        "en": "Nucleus sampling when stochastic decoding is on. **Suggested**: transcription 0.9–1.0; lower slightly to narrow diversity.",
    },
    "v2_top_k_label": {"zh": "Top-K", "en": "Top-k"},
    "v2_top_k_help": {
        "zh": "仅在随机采样时生效；每步只从概率最高的 K 个 token 中采样。**建议**：40–60 常用默认 50。",
        "en": "Used with stochastic decoding: sample from top-k logits. **Suggested**: 40–60; default 50 is fine.",
    },
    "v2_repetition_penalty_label": {"zh": "重复惩罚（生成期）", "en": "Repetition penalty (generation)"},
    "v2_repetition_penalty_help": {
        "zh": "大于 1.0 时传给模型 **repetition_penalty**，在解码过程中压低近期已出现 token，**提前**减轻机械复读；为 **1.0** 时不传该参数，服务端仍可读环境变量 **MOSS_AUDIO_REPETITION_PENALTY**。**建议**：实录先试 **1.08–1.12**；过大可能伤合理重复（口号、枚举）。上限 1.5。",
        "en": "If **> 1.0**, passed as HF **repetition_penalty** to reduce loops during decoding. At **1.0**, the field is omitted so **MOSS_AUDIO_REPETITION_PENALTY** can still apply server-side. **Try** 1.08–1.12 for transcripts; too high may hurt intentional repetition. Max 1.5.",
    },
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
    "video_upload_note": {
        "zh": "此处仅支持 **.mp4**（与旧版一致，API 会抽取音轨）。m4a / AAC / MP3 请用下方「上传音频」。",
        "en": "**.mp4** only (legacy behavior; API extracts audio). Use **Upload audio** below for m4a/AAC/MP3.",
    },
    "video_slot_non_mp4_hint": {
        "zh": "当前文件不是 .mp4，无法作为视频抽音提交。请点右侧 ✕ 移除后，改用下方「上传音频」，或换为 .mp4。",
        "en": "Not a .mp4 file; cannot submit as video. Remove it (✕), then use **Upload audio** below or pick a .mp4.",
    },
    "video_submit_mp4_only": {
        "zh": "视频上传仅接受 .mp4；请移除当前文件后改用「上传音频」，或更换为 MP4。",
        "en": "Video upload accepts .mp4 only; remove the file and use **Upload audio**, or pick an MP4.",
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
    # 主区下方结果块标题（与左侧主列同宽展示）
    "result_heading": {"zh": "返回结果", "en": "Returned output"},
    "result_text_label": {"zh": "result_text", "en": "result_text"},
    "export_section": {"zh": "导出结果文件", "en": "Export result files"},
    "export_format_label": {"zh": "导出格式", "en": "Export format"},
    "export_btn": {"zh": "导出到服务器", "en": "Export to server"},
    "export_ok": {"zh": "已导出：", "en": "Exported:"},
    "export_fail": {"zh": "导出失败：", "en": "Export failed:"},
    "export_download": {"zh": "下载该文件", "en": "Download file"},
    "export_only_succeeded": {"zh": "仅任务成功后可导出（SRT/VTT 需可解析时间戳）。", "en": "Export after success only (SRT/VTT need parseable timestamps)."},
    "export_bilingual": {"zh": "双语字幕（原文 + 机译第二行）", "en": "Bilingual subtitles (source + machine-translated line)"},
    "export_bilingual_help": {
        "zh": "勾选后服务端按 cue **逐条**纯文本机译第二行（不合并、不改时间轴）；自动从全文抽**拉丁专名表**统一拼写；cue 很多时会**分批**请求。耗时更长，输出 *.bilingual.srt / *.bilingual.vtt。",
        "en": "Runs text-only translation **per cue** (no merge, timestamps unchanged), with an auto **Latin glossary** and **batched** requests when there are many cues. Slower; outputs *.bilingual.srt / *.bilingual.vtt.",
    },
    "export_translate_to": {"zh": "第二行译文语言", "en": "Second-line translation language"},
    "export_lang_en": {"zh": "英文", "en": "English"},
    "export_lang_zh": {"zh": "简体中文", "en": "Chinese (Simplified)"},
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
    "preset_expander_title": {"zh": "场景模板（一键填入）", "en": "Scene presets (fill in)"},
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
