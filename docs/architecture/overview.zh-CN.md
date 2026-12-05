# Aether 架构与技术栈

[English](overview.md) · [返回中文 README](../../README.zh-CN.md)

Aether 是一个可自行部署的 AI 平台，目标是协调多个专业 Agent，并接入不同供应商的模型。**Agent** 是负责完成某项工作的角色，比如审阅草稿，它有自己的指令、权限和任务。**模型**负责为这个角色生成回答。Aether 让 Agent 拥有独立的身份，因此主模型失效时，符合条件的备用模型可以接手同一个步骤。

**现在可以体验什么？** 本地诊断页面会让 Aether API 和模型网关把请求发给一个每次返回固定结果的模拟供应商（mock）。这样无需 GPU 或付费 API 凭证，就能验证整条调用路径。Agent 工作流、真实模型路由和自动回退仍在规划中。验证记录和剩余工作见[实施状态](../../IMPLEMENTATION_STATUS.md)。

## 当前运行架构

```mermaid
flowchart LR
    Browser["浏览器"] --> Nginx["Nginx · 本地入口"]
    Nginx -->|网页| UI["Next.js · 诊断页面"]
    Nginx -->|API 请求| API["FastAPI · 后端"]
    API --> Gateway["LiteLLM Proxy · 模型网关"]
    Gateway --> Mock["模拟供应商 · 固定响应"]
    API -->|就绪检查| DB[("PostgreSQL")]
    API -->|就绪检查| Redis[("Redis")]
    API -->|获取令牌验签公钥| Keycloak["Keycloak · 开发环境身份服务"]
    Migration["Alembic · 启动时迁移"] --> DB
```

1. 按[中文启动说明](../../README.zh-CN.md)运行服务，再打开[本地诊断页面](http://127.0.0.1:8080/)。Nginx 通过同一个地址提供 Next.js 网页并转发 API 请求。
2. 点击 **Run mock request**。FastAPI 生成固定的测试请求并发给 LiteLLM。LiteLLM 把请求转给本地模拟供应商，页面最终显示 **Aether mock is ready.**
3. 页面还会调用就绪接口。后端检查 Alembic 写入的数据库记录、Redis 连通性和 LiteLLM 就绪状态。独立的模型诊断则验证 LiteLLM 能实际转发请求并取回模型响应。

Keycloak 目前提供名为 `aether` 的开发身份域（realm）。API 的 `GET /api/v1/me` 会检查访问令牌的签名、签发者、接收方和有效期。开发环境的浏览器登录采用授权码流程和 S256 PKCE。API 接受该身份域签发的有效访问令牌，并拒绝未携带令牌的请求。租户权限仍在开发中。

## 技术栈与职责

| 层 | 技术 | 在 Aether 里做什么 |
|---|---|---|
| 部署与入口 | Docker Compose、Nginx | 在一台机器上启动各项服务。Nginx 给浏览器提供一个入口，转发网页和指定 API 请求。 |
| 网页 | Node.js 24、Next.js、React、TypeScript、Tailwind CSS、TanStack Query | 展示诊断页面并管理 API 请求的加载、错误和结果。 |
| 应用 API | Python 3.12、FastAPI、Pydantic、HTTPX | 定义 HTTP 接口、校验数据，并以异步方式调用内部服务。 |
| 关系数据库 | PostgreSQL 17、SQLAlchemy、asyncpg、Alembic | 当前保存平台安装记录。Alembic 在 API 启动前执行版本化的数据库迁移。未来 PostgreSQL 会持久化任务和租户数据。 |
| 内存存储 | Redis 7.4 | 当前用于就绪检查，未来会负责向后台 Worker 投递任务。 |
| 身份验证 | Keycloak、PyJWT | Keycloak 提供身份域信息和签名公钥。PyJWT 在 API 入口校验访问令牌。 |
| 模型接入 | LiteLLM Proxy、OpenAI 兼容的模拟供应商 | LiteLLM 给后端提供统一的模型接口。当前只配置了名为 `aether-mock` 的本地模拟模型。 |

准确的依赖版本见[前端锁文件](../../frontend/package-lock.json)和[后端依赖锁文件](../../backend/requirements.txt)。容器镜像与网络配置见 [Docker Compose](../../docker-compose.yml)。后端使用 pytest、Ruff 和 mypy，仓库中还有运行这些检查和 Compose 冒烟测试的 [GitHub Actions 工作流](../../.github/workflows/ci.yml)。

## 未来一次 Agent 任务怎么跑

```mermaid
flowchart LR
    User["用户或 API 客户端"] --> Control["FastAPI · 鉴权与提交任务"]
    Control --> Queue["Redis · 投递任务"]
    Queue --> Worker["Celery Worker · 执行任务"]
    Worker --> Graph["LangGraph · Agent 步骤与检查点"]
    Graph --> Router["Aether 路由策略"]
    Router --> Gateway["LiteLLM · 调用模型"]
    Gateway --> Cloud["获准使用的云端模型"]
    Gateway --> Local["获准使用的本地模型 · Ollama"]
    Control --> State[("PostgreSQL · 持久化任务状态")]
    Graph --> State
```

- **控制层。** FastAPI 将验证身份和租户权限、接收任务，并管理 Agent 定义与模型策略。
- **执行层。** Worker 从 Redis 接收任务，LangGraph 执行各个 Agent 步骤并保存检查点，以便在支持的情况下恢复运行。浏览器计划通过 SSE 接收进度。SSE 是服务器向浏览器单向推送事件的 HTTP 流。
- **数据层。** PostgreSQL 持久化任务状态。未来的知识库会用 S3 兼容对象存储保存原始文件，再用 Qdrant 按语义查找相关片段。后续阶段还会加入指标、日志、链路追踪和 Helm 部署。

**计划中的回退示例。** 审阅 Agent 调用获准使用的云端模型时遇到限流。Aether 会检查备用模型能否处理相同输入、工具和输出格式，并核对数据策略和剩余预算。如果已经配置符合条件的 Ollama 模型，Aether 就可以沿用同一个审阅角色 ID、指令版本、任务输入和检查点重试。每次模型尝试及其结果可以单独记录，审阅步骤只提交最终结果。可迁移的状态只包括应用保存的信息，供应商内部的隐藏推理状态不在其中。

## 本地服务边界与延伸阅读

- 默认网页入口和 Keycloak 开发控制台只监听本机，端口分别是 `8080` 和 `8081`。默认 Compose 配置不会把 PostgreSQL、Redis 或 LiteLLM 的端口发布到宿主机。
- 浏览器向 Aether 发请求，网关凭证由服务端持有。当前模拟调用走 Docker 内部的模型网络。
- 接口行为见 [API 概览（英文）](../api/overview.md)，实施顺序见[实施计划（英文）](../../IMPLEMENTATION_PLAN.md)，技术选型依据见[架构决策记录（英文）](../adr/0001-platform-foundation.md)。[主工程规范（英文）](../../MASTER_PROMPT.md)定义了完整发布目标。
