# 页间书局 · FastAPI + React 需求变更题（印次基线 × 增量勘误）

原创虚构「页间书局」出版后台的「FastAPI + React · 需求变更 · 困难」任务包，一题一件全部同仓：任务书三轮原文、初始 workspace、参考成品、独立 verifier、来源授权与实跑证据。

| 目录 | 内容 |
| --- | --- |
| `task/` | `brief.md` 任务书、`R1.md`/`R2.md`/`R3.md` 三轮变更原文、`contract.md` 接口/并发/页面可观测契约、`README.md` 导航 |
| `workspace/yebooks/` | 初始工程：`backend/` FastAPI 0.115.6 + SQLAlchemy 2.0.36 + SQLite（Alembic 1.14.0），`frontend/` React 18.3.1 + TypeScript 5.6.3 + Vite 5.4.11；旧 `/books`、`/printings`、`/categories`、CSV 导出与旧测试可用；尚无误删/勘误/重印/锁定接口 |
| `solution/` | `solution.patch`（22 个文件的参考实现）+ `README.md`（应用与启动） |
| `verifier/` | 独立黑盒验收器：`tests/` pytest 接口套件（20 用例）、`ui/` Playwright 页面套件（默认种子 5 用例 + 1,000 条卷册 2 用例）、`fixtures/` 隐藏种子、`run.py` 一键运行 |
| `provenance/` | 作者、来源、许可证、AI 训练/评测/改写授权、依赖许可、逐文件来源表 |
| `verification/` | 干净复跑、验收与反向对照（变异体）实跑日志 |
| `tools/` | `check-package.mjs` 交付自检 |

## 环境

- Python 3.12（实测 3.12.10）；Node 22 LTS（实测 v22.22.2）、npm 11；Playwright 1.66.1 及其 Chromium 浏览器。
- 无外部数据库、缓存或消息队列，无账号密钥与真实出版系统；种子数据全部合成。

## 快速开始（在仓库根）

```bash
cd workspace/yebooks/backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.seed_cli --reset   # {"books":3,"categories":3,"errata":18,"lockedPrintings":2,"printings":6,"users":4}
.venv/Scripts/python -m pytest                 # 8 passed（旧测试）
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

另开终端：

```bash
cd workspace/yebooks/frontend
npm ci
npm test        # 4 passed（旧 Vitest 用例）
npm run typecheck
npm run build
npm run dev     # 开发服务器；/api 代理到 YBOOKS_API_ORIGIN（默认 http://[::1]:8000）
```

演示账号：`editor1`、`editor2`（编辑）、`chief`（主编）、`printops`（印务），密码均为 `yebooks-demo`。前端登录后在 `/books` 可浏览、筛选、导出。

## 参考成品与验收

```bash
cp -r workspace/yebooks work-yebooks
(cd work-yebooks && git apply ../solution/solution.patch)
python -m venv work-yebooks/backend/.venv
work-yebooks/backend/.venv/Scripts/python -m pip install -r work-yebooks/backend/requirements-dev.txt
(cd verifier && npm install)
python verifier/run.py --app work-yebooks
```

（Linux/macOS 把 `.venv/Scripts/python` 换成 `.venv/bin/python`；`run.py` 会自动 `npm ci`、构建前端并安装 verifier 依赖。）

`run.py` 依次跑 pytest 接口套件、默认种子的 Playwright 页面套件、1,000 条勘误卷册的 `@volume` 页面套件；通过时末行输出 `VERIFIER api exit=0 ui exit=0 volume exit=0`，退出码 0。详细要求见 `verifier/README.md`。

## 实测结果（命令现算，证据见 verification/）

| 项目 | 初始态 | 参考解 |
| --- | --- | --- |
| 后端旧 pytest | 8 passed，EXIT=0 | 8 passed，EXIT=0 |
| 前端 Vitest | 4 passed，EXIT=0 | 7 passed，EXIT=0 |
| 前端 typecheck / build | EXIT=0 / EXIT=0 | EXIT=0 / EXIT=0 |
| 验收器 pytest（隐藏种子） | 失败（新接口缺失） | 20 passed，EXIT=0 |
| 验收器 Playwright（默认种子） | 失败（新页面缺失） | 5 passed，EXIT=0 |
| 验收器 Playwright（@volume） | 未执行（默认 UI 套件失败后跳过） | 2 passed，EXIT=0 |
| 种子重置两次 | 计数一致 | 计数一致 |
| 反向对照 | — | 10 个缺陷变体全部被拒；另一正确实现（互斥锁串行化）全部通过 |

逐项数值与原始输出见 `verification/README.md` 及各日志。

## 自检与卫生

- `node tools/check-package.mjs`：校验四部分、关键入口文件与 18 条种子勘误，输出四部分与勘误 id 列表，EXIT=0。
- 仓库与正文经本地卫生扫描：无平台密钥与 GitHub 令牌、无认证请求头、无本机回环主机名或回环/通配数字地址、无 40 位提交散列、无模板残留标记、无本机盘符路径。
- 许可证：代码与测试 MIT；任务文档、种子数据与手写界面文案 CC BY 4.0；第三方依赖许可见 `provenance/DEPENDENCIES.md`。

