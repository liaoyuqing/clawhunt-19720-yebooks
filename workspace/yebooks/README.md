# 页间书局 · 出版后台（初始工程）

虚构出版社的内部出版后台：FastAPI + SQLAlchemy + SQLite（Alembic）后端，React 18 + TypeScript + Vite 前端。本目录是「需求变更」任务的起点，已有书目/印次浏览、筛选与只读导出，尚无误删、勘误采编、重印与锁定接口（勘误与印次表结构及合成数据已就位，等待你的迁移与接口）。

## 技术栈（版本锁定）

- 后端：Python 3.12；FastAPI 0.115.6、SQLAlchemy 2.0.36、Alembic 1.14.0、Pydantic 2.10.4、Uvicorn 0.34.0；开发依赖 pytest 8.3.4、httpx 0.28.1（`backend/requirements.txt`、`requirements-dev.txt`）。
- 前端：Node 22 LTS、npm 11；React 18.3.1、react-router-dom 6.28.0、TypeScript 5.6.3、Vite 5.4.11、Vitest 2.1.8（`frontend/package.json`、`package-lock.json`）。
- 数据库：SQLite 文件 `backend/data/yebooks.db`（可用环境变量 `YBOOKS_DB_PATH` 覆盖）。无需外部服务、外网、账号或密钥。

## 目录结构

```text
backend/
  app/                 FastAPI 应用：database.py、models.py、security.py、deps.py、pagination.py、serializers.py、schemas.py、routers/{auth,categories,books,printings,exports}.py、main.py、seed_cli.py
  migrations/          Alembic：env.py、versions/0001_initial.py（categories、users、sessions、books、printings、errata）
  seed_data/default.json  默认种子（3 书、6 印次、18 条勘误、4 账号、3 类别）
  tests/               旧 pytest（test_books.py、test_printings.py）
  alembic.ini、pytest.ini、requirements*.txt
frontend/
  src/                 main.tsx、App.tsx、api.ts、auth.tsx、lib/{format,books,books.test,printings}.ts、pages/{LoginPage,BooksPage,BookDetailPage,PrintingsPage}.tsx、styles.css
  index.html、vite.config.ts、tsconfig.json、package.json、package-lock.json
```

## 安装与启动

Windows（PowerShell）：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m app.seed_cli --reset
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Linux/macOS 把 `.venv\Scripts\python` 换成 `.venv/bin/python`。

另开终端启动前端：

```bash
cd frontend
npm ci
npm test        # Vitest：2 个文件 4 个用例
npm run typecheck
npm run build
npm run dev     # 开发服务器；/api 代理到 YBOOKS_API_ORIGIN（默认 http://[::1]:8000）
```

`python -m app.seed_cli --reset` 会删除数据库文件、执行 `alembic upgrade head` 并写入种子，输出：

```json
{"books":3,"categories":3,"errata":18,"lockedPrintings":2,"printings":6,"users":4}
```

重复执行输出相同计数。`--data <json>` 可换一份同结构种子；`--reset` 不加时向现有库追加种子。

## 演示账号（密码均为 `yebooks-demo`）

| 账号 | 显示名 | 角色 |
| --- | --- | --- |
| `editor1` | 林知夏 | 编辑 editor |
| `editor2` | 周砚秋 | 编辑 editor |
| `chief` | 乔嘉树 | 主编 chief |
| `printops` | 文一苇 | 印务 print_ops |

## 现有接口与页面（初始态）

- 认证：`POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/me`。会话 Cookie 名为 `yebooks_session`（HttpOnly、7 天）。
- 书目：`GET /api/books?category=&q=&page=&pageSize=`、`GET /api/books/{id}`。
- 印次：`GET /api/printings?bookId=&status=`、`GET /api/printings/{id}`。
- 类别：`GET /api/categories`。
- 导出：`GET /api/exports/books.csv?category=`（`text/csv`，表头 `id,title,author,isbn,category`）。
- 未登录访问任一 `/api`（除登录与健康检查）返回 401 `{"detail":{"code":"unauthenticated"}}`。
- 页面路由：`/login`、`/books`、`/books/:bookId`、`/printings`；未登录访问受保护页面会跳到 `/login`。

## 默认种子数据

- 3 本书：潮汐观测手记（科普）、纸上的微光（文学）、风筝与算术（少儿）；3 个类别：文学、科普、少儿。
- 6 个印次：书目 1 有 #1（已锁定）与 #2（草稿）；书目 2 有 #1（已锁定）、#2、#3（草稿）；书目 3 有 #1（草稿）。
- 18 条合成勘误（id 1–18）：已采 10、待核 5、不采 3；其中 5 条已并入印次（1/2/3 → 印次 1；7/8 → 印次 3），其余已采 5 条尚未并入。

## 注意事项

- 数据库与演示账号全部为合成数据，不含真实书稿、合同或个人资料。
- 前端通过 Vite 代理访问 `/api`；若后端不在默认地址，设置 `YBOOKS_API_ORIGIN` 后重启 dev/preview。
- 本轮任务需求见仓库根 `task/`；请勿修改 `verifier/`、`task/`、`provenance/`。

