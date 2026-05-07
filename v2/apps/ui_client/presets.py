"""
Streamlit 预设场景：中英双语指令模板，便于一键填入任务框。

说明：模型能力由权重与指令共同决定；时间戳等效果依赖 ``enable_time_marker`` 与具体指令表述。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class ScenarioPreset:
    """
    单条预设场景定义。

    :param preset_id: 稳定标识，用于 ``selectbox`` 返回值。
    :param label_zh: 中文短标题。
    :param label_en: 英文短标题。
    :param hint_zh: 中文说明（可选展示）。
    :param hint_en: 英文说明。
    :param prompt_zh: 填入任务框的中文指令。
    :param prompt_en: 填入任务框的英文指令。
    :param suggested_max_tokens: 建议 ``max_new_tokens``；``None`` 表示不覆盖侧栏滑条。
    """

    preset_id: str
    label_zh: str
    label_en: str
    hint_zh: str
    hint_en: str
    prompt_zh: str
    prompt_en: str
    suggested_max_tokens: int | None = None


PRESETS: Final[tuple[ScenarioPreset, ...]] = (
    ScenarioPreset(
        preset_id="describe",
        label_zh="通用 · 描述音频",
        label_en="General · Describe audio",
        hint_zh="适合快速了解内容、风格与场景。",
        hint_en="Quick overview of content, style, and context.",
        prompt_zh="请用结构化段落描述这段音频：主要内容、说话人/音乐/环境声类型、整体氛围与关键信息。",
        prompt_en="Describe this audio in structured paragraphs: main content, speech/music/environment types, atmosphere, and key takeaways.",
    ),
    ScenarioPreset(
        preset_id="timestamp_transcribe",
        label_zh="时间戳转写",
        label_en="Timestamped transcription",
        hint_zh="请使用 Thinking 或 Instruct 权重；可勾选「保留 Thinking」查看中间推理。输出尽量带 [mm:ss] 或句级时间。",
        hint_en="Use Thinking/Instruct weights; enable “Show Thinking” if needed. Ask for [mm:ss] or sentence-level timestamps.",
        prompt_zh="请对音频做带时间戳的转写：按时间顺序输出，每一句或每一段话前标注大致开始时间（格式 [mm:ss]），保留重要语气词与停顿说明。若有多种说话人请标注「说话人A/B」。",
        prompt_en="Transcribe with timestamps: chronological lines, each line or segment prefixed with approximate start time as [mm:ss]. Note fillers/pauses if relevant. If multiple speakers, label Speaker A/B.",
        suggested_max_tokens=2048,
    ),
    ScenarioPreset(
        preset_id="meeting_summary",
        label_zh="会议摘要",
        label_en="Meeting summary",
        hint_zh="提炼决议、待办、负责人与时间线。",
        hint_en="Extract decisions, action items, owners, and timeline.",
        prompt_zh="假设这是一段会议或讨论录音。请输出：① 一句话摘要；② 按时间顺序的关键论点；③ 明确列出的行动项（谁/做什么/何时）；④ 待跟进问题。使用中文项目符号。",
        prompt_en="Treat as meeting/discussion audio. Output: (1) one-sentence summary; (2) key points in time order; (3) action items (who/what/when); (4) open questions. Use bullet lists.",
        suggested_max_tokens=2048,
    ),
    ScenarioPreset(
        preset_id="music_analysis",
        label_zh="音乐分析",
        label_en="Music analysis",
        hint_zh="风格、情绪、配器、节拍与显著乐句。",
        hint_en="Style, mood, instrumentation, tempo, salient phrases.",
        prompt_zh="请从音乐角度分析这段音频：曲风流派、情绪走向、主要乐器与人声特点、节拍速度感知、是否有副歌/重复段，并简要总结适合的使用场景（如 BGM、现场演出等）。",
        prompt_en="Analyze as music: genre/style, emotional arc, main instruments and vocals, perceived tempo, chorus/repetition, and suitable use cases (e.g. BGM, live).",
        suggested_max_tokens=1536,
    ),
    ScenarioPreset(
        preset_id="podcast_chapters",
        label_zh="播客 / 长内容分章",
        label_en="Podcast / chapter outline",
        hint_zh="适合访谈、播客、课程录音。",
        hint_en="Good for interviews, podcasts, lectures.",
        prompt_zh="请将音频内容整理为「章节大纲」：为每个大话题起一个小标题，下面用 2–4 条要点概括；最后给一段 100 字以内的总述。",
        prompt_en="Produce a chapter-style outline: small title per major topic with 2–4 bullets; end with a ≤100-word overall recap.",
        suggested_max_tokens=2048,
    ),
    ScenarioPreset(
        preset_id="env_sound_events",
        label_zh="环境声与事件",
        label_en="Environmental sounds & events",
        hint_zh="非语音为主时的场景还原。",
        hint_en="When non-speech dominates.",
        prompt_zh="请列出音频中可辨别的环境声与声学事件（如门铃、车流、风雨、键盘、脚步声等），并推断可能发生的场景与时间段氛围。若无明确事件请说明不确定之处。",
        prompt_en="List identifiable environmental sounds and acoustic events; infer likely scene and atmosphere. State uncertainty where needed.",
    ),
    ScenarioPreset(
        preset_id="speaker_emotion",
        label_zh="说话人与情绪",
        label_en="Speaker & emotion",
        hint_zh="多说话人时尽量区分。",
        hint_en="Separate speakers when possible.",
        prompt_zh="请分析语音中的说话人数量与角色（如主持人/嘉宾）、各自语气与情绪（平静/激动/犹豫等），并指出最能体现情绪变化的片段描述。",
        prompt_en="Estimate speaker count and roles, tone/emotion per speaker, and moments where emotion shifts most clearly.",
    ),
    ScenarioPreset(
        preset_id="audio_qa",
        label_zh="音频问答（开放式）",
        label_en="Open-ended audio QA",
        hint_zh="提交前请在指令末尾自行补充具体问题。",
        hint_en="Append your specific question before submit.",
        prompt_zh="请仅依据音频内容回答用户问题（不要编造音频中不存在的信息）。用户问题是：",
        prompt_en="Answer strictly based on the audio; do not invent content not present. User question: ",
    ),
    ScenarioPreset(
        preset_id="scene_atmosphere",
        label_zh="场景与氛围",
        label_en="Scene & atmosphere",
        hint_zh="综合语音与背景声推断场景。",
        hint_en="Infer setting from speech + background.",
        prompt_zh="请推断录音所在的大致场景类型（室内/室外、公共场所/家庭、交通工具等）、背景噪声所暗示的环境，并用 3–5 个形容词概括整体氛围。",
        prompt_en="Infer likely setting (indoor/outdoor, public/home, vehicle, etc.), what background noise suggests, and summarize atmosphere with 3–5 adjectives.",
    ),
    ScenarioPreset(
        preset_id="lyrics_theme",
        label_zh="歌词 / 歌曲主题",
        label_en="Lyrics / song theme",
        hint_zh="若为人声歌曲可概括主题与意象。",
        hint_en="For vocal music, summarize theme and imagery.",
        prompt_zh="若音频为歌曲或带歌词演唱，请概括主题、情感与关键意象（不必逐字听写），并说明曲风听感；若不像歌曲请如实说明。",
        prompt_en="If vocal music, summarize theme, emotion, key imagery (verbatim lyrics optional); describe perceived genre. If not song-like, say so.",
    ),
    ScenarioPreset(
        preset_id="keywords_terms",
        label_zh="关键词与术语",
        label_en="Keywords & terminology",
        hint_zh="适合课程、技术分享。",
        hint_en="Good for lectures and tech talks.",
        prompt_zh="请提取音频中的专业术语、产品名、数字与日期（如有），每项给出一句话解释或上下文；最后列出 10 个以内关键词。",
        prompt_en="Extract jargon, product names, numbers/dates with one-line context; end with ≤10 keywords.",
    ),
    ScenarioPreset(
        preset_id="timeline_bullets",
        label_zh="时间线要点",
        label_en="Timeline bullets",
        hint_zh="按时间顺序罗列关键节点。",
        hint_en="Key moments in order.",
        prompt_zh="请按时间顺序用项目符号列出音频中的关键事件或话题转折，每条尽量带大致时间或先后顺序说明。",
        prompt_en="Bullet key events or topic shifts in chronological order; include rough timing/order when possible.",
    ),
    ScenarioPreset(
        preset_id="kid_friendly",
        label_zh="儿童友好摘要",
        label_en="Kid-friendly summary",
        hint_zh="简短、正面、避免惊悚细节。",
        hint_en="Short, positive, avoid scary detail.",
        prompt_zh="请用 8–12 岁儿童能听懂的中文写一段简短摘要：说明音频里大致讲了什么，避免恐怖或不适细节；若有困难词汇请替换为简单说法。",
        prompt_en="Summarize in simple language suitable for ages 8–12; avoid scary or inappropriate detail; simplify hard words.",
    ),
    ScenarioPreset(
        preset_id="translate_zh_to_en",
        label_zh="转写并译为英文",
        label_en="Transcribe & translate to English",
        hint_zh="先理解再翻译，可保留原语片段对照。",
        hint_en="Understand then translate; optional source snippets.",
        prompt_zh="请先理解音频中的口语内容，输出：① 中文要点摘要；② 对应的英文翻译段落（口语化自然英文）。如有专名请保留英文或音译并注释。",
        prompt_en="Output: (1) Chinese bullet summary of spoken content; (2) natural English translation. Keep proper names in English or annotate transliteration.",
        suggested_max_tokens=2048,
    ),
    ScenarioPreset(
        preset_id="safety_moderation",
        label_zh="风险与敏感内容提示",
        label_en="Risk & sensitive content check",
        hint_zh="用于审核类场景，结论仅供参考。",
        hint_en="For review workflows; advisory only.",
        prompt_zh="请从内容安全与合规角度扫描音频：是否含辱骂、歧视、暴力威胁、隐私泄露（人名电话地址）等；若有请引用大致语境并给出「建议人工复核」标记；若无则说明「未检出明显风险」。",
        prompt_en="Scan for abuse, discrimination, threats, PII leaks; cite rough context if found and flag for human review; otherwise state no obvious risk.",
    ),
)


def preset_by_id(preset_id: str) -> ScenarioPreset | None:
    """按 ``preset_id`` 查找预设；不存在则返回 ``None``。"""
    for p in PRESETS:
        if p.preset_id == preset_id:
            return p
    return None


def preset_label(p: ScenarioPreset, lang: str) -> str:
    """本地化短标题。"""
    return p.label_zh if lang == "zh" else p.label_en


def preset_hint(p: ScenarioPreset, lang: str) -> str:
    """本地化说明。"""
    return p.hint_zh if lang == "zh" else p.hint_en


def preset_prompt(p: ScenarioPreset, lang: str) -> str:
    """本地化填入任务框的指令正文。"""
    return p.prompt_zh if lang == "zh" else p.prompt_en
