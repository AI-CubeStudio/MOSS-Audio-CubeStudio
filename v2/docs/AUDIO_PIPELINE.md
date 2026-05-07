# V2 音频处理管线说明

本文描述 **moss-audio-CubeStudio** 仓库中 **V2 API** 从 HTTP 请求到「预处理 → 分片 → 推理 → 合并」的完整路径，以及与旧版 `app.py` 对齐的常量与行为。

---

## 1. 总览

```mermaid
flowchart TB
  subgraph APIs["HTTP API"]
    A1["POST /inference/sync"]
    A2["POST /tasks"]
    A3["POST /tasks/batch"]
    A4["POST /tasks/{id}/retry"]
    A5["POST /batch/run-sync"]
  end
  subgraph Core["InferenceService.run_sync"]
    B1["resolve_media_path\nYouTube / 视频 / 音频 三选一"]
    B2["prepare_media_like_app\n下载 / 校验 / 标准化 / 分片"]
    B3["逐段 run_single_inference\n每段一个 chunk wav"]
    B4["combine_answers 合并文本"]
    B5["可选 export_chunk_outputs\nsave_chunks"]
  end
  subgraph Infra["基础设施模块"]
    C1["youtube: download_youtube_audio"]
    C2["preprocess: prepare_audio_source"]
  end
  APIs --> Core
  B2 --> C1
  B2 --> C2
  Core --> B3
```

**结论摘要**

- **切分、重采样、从视频抽音轨** 由 **`ffmpeg` / `ffprobe`** 与 **`yt-dlp`（仅 YouTube）** 完成，代码在 `v2/infra/media/` 与 `v2/core/services/app_legacy_pipeline.py`。
- **模型**只消费已经准备好的 **本地 wav 路径**（每分片一次 `generate`）；长音频不会在模型内部「自动切开」，由上游工具链切块。

---

## 2. 会触发完整音频管线的 API

| 方法 | 路径 | 路由文件 | 如何进入推理 |
|------|------|-----------|--------------|
| POST | `/inference/sync` | `v2/apps/api/routers/inference.py` | `inference_service.run_sync(request)` |
| POST | `/tasks` | `v2/apps/api/routers/tasks.py` | `task_executor.submit` → Worker 内 `inference_service.run_sync(..., progress_hook=...)` |
| POST | `/tasks/batch` | 同上 | 每个子任务同样 `run_sync` |
| POST | `/tasks/{task_id}/retry` | 同上 | 根据任务参数重建 `InferenceRequest` 后再 `run_sync` |
| POST | `/batch/run-sync` | `v2/apps/api/routers/batch_legacy.py` | `run_batch_sync_like_app` 对每个媒体构造请求并 `inference.run_sync` |

单例与队列在 **`v2/apps/api/deps.py`**：`InferenceService()`、`InMemoryTaskExecutor` / `RedisTaskExecutor`（见 `v2/infra/queue/in_memory_queue.py`、`redis_queue.py`），Worker 内部均调用 **`run_sync`**。

**不经过音频预处理**：`youtube_url`、`video_path`、`audio_path` 经 **`resolve_media_path`** 后为「无媒体」→ **`InferenceService._run_text_only`**，`audio_path=None`，不调 `prepare_media_like_app`。

---

## 3. 媒体优先级（与旧版一致）

**`v2/core/services/app_legacy_pipeline.py` → `resolve_media_path(audio_path, video_path, youtube_url)`**

1. 若 `youtube_url` 非空 → 返回该 URL 字符串（后续按 YouTube 下载）。
2. 否则若 `video_path` 非空 → 返回该本地路径。
3. 否则若 `audio_path` 非空 → 返回该本地路径。
4. 否则 → `None`（走纯文本分支）。

---

## 4. InferenceService（业务编排）

**文件：`v2/core/services/inference_service.py`**

| 成员 | 作用 |
|------|------|
| `run_sync` | 总入口：解析媒体 → 无媒体则 `_run_text_only`；有媒体则 `_run_with_media`。可选 `progress_hook` 供异步任务写进度。 |
| `_run_text_only` | 不调预处理；`run_single_inference(..., audio_path=None)`。 |
| `_run_with_media` | 使用临时目录 → `prepare_media_like_app` → 遍历 `prepared.chunk_paths` 多次 `run_single_inference` → `combine_answers` → 若 `save_chunks` 则导出分片 wav+txt。 |
| `clean_model_text` | 默认移除 `<think>...</think>`；`show_thinking=True` 时保留。 |

**视频与 `.mp4` 校验**：在 `run_sync` 中，若当前解析结果是 `video_path` 且路径后缀不是 `.mp4`，会抛出与旧版 Gradio 一致的 `ValueError`（仅 mp4 视频路径走此分支的严格校验）。

---

## 5. app_legacy_pipeline（常量 + 媒体准备 + 合并导出）

**文件：`v2/core/services/app_legacy_pipeline.py`**

### 5.1 与旧版对齐的常量

| 常量 | 值 | 含义 |
|------|-----|------|
| `INLINE_SECONDS_LIMIT` | 120 | 标准化后 **总时长 ≤120s** 时不切块，`chunk_paths` 仅含一个 `prepared.wav`。 |
| `CHUNK_SECONDS` | 60 | 超过 120s 时，按 **60 秒** 一段做 ffmpeg segment 切块。 |
| `TARGET_SAMPLE_RATE` | 16000 | 输出 **16kHz 单声道** PCM wav。 |

### 5.2 主要函数

| 函数 | 作用 |
|------|------|
| `prepare_media_like_app(media_path, work_dir)` | **YouTube**：`is_youtube_url` → `download_youtube_audio` → `prepare_audio_source`。**本地**：`validate_media_input` → `prepare_audio_source`。返回 `(PreparedAudio, source_label)`，`source_label` 用于 `outputs/` 目录命名。 |
| `combine_answers(chunk_answers)` | 多段时格式为 `Chunk 1:\n...\n\nChunk 2:\n...`；单段则直接返回该段文本。 |
| `export_chunk_outputs(chunk_paths, chunk_answers, output_dir)` | `save_chunks=True` 时：将每段 wav 复制为 `001.wav`…，对应模型输出写入 `001.txt`…。 |
| `ensure_output_dir(source_label)` | 非批处理「源文件路径」模式时，在 `outputs/<清洗后的 label>-<时间戳>/` 创建导出目录。 |
| `outputs_dir()` | 仓库根下 `outputs/` 目录。 |

---

## 6. preprocess（校验 + ffmpeg 标准化 + 切块）

**文件：`v2/infra/media/preprocess.py`**

| 函数 / 类型 | 作用 |
|-------------|------|
| `PreparedAudio` | 数据类：`normalized_audio_path`、`duration_seconds`、`chunk_paths`（**推理循环使用的是 `chunk_paths`**）。 |
| `validate_media_input` | 路径非空、文件存在；后缀须在支持的音频或视频集合内。 |
| `run_ffmpeg_normalize` | `ffmpeg`：`-vn -ac 1 -ar <sample_rate> -c:a pcm_s16le`，输出统一 wav（视频则抽音轨、无画面）。 |
| `probe_duration_seconds` | `ffprobe` 读取 `format=duration`，用于是否切块判断。 |
| `split_audio_chunks` | `ffmpeg -f segment -segment_time <chunk_seconds>`，生成 `chunk_001.wav`… |
| `prepare_audio_source` | 完整流程：`validate` → `run_ffmpeg_normalize` → `probe_duration` → 若时长 ≤ `inline_seconds_limit` 则 `chunk_paths=[prepared.wav]`；否则 `split_audio_chunks`。 |

---

## 7. youtube（仅 YouTube URL）

**文件：`v2/infra/media/youtube.py`**

| 函数 | 作用 |
|------|------|
| `is_youtube_url` | 正则判断 `youtube.com` / `youtu.be`。 |
| `download_youtube_audio` | 子进程执行 `python -m yt_dlp`，`-f bestaudio`，产物在指定目录；返回本地音频文件路径，再进入与本地文件相同的 `prepare_audio_source`。 |

---

## 8. 模型运行时（衔接点）

| 位置 | 作用 |
|------|------|
| `v2/infra/model_runtime/moss_runtime.py` → `run_single_inference` | 解析 `model_id`，懒加载 `MossAudioHFInference`，对当前 `audio_path`（单段 wav）调用 `generate`。 |
| `src/hf_inference.py` | `load_audio` 使用 processor 的 mel 采样率；processor 的 **`enable_time_marker`** 在**单段音频 token**上打时间标记，与「ffmpeg 长音频分片」是不同层次的能力。 |

---

## 9. 端到端时间线示例（有媒体且标准化后时长 >120s）

1. 客户端调用 `POST /tasks`（或同步 `/inference/sync` 等），body 含 `youtube_url` 或 `audio_path` / `video_path`。
2. `resolve_media_path` 得到唯一媒体源字符串。
3. `prepare_media_like_app`：若为 YouTube 则 **yt-dlp** 落盘，再 **`prepare_audio_source`**：**ffmpeg 标准化** → **ffprobe** → 若 **>120s** 则 **ffmpeg 按 60s segment 切块**。
4. `InferenceService` 对 `chunk_001.wav`, `chunk_002.wav`, … 各执行一次 `run_single_inference`。
5. 每段输出经 `clean_model_text` 后由 `combine_answers` 合并为最终 `result_text`。
6. 若 `save_chunks=True`：通过 `export_chunk_outputs` 写出分片对；批处理且提供 `batch_source_file` 时，导出目录为 `<源文件父目录>/<stem>_chunks/`（与旧版一致）。

---

## 10. 相关源码路径速查

| 模块 | 路径 |
|------|------|
| 推理编排 | `v2/core/services/inference_service.py` |
| 旧版对齐管线 | `v2/core/services/app_legacy_pipeline.py` |
| 预处理与切块 | `v2/infra/media/preprocess.py` |
| YouTube 下载 | `v2/infra/media/youtube.py` |
| 请求体字段 | `v2/core/schemas/request.py`（`InferenceRequest` 等） |
| API 路由 | `v2/apps/api/routers/inference.py`、`tasks.py`、`batch_legacy.py` |
| 依赖注入 | `v2/apps/api/deps.py` |
| 队列 Worker | `v2/infra/queue/in_memory_queue.py`、`redis_queue.py` |

---

## 11. 修订说明

内容与 `v2` 代码同步维护；具体修改以 Git 历史为准。
