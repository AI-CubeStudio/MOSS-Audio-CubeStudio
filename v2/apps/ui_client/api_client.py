"""
V2 API 客户端封装。

该模块负责将 Streamlit 页面与后端 API 解耦：
- 页面层只调用方法，不关心 HTTP 细节；
- 出错时返回统一可读错误，便于直接展示给用户。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


@dataclass(slots=True)
class ApiClient:
    """
    V2 API 客户端。

    :param base_url: API 根地址，例如 `http://127.0.0.1:18080`。
    :param timeout_seconds: 单请求超时时间（秒）。
    """

    base_url: str
    timeout_seconds: float = 60.0

    def health(self) -> dict[str, Any]:
        """请求健康检查接口。"""
        return self._request("GET", "/health")

    def submit_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        """提交异步任务。"""
        return self._request("POST", "/tasks", json=payload)

    def get_task(self, task_id: str) -> dict[str, Any]:
        """查询任务详情。"""
        return self._request("GET", f"/tasks/{task_id}")

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        """取消任务。"""
        return self._request("POST", f"/tasks/{task_id}/cancel")

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        发送 HTTP 请求并返回 JSON 对象。

        :raises RuntimeError: 网络失败、超时或非 2xx 响应时抛出。
        """
        url = f"{self.base_url.rstrip('/')}{path}"
        try:
            response = requests.request(
                method=method,
                url=url,
                json=json,
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            raise RuntimeError(f"请求失败：{exc}") from exc

        if response.status_code >= 400:
            # API 约定错误详情优先读取 detail 字段。
            detail: str
            try:
                detail = response.json().get("detail", response.text)
            except Exception:  # pragma: no cover - defensive
                detail = response.text
            raise RuntimeError(f"接口错误 {response.status_code}: {detail}")

        try:
            return response.json()
        except ValueError as exc:
            raise RuntimeError("接口返回非 JSON 数据，无法解析。") from exc
