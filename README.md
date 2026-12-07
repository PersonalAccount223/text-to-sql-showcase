# 智数引擎 · Text-to-SQL

把经营分析问题转换成 SQL。完整项目用 LangGraph 编排字段、指标和枚举值召回，结合 MySQL 元数据筛选 Schema、补齐关联上下文，再生成 SQL 并流式返回进度。

**[核心源码](source/README.md) · [系统截图](assets/system-frontend.png) · [在线演示](https://personalaccount223.github.io/text-to-sql-showcase/) · [项目复盘](#项目复盘)**

打开演示即可查看汇总结果、命中订单和案例 SQL，并下载 CSV。切换到「执行过程」可回看并行召回、预检和修正。克隆后也可以直接打开 `docs/index.html`，用模拟数据在浏览器离线运行。

![智数引擎原 Vue 前端，显示问数对话、步骤进度和查询结果表格](assets/system-frontend.png)

上图为原项目的 Vue 前端，使用模拟 SSE 响应截取。[在线演示界面截图](assets/workflow.png)

```mermaid
flowchart LR
    Q[自然语言问题] --> K[提取关键词]
    K --> V[Qdrant 字段和指标召回]
    K --> E[Elasticsearch 枚举值召回]
    V --> M[结合 MySQL 元数据补充上下文]
    E --> M
    M --> G[生成 SQL]
    G --> P[EXPLAIN 预检]
    P -->|通过| R[执行]
    P -->|报错| C[带错误反馈重写]
    C --> R
```

## 项目复盘

自然语言问数容易在字段、指标口径和存储值上出错。系统并行召回这三类信息，先缩小可用表和字段，再把相关上下文交给模型。若 SQL 预检报错，工作流会把错误交给修正节点。 [LangGraph 工作流](source/app/agent/graph.py) · [问数 API](source/app/api/routers/query_router.py)

在 100 道自建题和模拟数仓上，完整链路的执行结果匹配率为 98%，全量 Schema 提示基线为 78%，移除 Elasticsearch 枚举值召回后为 79%。网页使用更小的模拟数据，适合核对节点行为和查询结果。 [评测汇总](evaluation.md)
