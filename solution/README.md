# 参考解（Reference solution）

`solution.patch` 是基于初始 `workspace/yebooks/` 的完整参考实现补丁（unified diff，根为应用目录）。补丁改 22 个文件：

- 后端：`backend/app/database.py`、`models.py`、`serializers.py`、`main.py`、`seed_cli.py`，新增 `errors.py`、`routers/errata.py`、`routers/reprints.py`、`routers/history.py`、`migrations/versions/0002_reprints.py`。
- 前端：`frontend/src/App.tsx`、`styles.css`、`pages/BookDetailPage.tsx`、`pages/PrintingsPage.tsx`，新增 `lib/errata.ts`、`lib/errata.test.ts`、`pages/ErrataPage.tsx`、`pages/ForbiddenPage.tsx`、`pages/HistoryPage.tsx`、`pages/ReprintsPage.tsx`、`pages/ReprintWorkbenchPage.tsx`。

## 设计要点

- **R1**：`errata` 表在初始迁移 0001 中已存在（初始态不暴露任何 API）；参考解只加路由与序列化。审核用条件 UPDATE（`WHERE status='pending'`）避免并发双审。
- **R2**：`0002_reprints` 迁移给 `printings` 加 `version`、`base_printing_id`，新建 `idempotency_records`（`UNIQUE(printing_id, key)`）与 `lock_audit`。新印次复制最新印次的 `pages/trimSize/paper` 并记录 `basePrintingId`；“可并入”= `accepted` 且 `applied_in_printing_id IS NULL`；历史接口按印次聚合已并入勘误与全部拒绝理由。旧 `/api/books` 响应未改，`/api/printings` 仅追加可选 `version`、`basePrintingId`。
- **R3**：SQLite 连接 `PRAGMA journal_mode=WAL`、`busy_timeout`、`foreign_keys=ON`，事务以 `BEGIN IMMEDIATE` 启动（写事务串行化）。并入：先按 `(printing_id, Idempotency-Key)` 查持久化记录（同 hash 回放存储的响应体，异 hash 409），再做 `version` 比较、锁定检查、可并入集合检查，最后条件 UPDATE（`version` 与 `applied_in_printing_id IS NULL`）并在同一事务写幂等记录。锁定：事务内重查状态、`version`、同书同号印次与并入集一致性，条件 UPDATE 并写 `lock_audit`。角色用 `require_roles(...)` 依赖在 FastAPI 层强制；前端 `RequireRole` 路由守卫渲染 `data-testid="forbidden"`。

## 应用与启动

```bash
# 在仓库根：复制初始工程到工作目录后应用补丁
cp -r workspace/yebooks work-yebooks
cd work-yebooks
git apply ../solution/solution.patch

# 后端（Python 3.12）
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
cd backend
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.seed_cli --reset
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn app.main:app --port 8000

# 前端（Node 22）
cd ../frontend
npm ci
npm test
npm run typecheck
npm run build
npm run dev
```

验收：回到仓库根运行 `python verifier/run.py --app work-yebooks`，通过时输出 `VERIFIER api exit=0 ui exit=0 volume exit=0`。

说明：`solution.patch` 可直接用 `git apply --check` 校验；补丁应用后 `npm ci` 需要网络或本机 npm 缓存，其余步骤离线可跑。实测日志见 `verification/`。

