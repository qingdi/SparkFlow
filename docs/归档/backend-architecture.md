# Backend 目录结构与架构分析

## 一、当前目录结构概览

```
backend/
├── main.py                 # FastAPI 入口、lifespan、CORS、全局异常
├── core/                   # 核心配置与日志
│   ├── config.py           # 配置（Settings、get_data_dir）
│   └── logging.py          # 日志
├── api/                    # HTTP 层
│   └── v1/
│       ├── router.py       # 聚合所有 endpoint 路由
│       └── endpoints/      # 按资源拆分的端点（统一放此目录）
│           ├── products.py
│           ├── scrape.py
│           ├── intelligence.py
│           ├── feedback.py    # 情报反馈（prefix /intelligence）
│           └── evolution.py   # 提示词演化（prefix /intelligence）
├── models/                 # Pydantic / 领域模型（请求响应、DTO）
│   ├── product.py
│   ├── content.py
│   └── intelligence.py
├── db/                     # 数据访问层（统一异步 AsyncSession）
│   ├── __init__.py         # 从 models  re-export，保持 from backend.db import X 可用
│   ├── models.py           # ORM 模型定义（Base、ProductDB、Intelligence*、ContentDB、Prompt*）
│   ├── connection.py       # PostgreSQL / Redis / ChromaDB / FileStorage 连接与初始化
│   ├── repository.py       # BaseRepository 泛型基类
│   ├── product_repository.py
│   ├── intelligence_repository.py
│   └── repositories.py     # 提示词/反馈仓储（异步：PromptTemplateRepository 等）
├── services/               # 业务逻辑层
│   ├── product_service.py
│   ├── product_scraper.py
│   └── intelligence/       # 情报子域
│       ├── coordinator.py, storage.py, analyzer.py, scorer.py, deduplicator.py
│       ├── fetchers/       # 数据源（Google News、GitHub Trending 等）
│       ├── scheduler.py, task_manager.py, websocket.py
│       ├── evolution_engine.py, prompt_evolution.py, prompt_manager.py
│       ├── enhanced_analyzer.py, keyword_analyzer.py
│       └── __init__.py
├── integrations/           # 外部集成
│   ├── llm/                # LLM 封装（create_llm，实际在用）
│   ├── twitter/            # 空或占位
│   ├── reddit/             # 空或占位
│   └── hackernews/         # 空或占位
├── cache/                  # Redis 缓存封装
│   └── redis_cache.py
├── vector/                 # 向量存储
│   └── chroma_store.py
├── agents/                 # 占位（__init__.py 为空）
├── utils/                  # 空目录
├── workflows/              # 空目录
├── tests/                  # 后端测试
├── requirements.txt
├── pyproject.toml
└── .env.example
```

---

## 二、架构合理性评估

### 做得好的地方

1. **分层清晰**
   - **api**：只做路由、参数校验、调用 service，不写业务逻辑。
   - **services**：业务逻辑与编排（如 IntelligenceCoordinator 协调 fetchers、scorer、analyzer、storage）。
   - **db**：连接、ORM 模型、Repository，与具体业务解耦。
   - **models**：Pydantic 与领域模型集中在 `backend/models`，与 `db` 的 ORM 分离，边界清楚。

2. **依赖方向正确**
   - 调用链：`api → services → db`，没有反向依赖。
   - `core`（config、logging）被各层使用，无循环依赖。
   - `integrations/llm` 仅被 services 使用，符合“外部依赖内聚”的用法。

3. **子域内聚**
   - `services/intelligence/` 把情报的采集、打分、分析、存储、调度、WebSocket、进化等收在一个包内，便于维护和测试。

4. **入口单一**
   - `main.py` 负责应用创建、中间件、路由挂载、lifespan（数据目录、DB 初始化），结构简单。

5. **配置与数据目录**
   - 配置集中在 `core/config.py`，`DATA_DIR` 可配置，便于部署。

---

### 可改进点

| 项目 | 说明 | 建议 |
|------|------|------|
| ~~**API 路由放置不一致**~~ | ~~`feedback.py`、`evolution.py` 在 `api/v1/` 下~~ | **已优化**：feedback、evolution 已移入 `api/v1/endpoints/`，与 products、scrape、intelligence 一致。 |
| ~~**db 层同步/异步混用**~~ | ~~同步 Session 与 AsyncSession 混用~~ | **已优化**：提示词/反馈相关仓储统一为异步（`repositories.py` 使用 AsyncSession）；`prompt_repositories.py` 已删除并合并进 `repositories.py`。 |
| ~~**db 模型全在 __init__.py**~~ | ~~模型与 re-export 混在一文件~~ | **已优化**：ORM 模型已拆到 `db/models.py`，`db/__init__.py` 仅做 re-export，保持 `from backend.db import ProductDB` 等用法不变。 |
| **空目录** | `agents/`、`utils/`、`workflows/` 基本为空。 | 若短期无规划，可在文档中标注“占位”；若确定不用，可删除并在需要时再建。 |
| **integrations 除 llm 外未用** | `twitter`、`reddit`、`hackernews` 未在代码中引用。 | 保留作占位或未来扩展均可；若长期不用可删或注明“预留”。 |

---

### 已修复问题

- **db.repositories 错误引用**：原 `from backend.db.models import ...`，但 `db` 包下无 `models` 子模块，已改为 `from backend.db import ...`，与 `db/__init__.py` 的导出一致。

---

## 三、数据流与层次关系（简要）

```
HTTP Request
    → api/v1 (router → endpoints / feedback / evolution)
        → services (ProductService, IntelligenceCoordinator, …)
            → db (Repository / connection) / integrations/llm / cache / vector
                → PostgreSQL, Redis, ChromaDB, 本地文件
```

- **config / logging**：被 api、services、db、integrations 使用，无反向依赖。
- **models**：被 api、services、db 使用，仅作数据结构与校验，不依赖业务或 DB 实现。

---

## 三.1 API 返回规范（/api/v1）

所有 `/api/v1` 下接口统一采用信封格式，便于前端统一处理。

| 场景 | HTTP 状态 | Body 格式 |
|------|-----------|-----------|
| 成功（有 body） | 200 / 201 | `{ "code": 0, "data": <业务数据>, "message": "ok" }` |
| 错误（4xx/5xx） | 4xx 或 5xx | `{ "code": <状态码>, "data": null, "message": "<错误说明>" }` |
| 无 body（如 DELETE 某资源） | 204 | 无 body，不包 envelope |

- 后端：成功时在 endpoint 内使用 `from backend.models.response import success`，返回 `success(data=...)`；错误由 `main.py` 全局 exception 处理，统一返回上述错误格式。
- 前端：`frontend/src/api/client.ts` 的 response 拦截器在 `code === 0` 时把 `response.data` 解包为 `body.data`，业务层继续用 `response.data` 取业务数据；错误时从 `message` 取提示并弹窗。

---

## 四、结论与建议

- **整体**：后端目录与分层是合理的，符合“API → Service → DB/Integration”的常见结构，子域（尤其是 intelligence）内聚度高，依赖方向正确。此前提到的 API 路由统一、db 全异步、ORM 拆到 models.py 均已完成。
- **建议**：保持当前分层；空目录与未用 integrations 按需保留或标注；其余见下节。

---

## 五、当前仍存在的问题与建议

| 类型 | 说明 | 建议 |
|------|------|------|
| **空目录** | `agents/`、`utils/`、`workflows/` 仅有空 `__init__.py` 或空目录；`integrations/twitter`、`reddit`、`hackernews` 为空。 | 若短期无规划，可在 README 或本 doc 注明「占位」；若确定不用可删除，需要时再建。 |
| **connection 双入口** | `get_db()` 与 `get_db_session()` 行为一致（均为 async  yield AsyncSession），仅用途不同（Depends vs 上下文管理器）。 | 可选：保留双名（当前做法）或统一为一个入口再薄封装，非必须改。 |
| **功能 TODO** | `evolution.py`、`prompt_manager.py`、`evolution_engine.py`、`intelligence.py` 等含 TODO（从 DB 取提示词、保存到 DB、自动评估等）。 | 属功能未实现，非架构问题；按产品优先级逐步实现即可。 |

**小结**：backend 目前**无严重架构或结构问题**，分层与依赖方向正确，db 已统一异步、ORM 已拆分。剩余为：空目录清理（可选）、可选统一 get_db 命名、以及按需求实现各处 TODO。
