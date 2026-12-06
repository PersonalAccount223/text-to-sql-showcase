# 智数引擎源码

这是从本地 Text-to-SQL 项目整理的源码副本，保留 FastAPI、LangGraph 节点、检索仓储、元数据构建、SSE 和 Vue 前端。

| 想看什么 | 入口 |
| --- | --- |
| 字段、指标和枚举值如何召回 | [LangGraph](app/agent/graph.py)、[节点目录](app/agent/nodes/)、[仓储目录](app/repositories/) |
| SQL 生成、预检与回退 | [提示词](prompts/)、[预检节点](app/agent/nodes/validate_sql.py)、[修正节点](app/agent/nodes/correct_sql.py) |
| API、服务与进度推送 | [FastAPI 入口](main.py)、[问数路由](app/api/routers/query_router.py)、[问数服务](app/services/query_services.py) |
| 元数据与界面实现 | [元数据定义](conf/meta_config.yaml)、[初始化脚本](app/scripts/build_meta_knowledge.py)、[Vue](data-agent-fronted/src/App.vue) |

## 本地启动

完整链路需要自备 MySQL、Qdrant、Elasticsearch、兼容的 Embedding 服务和模型 API。从 `source` 目录将 `.env.example` 复制为 `.env`，填入服务配置。按 `meta.sql`、`dw.sql`、`seed.sql` 的顺序执行 [fixtures](fixtures/)，初始化模拟库。数仓账号在问数运行时使用只读权限。Elasticsearch 的中文分析插件应与构建逻辑匹配。

```powershell
conda run -n py312 python -m pip install -r requirements.txt
Copy-Item .env.example .env
conda run -n py312 python -m app.scripts.build_meta_knowledge -c conf/meta_config.yaml
conda run -n py312 python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

前端在 `data-agent-fronted` 目录运行 `npm ci` 和 `npm run dev -- --configLoader native`，开发代理连接本机 API。也可用 `npm run build -- --configLoader native` 验证前端构建。无需依赖服务的版本见 [静态演示](../docs/index.html)。
