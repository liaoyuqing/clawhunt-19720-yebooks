# 产物来源说明

| 产物 | 作者 | 来源 | 许可证 |
| --- | --- | --- | --- |
| `task/brief.md`、`R1.md`、`R2.md`、`R3.md`、`contract.md` | 本次交付作者（资深工程师角色） | 原创撰写：基于虚构出版社场景设计的三轮需求变更与可观测契约 | CC BY 4.0 |
| `workspace/yebooks/backend/**`（`seed_data/default.json` 除外） | 本次交付作者 | 原创 FastAPI/SQLAlchemy/Alembic 初始工程；使用官方公开 API 编写，无复制代码 | MIT |
| `workspace/yebooks/backend/seed_data/default.json` | 本次交付作者 | 原创合成数据（书目、印次、勘误、账号）；书名/人名/文本全部虚构 | CC BY 4.0 |
| `workspace/yebooks/frontend/**` | 本次交付作者 | 原创 React/TypeScript/Vite 界面；系统字体，无外部图片/CDN | MIT |
| `solution/solution.patch`、`solution/README.md` | 本次交付作者 | 原创参考实现（在初始工程之上）；不引用外部项目代码 | MIT |
| `verifier/**` | 本次交付作者（验收器工程师角色，依据 `task/contract.md` 独立于参考实现编写） | 原创黑盒验收器与隐藏种子；只经公开 HTTP/页面观察 | MIT |
| `provenance/**`、`verification/**`、根 `README.md`、`LICENSE` | 本次交付作者 | 原创文档与实跑日志；日志由仓库命令真实生成 | CC BY 4.0 |
| `tools/check-package.mjs` | 本次交付作者 | 原创自检脚本 | MIT |

说明：参考解与验收器由同一交付方内的不同工程角色产出——验收器先按契约与三轮需求编写，再以参考解、初始态、10 个缺陷变体与另一个满足契约的实现（互斥锁串行化）校准；验收器未导入参考实现模块，也未读取其内部数据表。

