# 契约：接口、数据、并发语义与页面可观测点

本契约固定三轮变更后系统对外的可观测行为。验收器只依赖本契约中的 HTTP 状态码、响应字段、排序、错误码、角色规则与 `data-testid`，不依赖内部表名、ORM 或事务实现；任何满足本契约的实现都应通过验收。

## 0. 三轮关系、取代关系与兼容矩阵

| 轮次 | 主题 | 与上一轮的关系 | 明确取代 | 必须保留 |
| --- | --- | --- | --- | --- |
| R1 | 勘误采编（录入/列表/筛选/采纳/拒绝+理由） | 新增 | 无 | 旧书目、印次、类别、CSV 导出、旧页面、旧测试 |
| R2 | 按印次管理：重印草稿、并入、锁定只读、历史 | 扩写 R1 的“采纳”语义 | “采纳即可全局生效”的隐含流程：只有已采且未并入任何印次的勘误能并入，已付印不可改 | R1 全部筛选、导出、拒绝理由与历史；旧 `/api/books`、`/api/printings` 字段语义（只可加可选字段） |
| R3 | 幂等并入、version 并发、单一归属、锁定事务、角色双端校验 | 在 R2 的并入/锁定上补并发与权限 | 无版本检查的并入/锁定、仅前端隐藏按钮的权限控制 | R1/R2 全部行为；旧接口与旧页面 |

接口兼容矩阵：

| 接口 | R1 后 | R2 后 | R3 后 |
| --- | --- | --- | --- |
| `GET /api/books`、`GET /api/books/{id}` | 原样 | 原样（允许追加可选字段） | 原样 |
| `GET /api/printings`、`GET /api/printings/{id}` | 原样 | 原样字段 + 新增可选 `version`、`basePrintingId` | 原样 |
| `GET /api/categories`、`GET /api/exports/books.csv` | 原样 | 原样 | 原样（登录角色可导出） |
| `POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/me` | 原样 | 原样 | 原样 |
| `POST/GET /api/books/{id}/errata`、`POST /api/errata/{id}/accept|reject` | 新增 | 原样 | 原样 |
| `POST /api/books/{id}/reprints`、`GET /api/reprints/{id}`、`GET /api/reprints/{id}/candidates`、`POST /api/reprints/{id}/apply`、`GET /api/books/{id}/history` | — | 新增 | apply 增加 `Idempotency-Key` 与 `version` 语义 |
| `POST /api/printings/{id}/lock` | — | 新增（R3 补版本/重号/并发/审计语义） | 最终语义见第 4 节 |

## 1. 通用约定

- 后端基础路径 `/api`；请求与响应均为 JSON（CSV 导出除外）。时间字段为 UTC ISO8601 字符串，以 `Z` 结尾。
- 登录：`POST /api/auth/login` body `{username,password}` → 200 `{user:{id,username,displayName,role}}`，并下发 `Set-Cookie: yebooks_session=...; HttpOnly; SameSite=Lax; Path=/`。失败 401 `{"detail":{"code":"invalid_credentials"}}`。`POST /api/auth/logout` → 204。`GET /api/auth/me` → 200 `{user}`，未登录 401。
- 角色：`editor`（编辑）、`chief`（主编）、`print_ops`（印务）。默认种子账号：`editor1`、`editor2`（编辑），`chief`（主编），`printops`（印务），密码均为 `yebooks-demo`。
- 错误响应统一为 `{"detail":{"code":"<snake_code>", ...附加字段}}`：参数校验失败 422；资源不存在 404；未登录 401（`unauthenticated`）；已登录但角色不符 403（`forbidden`）；业务状态/并发冲突 409；幂等请求头缺失等客户端错误 400。
- 分页参数：`page` 默认 1、最小 1；`pageSize` 默认 20、最小 1、最大 200（超过按 200 处理，并在响应 `pageSize` 回显实际值）。列表响应 `{items,total,page,pageSize}`，`total` 为过滤后的总条数（不受分页影响）。
- `GET` 列表类接口对所有已登录角色开放；写操作按第 4 节角色矩阵。

## 2. R1 勘误

勘误对象字段（所有返回勘误的接口一致）：

`id`（int）、`bookId`、`pageNo`、`lineNo`、`oldText`、`newText`、`category`（`typo|fact|layout|other`）、`note`（string）、`status`（`pending|accepted|rejected`）、`rejectReason`（string|null）、`createdBy`（username）、`reviewedBy`（username|null）、`reviewedAt`（string|null）、`createdAt`、`appliedAt`（string|null）、`appliedInPrintingId`（int|null）。

- `POST /api/books/{bookId}/errata`（editor）body：`{pageNo:int≥1, lineNo:int≥1, oldText:非空白, newText:非空白, category:typo|fact|layout|other, note?:string}`。成功 201，返回新勘误：`status="pending"`，`createdBy=当前用户名称`，`rejectReason/reviewedBy/reviewedAt/appliedAt/appliedInPrintingId` 均为 `null`。book 不存在 404 `book_not_found`；字段非法 422。
- `GET /api/books/{bookId}/errata?status=&category=&pageNo=&page=&pageSize=`：按 `(pageNo,lineNo,id)` 升序。响应 `{items,total,page,pageSize,counts:{pending,accepted,rejected}}`；`counts` 是该书**全书**三种状态的条数，不受 `status/category/pageNo` 过滤影响。`status`、`category` 传入非法枚举值 422；book 不存在 404 `book_not_found`。
- `POST /api/errata/{id}/accept`（editor）→ 200 更新后勘误：`status="accepted"`，`reviewedBy=当前用户`，`reviewedAt=now`，`rejectReason=null`。不存在 404 `errata_not_found`；当前不是 `pending` → 409 `invalid_transition`。
- `POST /api/errata/{id}/reject`（editor）body `{reason:string}`：`reason` 必填，去除首尾空白后非空、长度 ≤500；成功 200，`status="rejected"`，`rejectReason` 为去除首尾空白后的理由，并写 `reviewedBy/reviewedAt`。`reason` 缺失/空白/超长 422 且状态不变；不存在 404 `errata_not_found`；当前不是 `pending` → 409 `invalid_transition`。
- 拒绝理由一旦写入不可被后续操作改写；列表、重印详情、历史接口都必须原样返回该理由。
- 旧接口：`GET /api/books` 响应 `{items,total,page,pageSize}`（`pageSize` 默认 20），每项至少含 `id,title,author,isbn,category,createdAt` 且类型与取值语义不变；`category` 与 `q` 过滤保留（`q` 匹配书名/作者/ISBN 的子串，不区分大小写）。`GET /api/books/{id}` 404 `book_not_found`。`GET /api/printings?bookId=&status=` 返回 `{items,total}`，每项至少含 `id,bookId,printingNo,pages,trimSize,paper,status,lockedAt,createdAt`，允许追加可选 `version`、`basePrintingId`。`GET /api/categories` 返回 `{items:[{id,name}]}`。`GET /api/exports/books.csv?category=`（任意已登录角色）返回 `text/csv`，表头 `id,title,author,isbn,category`，按 id 升序，按 category 过滤。

## 3. R2 印次、并入与历史

印次对象字段：既有 `id, bookId, printingNo, pages, trimSize, paper, status, lockedAt, createdAt`，以及新增 `version:int`（草稿初始 1；每次成功并入或锁定 +1）、`basePrintingId:int|null`（新建重印时记录被复制版式基线的最新印次 id）。

- `POST /api/books/{bookId}/reprints`（chief）→ 201 新印次：取该书当前最新印次（`printingNo` 最大；并列取 `id` 最大）的 `pages/trimSize/paper` 复制；`printingNo = 最新.printingNo + 1`；`status="draft"`；`version=1`；`basePrintingId=最新印次.id`；`lockedAt=null`；`createdAt=now`。book 不存在 404 `book_not_found`；该书没有任何印次 → 409 `no_printing`。
- 可并入条件：勘误 `status="accepted"` 且 `appliedInPrintingId` 为 `null`，且与目标印次 `bookId` 相同。
- `GET /api/reprints/{printingId}`（任意已登录角色）→ 200：
  `{printing, book:{id,title}|null, locked:boolean, previous:{printingId,printingNo,status,lockedAt}|null, stats:{appliedInPrevious,appliedInDraft,pending,rejected}, applied:[erratum...]}`。
  - `previous`：优先 `printing.basePrintingId` 指向的印次；若为空则取同书 `printingNo` 小于当前的最大印次（`printingNo,id` 降序取一）；都没有则 `null`。
  - `stats.appliedInPrevious`：并入 `previous` 的勘误数（`previous` 为 `null` 时为 0）；`stats.appliedInDraft`：并入本印次的勘误数；`stats.pending`：同书 `status="accepted"` 且 `appliedInPrintingId` 为 `null` 的勘误数；`stats.rejected`：同书 `status="rejected"` 的勘误数。
  - `applied`：并入本印次的勘误（含 `appliedAt`、`appliedInPrintingId`），按 `(pageNo,lineNo,id)` 升序。
  - 印次不存在 404 `printing_not_found`。已锁定印次同样可读（`locked=true`）。
- `GET /api/reprints/{printingId}/candidates?category=&pageNo=&page=&pageSize=`（任意已登录角色）→ `{items,total,page,pageSize}`：满足可并入条件、同书，按 `(pageNo,lineNo,id)` 升序；`category` 与 `pageNo` 精确过滤；`total` 为过滤后总数。不存在 404。
- `POST /api/reprints/{printingId}/apply`（editor）。请求头 `Idempotency-Key` 必填（去除首尾空白后非空，原始长度 ≤128）。body `{errataIds:int[] (长度 1..200，元素互异、正整数), version:int≥1}`。处理规则：
  1. 缺头或空白 → 400 `idempotency_key_required`；头长度 >128 → 400 `idempotency_key_too_long`；body 非法（空数组、重复 id、非正整数、version<1、缺字段）→ 422。
  2. 幂等键 `(printingId, Idempotency-Key)` 持久化：（a）已有成功记录且请求体相同（`version` 相同且 `errataIds` 集合相同）→ 直接返回首次成功时的响应体与原状态码 200，不改变版本、不重复并入；（b）已有记录但请求体不同 → 409 `idempotency_conflict`；（c）无记录则继续。失败的请求（任何 4xx）不得写入幂等记录，修好后同键可重试。
  3. 印次不存在 → 404 `printing_not_found`；印次已锁定 → 409 `printing_locked`；`version` 与当前 `printing.version` 不一致 → 409 `version_conflict`，`detail.currentVersion=当前 version`。
  4. 任一 `errataIds` 不存在、不属于同一 `bookId`、非 `accepted`、或 `appliedInPrintingId` 非空 → 409 `errata_not_applicable`，`detail.errataIds` 列出这些不合规的 id；整批原子，不得部分并入。
  5. 成功：200 `{printingId, printingNo, version, appliedCount, applied:[erratum...], appliedAt}`。`version` 为新版本（原 version +1）；`applied` 为本次并入的勘误（按 `pageNo,lineNo,id` 升序，`appliedInPrintingId=printingId`，`appliedAt` 与响应 `appliedAt` 一致）；`appliedCount` 为本次条数。成功结果与幂等记录必须在同一事务提交。
- `GET /api/books/{bookId}/history`（任意已登录角色）→ 200 `{book, printings:[printing + errata:[并入该印次的勘误]], rejected:[同书 status="rejected" 的勘误（含 rejectReason）]}`。`printings` 按 `printingNo` 降序、`id` 降序；`errata` 按 `pageNo,lineNo,id` 升序；`rejected` 按 `pageNo,lineNo,id` 升序；book 不存在 404 `book_not_found`。已并入旧印次的勘误不出现在 `rejected`。
- “已并入任何印次”的勘误永久只属于该印次：即使该印次已锁定，也不能再并入新草稿；新草稿候选列表不包含它。

## 4. R3 并发、幂等、锁定与角色

角色矩阵（由 FastAPI 依赖强制，403 body `{"detail":{"code":"forbidden"}}`；未登录 401 `unauthenticated`）：

| 操作 | editor | chief | print_ops |
| --- | --- | --- | --- |
| 创建勘误、采纳、拒绝 | 允许 | 403 | 403 |
| 并入勘误 `apply` | 允许 | 403 | 403 |
| 新建重印草稿 | 403 | 允许 | 403 |
| 锁定印次 | 403 | 允许 | 403 |
| 读取书目/印次/类别/勘误/重印详情与候选/历史、CSV 导出 | 允许 | 允许 | 允许 |

- 并发并入：多个请求以同一 `version` 并发并入同一（或重叠）勘误集合时，恰好一个 200，其余必须 409（版本过期 → `version_conflict` 且 `currentVersion` 为最新版本；若在冲突检查前已判定勘误不可并入，则 `errata_not_applicable`）。失败方随后 `GET /api/reprints/{id}` 必须读到最新 `version` 与并入结果。成功请求使 `version` 恰好 +1，不得丢更新。
- 单一归属：同一勘误同一时刻只能属于一个印次。已有 `appliedInPrintingId` 的勘误再次并入任何印次 → 409 `errata_not_applicable`（`errataIds` 包含该 id）。
- `POST /api/printings/{printingId}/lock`（chief）body `{version:int≥1}`。在单个事务中依次重查并执行：
  1. 印次不存在 → 404 `printing_not_found`；已锁定 → 409 `already_locked`；`version` 与当前不一致 → 409 `version_conflict`，`currentVersion=当前 version`。
  2. 同一 `bookId` 存在另一个 `printingNo` 相同的印次 → 409 `duplicate_printing_number`，`conflictingPrintingId` 为另一印次 id。
  3. 并入集一致性校验（并入本印次的勘误必须仍为 authorized 状态；如检测到异常 → 409 `invalid_state`）。
  4. 成功 → 200 更新后印次：`status="locked"`、`lockedAt=now`、`version` 原值 +1。任一步失败不得留下部分状态（仍为 draft、version 不变）。
- 两主编并发（可用同一账号的两个会话，或两个主编账号）以同一 `version` 锁定同一印次：恰好一个 200，另一个 409（`already_locked`，或 `version_conflict` 且 `currentVersion` 为最新版本）。
- 锁定后只读：对该印次 `apply` → 409 `printing_locked`；再次 `lock` → 409 `already_locked`。待定（pending）勘误与尚未并入的 accepted 勘误保持原状态，留给后续重印草稿。

## 5. 前端页面可观测契约（React）

路由与守卫：未登录访问受保护页面一律跳到 `/login`；已登录但角色不符时，页面内渲染 `data-testid="forbidden"` 的“无权限访问此页面”，不得只隐藏按钮。

| 路由 | 允许角色 |
| --- | --- |
| `/login` | 未登录 |
| `/books`、`/books/:bookId`、`/printings`、`/books/:bookId/history` | 所有已登录角色 |
| `/books/:bookId/errata` | 仅 editor |
| `/books/:bookId/reprints` | 仅 chief |
| `/reprints/:printingId` | editor 与 chief（print_ops 显示 forbidden） |

保留的旧可观测点：登录 `login-form/login-username/login-password/login-submit/login-error`；顶部 `nav-books/nav-printings/nav-logout`；书目页 `books-filter-category/books-search/books-total`（文本 `共 N 本`）/`books-table`/`books-export`（href 为 `/api/exports/books.csv` 加可选 `?category=...`）/`book-row-{id}`；详情页 `book-title`、`printings-table`、`printing-row-{id}`；印次页 `printings-filter-status`、`printings-total`、`printings-table`、`printing-row-{id}`。

书目详情新增：`link-errata`（仅 editor 可见，指向 `/books/:id/errata`）、`link-reprints`（仅 chief，指向 `/books/:id/reprints`）、`link-history`（所有角色，指向 `/books/:id/history`）；草稿印次行内 `printing-workbench-{id}` 链接到 `/reprints/{id}`，锁定印次行内 `printing-history-{id}`。

勘误页（`/books/:bookId/errata`，editor）：
- `errata-page`、`errata-form`、`errata-page-no`、`errata-line-no`、`errata-old-text`、`errata-new-text`、`errata-category`（option value 为 `typo|fact|layout|other`）、`errata-note`、`errata-submit`；
- `errata-total` 文本 `共 N 条`；`errata-count-pending`、`errata-count-accepted`、`errata-count-rejected` 为数字；`errata-list`、`errata-row-{id}`、`errata-status-{id}` 文本为 `待核`/`已采`/`不采`；
- `errata-accept-{id}`；`errata-reject-{id}` → 点击后出现 `errata-reject-reason-{id}` 输入与 `errata-reject-confirm-{id}` 确认；已拒绝行有 `errata-reject-reason-text-{id}` 显示理由文本；已采纳行有 `errata-applied-{id}` 显示 `已并入印次 #N` 或 `未并入任何印次`；
- 筛选：`errata-filter-status`（value `pending|accepted|rejected|""`）、`errata-filter-category`、`errata-filter-page`；分页：`errata-prev-page`、`errata-next-page`、`errata-page-info` 文本 `第 p / tp 页`；每页 20 条；
- 提示：`errata-message`（成功消息，录入成功包含“待核”）、`errata-error`。

重印管理页（`/books/:bookId/reprints`，chief）：`reprints-page`、`reprint-create`（点击后新建草稿并进入其工作台 `/reprints/{newId}`）、`reprints-list`、`reprints-row-{id}`、`reprints-open-{id}`、`reprints-error`、`link-history`。

重印工作台（`/reprints/:printingId`，editor/chief）：
- `reprint-workbench`、`reprint-title`（含书名与第 N 次印次）、`reprint-version` 文本 `版本 N`、`reprint-locked`（锁定后可见，含“已锁定”与“只读”）、`reprint-message`、`reprint-error`；
- `reprint-stat-applied-previous`、`reprint-stat-applied-draft`、`reprint-stat-pending`、`reprint-stat-rejected` 为数字；`reprint-previous`；
- 已并入列表：`reprint-applied-list`、`reprint-applied-{id}`；候选：`reprint-candidates`、`reprint-candidates-total` 文本 `共 N 条`、`reprint-candidate-{id}`、`reprint-select-{id}`（checkbox）、`reprint-apply-{id}`（一键并入单条）、`reprint-apply-selected`（并入所选）；筛选：`reprint-filter-category`、`reprint-filter-page`；分页：`reprint-prev-page`、`reprint-next-page`、`reprint-page-info` 同步 `第 p / tp 页`；
- editor 在未锁定时可见并可用 `reprint-select-*`、`reprint-apply-*`、`reprint-apply-selected`；chief 不见这些控件，但在未锁定时可见 `reprint-lock`（`reprint-lock-hint` 可提示“锁定印次由主编操作”）。锁定后任何人都不见/不能用写入控件。
- 每次点击 apply 生成新的 `Idempotency-Key`；收到 409 时在 `reprint-error` 显示可见错误（版本冲突含“冲突”字样），并重新拉取详情与候选，使 `reprint-version` 更新为最新版本。

历史页（`/books/:bookId/history`，所有角色）：`history-page`、`history-title`、`history-printings`、`history-printing-{id}`、`history-errata-{id}`、`history-rejected`、`history-rejected-{id}`、`history-rejected-reason-{id}`、`history-error`。

请求次数约束：勘误页首屏只发 1 次列表请求（`GET /api/books/{id}/errata?...`，计数随列表响应返回，不额外请求计数）；每次翻页/改筛选再各发 1 次。工作台首屏详情 1 次 + 候选 1 次，翻页/筛选候选各 1 次。1,000 条勘误时每页仍为 20 条、请求次数不随数据量增加。

## 6. 数据与运行

- 默认种子 `workspace/yebooks/backend/seed_data/default.json`：3 本书、6 印次（2 已锁定）、18 条勘误（accepted 10 / pending 5 / rejected 3；已并入：1,2,3→印次 1；7,8→印次 3）、4 账号、3 类别。`python -m app.seed_cli --reset` 输出 `{"books":3,"categories":3,"errata":18,"lockedPrintings":2,"printings":6,"users":4}`，重复执行同值。
- 种子文件可换：`python -m app.seed_cli --reset --data <json>`；结构含 `categories`（名称数组）、`users`（id,username,password,displayName,role,createdAt）、`books`（id,title,author,isbn,category,createdAt）、`printings`（id,bookId,printingNo,pages,trimSize,paper,status,lockedAt,createdAt,可选 version/basePrintingId）、`errata`（id,bookId,pageNo,lineNo,oldText,newText,category,note,status,rejectReason,createdBy,reviewedBy,reviewedAt,createdAt,appliedAt,appliedInPrintingId）。id 可为本包以外的任意整数，代码不得硬编码演示种子的编号。
- 数据库默认 `backend/data/yebooks.db`，可用环境变量 `YBOOKS_DB_PATH` 覆盖；迁移必须可从空库 `alembic upgrade head` 成功，`seed_cli --reset` 会删除数据库文件后升级并写入种子。
- 前端 dev/preview 通过环境变量 `YBOOKS_API_ORIGIN` 指定 API 源（默认 `http://[::1]:8000`）。

