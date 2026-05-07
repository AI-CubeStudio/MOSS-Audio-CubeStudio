# MOSS-Audio CubeStudio V2

V2 为本仓库的工程化层：**FastAPI** + **Streamlit**，任务化推理与媒体预处理。底层推理依赖根目录 **`src/`** 中的 MOSS-Audio 封装。

## 核心能力

- 任务：提交、查询、取消、重试；可选 Redis 队列。
- 推理：同步 `/inference/sync` 与异步 `/tasks`；长音频 ffmpeg 分片与结果合并。
- 媒体：YouTube、MP4 抽音、多格式音频；优先级与旧版行为对齐。
- 可观测：日志、指标；导出 JSON / TXT / CSV / SRT / VTT。

## 快速启动

1. 安装依赖（含 `fastapi`、`uvicorn`、模型与 `torch` 等）。
2. 可选环境变量：`MOSS_AUDIO_MODEL_ID`、`MOSS_AUDIO_DEVICE`、`V2_QUEUE_BACKEND`、`V2_REDIS_URL`。
3. 启动 API：

```bash
python -m v2.apps.api.main
```

4. 启动 Streamlit：

```bash
streamlit run v2/apps/streamlit_app.py
```

或使用 `bash v2/scripts/run_ui.sh`。

## 文档索引

详见 **`docs/README.md`**，主要包括：

- **`docs/AUDIO_PIPELINE.md`** — 音频处理与 API 调用链  
- **`docs/IMPLEMENTATION_PLAN.md`** — 架构与路线图  
- **`docs/UI_PLAN.md`** — UI 与 API 分工  

根目录 **`README.md`** / **`README_zh.md`** 为项目总览与克隆说明。

## 目录约定

| 目录 | 职责 |
|------|------|
| `apps/` | HTTP 入口、路由，薄层。 |
| `core/` | 领域模型、服务、请求响应协议。 |
| `infra/` | 模型运行时、媒体、队列、可观测性。 |
| `configs/` | 环境与模型档位模板。 |
| `docs/` | 设计与管线说明。 |

训练与独立脚本仍在仓库根目录 **`finetune/`**、**`train-acestep.py`** 等，与 V2 服务可分开部署。
