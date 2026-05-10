# 流程图资源（CubeStudio UI）

| 文件 | 说明 |
|------|------|
| `cubestudio_ui_flow.mmd` | Mermaid 源：Streamlit 工作台与 V2 任务 API 的对应关系。 |
| `cubestudio_ui_flow.svg` | 与主题色（青绿 + 蓝灰）一致的矢量图，供侧栏「界面与 API 流程图」展示。 |

## 使用 pretty-mermaid 换主题重渲

若已安装 [pretty-mermaid](https://github.com/streamlit/agent-skills/tree/main/developing-with-streamlit/skills/pretty-mermaid) 技能目录（含 `node_modules`），可在本机执行：

```bash
node /path/to/pretty-mermaid/scripts/render.mjs \
  --input "$(pwd)/cubestudio_ui_flow.mmd" \
  --output "$(pwd)/cubestudio_ui_flow.svg" \
  --format svg \
  --theme tokyo-night \
  --font "Inter" \
  --transparent
```

将 `tokyo-night` 换成 `github-light`、`dracula`、`nord` 等即可对比主题；`--transparent` 便于叠在深浅色侧栏上。
