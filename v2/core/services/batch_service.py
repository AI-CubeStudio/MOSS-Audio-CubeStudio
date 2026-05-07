"""
批处理服务（第一版）。

能力范围：
- 扫描目录中的媒体文件；
- 为每个文件生成独立任务请求并提交到任务系统。
"""

from __future__ import annotations

from pathlib import Path

from v2.core.schemas.request import BatchSubmitRequest, InferenceRequest
from v2.core.schemas.response import BatchSubmitResponse


class BatchService:
    """批处理任务拆分与扫描服务。"""

    def list_media_files(self, input_dir: str, max_files: int, *, recursive: bool) -> list[Path]:
        """
        扫描媒体文件。

        :param recursive: ``False`` 时仅第一层（与 ``app.py`` 一致）；``True`` 时递归子目录。
        :raises ValueError: 输入目录无效时抛出。
        """
        from v2.core.services.app_legacy_pipeline import (
            iter_media_files_recursive,
            iter_media_files_top_level,
        )

        if recursive:
            return iter_media_files_recursive(input_dir, max_files)
        files = iter_media_files_top_level(input_dir)
        return files[:max_files]

    def split_to_requests(self, request: BatchSubmitRequest) -> list[InferenceRequest]:
        """将批处理请求拆解为多个单任务请求。"""
        files = self.list_media_files(
            request.input_dir, request.max_files, recursive=request.recursive
        )
        return [
            InferenceRequest(
                question=request.question,
                audio_path=str(path),
                model_id=request.model_id,
                save_chunks=request.save_chunks,
                batch_source_file=str(path),
                max_new_tokens=request.max_new_tokens,
                do_sample=request.do_sample,
                temperature=request.temperature,
                top_p=request.top_p,
                top_k=request.top_k,
                show_thinking=request.show_thinking,
            )
            for path in files
        ]

    def to_submit_response(self, task_ids: list[str], scanned_count: int) -> BatchSubmitResponse:
        """构造批处理提交响应。"""
        return BatchSubmitResponse(
            submitted_count=len(task_ids),
            task_ids=task_ids,
            skipped_count=max(scanned_count - len(task_ids), 0),
        )
