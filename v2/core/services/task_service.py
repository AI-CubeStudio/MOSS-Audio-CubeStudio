"""
任务服务层（第一阶段：内存实现）。

说明：
- 当前版本使用进程内字典保存任务，便于快速验证状态机。
- 下一阶段会替换为数据库 + 队列实现。
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import MutableMapping
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from v2.core.domain.task import InferenceTask, TaskStatus, utcnow
from v2.core.schemas.request import InferenceRequest
from v2.core.schemas.response import (
    TaskCancelResponse,
    TaskDetailResponse,
    TaskRetryResponse,
    TaskSubmitResponse,
)
from v2.infra.model_runtime.moss_runtime import read_default_model_id


class TaskService:
    """任务领域服务。"""

    def __init__(
        self,
        task_store: MutableMapping[str, InferenceTask] | None = None,
        persistence_path: str | None = None,
        sqlite_path: str | None = None,
    ):
        self._store = task_store if task_store is not None else {}
        self._persistence_path = Path(persistence_path).expanduser().resolve() if persistence_path else None
        self._sqlite_path = Path(sqlite_path).expanduser().resolve() if sqlite_path else None
        if self._sqlite_path is not None:
            self._ensure_sqlite_schema()
            self._load_from_sqlite()
        else:
            self._load_from_disk()

    def submit(self, request: InferenceRequest) -> TaskSubmitResponse:
        """
        提交任务并创建初始状态。

        :param request: 推理请求。
        :return: 任务提交响应（任务 ID + 初始状态）。
        """
        task_id = uuid.uuid4().hex
        task = InferenceTask(
            task_id=task_id,
            status=TaskStatus.PENDING,
            question=request.question,
            audio_path=request.audio_path,
            model_id=request.model_id or read_default_model_id(),
            params={
                "max_new_tokens": request.max_new_tokens,
                "do_sample": request.do_sample,
                "temperature": request.temperature,
                "top_p": request.top_p,
                "top_k": request.top_k,
                "youtube_url": request.youtube_url,
                "video_path": request.video_path,
                "save_chunks": request.save_chunks,
                "batch_source_file": request.batch_source_file,
                "show_thinking": request.show_thinking,
            },
        )
        self._store[task_id] = task
        self._save_to_disk()
        return TaskSubmitResponse(task_id=task_id, status=task.status.value)

    def get(self, task_id: str) -> TaskDetailResponse | None:
        """
        查询任务详情。

        :param task_id: 任务 ID。
        :return: 任务详情，若不存在则返回 None。
        """
        task = self._store.get(task_id)
        if task is None:
            return None
        elapsed_wall = self._elapsed_wall_seconds(task)
        return TaskDetailResponse(
            task_id=task.task_id,
            status=task.status.value,
            question=task.question,
            audio_path=task.audio_path,
            model_id=task.model_id,
            result_text=task.result_text,
            error_message=task.error_message,
            created_at=task.created_at,
            updated_at=task.updated_at,
            progress=task.progress,
            stage=task.stage,
            eta_seconds=task.eta_seconds,
            chunk_index=task.chunk_index,
            chunk_total=task.chunk_total,
            media_duration_seconds=task.media_duration_seconds,
            elapsed_wall_seconds=elapsed_wall,
        )

    def update_progress(
        self,
        task_id: str,
        *,
        progress: float,
        stage: str,
        eta_seconds: float | None = None,
        chunk_index: int | None = None,
        chunk_total: int | None = None,
        media_duration_seconds: float | None = None,
    ) -> None:
        """
        更新任务执行进度（由推理 worker 在分片循环中调用）。

        :param task_id: 任务 ID。
        :param progress: ``0~1``，越界会被裁剪。
        :param stage: 当前阶段短文案。
        """
        task = self._must_get(task_id)
        # 仅运行中任务接受细粒度进度，避免与终态竞争写入。
        if task.status != TaskStatus.RUNNING:
            return
        task.progress = max(0.0, min(1.0, float(progress)))
        task.stage = stage
        task.eta_seconds = eta_seconds
        task.chunk_index = chunk_index
        task.chunk_total = chunk_total
        if media_duration_seconds is not None:
            task.media_duration_seconds = float(media_duration_seconds)
        task.touch()
        self._save_to_disk()

    def mark_running(self, task_id: str) -> None:
        """将任务标记为运行中。"""
        task = self._must_get(task_id)
        task.status = TaskStatus.RUNNING
        task.progress = 0.02
        task.stage = "任务已开始，准备推理…"
        task.eta_seconds = None
        task.touch()
        self._save_to_disk()

    def mark_succeeded(self, task_id: str, result_text: str) -> None:
        """将任务标记为成功并记录结果文本。"""
        task = self._must_get(task_id)
        task.status = TaskStatus.SUCCEEDED
        task.result_text = result_text
        task.error_message = None
        task.progress = 1.0
        task.stage = "已完成"
        task.eta_seconds = 0.0
        task.touch()
        self._save_to_disk()

    def mark_failed(self, task_id: str, error_message: str) -> None:
        """将任务标记为失败并记录错误消息。"""
        task = self._must_get(task_id)
        if task.status == TaskStatus.CANCELLED:
            # 用户已取消的任务不应再被失败状态覆盖，避免状态倒退。
            return
        task.status = TaskStatus.FAILED
        task.error_message = error_message
        task.stage = "失败"
        task.eta_seconds = None
        task.touch()
        self._save_to_disk()

    def cancel(self, task_id: str) -> TaskCancelResponse:
        """
        尝试取消任务。

        规则：
        - `pending` / `running` 可以标记为 `cancelled`；
        - 已结束任务（`succeeded` / `failed` / `cancelled`）返回 `accepted=False`。
        """
        task = self._must_get(task_id)
        accepted = task.status in {TaskStatus.PENDING, TaskStatus.RUNNING}
        if accepted:
            task.status = TaskStatus.CANCELLED
            task.error_message = "Cancelled by user."
            task.touch()
            self._save_to_disk()
        return TaskCancelResponse(
            task_id=task.task_id,
            status=task.status.value,
            accepted=accepted,
        )

    def retry(self, task_id: str) -> tuple[TaskRetryResponse, InferenceRequest]:
        """
        基于历史任务创建重试任务。

        规则：
        - 仅允许从 `failed` 或 `cancelled` 状态重试；
        - 重试会生成全新任务 ID，保留原任务记录用于审计。
        """
        source = self._must_get(task_id)
        if source.status not in {TaskStatus.FAILED, TaskStatus.CANCELLED}:
            raise ValueError("Only failed or cancelled tasks can be retried.")

        p = source.params
        retry_request = InferenceRequest(
            question=source.question,
            audio_path=source.audio_path,
            youtube_url=p.get("youtube_url"),
            video_path=p.get("video_path"),
            save_chunks=bool(p.get("save_chunks", False)),
            batch_source_file=p.get("batch_source_file"),
            model_id=source.model_id,
            max_new_tokens=int(p.get("max_new_tokens", 1024)),
            do_sample=bool(p.get("do_sample", True)),
            temperature=float(p.get("temperature", 1.0)),
            top_p=float(p.get("top_p", 1.0)),
            top_k=int(p.get("top_k", 50)),
            show_thinking=bool(p.get("show_thinking", False)),
        )
        submit = self.submit(retry_request)
        return (
            TaskRetryResponse(
                source_task_id=source.task_id,
                new_task_id=submit.task_id,
                status=submit.status,
            ),
            retry_request,
        )

    def _must_get(self, task_id: str) -> InferenceTask:
        """内部工具函数：获取存在的任务，不存在则抛出 KeyError。"""
        task = self._store.get(task_id)
        if task is None:
            raise KeyError(f"Task not found: {task_id}")
        return task

    @staticmethod
    def _as_utc_aware(dt: datetime) -> datetime:
        """将 ``datetime`` 规范为 UTC 带时区，避免 naive/aware 相减异常或差值为 0 的假象。"""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    @classmethod
    def _elapsed_wall_seconds(cls, task: InferenceTask) -> float:
        """
        自 ``created_at`` 起算的墙钟秒数。

        未结束任务用当前 UTC 时间；已结束任务用 ``updated_at``（最后一次状态写入时刻）。
        """
        start = cls._as_utc_aware(task.created_at)
        if task.status in {TaskStatus.SUCCEEDED, TaskStatus.FAILED, TaskStatus.CANCELLED}:
            end = cls._as_utc_aware(task.updated_at)
        else:
            end = cls._as_utc_aware(utcnow())
        return max(0.0, (end - start).total_seconds())

    def _save_to_disk(self) -> None:
        """将任务状态保存到磁盘，用于进程重启后的状态恢复。"""
        if self._sqlite_path is not None:
            self._save_to_sqlite()
            return
        if self._persistence_path is None:
            return
        self._persistence_path.parent.mkdir(parents=True, exist_ok=True)
        payload: list[dict[str, object]] = []
        for task in self._store.values():
            row = asdict(task)
            row["status"] = task.status.value
            row["created_at"] = task.created_at.isoformat()
            row["updated_at"] = task.updated_at.isoformat()
            payload.append(row)
        self._persistence_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _ensure_sqlite_schema(self) -> None:
        """初始化 SQLite 表结构。"""
        if self._sqlite_path is None:
            return
        self._sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self._sqlite_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    question TEXT NOT NULL,
                    audio_path TEXT,
                    model_id TEXT NOT NULL,
                    params_json TEXT NOT NULL,
                    result_text TEXT,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._migrate_sqlite_columns(conn)
            conn.commit()

    def _migrate_sqlite_columns(self, conn: sqlite3.Connection) -> None:
        """为旧库追加进度相关列（幂等）。"""
        rows = conn.execute("PRAGMA table_info(tasks)").fetchall()
        existing = {str(r[1]) for r in rows}
        migrations: list[tuple[str, str]] = [
            ("progress", "REAL"),
            ("stage", "TEXT"),
            ("eta_seconds", "REAL"),
            ("chunk_index", "INTEGER"),
            ("chunk_total", "INTEGER"),
            ("media_duration_seconds", "REAL"),
        ]
        for col, typ in migrations:
            if col not in existing:
                conn.execute(f"ALTER TABLE tasks ADD COLUMN {col} {typ}")

    def _save_to_sqlite(self) -> None:
        """将内存任务快照写入 SQLite。"""
        if self._sqlite_path is None:
            return
        with sqlite3.connect(str(self._sqlite_path)) as conn:
            for task in self._store.values():
                conn.execute(
                    """
                    INSERT INTO tasks (
                        task_id, status, question, audio_path, model_id, params_json,
                        result_text, error_message, created_at, updated_at,
                        progress, stage, eta_seconds, chunk_index, chunk_total,
                        media_duration_seconds
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(task_id) DO UPDATE SET
                        status=excluded.status,
                        question=excluded.question,
                        audio_path=excluded.audio_path,
                        model_id=excluded.model_id,
                        params_json=excluded.params_json,
                        result_text=excluded.result_text,
                        error_message=excluded.error_message,
                        created_at=excluded.created_at,
                        updated_at=excluded.updated_at,
                        progress=excluded.progress,
                        stage=excluded.stage,
                        eta_seconds=excluded.eta_seconds,
                        chunk_index=excluded.chunk_index,
                        chunk_total=excluded.chunk_total,
                        media_duration_seconds=excluded.media_duration_seconds
                    """,
                    (
                        task.task_id,
                        task.status.value,
                        task.question,
                        task.audio_path,
                        task.model_id,
                        json.dumps(task.params, ensure_ascii=False),
                        task.result_text,
                        task.error_message,
                        task.created_at.isoformat(),
                        task.updated_at.isoformat(),
                        task.progress,
                        task.stage,
                        task.eta_seconds,
                        task.chunk_index,
                        task.chunk_total,
                        task.media_duration_seconds,
                    ),
                )
            conn.commit()

    def _load_from_disk(self) -> None:
        """从磁盘恢复任务状态。"""
        if self._persistence_path is None or not self._persistence_path.exists():
            return
        raw = self._persistence_path.read_text(encoding="utf-8").strip()
        if not raw:
            return
        data = json.loads(raw)
        for row in data:
            task = InferenceTask(
                task_id=str(row["task_id"]),
                status=TaskStatus(str(row["status"])),
                question=str(row["question"]),
                audio_path=row.get("audio_path"),
                model_id=str(row["model_id"]),
                params=dict(row.get("params", {})),
                result_text=row.get("result_text"),
                error_message=row.get("error_message"),
                progress=row.get("progress"),
                stage=row.get("stage"),
                eta_seconds=row.get("eta_seconds"),
                chunk_index=row.get("chunk_index"),
                chunk_total=row.get("chunk_total"),
                media_duration_seconds=row.get("media_duration_seconds"),
                created_at=datetime.fromisoformat(str(row["created_at"])),
                updated_at=datetime.fromisoformat(str(row["updated_at"])),
            )
            self._store[task.task_id] = task

    def _load_from_sqlite(self) -> None:
        """从 SQLite 恢复任务状态。"""
        if self._sqlite_path is None or not self._sqlite_path.exists():
            return
        with sqlite3.connect(str(self._sqlite_path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM tasks").fetchall()
        for row in rows:
            task = InferenceTask(
                task_id=str(row["task_id"]),
                status=TaskStatus(str(row["status"])),
                question=str(row["question"]),
                audio_path=row["audio_path"],
                model_id=str(row["model_id"]),
                params=json.loads(str(row["params_json"] or "{}")),
                result_text=row["result_text"],
                error_message=row["error_message"],
                progress=row["progress"] if "progress" in row.keys() else None,
                stage=row["stage"] if "stage" in row.keys() else None,
                eta_seconds=row["eta_seconds"] if "eta_seconds" in row.keys() else None,
                chunk_index=row["chunk_index"] if "chunk_index" in row.keys() else None,
                chunk_total=row["chunk_total"] if "chunk_total" in row.keys() else None,
                media_duration_seconds=(
                    row["media_duration_seconds"] if "media_duration_seconds" in row.keys() else None
                ),
                created_at=datetime.fromisoformat(str(row["created_at"])),
                updated_at=datetime.fromisoformat(str(row["updated_at"])),
            )
            self._store[task.task_id] = task
