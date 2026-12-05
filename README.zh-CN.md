<h1 align="center">
  <img src="docs/architecture/assets/aether-readme-banner.svg" width="1000" alt="Aether AI Platform">
</h1>

<p align="center"><strong>可自行部署的模型网关与多 Agent 调度平台</strong></p>

<p align="center">
  <a href="#本地启动">快速启动</a> ·
  <a href="#一图看懂架构">数据流向</a> ·
  <a href="docs/architecture/overview.zh-CN.md">架构指南</a> ·
  <a href="IMPLEMENTATION_STATUS.md">实施状态</a> ·
  <a href="README.md">English</a>
</p>

> **开发预览。** 本地模拟请求已跑通。Agent 执行与供应商回退仍在规划中。

Aether 让用户和应用通过同一个入口，用云端或本地模型运行不同的专业 Agent。应用保存 Agent 的角色、指令、权限和任务状态。按目标设计，供应商调用失败时，符合要求的备用模型可以接手同一个步骤。

**现在可以体验：** 通过 FastAPI 和 LiteLLM Proxy 向本地模拟供应商发出固定请求，无需 GPU 或付费 API Key。

## 一图看懂架构

<p align="center">
  <img src="docs/architecture/assets/aether-target-architecture.svg" width="570" alt="Aether 目标架构，从企业控制台到云端和本地推理">
</p>

*此图展示目标架构。当前运行的服务见[架构指南](docs/architecture/overview.zh-CN.md#当前运行架构)。*

1. **入口与身份。** Nginx 转发 Next.js 网页和 API 请求。Keycloak 提供身份服务。网页通过 Keycloak 登录，FastAPI 校验访问令牌。租户权限仍在开发中。
2. **应用与任务执行。** FastAPI 提供应用接口，未来会执行任务和租户策略。目标架构中，Celery Worker 通过 Redis 接收任务，LangGraph 执行 Agent 步骤并保存检查点，PostgreSQL 持久化任务状态。
3. **模型接入。** LiteLLM 提供统一模型接口。计划中的 Aether 路由层会按模型能力、数据策略、上下文和预算选择符合条件的部署。网关目前只配置了一个本地模拟模型。
4. **共享服务。** PostgreSQL 和 Redis 已随 Compose 启动。图中的 Qdrant、S3 兼容对象存储和可观测性服务属于后续阶段。

例如，审阅 Agent 调用获准使用的云端模型时遇到限流，计划中的路由层可以改用符合条件的 Ollama 模型。重试沿用同一个审阅 Agent 的 ID、指令、权限、任务输入和检查点。如果没有满足策略和模型要求的候选项，Aether 会拒绝切换。

## 技术栈与当前状态

| 领域 | 技术 | 当前状态 |
|---|---|---|
| 网页与 API | Next.js、React、TypeScript、Tailwind CSS、TanStack Query、Python 3.12、FastAPI | 本地诊断页面和 API 已跑通。 |
| 模型网关 | LiteLLM Proxy、兼容 OpenAI API 的模拟供应商 | 模拟请求已端到端验证。云端和本地模型配置、回退仍在规划中。 |
| 数据库与基础设施 | PostgreSQL、SQLAlchemy、Alembic、Redis、Docker Compose、Nginx | 服务可在本地启动，数据库迁移和 API 就绪检查已验证。 |
| 身份 | Keycloak、PyJWT | 开发身份域已运行，网页采用授权码流程和 S256 PKCE。租户权限和数据库隔离待完成。 |
| Agent 执行 | LangGraph、Celery、Redis | 工作流、后台任务、检查点和事件推送在路线图中。 |
| 知识库与运维 | Qdrant、S3 兼容存储、Prometheus、Grafana、Loki、OpenTelemetry | 知识检索、可观测性和生产部署在路线图中。 |

各阶段见[实施计划](IMPLEMENTATION_PLAN.md)，验证证据和待完成事项见[发布验收记录](IMPLEMENTATION_STATUS.md#release-acceptance)。

## 本地启动

需要 Docker Engine、Docker Compose（插件或独立版本）、Make、OpenSSL 和用于冒烟测试的 Python 3。首次拉取镜像和依赖需要网络。

```sh
make init
make config
make up
make smoke PYTHON=python3
```

打开[诊断页面](http://127.0.0.1:8080/)，点击 **Run mock request**，预期显示 **Aether mock is ready.** [Keycloak 开发控制台](http://127.0.0.1:8081/auth/)的初始用户为 `aether-admin`，密码由 `make init` 生成到 Git 忽略的 `.env` 中。当前配置仅用于本地开发。

用 `make status` 和 `make logs` 查看服务状态与日志。`make down` 停止服务并保留数据卷。如果在 `.env` 中修改了默认端口，运行冒烟测试时同步设置 `AETHER_BASE_URL` 和 `AETHER_IDENTITY_URL`。

## 仓库导航

| 路径 | 内容 |
|---|---|
| [backend/](backend/) | FastAPI、模拟供应商、Alembic 迁移和后端测试 |
| [frontend/](frontend/) | Next.js 诊断页面和 npm 依赖锁文件 |
| [infra/](infra/) | Nginx、Keycloak 和 LiteLLM 配置 |
| [scripts/](scripts/) | 环境初始化和冒烟检查 |
| [docs/](docs/) | 架构指南、API 参考和设计决策 |

当前端点见 [API 概览](docs/api/overview.md)，开发检查命令见 [English README](README.md#development-checks)，完整发布目标见[主工程规范](MASTER_PROMPT.md)。

登录前，在 Keycloak 的 **aether** Realm 新建一个启用的用户并设置密码，再到诊断页面点击 **Sign in**。初始管理员位于 **master** Realm，用于管理 Keycloak。启动时 `make up` 会配置网页客户端。修改端口或升级已有开发 Realm 后，可用同一份 Compose 配置运行 `make identity-config`。
