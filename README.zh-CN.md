# Aether AI Platform

[English](README.md) · [架构与技术栈](docs/architecture/overview.zh-CN.md)

当前版本提供 Next.js 诊断页面、FastAPI、PostgreSQL 迁移、Redis、Keycloak 开发 Realm 和 LiteLLM 模型网关。诊断使用确定性 mock，无需付费模型凭证或 GPU。

安装 Docker、Docker Compose、Make、OpenSSL 和 Python 3，然后运行：

```sh
make init
make config
make up
make smoke PYTHON=python3
```

打开 [诊断页面](http://127.0.0.1:8080/) 并点击 **Run mock request**。Keycloak 的本地入口为 [端口 8081](http://127.0.0.1:8081/auth/)。API 已提供 `GET /api/v1/me`，使用测试签名令牌验证了鉴权逻辑。浏览器登录、Keycloak 客户端配置和租户权限仍在 Phase 2。当前 Compose 配置仅用于本地开发。

`make status` 查看服务状态，`make down` 停止服务并保留数据卷。查看[实施状态](IMPLEMENTATION_STATUS.md)了解验证结果和后续工作。
