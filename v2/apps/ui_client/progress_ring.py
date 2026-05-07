"""
Streamlit 环形进度展示（确定性进度 + 排队/早期不确定旋转环）。

使用 ``st.components.v1.html`` 注入独立 SVG；旋转不确定态使用 SVG ``animateTransform``，
避免与 ``transform="rotate(-90 …)"`` 叠在同一节点上导致错位。

总耗时文案放在 Streamlit 原生组件中展示，避免 iframe 固定高度裁切底部。
"""

from __future__ import annotations

import json
import math

import streamlit.components.v1 as components

from v2.apps.ui_client.i18n import tr


def format_wall_duration(seconds: float, lang: str = "zh") -> str:
    """
    墙钟秒数格式化为简短本地化字符串（小数值保留两位小数，避免长时间显示 ``0.0``）。

    :param seconds: 非负秒数。
    :param lang: ``"zh"`` 或 ``"en"``。
    :return: 人类可读字符串。
    """
    s = max(0.0, float(seconds))
    if s < 60:
        return f"{s:.2f} {tr(lang, 'unit_sec')}"
    minutes = int(s // 60)
    sec = s % 60
    if minutes < 60:
        return tr(lang, "wall_fmt_submin", m=minutes, sec=sec)
    hours = minutes // 60
    minutes %= 60
    return tr(lang, "wall_fmt_hours", h=hours, m=minutes)


def _fmt_eta(seconds: float | None, lang: str) -> str:
    if seconds is None:
        return ""
    if seconds <= 0:
        return tr(lang, "ring_eta_done")
    if seconds < 60:
        return tr(lang, "ring_eta_sec", n=int(round(seconds)))
    return tr(lang, "ring_eta_min", n=seconds / 60.0)


def build_progress_ring_html(
    *,
    progress: float | None,
    status: str,
    stage: str | None,
    eta_seconds: float | None,
    chunk_index: int | None,
    chunk_total: int | None,
    media_duration_seconds: float | None,
    lang: str = "zh",
) -> str:
    """
    生成环形进度条 HTML（含内联样式与 SVG，不含总耗时行）。

    :param progress: ``0~1``；``None`` 或与 ``pending`` 状态组合时显示旋转不确定环。
    :param status: 任务状态字符串。
    :param stage: 阶段文案。
    :param eta_seconds: 预估剩余秒数。
    :param chunk_index: 已完成分片（1-based），可选。
    :param chunk_total: 分片总数，可选。
    :param media_duration_seconds: 媒体总时长，可选。
    :return: 可嵌入 ``components.html`` 的 HTML 片段。
    """
    indeterminate = status == "pending" or (status == "running" and progress is None)
    p = 0.0 if progress is None else max(0.0, min(1.0, float(progress)))
    if status == "succeeded":
        p = 1.0
    if status in {"failed", "cancelled"}:
        indeterminate = False
        p = max(p, 0.0)

    r = 38.0
    cx, cy = 50.0, 50.0
    circ = 2.0 * math.pi * r
    dash_offset = circ * (1.0 - p)

    stroke_main = "#6366f1" if status not in {"failed", "cancelled"} else "#94a3b8"
    if status == "succeeded":
        stroke_main = "#22c55e"

    if indeterminate:
        arc_len = circ * 0.24
        gap_len = circ - arc_len
        foreground_svg = f"""
    <g>
      <animateTransform
        attributeName="transform"
        type="rotate"
        from="0 {cx} {cy}"
        to="360 {cx} {cy}"
        dur="1.12s"
        repeatCount="indefinite"
      />
      <g transform="rotate(-90 {cx} {cy})">
        <circle
          cx="{cx}" cy="{cy}" r="{r}"
          fill="none"
          stroke="{stroke_main}"
          stroke-width="8"
          stroke-linecap="round"
          stroke-dasharray="{arc_len:.2f} {gap_len:.2f}"
          stroke-dashoffset="0"
        />
      </g>
    </g>"""
    else:
        foreground_svg = f"""
    <g transform="rotate(-90 {cx} {cy})">
      <circle
        cx="{cx}" cy="{cy}" r="{r}"
        fill="none"
        stroke="{stroke_main}"
        stroke-width="8"
        stroke-linecap="round"
        stroke-dasharray="{circ:.2f}"
        stroke-dashoffset="{dash_offset:.2f}"
      />
    </g>"""

    chunk_line = ""
    if chunk_total is not None and chunk_index is not None and chunk_index > 0:
        chunk_line = (
            f"<div class='sub'>{tr(lang, 'ring_chunk', i=int(chunk_index), t=int(chunk_total))}</div>"
        )
    media_line = ""
    if media_duration_seconds is not None and media_duration_seconds > 0:
        media_line = (
            f"<div class='sub'>{tr(lang, 'ring_media', s=float(media_duration_seconds))}</div>"
        )

    eta_line = _fmt_eta(eta_seconds, lang)
    eta_html = f"<div class='eta'>{eta_line}</div>" if eta_line else "<div class='eta'></div>"

    pct = int(round(p * 100)) if not indeterminate else None
    pct_html = f"<div class='pct'>{pct}%</div>" if pct is not None else "<div class='pct'>…</div>"

    stage_safe = (stage or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    return f"""
<div class="moss-ring-wrap">
  <style>
    .moss-ring-wrap {{
      font-family: system-ui, -apple-system, sans-serif;
      text-align: center;
      color: #334155;
      padding: 8px 6px 6px 6px;
      background: linear-gradient(160deg, #f8fafc 0%, #eef2ff 100%);
      border-radius: 16px;
      border: 1px solid #e2e8f0;
    }}
    .moss-ring-wrap .pct {{
      font-size: 17px;
      font-weight: 700;
      color: #0f172a;
      margin-top: 4px;
    }}
    .moss-ring-wrap .stage {{
      font-size: 13px;
      color: #475569;
      margin-top: 4px;
      line-height: 1.35;
      min-height: 1.4em;
    }}
    .moss-ring-wrap .sub {{
      font-size: 11px;
      color: #64748b;
      margin-top: 2px;
    }}
    .moss-ring-wrap .eta {{
      font-size: 12px;
      color: #4f46e5;
      margin-top: 2px;
      min-height: 1em;
      font-weight: 600;
    }}
  </style>
  <svg width="140" height="132" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#cbd5e1" stroke-width="8" />
    {foreground_svg}
  </svg>
  {pct_html}
  <div class="stage">{stage_safe or status}</div>
  {chunk_line}
  {media_line}
  {eta_html}
</div>
"""


def render_task_progress_ring(
    *,
    progress: float | None,
    status: str,
    stage: str | None,
    eta_seconds: float | None,
    chunk_index: int | None,
    chunk_total: int | None,
    media_duration_seconds: float | None,
    lang: str = "zh",
) -> None:
    """
    在 Streamlit 当前位置渲染环形进度组件（不含总耗时，请在外层用原生组件展示）。

    :param progress: 任务进度 ``0~1``，未知为 ``None``。
    :param status: ``pending`` / ``running`` / ``succeeded`` 等。
    :param stage: 阶段说明。
    :param eta_seconds: 预估剩余秒数。
    :param chunk_index: 已完成分片序号。
    :param chunk_total: 分片总数。
    :param media_duration_seconds: 媒体时长。
    :param lang: 界面语言 ``zh`` / ``en``。
    """
    html = build_progress_ring_html(
        progress=progress,
        status=status,
        stage=stage,
        eta_seconds=eta_seconds,
        chunk_index=chunk_index,
        chunk_total=chunk_total,
        media_duration_seconds=media_duration_seconds,
        lang=lang,
    )
    components.html(html, height=248, scrolling=True)


def render_live_elapsed_wall_seconds(
    *,
    initial_elapsed_seconds: float,
    label: str,
    lang: str = "zh",
) -> None:
    """
    在浏览器内对总耗时做实时递增显示（约 100ms 刷新），不依赖 Streamlit 整页轮询间隔。

    以 ``initial_elapsed_seconds`` 为基线（通常取 ``max(API 墙钟, 本机提交时刻)``），
    用 ``performance.now()`` 累加本地经过时间，避免两次轮询之间数字冻结。

    :param initial_elapsed_seconds: 组件挂载时刻已知的累计秒数（非负）。
    :param label: 前缀文案（已由调用方按语言传入）。
    :param lang: ``zh`` / ``en``，用于数字与单位格式。
    """
    base = max(0.0, float(initial_elapsed_seconds))
    label_json = json.dumps(label, ensure_ascii=False)
    sep = ": " if lang == "en" else "："
    sep_json = json.dumps(sep, ensure_ascii=False)
    lang_json = json.dumps(lang, ensure_ascii=False)
    html_page = f"""
<div id="moss-live-wall-root" style="font-family:system-ui,-apple-system,sans-serif;text-align:center;
     font-size:15px;font-weight:700;color:#0f172a;padding:2px 0 10px 0;line-height:1.4;">
  <span id="moss-live-wall-text"></span>
</div>
<script>
(function() {{
  const label = {label_json};
  const sep = {sep_json};
  const lang = {lang_json};
  const e0 = {json.dumps(base)};
  const el = document.getElementById('moss-live-wall-text');
  if (!el) return;
  function fmt(s) {{
    s = Math.max(0, s);
    if (lang === 'en') {{
      if (s < 60) return s.toFixed(2) + ' s';
      const m = Math.floor(s / 60);
      const sec = s % 60;
      if (m < 60) return m + 'm ' + sec.toFixed(1) + 's';
      const h = Math.floor(m / 60);
      const mm = m % 60;
      return h + 'h ' + mm + 'm';
    }}
    if (s < 60) return s.toFixed(2) + ' 秒';
    const m = Math.floor(s / 60);
    const sec = s % 60;
    if (m < 60) return m + ' 分 ' + sec.toFixed(1) + ' 秒';
    const h = Math.floor(m / 60);
    const mm = m % 60;
    return h + ' 小时 ' + mm + ' 分';
  }}
  const t0 = performance.now();
  function tick() {{
    const sec = e0 + (performance.now() - t0) / 1000;
    el.textContent = label + sep + fmt(sec);
  }}
  tick();
  setInterval(tick, 100);
}})();
</script>
"""
    components.html(html_page, height=56, scrolling=False)
