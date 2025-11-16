## 项目概览

* 目标：按项目规则构建“通过 AI 生成 APIDOC”的前后端一体化项目，前端基于 Next.js，后端基于 FastAPI，使用 SQLite 存储，支持并发生成与进度查询。

* 技术栈：`Next.js 14 + React 18 + SWR`；`FastAPI + Python 3.12 + SQLite`；`OpenAI SDK`（可自定义 `BaseUrl` 与 `APIKey`）。

* 当前仓库观察：存在前端构建产物 `frontend/.next` 与 SWR 依赖（已锁定），后端源代码缺失但有 `backend/__pycache__` 与 `data/app.db`。计划补齐源代码与前端应用目录结构。

## 目录结构

* `frontend/`：Next.js 应用（`app/` 路由、页面与组件、SWR 数据层、样式）。

* `backend/`：FastAPI 应用（API 路由、任务调度、LLM 接入、代码解析、数据写库）。

* `data/app.db`：SQLite 数据库文件，统一持久化项目与生成结果。

* `.trae/`：保留 IDE 配置与项目规则。

## 前端实现

* 列表页（默认首页 `app/page.tsx`）：

  * 顶部：项目名输入、`repo_url` 输入、可选 `access_token` 输入；提交后弹出分支选择框（调用后端 `/projects/{id}/branches`）。

  * 中部：项目列表与生成进度（轮询或 SWR 订阅 `/projects` 与 `/projects/{id}/progress`）。

  * 交互：选择分支后触发生成（`POST /projects/{id}/generate`），列表实时显示进度与状态。

  * 整体要求样式简洁，有科技感，可以参考[https://github.com/AsyncFuncAI/deepwiki-open/tree/main/src 对应链接下的前端样式及设计](https://github.com/AsyncFuncAI/deepwiki-open/tree/main/src)

* 详情页（`app/project/[id]/page.tsx`）：

  * 左侧导航：两级结构「模块 → API」，支持通过 API 路径模糊搜索（客户端过滤 + 后端 `/projects/{id}/navigation`）。

  * 右侧内容：

    * API 基本信息（路径、方法、摘要）。

    * 入参/出参字段表格（简洁文案）。

    * 参数下钻入口：点击字段弹出/展开数据流图与文字解析（从 `/projects/{id}/apis/{api_id}/fields/{field_id}` 获取）。

  * 可视化：优先用轻量组件实现 DAG（如自绘 Canvas/SVG）；如需增强再引入 `react-flow` 或 `mermaid`（后续由依赖评估决定）。

* 数据层：

  * 封装 SWR hooks（`useProjects`, `useProjectNavigation`, `useApiDetail`, `useProgress`）。

  * 统一错误与加载状态；避免在客户端持久化 `access_token`（仅传后端，前端不存储）。

* 样式与设计：对齐 <https://github.com/AsyncFuncAI/deepwiki-open> 的基础风格（现代简洁、左侧导航、右侧正文）。

## 后端实现

* 配置管理：

  * 环境变量：`OPENAI_API_KEY`, `OPENAI_BASE_URL`（可选），`WORKSPACE_DIR`（临时代码存储）。

  * 启动参数与校验，记录模型名称与版本。

* 数据库（SQLite）表设计（简洁可扩展）：

  * `projects(id, name, repo_url, created_at)`

  * `branches(id, project_id, name, last_commit_sha)`

  * `jobs(id, project_id, branch, status{pending,running,done,failed}, progress_int, error_text, created_at, updated_at)`

  * `apis(id, project_id, module, path, method, summary)`

  * `fields(id, api_id, name, direction{in,out}, type, description, graph_id_nullable)`

  * `graphs(id, api_id, field_id_nullable, nodes_json, edges_json)`

  * `analyses(id, api_id, pass_type{initial,validation}, model_name, version, created_at)`

* API 路由：

  * `POST /projects`：创建项目（`name`, `repo_url`, `access_token?`），返回 `project_id`。

  * `GET /projects`：分页/列表查询（含最近一次生成状态）。

  * `GET /projects/{id}/branches`：远端分支获取（`git ls-remote --heads`，支持 token）。

  * `POST /projects/{id}/generate`：提交生成任务（`branch`，可选模块过滤），返回 `job_id`。

  * `GET /projects/{id}/progress`：返回总体进度与当前阶段说明。

  * `GET /projects/{id}/navigation`：返回两级导航结构（模块 → apis）。

  * `GET /projects/{id}/doc`：返回项目级 APIDOC 概览与统计。

  * `GET /projects/{id}/apis/{api_id}`：返回 API 详情（请求响应、字段文案）。

  * `GET /projects/{id}/apis/{api_id}/fields/{field_id}`：返回单字段的数据流图与详细文案。

  * `GET /jobs/{job_id}`：单任务状态查询。

* 生成流程（任务管线）：

  1. 获取分支并拉取代码（使用 `git` CLI；token 通过 URL 或临时凭证，确保不落盘）。
  2. 代码索引：按语言/框架检测路由与控制器（Node/Express、Python/FastAPI、Java/Spring Boot 优先）。
  3. 静态分析：构建 API 内数据流（参数 → 校验 → 业务调用 → 数据库/下游 → 返回），生成初版图与节点元信息。
  4. LLM 初版：对每个字段生成简洁文案与图注释；若逻辑过于简单仅生成文字描述。
  5. LLM 复审：第二模型对一致性、遗漏、错误进行检查与修订。
  6. 入库：写入 `apis/fields/graphs/analyses`，更新进度。

* 并发与任务调度：

  * 使用 FastAPI `BackgroundTasks`/`asyncio` 简易队列；队列状态入库，支持并发多用户。

  * 进度分段：`fetch→index→analyze→llm_initial→llm_validate→persist`（每段权重可配置）。

* 安全：

  * `access_token` 仅用于远端访问，不持久化；进程内临时使用后即销毁。

  * 禁止在日志中打印 token 与机密；LLM 输入做脱敏处理。

## 代码解析与数据流分析

* 覆盖框架：

  * Node.js：Express/koa → 路由、中间件、控制器、ORM（Sequelize/Prisma）。

  * Python：FastAPI/Flask → 路由、Pydantic 模型、依赖项、SQLAlchemy。

  * Java：Spring Boot → `@RestController`、`@RequestMapping`、JPA/Mapper。

* 策略：

  * AST + 语义规则：提取 API 路径、方法、参数模型、数据源/下游调用、转换步骤。

  * 图模型：节点（源/处理/汇/外部服务），边（数据流向与条件）。

  * 复杂度降级：无法完整解析时保留文字描述与关键节点，保持准确优先。

## 字段级文案生成规则

* 入参：用途、校验、影响的查询/写入对象与字段。

* 出参：来源（库表/下游服务/聚合计算）、处理中间步骤、最终返回结构。

* 简单逻辑：透传或直接查询时，仅生成文字描述，不强制画图。

## 二次 AI 质量校验

* 校验项：字段覆盖率、路径一致性、来源/去向闭合、与代码证据匹配度。

* 修订：对遗漏字段与歧义节点进行补充或更正；记录修改原因与证据片段。

## 本地启动与调试

* 环境变量：`OPENAI_API_KEY`（必须）、`OPENAI_BASE_URL`（可选）。

* 启动：

  * 前端：`npm run dev`（Next.js 开发模式）。

  * 后端：`uvicorn backend.main:app --reload`（热重载）。

* 联调：

  * 前端 `.env.local` 配置后端地址 `NEXT_PUBLIC_API_BASE`。

  * 先创建项目 → 选分支 → 触发生成 → 查看导航与详情。

* 示例：以公开仓库（如一个 FastAPI/Express 示例）完成端到端演示。

## 验证与交付

* 端到端用例：单仓库从创建到文档生成与详情下钻全链路跑通。

* 指标：字段覆盖率 ≥ 95%，数据流图与文案一致性 ≥ 98%。

* 回归：对多语言仓库做抽样校验，记录差异并迭代解析器规则。

## 里程碑

* Phase 1（框架搭建）：目录与基础路由/页面、API 骨架、SQLite 初始化。

* Phase 2（生成管线）：代码获取、索引与静态分析、任务与进度。

* Phase 3（LLM 集成）：初版生成 + 复审修订、数据入库与前端展示。

* Phase 4（可视化与优化）：数据流图交互优化、搜索与性能优化、安全与日志完善。

