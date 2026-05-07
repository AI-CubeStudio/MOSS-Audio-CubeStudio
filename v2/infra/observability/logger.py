"""
结构化日志工具。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any


def build_logger(name: str = "v2") -> logging.Logger:
    """构建标准 logger（单例）。"""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.setLevel(logging.INFO)
    logger.addHandler(handler)
    return logger


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    """输出 JSON 格式事件日志。"""
    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **fields,
    }
    logger.info(json.dumps(payload, ensure_ascii=False))
