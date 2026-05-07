# UI 开发方案（V2）

## 决策结论

V2 第一阶段采用 **Streamlit 作为新 UI 壳层**，通过 HTTP 调用 `v2` API，避免 UI 直接耦合模型运行时。

## 选择原因

1. 当前项目是 Python 主栈，Streamlit 开发与维护效率高。  
2. 任务型交互（提交/轮询/取消）适合 Streamlit 快速构建。  
3. API 先行可保证后续切换 React/Next.js 时无需改动核心业务层。

## 分阶段路线

### Phase A（当前）

- 主 UI：`v2/apps/streamlit_app.py`（CubeStudio）；旧 `app.py` 已移除。
- UI 通过 API 调用推理与任务状态接口。

### Phase B（后续）

- 若有产品化外部交付需求，新增 `React + Next.js` 前端；
- 前端继续复用同一套 `v2` API，不直接访问模型代码。

## UI 与 API 契约

- 同步推理：`POST /inference/sync`
- 提交任务：`POST /tasks`
- 查询任务：`GET /tasks/{task_id}`
- 取消任务：`POST /tasks/{task_id}/cancel`

## 迁移注意事项

- UI 仅负责输入收集、参数校验、任务轮询与结果展示；
- 所有业务状态以 API 返回为准，避免 UI 内部维护“隐式状态”；
- 任务轮询间隔建议 1-2 秒，完成后立即停止轮询。

## 当前落地状态

- [x] Streamlit 主界面：任务提交、轮询、取消、参数面板、预设场景、本地权重选择等。
- [x] 批处理、导出等能力以 **HTTP API**（`/tasks/batch`、`/tasks/{id}/export` 等）为准；UI 可按需继续加厚。

## UI 切换策略（已执行）

- [x] V2 默认 UI：`v2/apps/streamlit_app.py`
- [x] 默认启动脚本：`v2/scripts/run_ui.sh`
- [x] 旧版单文件 Gradio 入口 `app.py` 已移除；请以 **V2 Streamlit + API** 为准。
