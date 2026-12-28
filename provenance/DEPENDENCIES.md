# 第三方依赖与许可证

所有依赖均锁定版本。许可证信息以各包发布物为准；下表用于来源追溯，不构成法律意见。

## 后端（Python 3.12，`workspace/yebooks/backend/requirements.txt` / `requirements-dev.txt`）

| 包 | 版本 | 用途 | 许可证 |
| --- | --- | --- | --- |
| fastapi | 0.115.6 | Web 框架（路由、依赖注入） | MIT |
| starlette（fastapi 依赖） | 随 fastapi 锁定 | ASGI 工具 | BSD-3-Clause |
| pydantic / pydantic-core | 2.10.4 / 2.27.2 | 请求校验与序列化 | MIT |
| SQLAlchemy | 2.0.36 | ORM 与事务 | MIT |
| alembic | 1.14.0 | 数据库迁移 | MIT |
| uvicorn | 0.34.0 | ASGI 服务器 | BSD-3-Clause |
| pytest | 8.3.4 | 后端测试（开发依赖） | MIT |
| httpx | 0.28.1 | 验收器 HTTP 客户端与测试（开发依赖） | BSD-3-Clause |

## 前端（Node 22 LTS，`workspace/yebooks/frontend/package.json`，`package-lock.json` 锁定）

| 包 | 版本 | 用途 | 许可证 |
| --- | --- | --- | --- |
| react / react-dom | 18.3.1 | UI 运行时 | MIT |
| react-router-dom | 6.28.0 | 客户端路由 | MIT |
| typescript | 5.6.3 | 类型检查 | Apache-2.0 |
| vite | 5.4.11 | 构建与开发服务器 | MIT |
| @vitejs/plugin-react | 4.3.4 | React 插件（Babel） | MIT |
| vitest | 2.1.8 | 前端单元测试 | MIT |
| @types/node / @types/react / @types/react-dom | 22.10.2 / 18.3.12 / 18.3.1 | 类型声明（开发依赖） | MIT |

## 验收器（`verifier/package.json`、`verifier/requirements.txt`）

| 包 | 版本 | 用途 | 许可证 |
| --- | --- | --- | --- |
| @playwright/test（含 playwright、playwright-core） | 1.66.1 | 浏览器自动化页面验收 | Apache-2.0 |
| Chromium（Playwright 下载的浏览器构建） | 随 Playwright 1.66.1 | 页面验收运行时 | BSD 风格等多许可（见浏览器发布说明） |
| pytest / httpx | 8.3.4 / 0.28.1 | 接口验收 | MIT / BSD-3-Clause |

Python 与 Node 运行时本身（PSF License、MIT）不随仓库分发。未使用未列出的第三方数据、字体、图片或服务。

