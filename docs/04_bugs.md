# 小步任务板 · 独立验证报告

> 验证日期：2026-12-21（Day 6）
> 复验日期：2026-12-21（类型修复与指定 UI 项）
> 验证角色：验证 Agent
> 验证对象：`app/`、`web/`、`tests/`、Nginx 入口（局部）、发布配置（静态审查）

## 1. 环境与可验证范围

### 1.1 环境

- Windows；当前 8000 为 FastAPI/Uvicorn，8080 为 Nginx 反向代理。
- 项目 `.venv` 为 Python 3.11.5。Dockerfile 指定 Python 3.12；本地 3.11 环境与文档的 3.12 存在差异，不属于产品代码缺陷。
- Docker、WSL 未安装，Dockerfile / compose.yaml / 容器内 Nginx 只能静态审查，不能构建运行。
- 未停止或重启现有 8000 / 8080 服务，未删除主数据库 id=2、id=4。
- 所有破坏性测试均使用临时 `DATABASE_PATH` 和临时端口；复验使用临时后端 8011 与临时数据库。
- 临时同源测试页和临时浏览器驱动文件均不属于业务代码，验证结束后已删除。
- 本验证未修改 `app/`、`web/` 业务代码或 `tests/`；实现者新增的 10 个回归测试已由本验证独立执行。

### 1.2 已执行的验证手段

| 手段 | 用途 | 结果 |
| --- | --- | --- |
| `pytest -q`（复验） | 执行现有 29 个测试 | `29 passed, 1 warning` |
| 真实 HTTP（临时 8011） | 复核 `due_date`、`done` 类型修复及 CRUD | 见 BUG-01 / BUG-02 复验证据 |
| Edge 159 headless + CDP | 实际点击筛选、处理原生 confirm、模拟 API 失败、375px 布局、采集异常 | A9 / A13 / A17 / A20 / A22 均有 DOM / 网络证据 |
| Edge 159 headless（`--dump-dom`） | 首轮实际页面渲染后的 DOM | 空状态、任务渲染、统计、标题文本转义、日期显示 |
| Nginx 1.30.9 | 8080 入口健康、静态页、响应头；8081 等价临时入口 | 200，安全响应头存在 |
| Git 检查 | `git ls-files`、`.gitignore`、跟踪路径扫描 | 未发现被跟踪的 `.env`、数据库、密钥文件 |

### 1.3 测试审查

复验时 `pytest -q` 为 **29 passed**。新增回归测试覆盖：

- `due_date`：`"2026-12-20T00:00:00"`、`0`、`"1766188800"`、`True` 均返回 422，且不新增任务（4 个参数）。
- `title`：数字标题返回 422。
- `done`：`1`、`0`、`"true"`、`"false"`、`null` 均返回 422，且任务状态不变（5 个参数）。

仍存在的主要测试缺口：

- 自动化测试仍全部是 API / TestClient 测试；页面交互没有进入 `tests/`，本次验证依靠一次性 Edge CDP 脚本。
- A7 现有测试断言新任务 id 顺序，没有构造不同 `created_at` 验证 `created_at DESC, id DESC`。
- 没有断言响应体恰好只有 5 个契约字段、`created_at` 为合法 ISO 8601、`Content-Type` 等细节。
- A16 的真实进程重启、Docker/Compose 仍不在现有测试范围内。

## 2. A1–A24 结果摘要

状态统计：**通过 13 项，部分通过 11 项，未验证 0 项**。

| 编号 | 状态 | 验证结果与证据 |
| --- | --- | --- |
| A1 | 通过 | 现有 pytest 通过；真实 HTTP `GET /api/health` 在 8000、临时 8011、Nginx 8080 均返回 200 `{"status":"ok"}`。 |
| A2 | 部分通过 | 临时空库新增返回 201；`"  交水费  "` 返回 `"交水费"`；返回字段为 `id/title/due_date/done/created_at`，`created_at` 为 `2026-12-21T04:22:38.351000Z`；列表新任务在前；Edge 渲染 DOM 中标题、日期正确。**未实际点击页面“添加任务”按钮**。 |
| A3 | 部分通过 | API 空标题/纯空格返回 422（pytest）；数据库未新增。页面 client-side 错误未实际点击验证。 |
| A4 | 通过 | 现有 pytest 80 字符标题 201；API 路径直接执行也通过。 |
| A5 | 部分通过 | 现有 pytest 81 字符标题 422；页面错误提示未实际点击验证。 |
| A6 | 部分通过 | 不填日期 201、`done` 默认 false；合法日期 201；`2026-02-31`、`12/20/2026` 返回 422；Edge DOM 正确显示 `2026-12-20`。BUG-01 修复后，datetime、数字时间戳字符串、数字 0、`True` 均 422。非法日期无法通过浏览器原生 date 控件输入，页面 422 提示未实际触发。 |
| A7 | 通过 | 直接创建三条任务后 GET 顺序为新到旧；现有 pytest 覆盖先后创建顺序；数据库排序语句为 `created_at DESC, id DESC`。 |
| A8 | 通过 | Edge 实际加载 3 条任务（2 未完成、1 已完成）的页面 DOM：`count-all=3`、`count-open=2`、`count-done=1`。 |
| A9 | 通过 | Edge CDP 实际点击：点“已完成”只显示已完成任务；点“未完成”只显示 2 条未完成任务；全部未完成时点“已完成”，显示 `这个筛选下没有任务`，列表隐藏、加载隐藏，统计 3/3/0，不显示全局空状态。 |
| A10 | 部分通过 | API PATCH true 返回 200，pytest 通过；Edge 渲染已完成任务带 `is-done` 类。页面勾选、数量刷新、刷新后保持未实际点击。 |
| A11 | 部分通过 | API PATCH false 返回 200，pytest 通过；页面取消勾选未实际点击。 |
| A12 | 部分通过 | API DELETE 204、后续 404、列表消失由 pytest 覆盖；A13 已实测原生确认框被触发；页面确认框“确认”分支及 UI 消失未实际点击。 |
| A13 | 通过 | Edge CDP 实际点击删除并在原生 confirm 对话框选择取消：捕获对话框 `确定删除“筛选未完成1”吗？\n删除后不能恢复。`；未发出 DELETE 请求；任务仍在，数量 3→3。 |
| A14 | 通过 | 现有 pytest：PATCH/DELETE 不存在 id 均 404，响应 `{"detail":"任务不存在"}`。 |
| A15 | 部分通过 | Edge 加载临时数据库已有任务并渲染成功（等价于重新获取列表）；浏览器刷新事件本身未执行点击。 |
| A16 | 部分通过 | TestClient 关闭并重开应用后数据仍在；真实 8011 进程停止/重启未执行。 |
| A17 | 通过 | Edge CDP 阻断 `/api/*` 后重新加载页面，实际显示“暂时没连上服务”“无法连接服务，请确认后端已启动。”，重试按钮可见；解除阻断并点击“重试”后任务列表恢复为 3 条。未真实停止后端进程，用网络层失败模拟。 |
| A18 | 通过 | API 保存原始 XSS 字符串；Edge 实际渲染 DOM 中标题为 `&lt;img src=x onerror=alert('xss')&gt;`，没有真实 `<img>` 子元素；未观察到脚本执行。 |
| A19 | 通过 | 现有 pytest：创建 `'); DROP TABLE tasks; --` 后表仍存在，可继续创建并查询。 |
| A20 | 通过 | Edge 设备指标宽 375px：`innerWidth=375`、`htmlScrollWidth=375`、`bodyScrollWidth=375`；13 个关键元素的边界均未越出视口，`outsideViewport=[]`。 |
| A21 | 部分通过 | Edge DOM 中 `.demo-pill` 存在且未被 hidden，文案为“无登录演示，请勿填写隐私信息”；“显著”视觉强弱未人工判断。 |
| A22 | 部分通过 | 正常加载、筛选、取消删除过程中：`Runtime.exceptionThrown=0`、控制台 error=0、Log error=0；捕获的 API 响应均为 `GET /api/tasks 200`。该轮未在浏览器中重放 POST/PATCH/DELETE 成功路径，状态码由 API 测试覆盖。 |
| A23 | 通过 | `git ls-files` 未发现 `.env`、`data/*.db`、密钥或真实隐私文件；`.gitignore` 已忽略 `.env*`、`data/*.db`、`.venv`。工作区 `AGENTS.md` 有既有未提交改动（非本验证写入），不包含密钥。 |
| A24 | 通过 | 现有 pytest：POST 带 `done`、PATCH 带 `title`、PATCH 缺 `done` 均 422；未修改未声明字段。复验后 PATCH 额外将 `done` 类型收紧为严格布尔，非布尔值 422。 |

### 2.1 入口与发布配置附加检查

| 项目 | 结果 |
| --- | --- |
| 现有 8080 Nginx 静态页 | `GET /` 200，返回 `index.html` |
| 现有 8080 `/api/health` | 200 `{"status":"ok"}`，代理正常 |
| 安全响应头 | 8080 返回 `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy: no-referrer`、`Permissions-Policy: camera=(), microphone=(), geolocation=()` |
| 临时 8081 Nginx | 使用等价配置成功托管静态页并代理临时后端，健康检查 200 |
| 限流 | 未实际制造 429；配置静态存在 `rate=10r/s`、`burst=20` |
| Docker / Compose | **未验证**：本机无 Docker/WSL；镜像构建、容器内启动、卷持久化、容器重启、8000 是否仅内网暴露均不能执行 |
| 公开部署 / 手机真实浏览器 | **未验证**（Day 7 发布前检查） |

## 3. Bug 清单

### BUG-01（S3）截止日期校验过宽，接受非 `YYYY-MM-DD` 的日期时间/时间戳

- 编号：BUG-01
- 严重度：S3（非阻断）
- 状态：**Fixed**
- 位置：`POST /api/tasks` 的 `due_date` 校验
- 修复内容：增加 `mode="before"` 校验器，只接受 `^YYYY-MM-DD$` 字符串，再交给 `date.fromisoformat` 验证真实日期；不再接受 datetime 字符串、数字或时间戳。
- 原复现（修复前）：`due_date` 为 `"2026-12-20T00:00:00"`、`0`、`"1766188800"` 时返回 201 并规范化成日期。
- 预期：以上均返回 422；合法的 `YYYY-MM-DD` 仍返回 201；数据库不新增任务。
- 复验证据（临时 8011 + 临时数据库，真实 HTTP）：

```text
POST due_date "2026-12-20T00:00:00" -> 422
POST due_date 0                     -> 422
POST due_date "1766188800"          -> 422
POST due_date true                  -> 422
POST due_date "2026-12-20"          -> 201
POST due_date "2026-02-31"          -> 422
POST due_date "12/20/2026"          -> 422
```

- 回归测试：`test_create_rejects_non_date_due_date_values`（4 个参数），`pytest -q` 通过。
- 结论：修复有效，原问题关闭。

### BUG-02（S3）`PATCH done` 接受非布尔值

- 编号：BUG-02
- 严重度：S3（非阻断）
- 状态：**Fixed**
- 位置：`PATCH /api/tasks/{id}` 请求体 `done`
- 原复现（修复前类型探针）：`{"done": 1}`、`{"done": "true"}` 返回 200，被自动转换成布尔值。
- 预期（`docs/02_model.md` §2.3）：`done` 必须是布尔值；`1`、`0`、`"true"`、`"false"`、`null` 均返回 422，任务状态不变；`true` / `false` 正常返回 200。
- 修复内容：`TaskUpdate.done` 使用 `StrictBool`。
- 复验证据（临时 8011 + 临时数据库，真实 HTTP）：

```text
PATCH done 1     -> 422
PATCH done 0     -> 422
PATCH done "true"  -> 422
PATCH done "false" -> 422
PATCH done null    -> 422
PATCH done true    -> 200 done=true
PATCH done false   -> 200 done=false
```

- 回归测试：`test_patch_requires_strict_boolean_done`（5 个参数），`pytest -q` 通过。
- 复核当前 8000 服务：`PATCH /api/tasks/999999 {"done":1}` 返回 422（修复前的旧代码会先接受布尔值再返回 404），未触碰主数据。
- 结论：修复有效，原问题关闭。

当前未发现 S1、S2 级产品缺陷，BUG-01 / BUG-02 均已关闭。

## 4. 关键证据摘要

### 4.1 回归测试

```text
$ .\.venv\Scripts\python.exe -m pytest -q
.............................                                            [100%]
29 passed, 1 warning in 1.21s
```

警告为 FastAPI/Starlette 关于 httpx TestClient 的弃用提示，不是业务失败。

### 4.2 类型修复真实 HTTP 证据

```text
due "2026-12-20T00:00:00" -> 422
due 0 -> 422
due "1766188800" -> 422
due true -> 422
due "2026-12-20" -> 201
done 1/0/"true"/"false"/null -> 422
done true/false -> 200
```

### 4.3 指定 UI 项 Edge CDP 证据

- A9：筛选实际点击，完成筛选 1 条、未完成筛选 2 条；无结果时 `empty-title="这个筛选下没有任务"`、`listHidden=true`、`loadingHidden=true`。
- A13：原生 `confirm` 对话框实际弹出并被取消；消息为“确定删除“筛选未完成1”吗？\n删除后不能恢复。”；`deleteRequests=[]`，任务仍在，数量保持 3。
- A17：阻断 `/api/*` 后页面显示错误标题和可读消息，重试按钮可见；解除阻断并点击重试后，错误隐藏、列表恢复、任务数 3。
- A20：375px 下 `innerWidth=375`、`htmlScrollWidth=375`、`bodyScrollWidth=375`，关键元素越界数 0。
- A22：正常加载、筛选、取消删除期间无运行时异常、无控制台 error、无 Log error；捕获的 API 响应为 `GET /api/tasks 200`。

### 4.4 首轮实际页面渲染证据

Edge 159.0.4402.55 headless 打开临时 8081 页面（数据由临时 8011 API 创建），`--dump-dom` 证据：

```html
<strong class="stat-number" id="count-all">3</strong>
<strong class="stat-number" id="count-open">2</strong>
<strong class="stat-number" id="count-done">1</strong>
...
<li class="task-item is-done" ...>
  <p class="task-title">&lt;img src=x onerror=alert('xss')&gt;</p>
</li>
```

同时观察到：

- 空数据库页面：`loading-state` 隐藏、`empty-state` 可见、标题“还没有任务”、统计 0/0/0。
- 3 条任务页面：标题新到旧；`交水费` 带 `2026-12-20`；XSS 标题以实体转义显示，没有真实 `<img>` 元素。

### 4.5 Git / 数据保护

- `git ls-files` 未包含 `.env`、`data/*.db`、`*.sqlite`、密钥文件。
- 主数据库现有任务 id=2、id=4 始终保留；本次未对其做删除。
- 临时任务均在临时数据库中，已随临时数据库清理。

## 5. 未验证项

1. **Docker / Compose 实机运行**：镜像构建、容器内启动、卷数据持久化、容器重启、8000 端口隔离。
2. **真实进程停止/重启（A16、A17 的进程级场景）**：A17 用网络层阻断 API 验证了页面错误与重试；未真实停止 8000/临时 8011，未验证容器/进程重启。
3. **浏览器中尚未重放的页面点击**：添加按钮、复选框勾选/取消、删除确认框“确认”分支；对应 A2/A3/A5/A6/A10/A11/A12 的页面部分仍为部分通过。
4. **A22 网络侧完整主流程**：控制台异常已验证；该轮未在浏览器中重放 POST/PATCH/DELETE 成功路径。
5. **Nginx 限流触发 429**：只确认配置存在，未压测。
6. **公开部署与手机真机访问**：尚未到 Day 7 发布阶段。

以上未验证项不构成已发现的产品缺陷，但不能把它们写成“已通过”。

## 6. 最终结论

**Go。**

理由：BUG-01、BUG-02 均已修复并由临时服务真实 HTTP 复验；`pytest -q` 29 passed；本次要求的 A9、A13、A17、A20 已取得真实浏览器 DOM/网络证据，A22 控制台异常采集通过；A1–A24 中 13 项通过、11 项部分通过、0 项未验证；无未解决的 S1/S2 缺陷。

保留条件：

- 当前结论只覆盖本次本地验证范围，不等于 Docker/Compose 或公开部署已放行。
- 进入 Day 7 前建议补做剩余浏览器点击回归（添加、勾选、删除确认）与真实容器运行检查；当前 A2/A3/A5/A6/A10/A11/A12/A15/A16/A21/A22 仍不能宣称完全独立通过。
- 主数据库 id=2、id=4 已保留，现有 8000/8080 服务未停止或重启。
