# AI 增长合伙人 — 技术架构

> 本文档基于《AI增长合伙人-OKR拆分与实施路径》定义技术架构，包括分层、数据模型、Agent 链、编排与接口。不依赖任何既有系统，仅描述本产品所需的技术形态。

---

## 一、架构与 OKR 的对应关系

### 1.1 第一步（当前落地范围）

与产品规划一致，第一步只做四块：

| 模块 | 技术架构对应 |
|------|----------------|
| **产品管理** | 产品/版本/功能 数据模型与 API，供生成时组装「输入规格」 |
| **营销案例库管理** | 营销案例 数据模型与 API，支持 CRUD、按标签/关键词/向量检索，供 Marketing Agent 检索参考 |
| **提示词库管理** | 提示词/模板 数据模型与 API，支持 CRUD、按名称取最新或指定版本；Agent 调用时按 name 取 prompt，改 prompt 无需发版、可追溯 |
| **Marketing 文案 Agent** | 单 Agent：输入 = 产品+版本+功能；从营销案例库检索相关案例；从提示词库按名称取 prompt；LLM 结合「产品信息 + 检索结果」生成 1～3 条文案；输出固定 Schema |

**数据流**：选择产品 → 触发生成 → 从营销案例库检索 + 从提示词库取「营销文案生成」模板 → 将「输入规格 + 检索到的案例」填入 prompt 后交给 LLM → 解析并返回文案。

### 1.2 全阶段与架构对应

| OKR 阶段 | 技术架构对应 |
|----------|----------------|
| **P0** | 产品/版本/功能 模型与 API；**营销案例库** 模型与 API；**提示词库** 模型与 API；增长合伙人入口 API |
| **P1** | **Marketing 文案 Agent**（营销案例库检索 + 提示词库取 prompt + LLM 生成）、输入输出 Schema、生成接口 |
| **P2** | 编排引擎（LangGraph 等）、状态传递、两节点图 |
| **P3** | 四 Agent 图、全局状态、节点可观测 |
| **P4** | Strategist Prompt 与评估管线 |
| **P5** | 发布任务接口、指标回写、反馈注入 |

---

## 二、系统分层总览

```
┌─────────────────────────────────────────────────────────────────────────┐
│  接入层 (Entry)                                                          │
│  API / 前端触发「增长合伙人」运行；查询运行结果、中间节点输出               │
├─────────────────────────────────────────────────────────────────────────┤
│  编排层 (Orchestration)                                                   │
│  有向图：Strategist → Planner → Growth → Marketing；状态在节点间传递     │
├─────────────────────────────────────────────────────────────────────────┤
│  Agent 层 (Agents)                                                       │
│  四类 Agent：产品战略 / 产品演进 / 增长策略 / 营销执行；每节点 = LLM+Prompt+Tools │
├─────────────────────────────────────────────────────────────────────────┤
│  输入与上下文 (Context)                                                   │
│  产品 + 版本 + 功能（+ 可选目标用户、阶段、市场/竞品摘要）                  │
├─────────────────────────────────────────────────────────────────────────┤
│  存储层 (Storage)                                                        │
│  产品/版本/功能、营销案例库、提示词库、运行记录、各 Agent 输出、评估结果、发布任务与指标 │
└─────────────────────────────────────────────────────────────────────────┘
```

- **接入层**：暴露「提交一次增长合伙人运行」「查询某次运行结果/中间结果」等能力。
- **编排层**：负责任务图定义、节点执行顺序、状态传递与重试；不包含业务逻辑。
- **Agent 层**：每个节点是独立可测的单元，输入输出为结构化 Schema，内部为 LLM + Prompt + 可选 Tools。
- **输入与上下文**：来自 P0 的「产品+版本+功能」及可选扩展字段，作为整条链的共享输入。
- **存储层**：持久化输入、每次运行的全局状态与各节点输出，支撑查询、回溯与 P5 反馈。

---

## 三、数据模型（P0 输入与链内状态）

### 3.1 输入规格（增长合伙人链的入参）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `product_id` | string | 是 | 产品标识 |
| `product_name` | string | 否 | 产品名称（便于 Agent 阅读） |
| `version_name` | string | 是 | 当前版本名，如 v1.0、Beta |
| `features` | string[] 或 Feature[] | 是 | 本版本功能列表；可为纯文案或带描述的结构 |
| `target_audience` | string | 否 | 目标用户描述 |
| `stage` | string | 否 | 阶段，如 idea / mvp / growth |
| `market_summary` | string | 否 | 市场/竞品摘要（P3+ 供 Strategist） |

**Feature 结构（可选）**：`{ name: string, description?: string }`，便于 Agent 更好理解功能。

### 3.2 产品 / 版本 / 功能 实体（落库）

- **产品 (Product)**：id, name, 创建/更新时间等；与「版本」一对多。
- **版本 (Version)**：id, product_id, version_name, 创建/更新时间等；与「功能」一对多。
- **功能 (Feature)**：id, version_id, name, description（可选），顺序等。

API：产品的 CRUD、版本的 CRUD、某版本下功能的 CRUD；以及「按 product_id + version_id 取一份完整输入」供链使用。

### 3.3 营销案例库（第一步必选）

- **营销案例 (MarketingCase)**：id, title, content（正文）, type/category（类型或标签）, source（来源）, tags[]（可选）, 创建/更新时间等；支持全文或向量检索时增加 embedding 字段。
- **API**：营销案例的 CRUD；按标签/关键词/向量检索（返回若干条案例，供 Marketing Agent 作为 context）。
- **检索策略**：第一步可用「关键词 + 标签」检索；后续可加向量检索（需 embedding 与向量库）。

### 3.4 提示词库（第一步必选）

- **提示词 / 模板 (PromptTemplate)**：id, name（如 `marketing_copywriting`）, version 或 is_latest, content（system 或 system+user 模板，支持占位符如 `{{product_name}}`、`{{cases}}`）, description（用途说明）, 创建/更新时间等。
- **API**：提示词的 CRUD；按 name 取最新版本、或按 name+version 取指定版本；供各 Agent 调用时获取 prompt。
- **价值**：改 prompt 无需改代码与发版；可版本管理与回滚；运行记录可关联 prompt 版本便于追溯。

### 3.5 链内全局状态（编排层传递）

一次运行对应一条**运行记录**，并有一份**全局状态**在节点间传递，建议包含：

| 字段 | 说明 |
|------|------|
| `run_id` | 本次运行唯一标识 |
| `input` | 上述「输入规格」的 snapshot |
| `strategist_output` | Strategist 的结构化输出 |
| `planner_output` | Planner 的结构化输出 |
| `growth_output` | Growth 的结构化输出 |
| `marketing_output` | Marketing 的结构化输出 |
| `current_node` / `status` | 当前节点、运行中/成功/失败 |
| `error` | 若失败，错误信息 |
| `created_at` / `updated_at` | 创建与更新时间 |

各 Agent 的 **output** 均应为**固定 JSON Schema**，便于下游消费与存储。

---

## 四、四 Agent 链（P3 目标形态）

### 4.1 节点顺序与数据流

```
  [输入: 产品+版本+功能 + 可选 market_summary]
              │
              ▼
  ┌─────────────────────┐
  │  Strategist         │  输出：是否建议做 / 方向建议 / 风险点 / 替代方案（P4）
  └──────────┬──────────┘
              │ strategist_output
              ▼
  ┌─────────────────────┐
  │  Planner            │  输出：路线图摘要 / 功能优先级 / MVP 建议
  └──────────┬──────────┘
              │ planner_output
              ▼
  ┌─────────────────────┐
  │  Growth             │  输出：渠道、节奏、内容形态等营销策略
  └──────────┬──────────┘
              │ growth_output
              ▼
  ┌─────────────────────┐
  │  Marketing          │  输出：文案、图片建议、视频脚本等
  └──────────┬──────────┘
              │ marketing_output
              ▼
  [ 持久化运行记录 + 各段产出 ]
```

- 每个节点：**输入** = 全局状态中的 `input` + 上游所有已写入的 `*_output`；**输出** = 写入全局状态中对应字段。
- 编排层负责：按序调用节点、注入状态、捕获输出、持久化；支持单节点重试与跳过（如仅重跑 Marketing）。

### 4.2 各 Agent 输入输出 Schema（概要）

| Agent | 输入（从状态中取） | 输出（写入状态） |
|-------|--------------------|------------------|
| **Strategist** | input（含 product, version, features, 可选 market_summary） | recommendation: go/caution/no, direction, risks[], alternatives[] |
| **Planner** | input + strategist_output | roadmap_summary, feature_priority[], mvp_suggestion |
| **Growth** | input + strategist_output + planner_output | channels[], rhythm, content_formats[], strategy_notes |
| **Marketing** | input + growth_output（及可选上游） | copywriting[], image_suggestions[], video_scripts[] |

每个输出都应有**严格的 JSON Schema**，在实现时作为 Pydantic 模型或等价结构，便于校验与存储。

### 4.3 第一步：Marketing 文案 Agent 形态（P1）

当前仅实现 **Marketing 文案 Agent**，且不依赖 Growth 输出，而是依赖**营销案例库检索**：

- **输入**：产品+版本+功能（即 3.1 输入规格），由产品管理组装。
- **检索**：根据产品名、功能关键词、标签等从**营销案例库**检索 Top-K 条相关案例（K 可配置，如 5～10）。
- **Prompt**：从**提示词库**按名称（如 `marketing_copywriting`）取最新版模板，将「输入规格 + 检索到的案例」填入占位符得到最终 prompt。
- **生成**：将填入后的 prompt 交给 LLM，生成 1～3 条营销文案；输出格式固定（如 `{ "copywriting": [ { "title": "", "body": "" } ] }`）。
- **无编排**：单节点调用，无需 LangGraph；P2 再引入编排与多 Agent。

### 4.4 Agent 内部结构（通用）

- **LLM**：统一通过一层封装调用（如 OpenAI / 国产大模型），支持配置模型与参数。
- **Prompt**：每 Agent 一个 system prompt + 将「输入」格式化为 user/messages；Strategist 的 prompt 需显式包含「必须质疑、必须给替代方案」（P4）。
- **Tools**：可选。例如 Strategist 可接「搜索竞品/市场」、Marketing 可接「图片生成」等，初期可无 Tools，仅 LLM + Prompt。
- **输出解析**：LLM 返回文本后，经解析（JSON 提取 + Schema 校验）写入全局状态；解析失败则重试或标记运行失败。

---

## 五、编排层技术选型

### 5.1 推荐：LangGraph

- **形态**：有向图，节点为 Agent 调用，边为顺序依赖；状态为 TypedDict 或 Pydantic 模型，在节点间传递。
- **能力**：顺序链、条件分支（后续若需要）、human-in-the-loop（后续若需要）、检查点与重试。
- **与 OKR 对应**：P2 两段链 = 两节点图；P3 四 Agent = 四节点图；P5 可在图中增加「发布」节点或通过回调触发发布。

### 5.2 状态图定义（概念）

- **State**：即上文「链内全局状态」；每个节点为 pure function：`(state) -> partial_state_update`。
- **图**：START → strategist → planner → growth → marketing → END；无分支时均为顺序边。
- **持久化**：每节点执行后可将 state 写入 DB，便于「可查看中间结果」与断点续跑（若需要）。

### 5.3 替代方案

- 若暂不引入 LangGraph：可用**顺序 Pipeline**（顺序调用 4 个 Agent，内存中传递 state），先满足 P2/P3 功能，再迁移到图编排以便扩展条件与分支。

---

## 六、接入层（API 与入口）

### 6.1 核心接口

| 能力 | 方法 | 说明 |
|------|------|------|
| **提交一次运行** | POST | 入参：product_id, version_id 或直接传「输入规格」；返回 run_id，异步或同步可选。 |
| **查询运行结果** | GET | 入参：run_id；返回状态、各 Agent 输出、错误信息。 |
| **查询运行列表** | GET | 过滤条件：product_id、时间范围等；返回 run_id、状态、创建时间。 |

### 6.2 输入与运行的关系

- **方式 A**：请求体直接带「输入规格」 snapshot，不强制落库产品/版本/功能；运行记录中保存该 snapshot。
- **方式 B**：请求体带 product_id + version_id，服务端从 DB 组装「输入规格」再启动链；适合已做 P0 产品/版本/功能管理的场景。

两种方式可在同一 API 中兼容（例如有 version_id 则从 DB 拉取，否则用 body 中的 input snapshot）。

### 6.3 同步 vs 异步

- **同步**：请求阻塞至整链跑完或失败，返回完整 state；适合演示与调试。
- **异步**：请求立即返回 run_id，客户端轮询或 WebSocket 取结果；适合长耗时与前端体验。  
建议先实现同步，再增加异步与轮询/WebSocket。

---

## 七、存储层

### 7.1 实体与用途

| 存储内容 | 用途 |
|----------|------|
| 产品 / 版本 / 功能 | P0 输入管理、按版本组装输入 |
| **营销案例 (MarketingCase)** | P0 营销案例库管理、P1 Marketing Agent 检索来源 |
| **提示词 (PromptTemplate)** | P0 提示词库管理、各 Agent 按 name 取 prompt，可版本与追溯 |
| 运行记录 (Run) | 每次运行的 run_id、input snapshot、status、created_at、updated_at |
| 运行结果 (RunResult 或 State 表) | 各 Agent 输出、error、完整 state 的 JSON 或分列字段 |
| 评估结果（P4） | Strategist 输出的评估维度得分、是否含质疑/替代方案等 |
| 发布任务与指标（P5） | 采纳的文案/任务、渠道、指标回写 |

### 7.2 技术选型建议

- **关系型 DB**：产品、版本、功能、**营销案例**、**提示词**、运行记录、评估结果、发布任务与指标；便于查询与报表。营销案例若做向量检索，可加向量库（如 ChromaDB/ pgvector）存 embedding。
- **运行结果**：大 JSON 可存 PostgreSQL JSONB 或单独 blob，按 run_id 关联；若单条很大可考虑对象存储，DB 存指针。
- **缓存**：非必须；若同一 input 短时间重复运行可做幂等或短时缓存。

---

## 八、技术栈建议

| 层级 | 建议 | 说明 |
|------|------|------|
| 语言与运行时 | Python 3.10+ | 与 LangGraph、LLM SDK、数据层生态一致 |
| 编排 | LangGraph | 状态图、节点、状态传递、可观测 |
| LLM | 统一封装层 + 多后端 | OpenAI / 国产大模型；配置化 model、temperature、max_tokens |
| 数据校验与 Schema | Pydantic | 输入规格、各 Agent 输出、全局 State |
| 存储 | PostgreSQL + 可选 Redis | 主数据与运行记录；Redis 可选做队列/缓存 |
| API | REST（FastAPI 等） | 提交运行、查询结果、运行列表；后续可加 WebSocket |
| 前端 | 任选 | 产品/版本/功能录入、触发运行、展示各段产出与「建议做/替代方案」区块（P4） |

---

## 九、与 OKR 阶段的实现映射

| 阶段 | 实现要点 |
|------|----------|
| **P0** | 产品/版本/功能模型与 API；**营销案例库**模型与 API（CRUD、按标签/关键词检索，可选向量）；**提示词库**模型与 API（CRUD、按 name 取最新/指定版本）；「生成营销文案」入口 API（可先占位）。 |
| **P1** | **Marketing 文案 Agent**：从营销案例库检索相关案例 + 从提示词库取 prompt + 产品输入 → LLM 生成 1～3 条文案；输入输出 Schema 固定；支持「选产品 → 一键生成」并返回/落库。 |
| **P2** | 引入 LangGraph（或顺序 Pipeline）；两节点 A→B，state 含 input + A_output + B_output；入口触发整链并返回 state。 |
| **P3** | 四节点图；Strategist/Planner/Growth/Marketing 各实现为节点；全局 State 与持久化；接口返回完整四段产出。 |
| **P4** | Strategist system prompt 增加「必须质疑、必须替代方案」；评估维度与规则/人工校验；API 或前端区分展示建议做/谨慎/不做与替代方案。 |
| **P5** | 发布任务模型与 API；Marketing 产出 → 发布任务；指标回写模型与 API；Growth/Marketing 输入中可注入「上一轮指标」。 |

---

## 十、安全、限流与可观测

- **鉴权**：提交运行、查询结果、运行列表需身份或 API Key，避免滥用。
- **限流**：按用户/租户限制并发运行数或 QPS，保护 LLM 与下游。
- **可观测**：每次运行打 log（run_id、节点、耗时、token 用量）；可选 tracing 串联各节点；错误与解析失败告警。

---

## 十一、文档与后续

- 本文档与《AI增长合伙人-OKR拆分与实施路径》对齐：OKR 定「做什么」，本架构定「怎么实现」。
- 后续可拆出：  
  - **P0 接口与数据模型草案**（产品/版本/功能 + **营销案例** + **提示词** 表结构、API 明细）；  
  - **P1 Marketing 文案 Agent 规格**（检索策略、提示词占位符约定、输入输出 JSON Schema）；  
  - **各 Agent 输入输出 JSON Schema**（P2+）；  
  - **Strategist Prompt 与评估规则**（P4）。
