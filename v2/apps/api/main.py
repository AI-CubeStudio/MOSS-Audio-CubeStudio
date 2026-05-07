"""
V2 API 服务启动入口。

运行方式：
    python -m v2.apps.api.main
"""

from __future__ import annotations

import sys


def create_app():
    """
    创建 FastAPI 应用实例。

    :raises RuntimeError: 当未安装 FastAPI 时抛出可读性错误。
    """
    try:
        from fastapi import FastAPI
    except ImportError as exc:  # pragma: no cover - dependency environment dependent
        raise RuntimeError(
            "FastAPI is required for v2 API. Please install: pip install fastapi uvicorn"
        ) from exc

    from v2.apps.api.routers.batch_legacy import router as batch_legacy_router
    from v2.apps.api.routers.health import router as health_router
    from v2.apps.api.routers.inference import router as inference_router
    from v2.apps.api.routers.tasks import router as tasks_router

    app = FastAPI(
        title="MOSS-Audio CubeStudio V2 API",
        version="0.1.0",
        description="CubeStudio V2: MOSS-Audio inference, tasks, batch, and exports.",
    )
    app.include_router(health_router)
    app.include_router(inference_router)
    app.include_router(tasks_router)
    app.include_router(batch_legacy_router)
    return app


def main() -> int:
    """
    本地启动函数。

    使用 uvicorn 启动 API；若缺少依赖会打印明确错误。
    """
    try:
        import uvicorn
    except ImportError as exc:  # pragma: no cover - dependency environment dependent
        print(
            "Missing dependency: uvicorn. Please install: pip install uvicorn",
            file=sys.stderr,
        )
        return 1

    try:
        app = create_app()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    uvicorn.run(app, host="0.0.0.0", port=18080)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
