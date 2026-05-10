# MOSS-Audio CubeStudio

**CubeStudio** 是本仓库中的应用层：**V2 FastAPI** + **Streamlit**，围绕开源 **MOSS-Audio** 音频理解模型；推理封装在根目录 **`src/`**，与上游 MOSS-Audio 技术栈一致。

<p align="center">
  <a href="./README.md">English</a> · <a href="./README_zh.md">简体中文</a>
</p>

<p align="center">
  <a href="https://huggingface.co/collections/OpenMOSS-Team/moss-audio"><img src="https://img.shields.io/badge/HuggingFace-模型-orange?logo=huggingface" alt="HuggingFace"></a>
  <a href="https://modelscope.cn/collections/openmoss/MOSS-Audio"><img src="https://img.shields.io/badge/ModelScope-模型-624AFF" alt="ModelScope"></a>
</p>

---

## 截图

<p align="center">
  <img src="./assets/cubestudio/streamlit-overview-e.png" alt="CubeStudio Streamlit 界面" width="92%" />
</p>

截图文件为 `assets/cubestudio/streamlit-overview-e.png`；命名说明见 **`assets/cubestudio/SCREENSHOTS.txt`**。

---

## 当前能力

| 模块 | 说明 |
|------|------|
| **界面** | Streamlit **CubeStudio**，**中文 / English**；任务提交、轮询、取消、与 API 进度联动。 |
| **API** | `GET /health`；`POST /inference/sync`；`POST /tasks` 与查询、取消、重试；`POST /tasks/batch`；`POST /batch/run-sync`；指标与导出等。 |
| **媒体** | YouTube、本机 **MP4**（服务端抽音）、路径或上传 **音频**；优先级 **YouTube > 视频 > 音频**；长音频 **ffmpeg 分片** + 分段推理；可选 **`save_chunks`**。 |
| **运行配置** | `MOSS_AUDIO_MODEL_ID`、`MOSS_AUDIO_DEVICE`；可选 **`V2_QUEUE_BACKEND=redis`** 与 `V2_REDIS_URL`。 |
| **训练** | `finetune/`、`train-acestep.py` 等，与 Streamlit 产品路径独立。 |

---

## 快速开始

### 1. 克隆与环境

将 **`YOUR_GITHUB_USERNAME`** 换成你的 GitHub 用户名或组织名（或任意 Git 远程地址）。

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/moss-audio-CubeStudio.git
cd moss-audio-CubeStudio

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

python -m pip install --upgrade pip
pip install -e ".[torch-runtime]"  # 按平台调整 PyTorch 源，参见上游 MOSS-Audio 说明
pip install fastapi uvicorn streamlit requests
# 按需：torchcodec、yt-dlp 等
```

### 2. 模型权重

设置 **`MOSS_AUDIO_MODEL_ID`** 为 Hugging Face 模型 id 或**本地**权重目录。本仓库支持以**仓库根**为基准的相对路径（如 `weights/MOSS-Audio-4B-Instruct`），解析逻辑见 `src/hf_inference.py`。

将权重下载到仓库根下的 **`weights/`** 目录（该目录已在 **`.gitignore`** 中，不会被提交）：

```bash
mkdir -p weights
pip install "huggingface_hub[cli]"   # 若尚未安装 huggingface-cli

# 任选其一（目录名需与 MOSS_AUDIO_MODEL_ID 一致）
huggingface-cli download OpenMOSS-Team/MOSS-Audio-4B-Instruct \
  --local-dir weights/MOSS-Audio-4B-Instruct
huggingface-cli download OpenMOSS-Team/MOSS-Audio-8B-Thinking \
  --local-dir weights/MOSS-Audio-8B-Thinking
huggingface-cli download OpenMOSS-Team/MOSS-Audio-8B-Instruct \
  --local-dir weights/MOSS-Audio-8B-Instruct
```

更多变体见 [Hugging Face 集合](https://huggingface.co/collections/OpenMOSS-Team/moss-audio)；国内网络可改用 [ModelScope 集合](https://modelscope.cn/collections/openmoss/MOSS-Audio) 下载后再放到 `weights/` 下同名目录。

```bash
export MOSS_AUDIO_MODEL_ID="weights/MOSS-Audio-8B-Thinking"
# 或使用绝对路径，例如：
# export MOSS_AUDIO_MODEL_ID="/path/to/MOSS-Audio-8B-Thinking"
export MOSS_AUDIO_DEVICE=mps       # Apple Silicon；或 cuda:0 / cpu
```

若移动了项目目录导致原本地路径失效，请更新 **`MOSS_AUDIO_MODEL_ID`** 并重启 API。

### 3. 启动 API 与界面

```bash
# 终端 1 — API（默认 http://127.0.0.1:18080）
python -m v2.apps.api.main

# 终端 2 — Streamlit
streamlit run v2/apps/streamlit_app.py
```

侧栏将 **API Base URL** 设为 `http://127.0.0.1:18080`。

更细的模块说明：**`v2/README.md`** · 文档索引：**`v2/docs/README.md`**。

---

## 接口速查

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/inference/sync` | 同步推理 |
| POST | `/tasks` | 异步任务 |
| GET | `/tasks/{task_id}` | 任务详情与进度 |
| POST | `/tasks/{task_id}/cancel` | 取消 |
| POST | `/tasks/{task_id}/retry` | 重试 |
| POST | `/tasks/batch` | 目录批任务 |
| POST | `/batch/run-sync` | 同步批处理 |

交互式文档：**`http://127.0.0.1:18080/docs`**。

---

## 关于 MOSS-Audio（上游模型）

MOSS-Audio 为 [MOSI.AI](https://mosi.cn/#hero)、[OpenMOSS](https://www.open-moss.com/)、[上海创智学院](https://www.sii.edu.cn/) 等推出的开源 **音频理解** 模型系列。

- **权重集合**：[Hugging Face — MOSS-Audio](https://huggingface.co/collections/OpenMOSS-Team/moss-audio)  
- **用法与部署**：**`moss_audio_usage_guide.md`**  
- **微调**：**`finetune/FINETUNE.md`**  
- **上游源码**：[OpenMOSS/MOSS-Audio](https://github.com/OpenMOSS/MOSS-Audio)

---

## 许可证与引用

模型与 `src/` 相关代码遵循上游 **Apache 2.0**（以本仓库 **`LICENSE`** 为准）。

```bibtex
@misc{mossaudio2026,
  title={MOSS-Audio Technical Report},
  author={OpenMOSS Team},
  year={2026},
  howpublished={\url{https://github.com/OpenMOSS/MOSS-Audio}},
  note={GitHub repository}
}
```

---

## Star 历史（上游 MOSS-Audio）

[![Star History Chart](https://api.star-history.com/svg?repos=OpenMOSS/MOSS-Audio&type=date)](https://www.star-history.com/#OpenMOSS/MOSS-Audio&type=date)
