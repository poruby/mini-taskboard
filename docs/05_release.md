# 小步任务板 · 发布记录

> 状态：**发布准备中（Day 7）**
> 最后更新：2026-12-21

## 1. 发布目标

把 Day 6 验证通过的 `day6` 版本发布成一个可以公开访问的 Web 演示，并留下可核对的地址、版本、健康检查、已知限制和回滚方法。

- 发布版本：`v0.1.0`
- 公开地址：**待部署后填写**
- 平台：Render（免费 Web Service，Python 运行时）
- 入口：平台 HTTPS 网关 → FastAPI（同时托管页面与 `/api`）

## 2. 上线前检查

| 检查项 | 结果 | 证据 |
| --- | --- | --- |
| 自动化测试 | 通过 | `pytest -q` → 29 passed |
| 独立验证 | Go | `docs/04_bugs.md`，无未解决的 S1/S2 |
| Git 工作区 | 干净 | `git status` |
| 敏感文件 | 未发现 | `git ls-files` 中没有 `.env`、`data/*.db`、密钥 |
| 演示数据 | 仅测试数据 | 页面提示“无登录演示，请勿填写隐私信息” |

## 3. 构建与启动

Render 使用根目录的 `render.yaml`（Blueprint）：

```text
Build Command: pip install -r requirements.txt
Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
Health Check Path: /api/health
Python Version: 3.12.8
```

本地生产模式（需要 Docker Desktop）：

```powershell
docker compose up --build -d
```

## 4. 环境变量

| 变量 | 说明 | 默认 |
| --- | --- | --- |
| `DATABASE_PATH` | SQLite 文件路径 | `data/tasks.db` |
| `PORT` | 平台注入的监听端口 | 本地默认 8000 |
| `PYTHON_VERSION` | Render 构建使用的 Python 版本 | 3.12.8 |

没有密钥、Token 或账号信息。

## 5. 发布后冒烟测试

**待部署后填写真实结果。**

计划检查：

- 新浏览器打开公开地址，页面正常显示
- `https://<地址>/api/health` 返回 `{"status":"ok"}`
- 新增任务 → 刷新还在
- 标记完成 → 筛选正确
- 删除前确认 → 删除成功
- HTTPS 有效，部署日志无启动错误
- 手机宽度可用

## 6. 已知限制

- 没有登录，任何访问者可以读写同一份演示数据。
- Render 免费实例使用临时磁盘；重启、重新部署后 SQLite 数据可能被清空。
- 免费实例空闲后会休眠，首次访问可能较慢。
- 本地 Docker 容器未实际运行验证；本机验证使用 Nginx 1.30.9 替代，容器内路径与 upstream 不同但配置结构一致。
- 平台网关代替 Nginx 的静态托管、HTTPS 与入口转发；`infra/nginx.conf` 的限流与自定义安全头只在本地生产模式生效。

## 7. 回滚

- 代码回滚：`git checkout v0.1.0`（或上一个标签 `day6`）后重新部署。
- Render：在 Deployments 中选择上一个成功版本重新部署。
- 数据：演示数据可接受丢失；不要在此项目中保存真实数据。

## 8. 发布记录

| 时间 | 版本 | 动作 | 结果 |
| --- | --- | --- | --- |
| 2026-12-21 | v0.1.0 | 待发布 | 待填写 |
