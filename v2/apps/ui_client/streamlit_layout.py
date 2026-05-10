"""
Streamlit 商业风全局样式与轻量布局辅助。

目标：信息分区清晰、留白与层级统一；侧栏承载连接、布局、模型与解码参数，主区承担任务表单与运行状态。
浅色 / 深色与色板在 ``.streamlit/config.toml`` 的 ``[theme.light]``、``[theme.dark]`` 中维护；本模块仅保留布局壳层与 ``var(--…)`` 引用，与官方 Theming 一致。
滚动模型：根节点与 ``.stApp`` 锁定视口不滚动；侧栏内容区、主列、以及 ``st.container(height=…)`` 等分区各自纵向滚动。
主列在侧栏旁为 flex 子项时禁止 ``width:100%``，以免与侧栏抢宽被压成 0（右侧空白）。
"""

from __future__ import annotations

import html

import streamlit as st

from v2.apps.ui_client.i18n import tr


def inject_commercial_shell_css() -> None:
    """
    注入布局壳层样式（滚动、侧栏宽度、主列 flex、商业分区等）。

    颜色、圆角、字体由 ``.streamlit/config.toml`` 的 ``[theme.light]`` / ``[theme.dark]`` 提供；
    此处统一使用 Streamlit 注入的 ``var(--background-color)``、``var(--text-color)`` 等，与
    ``creating-streamlit-themes`` 推荐一致（避免在 CSS 中写死品牌色）。
    """
    _shell_theme = """
  .stApp,
  [data-testid="stAppViewContainer"] {
    background-color: var(--background-color) !important;
    color: var(--text-color) !important;
  }
  .stApp {
    overflow: hidden !important;
    overflow-x: hidden;
    height: 100dvh !important;
    max-height: 100dvh !important;
    min-height: 0 !important;
    color: var(--text-color);
  }
  header[data-testid="stHeader"] {
    background: var(--secondary-background-color) !important;
    border-bottom: 1px solid var(--border-color) !important;
    box-shadow: none !important;
  }
  header[data-testid="stHeader"] [data-testid="stToolbar"],
  header[data-testid="stHeader"] [data-testid="stToolbar"] > div {
    background: transparent !important;
  }
  [data-testid="stDecoration"] {
    background-image: none !important;
    background-color: var(--border-color) !important;
    opacity: 1 !important;
  }
  section[data-testid="stMain"] {
    background-color: var(--background-color) !important;
  }
  section[data-testid="stSidebar"] > div {
    background: var(--secondary-background-color) !important;
    border-right: 1px solid var(--border-color) !important;
    max-height: 100dvh !important;
    min-height: 0 !important;
    overflow: hidden !important;
  }
  section[data-testid="stSidebar"] {
    background: var(--secondary-background-color) !important;
  }
  div[data-testid="stExpander"] details {
    border: 1px solid var(--border-color) !important;
    border-radius: 10px !important;
    background: var(--secondary-background-color) !important;
  }
  .cs-kicker,
  .cs-title,
  .cs-tagline,
  .cs-sidebar-brand-title {
    color: var(--text-color) !important;
  }
  .cs-pill {
    color: var(--text-color) !important;
    border-color: var(--border-color) !important;
    background: var(--secondary-background-color) !important;
  }
"""

    _shell_common_head = """
  /* 禁止浏览器根节点滚动；应用壳占满一屏，滚动发生在侧栏 / 主区 / 固定高度容器内 */
  html, body {
    height: 100% !important;
    max-height: 100dvh !important;
    overflow: hidden !important;
    margin: 0;
  }
"""

    _shell_common_tail = """
  [data-testid="stAppViewContainer"] {
    /* 不覆盖 Streamlit 自带的 flex 结构；仅锁定视口高度与裁切，避免与内部 DOM 版本冲突导致主列为 0 宽 */
    overflow: hidden !important;
    overflow-x: hidden;
    height: 100dvh !important;
    max-height: 100dvh !important;
    min-height: 0 !important;
  }
  .main {
    overflow: visible !important;
  }
  /*
   * 主列：在横向 flex 行里须用 flex 吃剩余宽度；勿写 width:100%，否则与侧栏同级时基准宽度过大，
   * 经 flex-shrink 后易出现主区被压成 0 宽（右侧整块空白）。
   */
  section[data-testid="stMain"] {
    flex: 1 1 0% !important;
    min-width: 0 !important;
    min-height: 0 !important;
    overflow-x: hidden !important;
    overflow-y: auto !important;
  }
  /* 主区内最后一列（常为运行状态）：勿与左列强行等高限高，减少该列单独竖向滚动条 */
  section[data-testid="stMain"] [data-testid="column"]:last-child {
    max-height: none !important;
    overflow-y: visible !important;
  }
  /*
   * 主区内容竖向 flex：占满视口剩余高度，避免大段空白。
   * ``.cs-main-flex-spacer`` 仅提供与上方带边框卡片相近的竖向间距（不再 flex 撑满），避免「返回结果」与主工作台之间出现过大空白。
   */
  section[data-testid="stMain"] .main .block-container {
    display: flex !important;
    flex-direction: column !important;
    min-height: calc(100dvh - 4.5rem) !important;
    overflow: visible !important;
    box-sizing: border-box !important;
  }
  section[data-testid="stMain"] .main .block-container [data-testid="element-container"]:has(.cs-main-flex-spacer) {
    flex: 0 0 auto !important;
    min-height: 0 !important;
    align-self: stretch !important;
  }
  section[data-testid="stMain"] .cs-main-flex-spacer {
    display: block !important;
    flex: 0 0 auto !important;
    /* 与主区内各 bordered 区块之间的视觉间距大致同级（约 1rem 量级） */
    height: clamp(0.65rem, 1.2vh, 1rem) !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
  }
  .main .block-container,
  .block-container {
    /* 紧凑主区内边距，为表单 + 返回结果留出垂直空间 */
    padding-top: clamp(1.35rem, 2.2vh + 0.5rem, 2.35rem) !important;
    padding-bottom: 1rem !important;
    max-width: 100% !important;
    width: 100% !important;
    padding-left: clamp(0.75rem, 2vw, 2rem) !important;
    padding-right: clamp(0.75rem, 2vw, 2rem) !important;
  }
  section[data-testid="stSidebar"] {
    min-width: min(22rem, 100vw) !important;
    width: min(22rem, 92vw) !important;
    min-height: 0 !important;
    align-self: stretch !important;
    overflow: hidden !important;
  }
  /* 侧栏控件区：超出时在侧栏内滚动 */
  section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    width: 100% !important;
    min-width: 0 !important;
    min-height: 0 !important;
    max-height: 100% !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    box-sizing: border-box !important;
  }
  /* 侧栏品牌图：强制透明底（避免 Streamlit / BaseWeb 默认深色底） */
  section[data-testid="stSidebar"] [data-testid="stImage"],
  section[data-testid="stSidebar"] [data-testid="stImage"] figure,
  section[data-testid="stSidebar"] [data-testid="stImage"] button,
  section[data-testid="stSidebar"] [data-testid="stImage"] > div {
    background: transparent !important;
    background-color: transparent !important;
    box-shadow: none !important;
  }
  /* 侧栏顶部 Logo：水平居中（仅侧栏内首块 stImage，一般为品牌图） */
  section[data-testid="stSidebar"] [data-testid="stImage"] {
    border: none !important;
    border-radius: 0;
    padding: 0.15rem 0 0.45rem 0;
    margin: 0 auto 0.15rem auto;
    box-sizing: border-box;
    text-align: center !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    justify-content: center !important;
    width: 100% !important;
    max-width: 100% !important;
  }
  section[data-testid="stSidebar"] [data-testid="stImage"] figure,
  section[data-testid="stSidebar"] [data-testid="stImage"] > div {
    margin-left: auto !important;
    margin-right: auto !important;
  }
  section[data-testid="stSidebar"] [data-testid="stImage"] img {
    width: auto !important;
    max-width: 100%;
    margin: 0 auto !important;
    display: block;
    object-fit: contain;
    background: transparent !important;
    mix-blend-mode: normal;
    border-radius: 10px !important;
  }
  /* 侧栏完整产品名：略大于正文，避免占满窄侧栏 */
  section[data-testid="stSidebar"] .cs-sidebar-brand-title {
    font-size: clamp(1.02rem, 2.2vmin, 1.28rem) !important;
    font-weight: 700 !important;
    line-height: 1.28 !important;
    letter-spacing: -0.02em !important;
    text-align: center !important;
    margin: 0.15rem 0 0.55rem 0 !important;
    padding: 0 0.15rem !important;
    word-break: break-word !important;
    overflow-wrap: anywhere !important;
  }
  section[data-testid="stSidebar"] [data-baseweb="select"] > div {
    max-width: 100% !important;
  }
  section[data-testid="stSidebar"] [data-baseweb="select"] span {
    white-space: normal !important;
    word-break: break-word !important;
    overflow-wrap: anywhere !important;
    line-height: 1.35 !important;
  }
  /* 任务 ID 等等宽块自动换行 */
  .cs-mono-wrap {
    white-space: pre-wrap !important;
    word-break: break-all !important;
    overflow-wrap: anywhere !important;
  }
  .cs-kicker {
    color: var(--text-color);
    opacity: 0.72;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin: 0 0 0.35rem 0;
    line-height: 1.2;
  }
  .cs-title {
    font-size: clamp(1.28rem, 2.8vw, 1.48rem);
    font-weight: 700;
    color: var(--text-color);
    letter-spacing: -0.02em;
    /* 略增行高与上内边距，保证中文/拉丁大写上半笔画不被裁切 */
    margin: 0.2em 0 0.2rem 0;
    padding-top: 0.12em;
    line-height: 1.45;
    overflow: visible;
  }
  .cs-tagline {
    color: var(--text-color);
    opacity: 0.78;
    font-size: 0.9rem;
    margin: 0 0 0.45rem 0;
    line-height: 1.45;
  }
  .cs-pill {
    display: inline-block;
    padding: 0.28rem 0.75rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
    border: 1px solid var(--border-color, #e2e8f0);
    background: var(--secondary-background-color, #f1f5f9);
    color: var(--text-color);
    max-width: 100%;
    white-space: normal;
    word-break: break-word;
    line-height: 1.35;
  }
  .cs-pill-ok {
    border-color: rgba(34, 197, 94, 0.55) !important;
    background: rgba(34, 197, 94, 0.14) !important;
    color: var(--text-color) !important;
  }
  .cs-pill-bad {
    border-color: rgba(239, 68, 68, 0.55) !important;
    background: rgba(239, 68, 68, 0.12) !important;
    color: var(--text-color) !important;
  }
"""

    st.markdown(
        "<style>" + _shell_common_head + _shell_theme + _shell_common_tail + "</style>",
        unsafe_allow_html=True,
    )


def render_page_heading(*, lang: str, title_key: str, tagline_key: str) -> None:
    """主标题与一句话产品说明。"""
    st.markdown(f'<p class="cs-title">{html.escape(tr(lang, title_key))}</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="cs-tagline">{html.escape(tr(lang, tagline_key))}</p>', unsafe_allow_html=True)


def render_api_health_pill(client: object, *, lang: str) -> None:
    """
    右上角紧凑 API 状态（成功/失败用色块区分）。

    :param client: 带 ``health()`` 的 ``ApiClient``。
    """
    try:
        health = client.health()
        svc = html.escape(str(health.get("service", "v2")))
        tip = html.escape(tr(lang, "api_connected"))
        st.markdown(
            f'<p class="cs-pill cs-pill-ok" title="{tip}">API · {svc}</p>',
            unsafe_allow_html=True,
        )
    except RuntimeError as exc:
        msg = html.escape(str(exc)[:120])
        st.markdown(
            f'<p class="cs-pill cs-pill-bad" title="{msg}">{html.escape(tr(lang, "api_pill_fail"))}</p>',
            unsafe_allow_html=True,
        )


def section_kicker(text: str) -> None:
    """卡片内分区小标题（全大写样式由 CSS 控制）。"""
    st.markdown(f'<p class="cs-kicker">{html.escape(text)}</p>', unsafe_allow_html=True)


def bordered_section():
    """
    带边框的内容块；旧版 Streamlit 无 ``border`` 时退回普通 ``container``。
    """
    try:
        return st.container(border=True)
    except TypeError:
        return st.container()
