"""
推理服务层。

该服务对上提供稳定的业务接口，对下调用 runtime 适配层。
与旧版 ``app.py`` 对齐：支持 YouTube / 视频(.mp4) / 音频优先级、长音频分片多段推理与合并、
可选 ``save_chunks`` 分片导出。
"""

from __future__ import annotations

import re
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from v2.core.schemas.request import InferenceRequest
from v2.core.schemas.response import InferenceResponse
from v2.core.services.app_legacy_pipeline import (
    combine_answers,
    ensure_output_dir,
    export_chunk_outputs,
    prepare_media_like_app,
    resolve_media_path,
)
from v2.core.services.inference_progress import InferenceProgress
from v2.infra.model_runtime.moss_runtime import run_single_inference


class InferenceService:
    """封装同步推理业务逻辑（含与 ``app.py`` 对齐的分片流程）。"""

    _THINK_BLOCK_RE = re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE)

    def clean_model_text(self, text: str, *, preserve_thinking: bool = False) -> str:
        """
        清洗模型输出中的思维标记与多余空白。

        :param preserve_thinking: ``True`` 时保留 ``<think>`` 块（供 UI / 调试查看）。
        """
        raw = text or ""
        if preserve_thinking:
            return raw.strip()
        without_think = self._THINK_BLOCK_RE.sub("", raw)
        return without_think.strip()

    def run_sync(
        self,
        request: InferenceRequest,
        *,
        progress_hook: Callable[[InferenceProgress], None] | None = None,
    ) -> InferenceResponse:
        """
        执行同步推理并返回标准响应。

        无媒体输入时走纯文本生成；有媒体时先按旧版规则准备音频（含分片），再逐段推理并合并。

        :param progress_hook: 可选进度回调，供异步任务层写入 ``TaskService``（分片 ETA 为启发式估计）。
        """
        youtube = (request.youtube_url or "").strip() or None
        video = (request.video_path or "").strip() or None
        audio = (request.audio_path or "").strip() or None

        resolved = resolve_media_path(audio, video, youtube)

        if resolved is None:
            return self._run_text_only(request, progress_hook=progress_hook)

        if video and (resolved == video) and Path(resolved).suffix.lower() != ".mp4":
            raise ValueError("视频输入仅支持与旧版 Gradio 一致的 .mp4 文件。")

        return self._run_with_media(request, resolved, progress_hook=progress_hook)

    def _run_text_only(
        self,
        request: InferenceRequest,
        *,
        progress_hook: Callable[[InferenceProgress], None] | None,
    ) -> InferenceResponse:
        """无音频：与旧版 ``run_generation`` 中空分片列表分支一致。"""
        if progress_hook is not None:
            progress_hook(
                InferenceProgress(
                    0.1,
                    "纯文本生成（无法预估总时长）…",
                    eta_seconds=None,
                )
            )
        result = run_single_inference(
            question=request.question,
            audio_path=None,
            model_id=request.model_id,
            max_new_tokens=request.max_new_tokens,
            do_sample=request.do_sample,
            temperature=request.temperature,
            top_p=request.top_p,
            top_k=request.top_k,
        )
        cleaned = self.clean_model_text(result.text, preserve_thinking=request.show_thinking)
        if progress_hook is not None:
            progress_hook(InferenceProgress(0.97, "整理输出…", eta_seconds=0.0))
        return InferenceResponse(
            text=cleaned,
            model_id=result.model_id,
            device=result.device,
            elapsed_seconds=result.elapsed_seconds,
            chunk_export_dir=None,
            media_duration_seconds=None,
            chunk_count=None,
        )

    def _run_with_media(
        self,
        request: InferenceRequest,
        media_path: str,
        *,
        progress_hook: Callable[[InferenceProgress], None] | None,
    ) -> InferenceResponse:
        """有媒体：下载（若 YouTube）→ 标准化 → 分片 → 逐段推理 → 合并 → 可选导出。"""
        with tempfile.TemporaryDirectory(prefix="moss-audio-v2-") as temp_dir:
            prepared, source_label = prepare_media_like_app(media_path, temp_dir)

            chunk_answers: list[str] = []
            total_elapsed = 0.0
            first_model_id = ""
            first_device = ""
            n = max(len(prepared.chunk_paths), 1)
            dur = prepared.duration_seconds
            loop_start = time.perf_counter()

            if progress_hook is not None:
                dur_hint = f"，约 {dur:.1f}s 音频" if dur is not None and dur > 0 else ""
                progress_hook(
                    InferenceProgress(
                        0.07,
                        f"媒体预处理完成（共 {n} 段）{dur_hint}",
                        eta_seconds=None,
                        chunk_index=None,
                        chunk_total=n,
                        media_duration_seconds=dur,
                    )
                )

            for idx, chunk_path in enumerate(prepared.chunk_paths):
                if progress_hook is not None:
                    eta_before: float | None = None
                    if idx > 0:
                        avg = (time.perf_counter() - loop_start) / float(idx)
                        eta_before = max(0.0, avg * float(n - idx))
                    p_before = 0.08 + 0.78 * (float(idx) / float(n))
                    progress_hook(
                        InferenceProgress(
                            p_before,
                            f"分片 {idx + 1}/{n} 推理中…",
                            eta_seconds=eta_before,
                            chunk_index=idx,
                            chunk_total=n,
                            media_duration_seconds=dur,
                        )
                    )
                result = run_single_inference(
                    question=request.question,
                    audio_path=chunk_path,
                    model_id=request.model_id,
                    max_new_tokens=request.max_new_tokens,
                    do_sample=request.do_sample,
                    temperature=request.temperature,
                    top_p=request.top_p,
                    top_k=request.top_k,
                )
                total_elapsed += result.elapsed_seconds
                if not first_model_id:
                    first_model_id = result.model_id
                    first_device = result.device
                chunk_answers.append(
                    self.clean_model_text(result.text, preserve_thinking=request.show_thinking)
                )
                if progress_hook is not None:
                    done = idx + 1
                    avg = (time.perf_counter() - loop_start) / float(done)
                    eta_after = 0.0 if done >= n else max(0.0, avg * float(n - done))
                    p_after = 0.08 + 0.78 * (float(done) / float(n))
                    progress_hook(
                        InferenceProgress(
                            min(p_after, 0.9),
                            f"已完成分片 {done}/{n}",
                            eta_seconds=eta_after,
                            chunk_index=done,
                            chunk_total=n,
                            media_duration_seconds=dur,
                        )
                    )

            if progress_hook is not None:
                progress_hook(
                    InferenceProgress(
                        0.93,
                        "合并与导出…",
                        eta_seconds=0.0,
                        chunk_index=n,
                        chunk_total=n,
                        media_duration_seconds=dur,
                    )
                )

            merged = combine_answers(chunk_answers)
            export_dir: str | None = None

            if request.save_chunks and prepared.chunk_paths:
                if request.batch_source_file:
                    src = Path(request.batch_source_file)
                    out = src.parent / f"{src.stem}_chunks"
                    out.mkdir(parents=True, exist_ok=True)
                    export_chunk_outputs(prepared.chunk_paths, chunk_answers, out)
                    export_dir = str(out.resolve())
                else:
                    out = ensure_output_dir(source_label)
                    export_chunk_outputs(prepared.chunk_paths, chunk_answers, out)
                    export_dir = str(out.resolve())

            return InferenceResponse(
                text=merged,
                model_id=first_model_id,
                device=first_device,
                elapsed_seconds=total_elapsed,
                chunk_export_dir=export_dir,
                media_duration_seconds=prepared.duration_seconds,
                chunk_count=len(prepared.chunk_paths),
            )
