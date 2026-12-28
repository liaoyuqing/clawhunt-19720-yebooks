# 页间书局 · 印次基线 × 增量勘误（FastAPI + React 需求变更题）

一题一件的完整任务包，同仓交付以下五部分：

| 目录 | 内容 |
| --- | --- |
| `task/` | 任务书 `brief.md`、三轮变更原文 `R1.md`/`R2.md`/`R3.md`、契约 `contract.md` |
| `workspace/yebooks/` | 初始工程：FastAPI + SQLAlchemy + SQLite（Alembic）+ React 18 + TypeScript + Vite；旧书目、印次、只读导出、旧测试可用 |
| `solution/` | 参考解 `solution.patch` 与 `README.md`（补丁 + 应用/启动说明） |
| `verifier/` | 独立黑盒验收器：pytest 接口套件 + Playwright 页面套件 + 隐藏种子 + 运行器 |
| `provenance/` | 来源、授权与依赖许可；`verification/` 实跑证据；`tools/` 自检脚本 |

## 做题入口（给被测工程师）

1. 读 `task/brief.md`、`task/R1.md` → `R3.md`、`task/contract.md`。
2. 在 `workspace/yebooks/` 内实现三轮需求变更（保留旧功能与旧接口）。
3. 用 `verifier/` 自测：通过即满足验收。

## 阅卷入口（给评测方）

- 初始态：`workspace/yebooks/`。参考态：把 `solution/solution.patch` 应用到 `workspace/yebooks/` 的副本（见 `solution/README.md`）。
- 验收命令：`python verifier/run.py --app <工作副本目录>`，输出 `VERIFIER api exit=0 ui exit=0 volume exit=0` 为通过。
- 反向对照：`python verifier/run.py --app workspace/yebooks`（初始态）应失败；`verification/negative/` 记录了 10 个缺陷变体、另一正确实现与初始态的实测结果。
- 证据与实测值见 `verification/README.md` 与 `verification/` 下日志；来源授权见 `provenance/`。

## 种子与演示账号

默认种子 `workspace/yebooks/backend/seed_data/default.json`：3 本书、6 个印次（2 个已锁定）、18 条合成勘误（已采 10 / 待核 5 / 不采 3；已并入 5 条）、4 个演示账号、3 个类别。
账号：`editor1`、`editor2`（编辑），`chief`（主编），`printops`（印务），密码均为 `yebooks-demo`。

## 自检

```bash
node tools/check-package.mjs
```

校验四部分与种子计数、参考解/验收器入口文件，退出码 0 为通过，并列出 `task/`、`workspace/yebooks/`、`solution/`、`verifier/` 与 18 条种子勘误。

