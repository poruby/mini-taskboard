# 小步任务板

一个不用登录、打开就能用的单人任务板：写下任务，完成后勾选，不再需要就删除。数据保存在 SQLite，刷新页面和重启服务后仍在。

> **无登录演示，请勿填写隐私信息。** 所有访问者读写同一份任务列表，只适合放测试数据。

![小步任务板截图](docs/screenshot.png)

## 在线地址

**待部署**（Day 7 上架后更新）。本地生产模式入口：`http://127.0.0.1:8080/`。

## 功能

- 新增任务：标题 1–80 字，截止日期可选（`YYYY-MM-DD`）
- 查看全部任务，按“全部 / 未完成 / 已完成”筛选
- 统计全部、未完成、已完成数量
- 勾选标记完成，再次勾选恢复未完成
- 删除前确认，删除后不可恢复
- 加载中、空列表、筛选无结果、接口失败、提交中状态
- 标题按纯文本渲染，防止 HTML/脚本注入
- 手机宽度可用

## 技术栈

| 层 | 选择 |
| --- | --- |
| 前端 | 原生 HTML + CSS + JavaScript（无框架、无 CDN） |
| 后端 | Python 3.12 + FastAPI + Uvicorn |
| 数据库 | SQLite |
| 中间件 | Nginx：静态页面、`/api/` 反向代理、限流、安全响应头 |
| 测试 | pytest + httpx |
| 运行 | Git、Docker Compose |

```text
浏览器 → Nginx :8080 → /         → web/ 静态页面
                     → /api/...  → FastAPI :8000 → SQLite
```

## 本地运行

### 方式一：直接运行（最快）

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

打开 `http://127.0.0.1:8000/`，接口文档在 `http://127.0.0.1:8000/api/docs`。

数据库默认写入 `data/tasks.db`，可用环境变量 `DATABASE_PATH` 覆盖。

### 方式二：本地生产模式（Nginx + 后端）

需要 Docker Desktop 与 Docker Compose：

```powershell
docker compose up --build -d
docker compose ps
```

打开 `http://127.0.0.1:8080/`。后端 8000 不向宿主机暴露，只有 Nginx 的 8080 是对外入口。

```powershell
docker compose logs --tail=50 api gateway
docker compose down        # 停止，保留数据卷
docker compose down -v     # 停止并删除数据卷（会删数据）
```

## 运行测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

当前 **29 passed**。测试使用临时数据库，不会污染 `data/tasks.db`。

## 目录结构

```text
AGENTS.md                  Agent 小队共享规则
agents/                    六个角色岗位说明
app/                       后端：FastAPI、SQLite 访问层
web/                       前端：单页任务板
tests/                     pytest 自动化测试
infra/nginx.conf           Nginx 网关配置
docs/00_brief.md           项目一页纸
docs/01_PRD.md             需求与验收
docs/02_model.md           数据模型与接口契约
docs/03_acceptance.md      验收清单 A1–A24
docs/04_bugs.md            独立验证报告
docs/05_release.md         发布记录
docs/log.md                每日学习日志
Dockerfile / compose.yaml  本地生产模式
render.yaml                Render 部署配置
```

## Agent 小队工作流

```text
意图 → 建模 → 后端 + 数据库 → 前端联调 → 中间件 → 独立验证 → 上架 → 复盘
```

- **总控**：定范围、写 PRD、拆任务
- **建模**：字段、接口契约、验收清单
- **后端**：API、SQLite、pytest
- **前端**：页面与联调
- **验证**：独立测试、bug 清单、Go/No-Go
- **发布**：Nginx、Docker、部署、README

共享规则、角色说明和交接格式都在 `AGENTS.md` 与 `agents/` 中。核心原则：单一写手、证据优先、改契约/加依赖/删数据/公开上线必须人类批准。

## 已知限制

- **没有登录**：任何人都能修改公开演示数据，只放测试数据。
- **免费平台可能丢数据**：Render 免费实例使用临时磁盘，重启或重新部署后 SQLite 文件可能被清空。
- **免费实例会休眠**：一段时间无人访问后第一次打开可能较慢。
- **Docker 未在本机实机验证**：Day 5 在无 Docker 的 Windows 上用本地 Nginx 做了等价验证，容器构建和卷持久化仍需在安装 Docker 的环境补做。
- **不支持编辑**：标题和日期创建后不能修改；只支持完成/取消完成和删除。
- **没有搜索、分页、多用户**：本周 MVP 范围之外。

## 发布与回滚

详见 [docs/05_release.md](docs/05_release.md)。回滚到上一个标签：`git checkout day6`（或对应版本标签），重新部署即可。

## 许可

学习演示项目，可自由参考复用。
