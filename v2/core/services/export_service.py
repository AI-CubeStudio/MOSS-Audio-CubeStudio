"""
任务结果导出服务。
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from v2.core.schemas.response import TaskDetailResponse, TaskExportResponse


SUPPORTED_EXPORT_FORMATS = {"json", "txt", "csv", "srt", "vtt"}


class ExportService:
    """导出服务（第一版：单任务结果导出）。"""

    def export_task(
        self,
        *,
        detail: TaskDetailResponse,
        output_dir: str = "v2/runtime_exports",
        fmt: str = "json",
    ) -> TaskExportResponse:
        """
        导出单任务结果。

        :raises ValueError: 当格式不支持时抛出。
        """
        fmt = fmt.lower().strip()
        if fmt not in SUPPORTED_EXPORT_FORMATS:
            raise ValueError(f"Unsupported export format: {fmt}")

        root = Path(output_dir).expanduser().resolve()
        root.mkdir(parents=True, exist_ok=True)
        output_path = root / f"{detail.task_id}.{fmt}"

        if fmt == "json":
            self._write_json(output_path, detail)
        elif fmt == "txt":
            self._write_txt(output_path, detail)
        elif fmt == "csv":
            self._write_csv(output_path, detail)
        elif fmt == "srt":
            self._write_srt(output_path, detail)
        elif fmt == "vtt":
            self._write_vtt(output_path, detail)

        return TaskExportResponse(
            task_id=detail.task_id,
            format=fmt,
            output_path=str(output_path),
        )

    def _write_json(self, path: Path, detail: TaskDetailResponse) -> None:
        # 使用 mode="json" 将 datetime 等对象转换为可序列化字符串。
        payload = detail.model_dump(mode="json")
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_txt(self, path: Path, detail: TaskDetailResponse) -> None:
        text = detail.result_text or detail.error_message or ""
        path.write_text(text, encoding="utf-8")

    def _write_csv(self, path: Path, detail: TaskDetailResponse) -> None:
        with path.open("w", encoding="utf-8", newline="") as fp:
            writer = csv.DictWriter(
                fp,
                fieldnames=["task_id", "status", "question", "audio_path", "model_id", "result_text", "error_message"],
            )
            writer.writeheader()
            writer.writerow(
                {
                    "task_id": detail.task_id,
                    "status": detail.status,
                    "question": detail.question,
                    "audio_path": detail.audio_path or "",
                    "model_id": detail.model_id,
                    "result_text": detail.result_text or "",
                    "error_message": detail.error_message or "",
                }
            )

    def _write_srt(self, path: Path, detail: TaskDetailResponse) -> None:
        text = detail.result_text or detail.error_message or ""
        content = "1\n00:00:00,000 --> 00:00:05,000\n" + text + "\n"
        path.write_text(content, encoding="utf-8")

    def _write_vtt(self, path: Path, detail: TaskDetailResponse) -> None:
        text = detail.result_text or detail.error_message or ""
        content = "WEBVTT\n\n00:00.000 --> 00:05.000\n" + text + "\n"
        path.write_text(content, encoding="utf-8")
