# 任务说明：页间书局出版后台 · 三轮需求变更

## 背景

「页间书局」是一家虚构出版社的出版后台。现有系统（`workspace/yebooks/`）已经能管理书目、印次与只读导出：

- 后端：FastAPI + SQLAlchemy 2 + SQLite（Alembic 迁移），Cookie 会话登录，4 个角色（编辑、主编、印务）与 4 个演示账号。
- 前端：React 18 + TypeScript + Vite，已实现登录页、书目列表（类别/关键字筛选、导出链接）、书目详情（印次列表）、印次列表（状态筛选）。
- 数据：3 本书、6 个印次（2 个已锁定）、18 条合成勘误（结构上已存在，但本阶段没有任何读写接口）、3 个类别。
- 旧测试：后端 8 个 pytest、前端 4 个 Vitest 用例全部通过。

## 你的任务

按三轮真实反馈依次迭代这个后台（原文见 `R1.md`、`R2.md`、`R3.md`，接口与页面契约见 `contract.md`）：

1. **R1**：给编辑补「勘误采编」——录入、按书列出、按状态/类别筛选、采纳或拒绝并记录理由；保留既有书目、印次、导出与界面。
2. **R2**：把流程从“全局采集”改为“按印次管理”——复制最新印次基线新建重印草稿，只有“已采且未并入任何印次”的勘误能并入；已付印印次只读，历史与拒绝理由保留，旧接口向后兼容只允许加可选字段。
3. **R3**：两位编辑可能同时并入同一条勘误、两位主编可能同时锁定同一印次——并入要有 `Idempotency-Key` 幂等、草稿 `version` 条件更新与 409 冲突、同一勘误只能属于一个印次；锁定在事务中重查版本、并入集与重号；角色权限由后端依赖与前端路由双重校验。

## 环境与运行（从仓库根执行）

要求：Python 3.12、Node 22 LTS。不需要外网、真实出版系统或任何密钥。

```bash
cd workspace/yebooks/backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt      # Linux/macOS 用 .venv/bin/python
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.seed_cli --reset
.venv/Scripts/python -m uvicorn app.main:app --port 8000

cd ../frontend
npm ci
npm test          # 旧 Vitest 4 个用例
npm run typecheck
npm run build
npm run dev       # 开发服务器，/api 代理到 YBOOKS_API_ORIGIN
```

后端测试：`cd workspace/yebooks/backend && .venv/Scripts/python -m pytest`（初始 8 个用例）。
数据库默认落在 `backend/data/yebooks.db`，可用 `YBOOKS_DB_PATH` 指向别处；`seed_cli --data <json> --reset` 可换一份同结构种子（评测会用不同的书/印次/勘误编号）。

## 验收（评测怎么做）

- 独立验收器在 `verifier/`：pytest 黑盒接口套件 + Playwright 页面套件 + 1,000 条勘误的分页/请求次数检查 + 隐藏种子。
- 评测方会把你的 `workspace/yebooks/` 拷到干净目录、安装锁定的依赖、运行 `python verifier/run.py --app <该目录>`，并以它通过为准；`verifier/` 只观察公开 HTTP 与页面，不导入你的模块、不读你的数据库表。
- 验收覆盖正确性与回归：R1–R3、旧 `/api/books`、`/api/printings`、`/api/categories`、CSV 导出、旧前端页面；角色 401/403；幂等重放与重启后仍幂等；并发并入、并发锁定、重号锁定；1,000 条勘误分页与每页一次列表请求。

## 约束

- 保持已有数据库数据的可迁移性：`0001_initial` 之后新增 `0002` 迁移；`seed_cli --reset` 必须仍能从空库升级并写入种子。
- 不破坏旧接口与旧页面字段/语义（可新增可选字段）；旧测试保持通过。
- 所有校验错误返回 422、不存在 404、非法状态转换/并发冲突 409、未登录 401、越权 403；错误体为 `{"detail":{"code":"..."}}`（细节见契约）。
- 不引入外部服务、密钥或真实数据；不改 `verifier/`、`task/`、`provenance/`。
- 并发与幂等必须由后端存储/事务保证，不能只靠前端禁用按钮；幂等记录要持久化（服务重启后同键同体仍返回原结果）。

## 建议顺序

先读契约与旧测试；完成 R1 后跑旧测试与接口自测；再做 R2 的迁移与并入；最后做 R3 的 version/幂等/锁与角色依赖。前端按契约中的 data-testid 实现页面，用 Playwright 验收器核对。

