"""
与 ``app.py`` 中 ``batch_process_stream`` 对齐的同步批处理执行逻辑。

说明：
- 在同目录写出 ``<文件名>.txt`` 描述结果；
- ``save_chunks=True`` 时额外创建 ``<stem>_chunks`` 分片目录（由 ``InferenceService`` 完成）。
"""

from __future__ import annotations

from v2.core.schemas.request import BatchRunSyncRequest, InferenceRequest
from v2.core.schemas.response import BatchRunSyncResponse
from v2.core.services.app_legacy_pipeline import (
    iter_media_files_recursive,
    iter_media_files_top_level,
)
from v2.core.services.inference_service import InferenceService


def run_batch_sync_like_app(
    inference: InferenceService,
    req: BatchRunSyncRequest,
) -> BatchRunSyncResponse:
    """
    执行同步批处理。

    :raises ValueError: 目录无效或无媒体文件时抛出。
    """
    if req.recursive:
        files = iter_media_files_recursive(req.input_dir, req.max_files)
    else:
        files = iter_media_files_top_level(req.input_dir)
        files = files[: req.max_files]

    summaries: list[str] = []
    logs: list[str] = []
    total = len(files)

    for idx, media_file in enumerate(files, start=1):
        logs.append(f"Batch file {idx}/{total}: {media_file.name}")
        ir = InferenceRequest(
            question=req.question,
            audio_path=str(media_file),
            video_path=None,
            youtube_url=None,
            save_chunks=req.save_chunks,
            batch_source_file=str(media_file),
            model_id=req.model_id,
            max_new_tokens=req.max_new_tokens,
            do_sample=req.do_sample,
            temperature=req.temperature,
            top_p=req.top_p,
            top_k=req.top_k,
            show_thinking=req.show_thinking,
        )
        resp = inference.run_sync(ir)
        output_txt = media_file.with_suffix(".txt")
        output_txt.write_text(resp.text, encoding="utf-8")
        logs.append(f"Wrote caption file {output_txt.name}")
        if resp.chunk_export_dir:
            logs.append(f"Saved chunk pairs to {resp.chunk_export_dir}")

        dur = resp.media_duration_seconds or 0.0
        chunks = resp.chunk_count or 1
        summaries.append(
            f"{media_file.name} -> {output_txt.name} ({dur:.1f}s, {chunks} chunk(s))"
        )

    logs.append("Batch processing complete")
    return BatchRunSyncResponse(
        processed_count=len(files),
        summary_lines=summaries,
        log_lines=logs,
    )
