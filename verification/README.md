# 验证证据索引

所有数字均来自下列命令的原始输出（UTF-8 日志），时间、退出码与用例数未经改写；日志中的工作目录绝对路径已统一脱敏为 `<work>`。

## 证据目录

| 路径 | 内容 |
| --- | --- |
| `repro/ac1-check-package.txt` | 干净副本里 `node tools/check-package.mjs` 的真实输出（四部分 + 18 条种子勘误 + PASS） |
| `repro/ac2-initial-install-test-build.txt` | 第一轮（初始 workspace）干净目录：venv、pip 安装、alembic、两次 seed、旧 pytest、npm ci、旧 Vitest、typecheck、build 的完整输出与 EXIT 码 |
| `repro/ac2-reference-install-test-build.txt` | 第二轮（应用 `solution.patch` 后）：git apply、alembic 0002、两次 seed、旧 pytest、Vitest、typecheck、build 的输出与 EXIT 码 |
| `repro/ac2-dev-servers.txt` | `npm run dev`（Vite 5179 端口）+ `uvicorn`（8123 端口）实跑：FastAPI `/api/health` 200、Vite 首页含 title 与 meta charset、Vite `/api` 代理 200、`/login` SPA 路由 200 |
| `acceptance/verifier-run.txt` | `python verifier/run.py --app workspace/yebooks --skip-install` 完整输出：pytest 20 用例 + Playwright 默认种子 5 用例 + `@volume` 2 用例，末行 `VERIFIER api exit=0 ui exit=0 volume exit=0` |
| `acceptance/api-pytest-verbose.txt` | 验收器 pytest `-v` 输出：20 个用例名与 PASSED 结果 |
| `negative/starter-verifier.txt` | 反向对照：同一个 `run.py` 对初始 workspace 运行，验收失败（新接口/页面不存在） |
| `negative/mutants.txt` | 10 个缺陷变体（N1–N10）的变异点、运行命令、退出码与失败用例摘要 |
| `negative/mutants/*.log` | 每个变体的目标用例原始 pytest 输出 |
| `negative/alt-implementation.txt` | 另一正确实现（去掉 `BEGIN IMMEDIATE`，改用进程内互斥锁串行化并入/锁定）跑 `run.py` 的完整输出 |
| `ac5-provenance.txt` | 来源/授权核对与对象、路由、夹具指纹对照结果 |
| `hygiene-scan.txt` | 仓库与正文卫生扫描（密钥、认证请求头、本机回环与数字地址、40 位散列、模板残留标记、本机盘符路径） |

## 实测摘要（命令现算）

| 项目 | 初始态 | 参考解 |
| --- | --- | --- |
| 旧 pytest | 8 passed，EXIT=0 | 8 passed，EXIT=0 |
| Vitest | 4 passed，EXIT=0 | 7 passed，EXIT=0 |
| typecheck / build | EXIT=0 / EXIT=0 | EXIT=0 / EXIT=0 |
| seed reset 两次 | 同一计数 | 同一计数 |
| 验收器 pytest（隐藏种子） | 失败 | 20 passed，EXIT=0 |
| 验收器 Playwright（默认种子） | 失败 | 5 passed，EXIT=0 |
| 验收器 Playwright（@volume，1,000 条勘误） | 失败 | 2 passed，EXIT=0 |
| 缺陷变体 N1–N10 | — | 10/10 被验收器拒绝 |
| 另一正确实现 | — | 全部通过（见日志） |

## 复跑方式

见仓库根 `README.md` 与 `verifier/README.md`。要点：在干净副本里按初始 README 安装并跑旧测试；应用 `solution/solution.patch` 后再跑旧测试与验收器；反向对照直接对初始 workspace 跑验收器。

