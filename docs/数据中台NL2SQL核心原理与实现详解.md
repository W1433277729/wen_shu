# 数据中台 NL2SQL 项目核心重点：原理与实现详解

> 本文档是 [数据中台NL2SQL项目面试介绍.md](./数据中台NL2SQL项目面试介绍.md) 的配套深度学习与复习手册。  
> **定位**：无需回头翻源码，**少代码、偏大白话原理 + 数据结构清单 + 端到端实例推演**，把口述稿里每一个模块讲清楚 **「存什么 / 怎么来的 / 怎么存的 / 怎么跑的 / 面试深挖怎么答」**。

---

## 一、整体架构与通信机制

### 1. 复用中台公共底座：离线增量治理 + 在线多轮状态机双链路解耦

- **解决什么问题**：商业化数据中台以客户内网**私有化交付**为主，既要让耗时的离线元数据同步不阻塞在线低延迟问数，又要严格控制客户的 GPU 显存与中间件运维数量。因此 NL2SQL 与同平台的知识库 RAG、数据集成 ETL-Agent **共用同一套公共 AI 底座**（`FastAPI + LangGraph`、`中台公共 MySQL + Redis`、`统一多协议模型路由与租户 RPM/Token 守卫`、`Prometheus + Langfuse`、`统一 IAM 网关`），并与 RAG 共享 `Milvus + BGE-M3`，直接复用中台既有的 `ES 资产检索底座` 与 `StarRocks/Doris/ClickHouse` OLAP 引擎，不给客户额外堆叠冗余中间件。

- **平台角色协作与模块职责边界（面试必清）**：
  - **角色三侧分工**（避免说“四类人都在用自然语言问数”）：
    - **消费侧（业务分析师 / 运营 / 管理层）**：核心高频终端用户，自然语言自助即席取数、多轮下钻、核对业务口径与自动看图表；
    - **供给与治理侧（数据开发 / 数据治理）**：在中台可视化语义建模台维护 DWS/ADS 主题域白名单、两级敏感列、业务别名、指标公式、权限策略并审核回流黄金库，同时把数开从大量重复临时取数工单中解放出来；
    - **运维保障侧（平台运维）**：关注生产 OLAP 集群稳定性（防慢查询/全表扫）、安全合规、私有化模型部署与延迟/Token 成本可观测。
  - **AI 问数后端引擎 vs 中台公共能力边界**：
    - **本模块负责（核心后端引擎）**：定义对接上游的标准元数据与语义契约、三引擎增量同步与血缘失效、LangGraph 多轮状态机与三级语义路由、NL2DSL 多方言确定性编译器、SQLGlot AST 护栏/分区裁剪/动态 RLS 与 CLS、SSE 流式交付及 60 题双模式消融评测飞轮；
    - **中台公共团队承接（通过契约与网关解耦对接）**：数仓物理元数据采集端、可视化语义建模配置前端、统一 IAM 鉴权网关（验签 JWT 透传权限上下文）以及定时任务调度底座（DolphinScheduler/Airflow）。

- **商业价值与产品定位拷问（面试高频：已有固定 BI 报表和大屏，只做即席查询值得吗？）**：
  - **核心定位（绝非取代 BI，而是与 BI 互补）**：固定 BI 报表与经营大屏负责高频、确定视角的常规看数和法定出账；智能问数（NL2SQL）专门吃掉传统 BI 永远穷举不完的**“长尾一次性即席查询 + 临场多轮交叉下钻”**（避免堆出上千张僵尸报表）。
  - **三笔核心 ROI 账**：
    1. **解放数开人力黑洞**：一次性临时取数单往往吞掉数开团队 30%-50% 工时且业务排队需等 1-2 天，智能问数实现 30 秒自助多轮下钻，解放 60%-70% 重复工单；
    2. **边际投入极可控**：在已有商业化数据中台上直接复用治理好的 DWS/ADS 模型、指标口径、权限体系，以及与知识库 RAG 共享的 Milvus + BGE-M3 + Redis + IAM 底座，相当于在已修好的高速上装语音导航入口，将中台渗透率从少数数开放大到全体业务与管理层；
    3. **通向归因分析的统一入口**：结合同 Copilot 入口下的知识库 RAG，后续可自然演进为“NL2SQL 下钻定位异常数据 → RAG 查制度/复盘/排错手册 → 自动生成归因报告”。
  - **主动明确 3 类不值得硬上的反面边界**：① 底层未做数仓分层与口径治理（全是脏乱 ODS）；② 业务高度固定单一（每天仅看几张固定日报）；③ 对外披露的法定财务出账报表（必须走固化审批报表）。

- **什么是 LangGraph 状态图（StateGraph）？State 和 Context 分别存什么？**：
  - 可以把它理解成一个**带共享内存的有向流程图**。每次请求都会初始化两份东西：
    1. **可变状态字典 `DataAgentState`（只存纯 JSON 数据，可持久化到 Redis Checkpointer）**：
       - **会话与权限**：`query`（当前问句）、`thread_id`（会话 ID）、`dataset_id`（当前锁定的主题域 ID）、`user_context`（租户、角色、授权范围、可见数据集列表）、`history_dsl`（上一轮结构化 DSL，用于多轮下钻）；
       - **路由与召回中间态**：`route`（`verified / nl2dsl / free_sql`）、`keywords_bundle`（三类关键词）、`recall_columns / recall_metrics / recall_values`（三路召回原始结果）、`table_infos / metric_infos`（归并精排后的 Schema 与指标）、`verified_examples`（L1 召回的 Few-Shot）；
       - **执行与澄清控制**：`is_ambiguous / clarification_question / clarification_options / clarification_answer`、`date_info / db_info`（当前日期与 OLAP 方言版本）、`dsl / sql`、`error / error_type / fail_count`（校验报错与计数）、`result_rows / sql_explanation / chart_spec`、`llm_call_count`（自动累加器）。
    2. **只读运行上下文 `DataAgentContext`（不可序列化，不入 Redis）**：存放本次请求所需的外部客户端与工具句柄——OLAP 查询适配器、MySQL Meta 仓储、Milvus/ES/Redis 客户端、BGE-M3 Embedding 客户端、以及 `FeatureFlags` 特性开关。
  - **为什么必须拆成 State 和 Context 两份？** 因为人机澄清触发 `interrupt()` 时，LangGraph 要把整个 State 序列化存进 Redis；数据库连接、HTTP 客户端这类对象没法序列化，必须放在 Context 里，恢复执行（`resume`）时由后端重新组装注入。

- **对话历史与 Checkpointer“冷热分层”（全中台统一短期 Redis + 长期 MySQL 策略）**：
  - **热态运行引擎（Redis Checkpointer）**：存当前活跃会话的 `DataAgentState` 快照、`clarify_intent` 挂起断点、最近几轮滑动窗口与上一轮 `SemanticDSL`（带滑动 TTL 如 24h–7d 自动过期释放内存），支撑多 Worker 毫秒级读写与跨实例断点恢复；
  - **冷态持久化归档（中台公共 MySQL JSON 列）**：统一 Copilot 侧边栏聊天窗口里的全量历史会话（包括 SQL、`caliber` 口径、表格样本、ECharts JSON、反馈记录以及需跨天保存的长会话快照），异步持久化归档进**中台公共 MySQL** 的会话归档表（`JSON` 列存异构消息载荷，与高频元数据表分表隔离，无需客户为会话单独多运维一套数据库）；
  - **冷热回源兜底（Cache-Aside）**：用户翻开 10 天前的老会话继续追问时，若 Redis 热态已过期，入口按 `thread_id` 自动从 MySQL 回源最近几轮摘要与上一轮 `SemanticDSL` 预热回填 Redis，实现无缝续聊。

- **两条核心链路的流转逻辑**：

```mermaid
flowchart LR
    subgraph 离线元数据增量治理与血缘联动
        M1["中台元数据与指标中心(DWS/ADS主题模型)"] --> M2["Schema Diff感知与唯一ID增量写入MySQL Meta"]
        M2 --> M3["字段与指标拆条经BGE-M3双路向量化增量写入Milvus"]
        M2 --> M4["低中基数维度随T+1调度增量同步中台既有ES"]
        M2 -->|"指标公式或Schema变更事件"| INV["按血缘失效Milvus关联L1条目并清Redis缓存"]
        V1["冷启动预置 / 管理员防投毒审核回流"] --> V2["绑定血缘版本幂等写入Milvus黄金库与Redis缓存"]
    end
```

```mermaid
flowchart TD
    S["用户提问 + IAM验签JWT上下文"] --> MT["1. 多轮上下文改写与主题域路由"]
    MT -->|"同域L2增量下钻(槽位改写)"| CTX["8. 注入日期与目标OLAP方言上下文"]
    MT -->|"独立问句"| L1["2. L1黄金库路由(先查Redis精确命中/懒向量化)"]
    L1 -->|"精确命中且血缘有效无相对时间词"| VAL["11. 唯一安全关口: SQLGuard + 分区裁剪 + RLS/CLS + EXPLAIN"]
    L1 -->|"未直出 / 相对时间词"| EXT["3. 意图与关键词拆解"]
    EXT -->|"检索前ACL过滤并行扇出"| R1["4.1 Milvus字段双路召回"]
    EXT -->|"检索前ACL过滤并行扇出"| R2["4.2 Milvus指标双路召回"]
    EXT -->|"检索前ACL过滤并行扇出"| R3["4.3 既有ES枚举值召回"]
    R1 --> MERGE["5. 多路召回归并(去N+1补主外键)"]
    R2 --> MERGE
    R3 --> MERGE
    MERGE --> FILT["6. Schema精排与歧义检测(代码锁主外键)"]
    FILT -->|"存在歧义或缺少必选时间窗口"| CLR["7. 独立clarify_intent中断挂起"]
    CLR -->|"Command resume零重跑恢复"| CTX
    FILT -->|"意图清晰"| CTX
    CTX --> L2["9. L2语义层NL2DSL多方言确定性编译"]
    L2 -->|"编译成功"| VAL
    L2 -->|"下钻涉新字段/枚举需补召回"| EXT
    L2 -->|"纯明细或复杂长尾降级"| L3["10. L3自由SQL + 受控ReAct探查(<=4步)"]
    L3 --> VAL
    VAL -->|"L1失效回退"| EXT
    VAL -->|"语法错且fail_count<3(最多2次纠错)"| FIX["12. correct_sql自动纠错"]
    FIX --> VAL
    VAL -->|"安全或权限拦截 / 3次校验均失败"| END1["短路终止"]
    VAL -->|"校验通过"| EXEC["13. OLAP低优只读资源组执行与序列化"]
    EXEC --> SUM["14. 结论、业务口径说明与ECharts生成"]
```

---

### 2. SSE 全链路流式推送与数据库连接生命周期托管

- **解决什么问题**：一条问数请求要跑十几个节点、耗时数秒，前端不能白屏死等；必须实时推送每个阶段的进度条、澄清弹窗、SQL、结果表、结论与图表；同时要避开 FastAPI 异步流式响应里最隐蔽的“数据库连接提前关闭”坑。

- **一次请求按顺序向前端推送的 6 类 SSE 事件**：
  每条事件均为标准 `data: {...}\n\n` JSON 帧：
  1. `stage`（阶段进度）：每进一个节点主动推一次，如 `{"type": "stage", "stage": "语义层NL2DSL编译", "route": "nl2dsl"}`，前端渲染进度条；
  2. `clarification`（仅歧义时触发）：携带 `thread_id`、`question`（反问句）、`options`（候选项按钮），前端渲染选择卡片；
  3. `sql`（校验通过后触发）：推最终经过护栏与 RLS 改写的安全 SQL、命中路由和 `rls_applied` 标记；
  4. `result`（执行完成后触发）：推 `columns`（列名）、`rows`（序列化数据行）、`row_count`（行数），前端渲染数据表；
  5. `summary`（总结完成后触发）：推 `text`（文字结论）、`caliber`（业务口径与过滤范围说明）、`chart_spec`（ECharts 配置 JSON）；
  6. `error`（拦截或失败时触发）：区分 `security / permission / syntax / internal` 四类错误码与提示文案。

- **双模式流监听（`custom + updates`）怎么配合的？**：
  - 调用 `compiled_graph.astream(..., stream_mode=["custom", "updates"])` 同时订阅两种内部流：
    - `custom` 流：接收各节点主动调用 `runtime.stream_writer(...)` 写出的业务事件（`stage / sql / result / summary / error`）；
    - `updates` 流：专门盯住 LangGraph 在遇到 `interrupt()` 时抛出的 `__interrupt__` 特殊字段，捕获后补上 `thread_id` 转成 `clarification` 事件发给前端。

- **核心工程坑：为什么 FastAPI `Depends` 传 `AsyncSession` 会提前关连接？怎么修的？**：
  - **踩坑时间轴**：普通同步/非流式接口里，`Depends` 会在接口函数 `return` 之后关闭数据库 `AsyncSession`。但在流式接口里，路由函数一执行 `return StreamingResponse(async_gen)` 就立刻返回结束了，`Depends` 误以为请求处理完了，当场把数据库 Session 关掉；紧接着 FastAPI 才开始迭代 `async_gen` 跑 LangGraph，节点一查库直接崩溃报错！
  - **解法**：`Depends` 不注入已打开的 `AsyncSession`，而是注入**会话工厂（`session_factory`）**；在 `QueryService.search()` 和 `resume()` 这两个异步生成器**函数体内部**用 `async with session_factory() as session:` 包住整段 `astream` 迭代。这样只要流还在吐数据，连接就活着；无论是正常结束、用户关掉浏览器断连、还是中途抛异常，`async with` 退出时都会自动安全释放连接。

- **面试深挖点**：
  - *为什么早期 RAG 原型曾用 `/query + /stream/{session_id}` 队列模式，而全中台在线问答演进为单连接 `astream`？* 属于同中台的架构演进——早期 RAG 原型为解耦长耗时生成采用后台任务 + 内存队列双端点模式；后续全中台将短耗时在线问答（NL2SQL 与 RAG 在线查询）统一演进为无状态单连接 `astream(custom + updates)` 驱动，天然支持多副本部署并原生承接 LangGraph `interrupt/resume` 断点事件流；而真正跨分钟的长耗时离线任务（如 ETL 同步执行与 RAG 多模态解析入库）则统一走 Celery 异步队列 + Redis Stream SSE。

---

## 二、离线元数据增量治理与黄金库闭环

### 3. 三引擎元数据知识库（MySQL Meta + Milvus/BGE-M3 + 既有 ES）：存什么、怎么来、怎么存？

- **解决什么问题**：商业化数据中台卖给不同行业客户，绝不能硬编码表结构；且在线查数时有三种本质完全不同的检索需求，单一数据库根本吃不下：
  1. **精确结构回查**（按表 ID 查主外键/分区列、按列 ID 补指标关联列）→ 需要关系型库（**MySQL Meta**）；
  2. **语义与缩写对齐**（业务说“营收/达标率/毛利率/ROI”，对齐物理字段和指标公式）→ 需要双路向量库（**Milvus + BGE-M3**）；
  3. **中文实体枚举值分词对齐**（用户说“华东/某部门简称/某产品线”，对齐库里真实取值）→ 需要中文全文倒排索引（**复用中台既有 ES**）。

#### （1）三引擎里分别存什么？（一目了然数据结构表）

| 存储引擎 | 内部表 / 集合名 | 每条记录存哪些核心字段（均带 `tenant_id`） | 在线用来干什么 |
| :--- | :--- | :--- | :--- |
| **MySQL Meta**（7 张核心元表） | `dataset_info`（主题域/数据集总表） | `id`、`name`、`description`、`datasource_dialect`(StarRocks/Doris/ClickHouse等)、`core_fact_table`(L2 BFS起点)、`partition_guard_mode`(`ask / auto_default / block`)、`default_window_days`、`access_roles`、`is_active` | 百表主题域收敛、多 OLAP 方言路由、L2 寻路起点与分区裁剪策略总控 |
| **MySQL Meta** | `table_info`（表元数据） | 代理 `id`（唯一键 `tenant_id+dataset_id+table_name`）、`dataset_id`、`table_name`、`role`(`fact/dim`)、`description`、`partition_column`(如 `dt`)、`is_large_table`、`schema_version`、`access_roles`、`is_published`、`is_active` | 批量回查表描述、判断是否触发大表分区裁剪、支撑 Schema Diff 增量发布 |
| **MySQL Meta** | `column_info`（字段元数据） | `id`、`table_id`、`col_name`、`type`、`role`(`primary_key / foreign_key / dimension / measure / partition_key`)、`examples`(按角色分级抽样1~5条)、`description`、`alias`、`sync_es`、`distinct_count`、`sensitivity_level`(`normal / masked / forbidden`)、`mask_rule`、`is_published` | 批量补全主外键/分区列与安全样例、高低基数 ES 分层、两级敏感列拦截与 CLS 脱敏 |
| **MySQL Meta** | `metric_info`（指标元数据） | 代理 `id`（唯一键 `tenant_id+dataset_id+metric_name`）、`dataset_id`、`metric_name`、`description`、`formula`(官方计算公式)、`default_filters`(默认业务修饰过滤)、`default_time_column`、`alias`、`metric_version`、`is_active` | 为 L2 编译器提供官方公式与默认修饰过滤，支撑指标版本血缘追踪 |
| **MySQL Meta** | `column_metric` & `table_joins` | 指标-字段多对多血缘映射（`metric_id / column_id / table_id`）；按 `dataset_id` 隔离的表间关联拓扑（`left_table/col`、`right_table/col`、`join_type`） | 指标/表变更联动失效 L1；供 L2 编译器按主题域建图做 BFS 最短路径 JOIN |
| **MySQL Meta** | `rls_policy`（行级权限策略表） | `dataset_id`、`scope_key`(如 `org_name / project_id`)、`target_table`、`auth_dim_table`、`auth_column`、`join_path_json`(生成 `EXISTS` 的关联路径)、`is_public_exempt`(公共维表豁免标记) | 驱动 `SQLGuard` 零代码跨客户适配组织/租户/项目等任意行级权限模型 |
| **Milvus**（与 RAG 共享集群） | **字段向量集合**（`nl2sql_columns`） | `id`、`dense_vector`(BGE-M3 1024维)、`sparse_vector`(BGE-M3稀疏)、完整字段 Payload + 零信任治理键（`tenant_id / dataset_id / access_roles / column_visibility / is_active`） | 在线按关键词召回候选字段（兼顾中文黑话与英文列名） |
| **Milvus** | **指标向量集合**（`nl2sql_metrics`） | 同上结构（双路向量 + 完整指标 Payload + 零信任治理键） | 在线按关键词召回候选官方指标（如 `ROI / DAU / 达成率`） |
| **Milvus** | **黄金问答集合**（`nl2sql_verified_queries`） | `id`(UUID5)、`dense_vector`、`query`、`normalized_query`、`sql`(纯净通用SQL)、`description` + 权限与血缘版本（`tenant_id / dataset_id / access_roles / table_ids / metric_ids / schema_version / metric_version / is_active`） | L1 阶段二 Few-Shot 语义召回与血缘联动失效 |
| **Elasticsearch**（复用中台既有 ES） | **维度枚举值索引**（`nl2sql_dim_values`） | `id`(`表.列.值`)、`value`（开启 `ik_max_word` 中文分词）、`column_id / column_name / table_id / table_name / type` + 零信任过滤键（`tenant_id / dataset_id / access_roles / column_visibility / is_active`，仅 `value` 与过滤键建索引，其余 `index: False`） | 在线将用户口语简称/实体名精准对齐到库内真实枚举值 |

#### （2）这些数据是怎么来的？（数据来源全链）
绝不是靠开发手写死，而是**“自动采集 + 可视化治理补充 + 安全受控抽样”**三源汇聚成一份标准元数据契约：
1. **物理结构（自动来）**：中台元数据采集端定期读取客户 OLAP 数仓的 `information_schema` / 元数据中心，自动拉出表名、列名、类型、分区键和数据库 Comment；新增列默认 `is_published=False` 进入待治理池；
2. **业务语义与权限策略（治理台配 + AI 帮写）**：客户数据治理/数开人员在数据中台的**可视化语义建模页**，先建立主题域 `dataset_info`（选定 OLAP 数据源、核心事实表与分区裁剪模式），再勾选开放给 AI 的 DWS/ADS 表（屏蔽 ODS 原始层）与三态敏感级（`normal / masked / forbidden` 及 `mask_rule`），配置表间 `table_joins`、官方指标公式、`rls_policy` 行权规则，并勾选低/中基数维度开启 `sync_es=true`。平台支持**调用大模型结合字段名、注释和安全样例自动生成描述与别名草稿**，治理人员审阅微调后点“发布”；
3. **生产级 `examples` 样例抽样规范（防打挂 + 防泄密 + 省 Token）**：
   - **`examples` 的作用**：给大模型当“物理存储格式探针”（例如区分 `quarter` 存的是 `"Q1"` 还是 `"1"`、`dt` 存的是 `20260115` 还是 `'2026-01-15'`、比率存的是 `0.85` 还是 `85`），并辅助 AI 生成字段描述草稿；
   - **绝不逐列跑全表 `SELECT DISTINCT`**：对分区大表强制限定**最新 1 个分区**只执行 1 次轻量采样（如 `SELECT * FROM tbl WHERE dt = latest_dt LIMIT 1000`），在应用内存中一次性按列去重提取，防止大表稀疏列触发全表扫；
   - **敏感列与涉密明细列强隔离**：`forbidden` 禁查列严禁抽样（`examples` 强制为空）；`masked` 脱敏列必须先过 `mask_rule` 打码后再存（如 `["138****5678"]`）或仅存格式占位符，绝不存明文；受 RLS 强保护的涉密明细列不入公共 `examples`；
   - **按角色差异化控量**：维度/状态/日期列保留 **3-5 个**代表性样例，主外键与度量列仅保留 **1-2 个**（看清编码格式或量级单位即可，省 Token 且防噪音），与 ES 枚举检索、L3 ReAct 实时探查形成清晰三层分工。

#### （3）怎么存进去的？（关键写入技巧：拆条向量化 + 幂等增量 + 高低基数分层）
1. **为什么字段/指标要“拆条向量化”存入 Milvus？**
   - **举例**：假设有一张组织维表的字段 `org_name`，它的描述是“业务归属的一级大区或分公司名称”，治理人员配了 3 个业务别名：`["大区", "分公司", "战区"]`。
   - 如果把这些全拼成一段长句子只算 1 个向量，用户只搜“战区”两个字时，相似度会被长描述大幅稀释掉！
   - **正确存法**：把 `org_name`（物理名）、业务描述、以及 3 个别名**拆成 5 个独立的向量点**，分别调 BGE-M3 生成 1024 维稠密 + 稀疏双路向量（每 16 条攒批调用推理服务，每 50 条攒批写入 Milvus），但 **5 个点挂载的 Payload 全部指向同一份 `org_name` 字段信息**。这样用户无论说“战区”还是英文 `org_name`，都能高分精准命中！
2. **为什么选 BGE-M3 双路（稠密 + 稀疏）？**
   - 直接复用与 RAG 共用的 BGE-M3 推理服务（支持 remote GPU 服务与 local 回落双模式，省显卡），稠密向量（`HNSW + COSINE`）懂中文同义黑话，稀疏向量（`SPARSE_INVERTED_INDEX + IP`）对 `ROI`、`DAU`、`dept_code` 这类精确英文指标缩写召回极强。
3. **怎么更新不产生空窗？怎么防止千万级大字段撑爆 ES？**
   - **增量热更新**：表/列/指标改动时，通过 Schema Diff 识别增删改，按唯一 ID 对 MySQL（`merge`）与 Milvus 做幂等增量 `upsert / delete`，绝不全量删集合重建；
   - **高低基数与敏感级分层（默认阈值 `<= 50,000`）**：**仅允许非敏感（`normal`）的低/中基数维度列**开启 `sync_es=true`（`forbidden / masked` 敏感列、数值度量列与纯 ID 列严禁入 ES，防侧信道泄露）。治理台勾选时，后台优先用 OLAP 近似去重函数（如 `APPROX_COUNT_DISTINCT / NDV / uniq`）预检并记入 `column_info.distinct_count`——默认去重值 `<= 50,000` 的低/中基数维度（如组织架构、业务线、项目类型、审批状态）挂到 DolphinScheduler/Airflow 随维度表 T+1 自动增量刷新 ES（每 50 条 `bulk` 写入）；超过阈值（十万/百万/千万级高基数字段，如往来单位全称、合同明细编号、平台调度任务名）阻断勾选不入 ES，留给在线 L3 ReAct 工具按需 `LIKE ... LIMIT 10` 实时探查。

#### （4）白话速记与实战推演：为什么拆成 7 张 MySQL 表 + 4 个检索集合？（不用死背字段）

直接看字段表容易觉得碎，换个视角按**“分工关系 + 1+2+3+1 四组职责 + 一句提问全链路接力”**来记就非常直观：

1. **三引擎一句话关系**：
   - **MySQL Meta** = **总档案库（唯一真相源）**，按 ID 精确管结构、血缘和权限规则，但听不懂业务黑话；
   - **Milvus + BGE-M3** = **黑话与缩写翻译官**，听懂中文同义黑话（“战区”→ `org_name`）和英文指标缩写（`ROI/DAU`）；
   - **中台既有 ES** = **实体花名册字典**，把口语实体简称（“华东分公司”）分词对齐成库里真实字符串（`"华东"`）；
   - **Milvus 和 ES 都是从 MySQL 同步出去的“检索分身”**，同步时顺手把 `tenant_id / dataset_id / access_roles / column_visibility / is_active` 权限键冗余抄过去，确保检索底层就能直接挡掉越权表和 `forbidden` 禁查列（检索前零信任）。

2. **MySQL 7 张表按“1 + 2 + 3 + 1”四组记（结合真实样例值）**：
   - **1 张域总控（`dataset_info`）**：按业务把百表切成主题域，存整个域的总规矩——例如 `"企业经营分析域"` 绑定方言 `starrocks`、L2 BFS 起点 `core_fact_table = "dws_biz_kpi"`、分区护栏模式 `partition_guard_mode = "auto_default"` 与 `default_window_days = 30`。
   - **2 张表列与安全（`table_info` + `column_info`）**：
     - `table_info` 管表级身份：是不是大表（`is_large_table`）+ 分区键（`partition_column = "dt"`，供护栏防全表扫）、`schema_version`（结构变更涨版本触发旧缓存失效）、`is_published`（新采集表默认草稿不暴露给 AI）；
     - `column_info` 字段虽多，其实只干 **4 件事**：① **结构身份**（`role` 标出主键/外键/分区键，精排时代码层强锁不准删）；② **语义与格式探针**（`description / alias / examples`，例如 `quarter` 样例 `["Q1","Q2"]`）；③ **ES 同步分层**（`sync_es + distinct_count`）；④ **三态安全红线**（`normal` 正常、`masked` 配 `mask_rule` 执行前 AST 脱敏、`forbidden` 如员工薪酬/内部底价在检索前屏蔽且禁抽样例）。
   - **3 张指标与连表（`metric_info` + `column_metric` + `table_joins`——L2 编译器三件套）**：
     - `metric_info` 存官方公式（如回款达标率 `SUM(dws_biz_kpi.received_amt) / NULLIF(SUM(dws_biz_kpi.target_amt), 0)`）、默认修饰过滤（如 `biz_status = 'VALID'` 排除草稿/作废记录）及 `metric_version`；
     - `column_metric`（血缘桥表，仅存 `metric_id / column_id / table_id`）有**两大硬核作用**：① **在线自动补列**（用户只说“回款达标率”没提 `received_amt / target_amt`，靠桥表自动补齐依赖列）；② **离线血缘联动失效**（底层列变更时顺藤摸瓜预警受影响指标并失效关联 L1 缓存）；
     - `table_joins` 存域内显式表关联（如 `dws_biz_kpi.org_id = dim_org.org_id`），供 L2 编译器建图跑 BFS 最短路径 JOIN。
   - **1 张跨客户行权策略（`rls_policy`）**：解耦不同客户的隔离维度（分公司/项目组/成本中心等）——对事实表记录权限维表与关联路径 `join_path_json`（SQL 已连权限维表直接下推 `IN`，未连则自动拼 `EXISTS` 子查询），对日期表等公共维表标记 `is_public_exempt = true` 自动豁免。

3. **实战串一遍：一句问句看懂 7 张表 + 4 个检索集合如何接力上场**
   假设华东分析师（仅有华东权限）问：**“今年一季度华东分公司各业务线的回款达标率排名”**：
   - **① 进门定规矩**：查 `dataset_info` → 锁定经营分析域，拿到方言 `starrocks`、BFS 起点 `dws_biz_kpi`、分区策略；
   - **② 查 L1 黄金库**：先查 Redis 再查 Milvus `nl2sql_verified_queries` → 因含“今年”相对时间词，命中也仅降级为 Few-Shot；
   - **③ 三路并行找线索（带权限键前置过滤）**：Milvus `nl2sql_columns` 命中 `org_name / line_name / quarter / year`（同时 `forbidden` 禁查列 `employee_salary` 直接被挡在门外）；Milvus `nl2sql_metrics` 命中“回款达标率”；既有 ES `nl2sql_dim_values` 将“华东分公司”对齐为真实值 `"华东"`；
   - **④ 回 MySQL 一次性补全骨架（3 次批量 `IN` 去 N+1）**：查 `column_metric` 挖出公式依赖列 `received_amt / target_amt` → 查 `column_info` 批量补齐缺失列、ES 样例及 4 张表全部主键/外键/分区键 → 查 `table_info` 批量拉取表描述与大表分区信息；
   - **⑤ L2 确定性编译**：查 `metric_info` 取官方公式与 `default_filters`，查 `table_joins` 从 `dws_biz_kpi` 出发跑 BFS 自动连出 `dim_org / dim_biz_line / dim_date`；
   - **⑥ 执行前护栏与权限注入**：按 `table_info + dataset_info` 核验 `WHERE` 是否带分区列 `dt`；按 `rls_policy` 括号隔离下推 `AND dim_org.org_name IN ('华东')` 并豁免 `dim_date`；若含 `masked` 列则按 `column_info.mask_rule` 包裹脱敏函数。

#### （5）面试深挖：这 7 张元数据表的初始化与冷启动成本会不会非常高？

- **直面痛点**：如果把客户全库几百张 ODS/DWD/DWS 表一次性让人工从零手填 7 张表，冷启动成本确实极高、难以交付。但在商业化数据中台场景下，**80% 以上元数据是自动采集、静态解析或 AI 起草的，人只做“审核与划安全红线”**，单个高频主题域（10-20 张 DWS/ADS 表）冷启动可压到 **1-3 天**：

| 元数据表 / 索引 | 自动化生成部分（零手工录入） | 人工实际工作量 |
| :--- | :--- | :--- |
| **`dataset_info`** | — | 每个主题域仅 **1 条配置**（选方言、核心事实表、分区护栏模式），约 5 分钟 |
| **`table_info`** | 对接中台元数据中心 / `information_schema` 自动拉表名、分区键、数据量（自动标大表）与表注释 | 勾选开放给 AI 的 10-20 张 DWS/ADS 表（屏蔽 ODS 原始层） |
| **`column_info`** | ① 列名/类型/注释自动同步；② 后台预检 `COUNT(DISTINCT)` 推荐低/中基数开 `sync_es`；③ 最新分区单次采样自动生成 `examples`；④ **LLM 结合注释与安全样例批量生成描述和别名草稿** | 只做两件事：**划安全红线**（标出 `forbidden / masked` 列）+ 快速审阅 AI 别名草稿点发布 |
| **`metric_info`** | **优先直接复用数据中台既有的指标管理平台**（BI 官方指标）按标准契约一键同步 | 若客户无指标平台，先配最高频 **Top 15-20 个核心指标**，长尾指标由 L3 兜底 |
| **`column_metric`** | **100% 全自动**：后台用 SQLGlot 静态解析 `metric_info.formula`，自动抽取依赖表/列写入桥表 | **无需人工配置** |
| **`table_joins`** | 可从中台血缘中心、建表主外键或历史高频 BI SQL 日志中用 SQLGlot 自动抽取候选 JOIN 草稿 | 单个主题域星型/雪花模型约 10-20 条边，数开人工复核确认即可 |
| **`rls_policy`** | — | 按组织/项目维度配而非按人配，一个域通常仅 **2-5 条规则**，约 10 分钟 |
| **Milvus / ES / 黄金库** | Milvus 拆条双路向量、ES 低中基数 T+1 枚举全是后台自动增量流水线 | 黄金库冷启动可直接导入客户 20-30 条现成高频取数 SQL（甚至为空也可运行），上线后滚雪球积累 |

- **商业化交付三层降本策略（面试标准答法）**：
  1. **复用中台既有资产**：物理结构来自元数据中心、官方指标对接既有指标平台、`column_metric` 由 SQLGlot 解析公式全自动生成、连表草稿可从血缘与历史 BI 查询日志抽取；
  2. **AI 辅助起草 + 人工只审红线**：字段描述与业务别名由大模型批量生成草稿，数据治理人员只聚焦把关两级敏感列、少量 RLS 策略和最终发布，Milvus 与 ES 全自动增量同步；
  3. **按主题域 MVP 渐进上线 + 运营驱动补齐**：绝不追求第一天全库上线，先用 1-3 天交付业务最痛的 1 个高频 DWS/ADS 主题域（配齐安全底线 + 核心指标），未覆盖的长尾分析由 L3 受控 ReAct 兜底，上线后依据 **Langfuse Badcase 看板**按需补别名和沉淀黄金库，将高昂的冷启动拆解为低成本的持续运营，再按周复制到其他业务域。

---

### 4. 黄金问答库、血缘联动失效与防投毒回流闭环

- **解决什么问题**：高频标准问法走黄金库直出能秒级返回且 100% 稳定，但必须解决两个生产致命隐患：① 普通用户点个赞就把错 SQL 或带个人权限的 SQL 写进公共库（知识投毒）；② 表结构没改，但中台改了某个核心指标的计算公式，`EXPLAIN` 不会报错，导致旧黄金 SQL 持续吐出“脏口径”。

- **实现逻辑（3 个核心环节）**：
  1. **归一化与确定性 UUID5 幂等入库**：
     - 收到问句（如 `"今年 华东区 营收是多少？"`）先做归一化：去空白、去所有中英文标点、转小写 → `"今年华东区营收是多少"`；
     - 用 `tenant_id + dataset_id + normalized_query` 做确定性 `uuid5` 哈希生成 Point ID。同一问句反复修正入库只会幂等覆盖，绝不产生多条冲突副本；
     - 同时把精确映射写一份热点副本进 **Redis**（Key 为 `l1_exact:{tenant_id}:{dataset_id}:{normalized_query}`），并把完整向量与权限/血缘字段（`access_roles`、`table_ids`、`metric_ids`、`schema_version`、`metric_version`、`is_active`）写入 Milvus 黄金库。
  2. **血缘联动自动失效（根治脏口径）**：
     - 当数据治理人员在中台指标平台改了某指标的公式（如把“营收”口径从含税改为不含税），或元数据采集嗅探到某张表发生 Schema Diff 变更时，事件总线推送变更通知；
     - 后端按血缘检索出 Milvus 中所有 `metric_ids` 或 `table_ids` 命中该变更对象的 L1 黄金条目，将其 `is_active` 置为 `False`（待复核），并利用命中条目自带的 `(tenant_id, dataset_id, normalized_query)` **精准拼出 Redis Key 直接执行 `DEL`（绝不在生产 Redis 上跑高危 `KEYS *` 扫描）**，与 RAG 文档热更新清空租户缓存保持同一套防脏读设计，强制后续提问重走 L2 按最新官方公式编译。
  3. **管理员防投毒三道闸（`/api/feedback`）**：
     - **闸门 1（角色门禁）**：IAM 网关验签仅放行管理员/数据治理角色，普通业务分析师调该接口直接返 `403`；若管理员点踩（`is_positive=False`）但未填修正 SQL，直接忽略不入库；
     - **闸门 2（纯净 SQL 护栏）**：将待入库 SQL 送入 `SQLGuard`，**刻意传参 `enable_rls=False, inject_hint=False`**，校验只读单语句与表白名单的同时，确保入库的是**不含某人行级权限、不含运行时 Hint 的通用纯净 SQL**（以后张三或李四命中 L1，都会再过 `validate_sql` 按各自权限动态注入 RLS）；
     - **闸门 3（`EXPLAIN` 验真）**：在目标数仓执行 `EXPLAIN` 确认真正可执行，通过后才算向量并绑定最新血缘版本入库。

- **一表看懂“血缘 4 层传导”（上游一变，如何顺藤摸瓜清下游）**：
  - **血缘从哪来？** L2 编译产出的 SQL 天生知道所用 `table_ids / metric_ids`；管理员手写或修改的 SQL 在入库前由 **SQLGlot 解析 AST** 自动抽出依赖表/列，并结合标注或 `column_metric` 桥表绑定指标 ID。

| 层级（从上游到下游） | 对象 | 靠什么连到下一层？ | 上游变更时的联动动作 |
| :--- | :--- | :--- | :--- |
| **第 1 层** | **底层物理表与列**（如 `dws_biz_kpi.received_amt / target_amt`） | MySQL `column_metric` 桥表 | 列改名/删除 → 顺着桥表预警受影响指标并触发下游失效 |
| **第 2 层** | **官方指标**（如 `总营收`、`回款达标率`） | 黄金问答入库绑定的 `table_ids / metric_ids / version` | 公式改口径（表列未变）→ 按 `metric_ids` 去 Milvus 搜出全部受牵连黄金问答 |
| **第 3 层** | **Milvus 黄金问答**（`nl2sql_verified_queries`） | 每条记录自带 `(tenant_id, dataset_id, normalized_query)` | 将命中记录全部置 **`is_active = false`**（在线检索立即可见性失效） |
| **第 4 层** | **Redis 精确缓存**（`l1_exact:...`） | —（终点） | 直接用第 3 层查出的字段拼出精确 Key 批量 **`DEL`**，无阻塞清除旧缓存 |

- **大白话实例秒懂血缘（“餐厅预制菜贴配料标签”点杀推演）**：
  - 把数仓物理列（表 `10` = `dws_biz_kpi`，列 `101` = `received_amt`，列 `102` = `target_amt`）比作**原材料**，官方指标（指标 `20` = `回款达标率`，依赖 `101/102` 记在 `column_metric`；指标 `21` = `总签约额`）比作**菜谱**，L1 黄金问答缓存比作提前放进保温箱的**预制菜**；每条预制菜入库时贴上血缘“配料标签”：
    - **Q1**（`"2025年华东回款达标率"`）与 **Q2**（`"2025年各业务线达标率排名"`）贴着 `table_ids: [10], metric_ids: [20]`；
    - **Q3**（`"2025年华东总签约额"`）贴着 `table_ids: [10], metric_ids: [21]`。
  - **场景 A（改公式，表列没动）**：财务改了指标 `20` 的公式 → 系统按 `metric_ids` 含 `20` 精准捞出 **Q1、Q2**，在 Milvus 置 `is_active = false` 并拼 Key 精准 `DEL` Redis；**Q3 贴着 `21` 毫发无伤，继续 0ms 秒出，绝不误杀！**
  - **场景 B（数仓把列 `102` 改名）**：Schema Diff 捕获变更 → 先查 `column_metric` 发现指标 `20` 受牵连发告警 → 再按 `table_ids / metric_ids` 精准清理关联 Milvus 与 Redis 旧缓存。

- **Milvus 与 Redis 黄金库存储结构全字段对照（以表 `10` / 指标 `20` 回款达标率为例）**：
  - **表 1：Milvus `nl2sql_verified_queries`（完整总档案：扛 Few-Shot 召回 + 前置 ACL + 血缘反查）**

| 分组 | 字段名 | 含义与用意 | 真实举例值 |
| :--- | :--- | :--- | :--- |
| **主键与向量** | `id` / `dense_vector` | 确定性 UUID5（`tenant_id+dataset_id+normalized_query`，修正入库原地幂等覆盖）；BGE-M3 1024 维稠密向量（`>= 0.78` 捞 Few-Shot） | `"7f3c9a12-..."` / `[0.021, -0.148, ...]` |
| **问答内容** | `query` / `normalized_query` | 原问句（后台查看与 Few-Shot 原文）；归一化问句（降级精确查 + **血缘失效时拼出 Redis Key 精准 `DEL`**） | `"2025年华东各业务线回款达标率？"` / `"2025年华东各业务线回款达标率"` |
| **问答内容** | `sql` / `description` | **纯净通用 SQL**（不含个人 RLS 与 Hint，用时由 `validate_sql` 现场注 RLS）；一句话口径说明 | `"SELECT l.line_name, SUM(f.received_amt)/..."` / `"按业务线统计2025年华东回款达标率"` |
| **零信任权限** | `tenant_id` / `dataset_id` / `access_roles` | 多租户隔离、域隔离、允许命中的角色数组（检索前 `array_contains_any` 过滤） | `"tenant_01"` / `"ds_biz_analysis"` / `["analyst","exec"]` |
| **血缘与状态** | `table_ids` / `metric_ids` / `schema_version` / `metric_version` / `is_active` | 依赖表/指标 ID 数组与版本快照；血缘失效时瞬间将 `is_active` 置 `false`（在线全带 `is_active == true`） | `[10,11,12,13]` / `[20]` / `{"10":3}` / `{"20":1}` / `true` |

- **表 2：Redis 精确缓存（轻量 KV 前哨站：不存向量，扛 0ms 懒向量化直出）**
  - **Key**：`l1_exact:{tenant_id}:{dataset_id}:{normalized_query}`（租户/域隔离，且与 Milvus 三字段 1:1 拼出用于精准 `DEL`）
  - **Value（轻量 JSON，可配 TTL / LRU）**：

| Value 字段 | 含义与用意 | 真实举例值 |
| :--- | :--- | :--- |
| `verified_id` | 对应 Milvus 的 UUID5，写入 Langfuse 方便溯源 | `"7f3c9a12-..."` |
| `sql` | **纯净通用 SQL**（不含个人 RLS），命中后送 `validate_sql` 现场注 RLS + 跑 `EXPLAIN` | `"SELECT l.line_name, SUM(f.received_amt)/..."` |
| `access_roles` | **防蹭缓存安全校验**：命中后必须核验当前登录人角色与之有交集才放行 | `["analyst", "exec", "admin"]` |
| `description` | 简短口径说明，顺手供下游生成 `caliber` | `"按业务线统计2025年华东回款达标率"` |
| `table_ids` / `metric_ids` | 轻量血缘快照（可选，便于排查与审计留痕） | `[10, 11, 12, 13]` / `[20]` |

- **问数引擎如何感知“改公式”与“改物理表”？（一推 + 一拉双通道，零额外中间件负担）**：
  - **通道 1：改指标公式 / 改语义配置（实时推送，秒级失效）**——动作发生在中台可视化语义建模台/指标平台，治理人员点“发布”时，配置后台通过问数引擎暴露的 **HTTP 标准同步契约接口** 或复用公共底座 **Redis Stream / 既有 MQ** 推送变更事件（不强绑 Kafka），秒级更新 Milvus 指标向量并按 `metric_ids` 触发血缘失效与 Redis 精准 `DEL`；
  - **通道 2：数开直接去 OLAP 改物理表结构（定时拉取 + Schema Diff）**——由中台公共元数据采集端挂在 DolphinScheduler / Airflow 定时拉取 `information_schema` 快照同步过来，问数引擎做 **Schema Diff**：新增列默认 `is_published = false`（无害草稿，不清缓存）；删列/改名/改类型/删表则涨 `schema_version`，顺着 `column_metric` 告警受影响指标，并按 `table_ids + metric_ids` 自动触发血缘失效；
  - **与在线兜底闭环**：通道 1（实时推）+ 通道 2（定时 Diff）+ 在线 L1 命中后必过 `validate_sql` 的 `EXPLAIN` 失败回退，构成三层无死角防脏闭环。

- **面试高频追问精解（3 个核心设计权衡）**：
  1. **为什么不直接用 Redis 语义缓存？**
     - ① **NL2SQL 业务红线（最关键）**：闲聊 FAQ 语义相近可复用，但问数差两字就报假账（如 `"2025年华东总营收"` vs `"2025年华南总营收"`、`"回款前5"` vs `"回款后5"`，向量相似度轻松 `0.93+`），**语义相似绝不能直接吐缓存 SQL**；
     - ② **私有化运维成本**：标准 Redis 不带向量能力，上 Redis Stack 会额外运维第二套向量引擎并吃昂贵内存，而中台已有公共 Milvus；
     - ③ **懒向量化省算力**：先查 Redis 精确 KV（0ms、不调 BGE-M3），未命中才算向量；
     - ④ **ACL 与血缘过滤**：Milvus 原生支持复用 `build_milvus_filter` 权限过滤与 `metric_ids / table_ids` 数组血缘反查。
  2. **流程图中 `2. L1黄金库路由` 没命中 Redis，就直接走三路召回了吗？**
     - 节点 `2.` 内部其实分两步：先查 Redis 精确命中（命中且无相对时间词则短路直出跳 `11.`）；若未精确命中，会先触发懒向量化去 Milvus 捞 Top-3 相似问答存入 `verified_examples` 当 Few-Shot 参考（**绝不直出**），再带着参考例题走 `3. 意图拆解 → 三路召回` 重新生成。
  3. **同一问题不同问法都由管理员入库，Redis 会存多条同义缓存吗？改口径会漏删吗？**
     - 仅空格/标点不同经归一化会 UUID5 幂等覆盖只存 1 条；字面表达确实不同时 Redis 确实会存多条（指向相同纯净 SQL），这样反而提高不同口语的 0ms 命中率且内存仅 KB 级。改口径时因每条都在 Milvus 绑定了同一套 `metric_ids / table_ids` 血缘，会**全部一并被查出失效并精准批量 `DEL`**，不会漏删。

---

## 三、在线多轮状态机与三级语义路由全链路

### 5. 多轮下钻改写、主题域路由与检索前零信任过滤

- **解决什么问题**：真实企业中台动辄数百张表、七八个业务域，全库裸搜必然串表；同时分析师 70% 的交互是连续多轮追问下钻，而且未授权表与禁查敏感列绝不能在检索阶段泄露进大模型上下文。

- **多轮下钻具体怎么跑？（举例走一遍）**：
  - 入口按 `thread_id` 先从 **Redis Checkpointer** 取出热态近几轮问答记录及上一轮结构化 `SemanticDSL`（若老会话热态已过期，则自动从中台公共 **MySQL** 会话归档表回源预热）。
  - **场景 A：同域 L2 增量下钻（快路径）**
    - 第 1 轮用户问：“今年华东分公司各业务线总营收是多少？” → 上一轮 L2 产出 `SemanticDSL`：`{metrics: ["总营收"], dimensions: ["dim_biz_line.line_name"], filters: [{dim_org.org_name = "华东"}, {dim_date.year = 2026}]}`；
    - 第 2 轮用户追问：“按月份拆开，按营收降序排前 5”；
    - 快模型识别为同域下钻，先经 `add_extra_context` 刷新当前日期与目标 OLAP 方言上下文，再将**当前已锁定主题域的轻量表/列目录（仅几张核心表）+ 上一轮 `SemanticDSL`** 交给快模型做**增量槽位修改**（追加 `dim_date.month` 维度、修改 `order_by` 与 `limit = 5`），直接交给 L2 编译器确定性生成新 SQL！比让大模型去修改一段长自由 SQL 稳 10 倍。
    - *兜底回退（防追问缺枚举/跨域）*：如果第 2 轮追问带了需要对齐库内真实取值的新筛选实体（如“只看某简称项目组”，需查 ES 对齐枚举）或跨主题域新表导致 L2 无法直接编译，状态机自动回退到 `extract_intent` 补全三路召回，绝不带着残缺 Schema 盲目降级 L3。
  - **场景 B：换话题或复杂追问**
    - 快模型先做指代消解（把“它上个月呢？”补全为独立完整问句），再走 L1 与主题域主链路。

- **主题域收敛 + 检索前零信任过滤（Early-Binding ACL）**：
  1. **百表收窄到十几张表**：优先采用用户前端选定的数据集；若用户未选，则由轻量主题域路由结合用户可见数据集列表，先锁定 `1~2` 个目标业务域（及域内核心事实表/宽表），避免跨财务域/人力域/运营域串表。
  2. **检索前 ACL 过滤（复用 RAG 的 `build_milvus_filter`）**：承接 IAM 网关验签 JWT（最小权限默认拒绝），在 Milvus ANN 与 ES 底层查询前强制拼接过滤表达式（并转义双引号、反斜杠、换行防表达式注入）：
     - `tenant_id == "..."` AND `is_active == true` AND `dataset_id in [...]` AND `array_contains_any(access_roles, [...])`
  3. **两级敏感列治理区分**：
     - **禁查敏感列**（如员工薪酬、内部底价）：在检索前 `column_visibility` 过滤阶段直接屏蔽，**永远不会进入大模型 Prompt**；
     - **脱敏可见列**（如联系人手机号、银行账号）：允许被召回参与查询，但会在下游 `SQLGuard` 执行前由 AST 投影层自动包裹脱敏函数（CLS）。

---

### 6. L1 黄金库两阶段检索（懒向量化）与相对时间词防失效

- **解决什么问题**：高频标准问法想压到毫秒级直出，但必须防止“今年/本月/近 7 天”这类相对时间问句复用过期静态 SQL，也要防止数仓改表导致旧 SQL 报错卡死。

- **实现逻辑（一步步拆解）**：
  1. **阶段一：Redis 归一化精确命中（零 Embedding 耗时）**
     - 把独立问句归一化后，先按 `l1_exact:{tenant_id}:{dataset_id}:{normalized_query}` 查 Redis（Redis 不可用时降级查 Milvus Scalar Filter 且限定 `is_active == true`）。
     - 若命中记为 `exact_hit`，**完全不需要调 BGE-M3 算向量**，耗时压在毫秒级。
  2. **阶段二：懒向量化 Few-Shot 召回（仅未精确命中时触发）**
     - 阶段一没命中，才调 BGE-M3 计算查询向量，在 Milvus 黄金库（带前置 ACL 与 `is_active == true` 过滤）中按**稠密余弦相似度 `>= 0.78`** 召回 Top-3 相似历史问答，存入 `verified_examples` 给下游 L3 当 Few-Shot 参考。
  3. **相对时间词正则防坑**：
     - 用正则扫描问句是否含 `今天|昨天|本周|上周|本月|上个月|上月|今年|去年|前年|最近|近\d+`。
     - **为什么必须拦？** 假如去年入库过一条“今年总营收是多少”的静态 SQL（里面写死了 `year = 2025`），今年再问同样的话，直接复用静态 SQL 就会查出 2025 年的错数！
     - **拦截后怎么处理？（对 Redis 与 Milvus 同时生效）** 相对时间词拦截卡的是 L1“能否静态直出”的总闸门——无论精确命中来自 Redis 还是 Redis 异常降级的 Milvus 精确查询，只要含相对时间词一律禁止直出，而是把该条高质量命中插到 `verified_examples` 第一位降级为 Few-Shot 参考（Milvus 阶段二语义召回本身也永不直出，仅提供 Few-Shot），让下游结合 `add_extra_context` 注入的当前真实日期动态生成最新年份/时间段的 SQL。
  4. **L1 失效自动回退主链路**：
     - 即使 L1 精确命中，也必须送往 `validate_sql` 动态注入当前用户 RLS 并跑 `EXPLAIN`。如果底层表改名导致 `EXPLAIN` 报错，条件边检查到 `route == "verified"` 且 `table_infos` 为空（说明还没跑过 RAG），立刻自动跳回 `extract_intent` 走完整检索重新生成！

---

### 7. 意图拆解、三路并行召回、去 N+1 归并与代码锁键精排

- **用一句真实中台问句端到端走一遍**：假设用户问 **“今年一季度华东分公司各业务线的回款达标率排名”**（已锁定经营分析域）：
  1. **意图拆解（`extract_intent`）**：
     - 先用 `jieba` TF-IDF 抽出实词底表（如 `["华东分公司", "业务线", "回款达标率", "排名", 原问句]`）防漏词；
     - 再调 1 次 `fast_llm`（强约束结构化输出 `QueryKeywords`）把问句拆成三组词并和底表去重合并：
       - `column_keywords`：["分公司", "业务线", "季度", "年份"]
       - `metric_keywords`：["回款达标率"]
       - `value_keywords`：["华东分公司", "华东"]
  2. **三路并行召回（零 LLM 并发提速）**：
     - LangGraph 同时并行触发 3 个节点，节点内均不调 LLM，直接用 `asyncio.gather` 并发检索并按 ID 去重：
       - `4.1 recall_column`：拿 `column_keywords` 去 Milvus 字段集合做 BGE-M3 稠密+稀疏（`0.5 : 0.5`）双路 Top-K 召回 → 召回 `dim_org.org_name`、`dim_biz_line.line_name`、`dim_date.year / quarter / dt` 等；
       - `4.2 recall_metric`：拿 `metric_keywords` 去 Milvus 指标集合做 BGE-M3 双路 Top-K 召回 → 召回官方指标 `回款达标率`（含公式与依赖列 `received_amt / target_amt`）；
       - `4.3 recall_value`：拿 `value_keywords` 去中台既有 ES 做 `ik_max_word` 分词检索 → 命中 `dim_org.org_name = "华东"`（帮大模型把口语“华东分公司”纠正为库内真实值 `"华东"`！）。
  3. **归并节点如何消除 N+1 并自动补齐主外键（`merge_retrieved_info`）**：
     - **什么是 N+1 查询问题？** 三路召回后，指标公式依赖的底层列（如 `received_amt`）和 ES 命中的列可能不在 `recall_column` 结果里，而且涉及的 4 张表都缺用于关联的主外键。如果在 `for` 循环里每缺 1 个字段或每张表都单独查 1 次 MySQL，就会发出十几次数据库网络往返（即 N+1 慢查询）。
     - **去 N+1 批量归并 3 步**：
       1. 先按 `column_id` 把 ES 命中的多个值聚成列表（防同列多值互相覆盖），收集所有缺失列的 ID，发 **1 次 `WHERE id IN (...)`** 批量从 MySQL Meta 补齐列信息并把 ES 命中值追加进 `examples`；
       2. 把所有候选列按 `table_id` 分组，在同一个 `AsyncSession` 上顺序发 **第 2 次批量 `IN`**（一次性拉出这些表全部 `primary_key / foreign_key / partition_key`）和 **第 3 次批量 `IN`**（拉出表描述与角色；注：同一 SQLAlchemy `AsyncSession` 不支持多协程并发共享，顺序执行避免连接状态错乱）——总共仅 3 次批量查询就拼出了带完整主外键、分区列和样例值的 `table_infos`！
  4. **精排 + 歧义检测合一与代码锁键（`filter_schema`）**：
     - 只调 **1 次** `fast_llm`（结构化输出 `PrunedSchema`），同时裁剪掉无关噪音表/列，并判断是否存在口径歧义（或分区大表缺少必选时间窗口）；
     - **代码层强制锁键**：LLM 精排经常“好心”把问句里没提过的 `org_id / line_id` 等外键或分区键删掉，导致下游无法 JOIN 或全表扫。代码在过滤列时硬性兜底：**凡 `role` 为 `primary_key / foreign_key / partition_key` 的列一律强制保留**；万一误裁成空表则回退保留原候选表。

- **深度拆解：归并产出什么？精排具体怎么干？（面试防追问速记）**：
  1. **为什么三路召回后 4 张表全缺主外键？**
     - 业务人员提问只说业务名词（“分公司/业务线/季度/回款达标率”），绝不会说出 `org_id / line_id / dt` 这些物理 ID 字段；因此向量和 ES 召回的只是“缺连表挂钩的残缺表”（`dws_biz_kpi` 缺 `org_id/line_id/dt`、三张维表各缺主键）。若不补齐，下游只能盲猜 `JOIN ON` 引发幻觉，且会漏掉分区裁剪键。
  2. **经过去 N+1 归并（3 次批量 `IN`）后拿到哪 2 份成品？**
     - **成品 1：`table_infos`**（按表分组的完整候选表结构）：每张表齐备表级属性（描述、角色、`is_large_table`、`partition_column`）与字段明细（已补齐公式底层列、所有主外键/分区键，且 **ES 命中的真实枚举值如 `"华东"` 已合并追加进对应列的 `examples`**，`forbidden` 禁查列早已被前置过滤挡掉；此时仅可能混有 1-2 张召回噪音表/无关列）；
     - **成品 2：`metric_infos`**（候选官方指标清单）：含指标名、描述、官方 `formula`、`default_filters`（如 `biz_status = 'VALID'`）及 `default_time_column`。
  3. **精排（`filter_schema`）的“一石三鸟 + 两道代码兜底”与 `PrunedSchema` 结构**：
     - **1 次 `fast_llm` 同时干 3 件事**：① 裁掉无关噪音表/列并选定指标；② 检测指标/口径一对多撞车（如“业绩”同时对应签约额与回款额）；③ 预检选中表是否含 `is_large_table = true` 且用户未给时间范围（当域模式为 `ask` 时提前触发澄清反问）；
     - **紧接 2 道代码兜底手术**：① 强锁 `primary_key / foreign_key / partition_key`（防止 LLM 把未提及的主外键再删掉）；② 若误裁成空表则自动回退保留精排前原候选列表；
     - **工程巧思**：只让快模型输出几十 Token 的“名称勾选名单”（见下表 `PrunedSchema`），再由代码反滤内存里的完整 `table_infos / metric_infos`——既比让模型重抄完整 Schema **提速 3-5 倍**，又杜绝模型抄错字段类型、官方公式或 ES 真实样例；
     - **合并精排与歧义检测、但独立拆分 `clarify_intent` 的原因**：精排与歧义判别共享同一份 Schema 上下文，合为 1 次 `fast_llm` 省掉一遍重复输入耗时；而将 `interrupt()` 独立到无模型节点 `clarify_intent`，保证用户点选恢复时**零重跑精排、零额外 Token**。

- **`PrunedSchema` 核心结构（仅 6 个轻量字段）**：

| 字段名 | 类型 | 作用 |
| :--- | :--- | :--- |
| `selected_tables` | `list[{table_name, columns}]` | 保留的表名及每张表保留的列名清单 |
| `selected_metrics` | `list[str]` | 保留的官方指标名清单 |
| `is_ambiguous` | `bool` | 是否存在口径歧义或大表缺必选时间窗 |
| `clarification_question` | `str \| None` | 弹窗反问句（清晰时为 `null`） |
| `clarification_options` | `list[str]` | 前端可点选的 2-4 个选项按钮（清晰时为 `[]`） |
| `reason` | `str` | 一句话裁剪/歧义判定依据（进 Langfuse 排错） |

---

### 8. 独立人机澄清节点（`clarify_intent`）、多副本断点零重跑与环境上下文注入（`add_extra_context`）

- **解决什么问题**：业务提问含糊（如问“看业绩”没说按签约额还是回款额，或查分区大表没给时间范围），模型瞎猜会破坏业务信任；但如果把中断挂起直接写在精排节点里，用户回复后恢复执行会白白重跑精排 LLM。

- **一次完整的断点中断与恢复时间轴**：
  1. **第 1 次 HTTP 请求（`POST /api/query`）**：
     - `filter_schema` 输出 `is_ambiguous = True`、`clarification_question = "请问业绩按哪种口径统计？"`、`clarification_options = ["签约金额", "回款金额"]`；
     - 条件边路由到无任何模型调用的独立节点 `clarify_intent`；
     - `clarify_intent` 调用 LangGraph 原生 `interrupt(...)`：框架把当前完整的 `DataAgentState`（包含已经辛辛苦苦召回、精排好的全部 Schema 和指标）写入 **Redis Checkpointer**（以 `thread_id` 为键），立即暂停图执行；
     - SSE 向前端推送 `type: "clarification"` 事件并结束本次流，前端弹出选项按钮。
  2. **第 2 次 HTTP 请求（`POST /api/query/resume`）**：
     - 用户点击“回款金额”，前端带上 `thread_id` 和 `user_choice = "回款金额"` 请求恢复接口；
     - 后端先调 `compiled_graph.aget_state()` 核验该 `thread_id` 确实存在且处于等待中断态（防非法重放或过期 ID，无效直接返 `404`）；
     - 随后调用 `Command(resume="回款金额")` 恢复图执行：由于 LangGraph 恢复时会**从当前中断节点（`clarify_intent`）的开头重新执行**，而 `clarify_intent` 里面没有任何大模型调用，所以它瞬间拿到 `"回款金额"` 写入 `clarification_answer` 并清零 `is_ambiguous`，直接流向下游 `add_extra_context`——**上游三路召回与 Schema 精排零重跑、零额外 Token 消耗**！且因 Checkpointer 存在共享 Redis 中，多 Worker 集群任意一台机器都能承接恢复请求。

- **紧接下游的汇合节点：`add_extra_context`（流程图节点 `8.`，纯代码零 LLM 调用，耗时 `< 1ms`）**：
  - **干哪 2 件事？** 往 `DataAgentState` 实时注入两份环境上下文：① **`date_info`**（当前真实日期、当前年/季/月、上月及近 7/30 天起止日期，解决大模型无实时时钟导致的“今年/上月/近 7 天”乱猜问题）；② **`db_info`**（读取当前 `dataset_info` 绑定的目标 OLAP 引擎方言如 StarRocks/Doris/ClickHouse、版本与函数提示及默认分区窗口）；
  - **为什么偏偏插在节点 `8.`（三条上游路的汇合咽喉），而不放在入口节点 `1.`？**
    1. **防跨天恢复时日期过期**：若用户 23:59 触发澄清弹窗、00:02 才点确认恢复，放在 `clarify_intent` 之后可保证恢复时现场刷新最新日期，不会沿用存进 Redis 的昨天日期；
    2. **多轮下钻快路径同步刷新**：同域 L2 下钻虽跳过 L1 与三路召回，但依然经过节点 `8.` 刷新此刻最新日期与方言；
    3. **三路统一收口零冗余**：L1 短路直接跳 `11.` 不浪费，其余准备进入 L2/L3 生成 SQL 的全部路径统一经节点 `8.` 拿齐新鲜环境上下文。

---

### 9. L2 语义层 NL2DSL 多方言确定性编译器（核心亮点全拆解）

- **解决什么问题**：企业问数 70%~80% 是“标准指标 + 维度下钻 + 条件过滤 + 排序”。直接让 LLM 写 SQL 存在概率性幻觉（写偏复合公式、漏 JOIN 键、不同 OLAP 方言报错），且强模型慢而贵。

- **什么是 `SemanticDSL`？（看一眼具体长什么样就全懂了）**：
  快模型不写一句 SQL，只输出下面这样极短的结构化 JSON：
  ```json
  {
    "can_compile": true,
    "metrics": ["回款达标率"],
    "dimensions": ["dim_biz_line.line_name"],
    "filters": [
      {"column": "dim_org.org_name", "op": "=", "value": "华东"},
      {"column": "dim_date.year", "op": "=", "value": 2026},
      {"column": "dim_date.quarter", "op": "=", "value": "Q1"},
      {"column": "dws_biz_kpi.dt", "op": ">=", "value": "2026-01-01"}
    ],
    "order_by": "回款达标率",
    "order_dir": "DESC",
    "limit": 10
  }
  ```

- **确定性编译器 6 步流水线（零 LLM 参与，100% 确定性）**：
  1. **指标白名单与公式 AST 解析**：核验 `"回款达标率"` 在白名单内，从元数据取出中台官方公式（如 `SUM(dws_biz_kpi.received_amt) / NULLIF(SUM(dws_biz_kpi.target_amt), 0)`）及默认业务过滤修饰词，用 `sqlglot.parse_one` 解析成合法表达式树，从根源消灭口径漂移与除零报错。
  2. **维度与排序白名单校验**：要求所有列必须是白名单中合法的 `表.列` 格式，自动去重。
  3. **过滤条件强类型防护**：按列元数据区分数值型与字符型——数值列严查有限数字且拒收布尔/空串，字符列用 SQLGlot 字面量节点封装（天然防单引号注入），`IN` 强校验非空列表。
  4. **BFS 最短路径寻路（怎么自动把表连对的？）**：
     - 编译器初始化时，读取 `table_joins` 中属于当前 `dataset_id` 的显式表关联（例如 `经营指标汇总事实表 <-> 组织维表`、`经营指标汇总事实表 <-> 业务线维表`、`经营指标汇总事实表 <-> 日期维表`）建成一张**无向邻接图**；
     - 编译时收集本次涉及的全部表（上面例子涉及 `dim_biz_line`、`dim_org`、`dim_date`），以 `dataset_info.core_fact_table` 指定的主题域核心事实表（`dws_biz_kpi`）为起点，执行**广度优先搜索（BFS）**，找出到达每张目标维度表的最短边路径，按顺序去重生成 JOIN 计划；
     - 这样彻底杜绝了大模型漏写 `ON` 条件、连错外键、或者多连无关大表出笛卡尔积。
  5. **SQLGlot AST 拼装**：按标准语法树依次挂接 `SELECT（维度 + 官方公式 AS 指标名）→ FROM 核心表 → BFS JOIN 链 → WHERE（AND 合并）→ GROUP BY（所有维度）→ ORDER BY → LIMIT`。
  6. **多方言输出与平滑降级**：根据该主题域绑定的目标 OLAP 引擎方言（StarRocks / Doris / ClickHouse / MySQL 等）渲染出标准 SQL。

- **哪 4 种情况会触发 L2 降级或回退？**
  - ① 模型自评 `can_compile = False`（遇到同比环比、窗口函数、多层嵌套）；② `metrics` 为空（纯明细列表查询，不含聚合指标）；③ 白名单、类型或关联图不连通触发 `DSLCompileError` → 以上常规情况平滑降级至 **L3 自由 SQL**；
  - ④ 若本轮是“多轮下钻快路径”且因新字段/未对齐枚举编译受阻 → 回退 `extract_intent` 补全三路召回。

- **面试高频追问精解**：
  1. **为什么用 SQLGlot 拼 AST 而不是 Python 字符串模板拼接 SQL？** ① 字面量节点天然转义防 SQL 注入；② 嵌套公式、`AND/OR` 优先级括号与自动 `GROUP BY` 结构零出错；③ 一套 AST 逻辑只换 `dataset_info.datasource_dialect` 参数即可多方言适配 StarRocks / Doris / ClickHouse。
  2. **若涉及多张事实表联合查询（星座模型），单起点 BFS 怎么处理？** 当前 L2 面向已治理的 DWS 主题宽表，以 `core_fact_table` 为单起点覆盖绝大多数标准聚合；若跨多事实表关联不连通，自动交棒 L3 用 CTE 各自聚合再关联防多对多数据膨胀，未来可演进基于一致维度（Conformed Dimensions）的多事实表联邦编译。
  3. **只开放 DWS/ADS 层，为何还会出现“纯明细列表查询”？** 这里的“纯明细列表”指**无 `GROUP BY` 聚合指标的清单 SQL 形态**（`SELECT ... ORDER BY ... LIMIT N`），并非去查 ODS 原始流水表——ADS 应用层本身就有大量面向业务的**专题清单宽表**（如逾期项目跟进清单、每日失败调度任务清单，含脱敏联系人手机号），加上 DWS 逐日记录与维表名单均无需二次聚合，故由 L3 承接；数仓四层红线为**严禁开放 ODS、默认以治理后的 DWS/ADS（含维表）为主力、仅在确有强核对需求时对个别已治理 DWD 明细表加白并强制叠加分区裁剪 + `LIMIT <= 200` + RLS + CLS 四重兜底**。

---

### 10. L3 自由 SQL 与受控只读 ReAct 探查循环

- **解决什么问题**：复杂即席分析（同比环比、窗口排名、纯明细列表、高基数字段模糊筛选）必须靠强模型/专用 SQL 模型写自由 SQL，但盲写经常因不知道物理日期格式（`20260101` 还是 `2026-01-01`）或千万级高基数枚举真实拼写而报错或查空。

- **3 个受控只读探查工具**：
  1. `sample_table_rows(table, limit)`：抽样白名单表真实数据（代码硬限 `1~5` 行），确认日期、编码格式；
  2. `search_column_values(table, column, keyword)`：执行 `SELECT DISTINCT col FROM tbl WHERE col LIKE '%kw%' LIMIT 10`，专门承接**未进 ES 的高基数维度值**在线模糊对齐；
  3. `dry_run_explain(sql)`：提交前由模型主动过一遍护栏与 `EXPLAIN`，有字段/语法报错当场改掉。

- **最多 4 步硬熔断 + 强制收口是怎么跑的？**
  - **第 1~3 步（`bound_llm` 绑定了 3 个工具）**：模型思考后若发起 `tool_calls`（例如平台管理员查中台运维域“近 7 天哪个离线调度任务失败率最高”，先调 `search_column_values` 模糊对齐百万级任务名，或业务分析师对齐往来单位全称），后端执行工具、通过 SSE 推送 `L3探查(search_column_values)` 进度、把结果封装成 `ToolMessage` 喂回模型；只要某一轮模型不调工具直接吐出 SQL，循环立刻结束。
  - **第 4 步（强制收口防死循环）**：如果前 3 轮全在调工具还没给最终 SQL，代码直接往对话里追加一条硬指令“已达探查上限，立即输出最终单条 SELECT”，并改调**解绑了所有工具的纯 `sql_llm`**，模型此时无法再调工具，只能 100% 收敛输出最终 SQL，彻底防死循环与 Token 爆炸。

- **探查工具零侧信道底线**：3 个工具底层绝不裸连数仓，而是先用 SQLGlot 构造查询，再**强制经过 `SQLGuard` 走白名单与当前用户动态 RLS/CLS**，防止模型在探查抽样阶段偷看到其他组织/租户数据并带入上下文泄露。

- **面试高频追问精解**：
  1. **已有 `dry_run_explain`，为何交卷后下游 `11. validate_sql` 还要再跑 `SQLGuard + EXPLAIN`？** `dry_run_explain` 只是模型的草稿自检工具（可跳过，或自检后又修改 SQL）；`11. validate_sql` 是 L1/L2/L3 所有路径**不可绕过的唯一生产安全关口**，确保零信任底线。
  2. **高基数 `search_column_values` 跑 `LIKE '%kw%'` 如何防打挂 OLAP 数仓？** 三重防护：① 绑定只读低优资源组与短超时；② 强加 `LIMIT 10` 早停，且对分区大表自动附加默认近期分区窗口（不扫全历史分区）；③ 生产 OLAP 侧可对高频高基数字段配 N-gram / 倒排索引加速模糊匹配。
  3. **第 4 步为何物理切换为解绑工具的纯 `sql_llm`？** 仅靠 Prompt 口头提示“不要再调工具”经常被模型无视导致死循环；物理拿掉 `tools` 参数可 100% 保证收敛交卷。

---

### 11. 唯一安全关口：SQLGlot AST 护栏、分区裁剪、动态 RLS 与 EXPLAIN 自愈

- **先用大白话理解什么是 AST（抽象语法树）**：
  正则校验只是把 SQL 当普通字符串匹配，加个注释、换个行、嵌套子查询就绕过去了。**SQLGlot AST** 是把整句 SQL 真正按语法解析成一棵结构化树（根节点是 `Select` 或 `Union`，子树是 `From`、`Join`、`Table`、`Where`、`And/Or`、`In`、`Exists`、`Limit`），代码直接在语法树节点上做检查和改写，既严密又不会破坏合法 SQL。

- **6 道静态安全与 OLAP 数仓防护护栏（`SQLGuard`）**：
  1. **去围栏**：剥离大模型顺手带上的 ```` ```sql ... ``` ```` 代码块标记；
  2. **单语句只读与禁写节点遍历**：`sqlglot.parse` 强制解析结果**仅有 1 条语句**（杜绝分号堆叠注入），根只能是 `Select / Union`，再全树 `walk()` 拦截 20 类非只读节点（`Insert/Update/Delete/Drop/Alter/Create/Truncate/Grant/Revoke/Command/LoadData/Set/Show` 等）；
  3. **表/列白名单、CTE 词法作用域与 `SELECT *` 封堵**：拦截一切带 `db/catalog` 前缀跨库访问（如 `information_schema.tables`），核验物理表与列全在白名单内；对含 `forbidden / masked` 敏感列的受控表**禁止 `SELECT *` 或强制做 AST 显式可见列展开**（剔除 `forbidden`、对 `masked` 套脱敏），封堵通配符绕过列级权限；同时沿 AST 父链追踪当前可见的 CTE 名称（含 `WITH RECURSIVE`）——例如 `WITH tmp AS (SELECT ...) SELECT * FROM tmp`，能精准认出 `tmp` 是临时 CTE 而不是非法物理表，不误杀复杂 SQL；
  4. **大表时间分区裁剪校验（OLAP 核心护栏，上下游协同）**：
     - **上游**：`filter_schema` 读取 `table_info.is_large_table / partition_column` 与 `dataset_info.partition_guard_mode`，若查询涉及分区大表、用户没给时间范围且域模式为 `ask`（强询问），直接走 `clarify_intent` 弹窗让用户选时间窗口；
     - **下游兜底**：`SQLGuard` 检查 AST 的 `WHERE` 是否包含分区键（如 `dt / p_date`）范围过滤；若仍缺失，当 `partition_guard_mode == auto_default` 时按 `dataset_info.default_window_days` 确定性注入默认安全窗口（如近 30 天）并在最终 `caliber` 口径说明中显式提示，若模式为 `block` 则直接以安全错误拦截拒绝全表扫；
  5. **强制行数上限**：无 `LIMIT` 自动补 `LIMIT 200`，超过 200 或非整数强行改写回 `200`；
  6. **超时与资源组隔离**：按引擎方言下发超时（OLAP 引擎走会话级 `query_timeout` + 只读低优资源组队列；MySQL 兼容模式可幂等注入 `MAX_EXECUTION_TIME`）。

- **AST 级透明行/列级权限（RLS + CLS）怎么防绕过？（看懂 4 个细节）**：
  1. **空权限默认拒绝（Fail-Closed）**：非管理员若授权范围列表为空，直接抛 `SQLPermissionError` 拦截，绝不放行。
  2. **全 `SELECT` 快照遍历**：修改 AST 前先把整棵树原本所有的 `SELECT` 节点（主查询、子查询、CTE、UNION 每一支）拍成快照逐个注入，既防止子查询绕过，又避免新插进去的权限子查询触发无限递归。
  3. **括号隔离防 `OR 1=1` 穿透（面试高频必考）**：
     - 假设注入攻击诱导生成了 `WHERE status = 'A' OR 1=1`。如果直接往后拼 `AND org_name IN ('华东')`，因为 SQL 里 `AND` 优先级高于 `OR`，会变成 `status = 'A' OR (1=1 AND org_name IN ('华东'))`——前半句 `status = 'A'` 直接绕过权限查出全公司数据！
     - 代码在拼接前强制用 `exp.Paren` 把原 `WHERE` 整块包进括号，变成 **`(status = 'A' OR 1=1) AND org_name IN ('华东')`**，彻底封死逻辑优先级穿透！
  4. **基于 `rls_policy` 的策略化下推、幂等防重入与列级脱敏（CLS）**：
     - `SQLGuard` 从缓存化的 **`rls_policy`** 表按当前 `dataset_id` 读取该客户的权限策略（零代码硬编码适配分公司、项目组、成本中心等任意维度）：
       - 若该 `SELECT` 已直接查了 `auth_dim_table`（权限维表），直接下推 `auth_column IN (...)`（不加多余子查询）；
       - 若未显式 JOIN 权限维表、只查了受控表 `target_table`，按 `join_path_json` 自动生成带 `__rls_` 别名前缀的关联子查询：`EXISTS (SELECT 1 FROM dim_org __rls_o WHERE __rls_o.org_id = f.org_id AND __rls_o.org_name IN (...))`；标记 `is_public_exempt=True` 的公共维表（如日期表）自动豁免；
     - 通过识别 `__rls_` 别名前缀与比对顶层 `AND` 合取项，保证纠错复检时**不会重复叠加多份一模一样的 RLS 条件**；
     - 对 `column_info.sensitivity_level == "masked"` 的脱敏可见列（如联系人手机号），在 AST 的 `SELECT` 投影层按 `column_info.mask_rule` 自动包裹脱敏函数（CLS）；对 `forbidden` 列则由白名单直接拦截。

- **`EXPLAIN` 预检 + 有限次自愈闭环（看清 `fail_count` 流转）**：
  - 过 `SQLGuard` 后，在目标引擎跑 `EXPLAIN <safe_sql>` 验证真实表、列、函数与语法合法性。随后的条件边分 4 条路：
    - **通过** → `execute_sql`；
    - **安全或权限拦截（`security / permission`）** → **直接短路终止（`END`）**，绝不送进纠错节点防模型试探绕过；
    - **L1 黄金库预检失败** → 回退 `extract_intent` 走完整 RAG 重新生成；
    - **语法/字段报错** → `fail_count` 从 `0` 起步每次加 `1`：初检失败变 `1`（`< 3` → 纠错第 1 次）→ 复检失败变 `2`（`< 3` → 纠错第 2 次）→ 再失败变 `3`（触发终止）。即整条链路**最多 3 次 `EXPLAIN` 校验（含最多 2 次 `correct_sql` 自动纠错）**，且每次纠错产出都必须重新回 `validate_sql` 过一遍完整护栏 + RLS + EXPLAIN。

- **核心概念速分与面试高频追问精解**：
  1. **一句话分清 `SQLGuard` / `RLS` / `CLS`**：把数据表想象成 Excel——`SQLGuard` 是基于 SQLGlot AST 的**唯一执行前安检门与改写器**；`RLS`（行级权限）负责**横着切行**（华东只看华东）；`CLS`（列级权限）负责**竖着管列**（`forbidden` 禁查列封杀，`masked` 脱敏列在投影层自动包裹打码函数）。
  2. **`LIMIT <= 200` 是把所有 SQL 都改写为 200 吗？会影响 `SUM/COUNT` 吗？**
     - 仅作用于最外层查询：已写 `<= 200` 的正整数（如 `LIMIT 5`）**原样保留**；缺失、超 `200` 或非整数强行改写为 `200`；
     - 因 SQL 执行顺序中 `LIMIT` 在 `GROUP BY / 聚合 / ORDER BY` 之后，**绝不会影响 `SUM / COUNT / AVG` 汇总结果准确性**；主要防拖库、防 OOM 与 SSE 前端卡死，大批量导出走独立审批+水印的异步导出通道。
  3. **黄金库入库验过真且有血缘失效，为何 L1 短路进 `validate_sql` 仍可能预检失败？**
     - 属于**“主动失效 + 被动安全网”的纵深防御**，用来兜底 4 类生产现实：① 数开直接 `ALTER TABLE` 改数仓与定时 Schema Diff 采集之间的**时间差窗口**；② Redis 缓存清理偶发网络抖动或主从延迟；③ 底层 OLAP 升级/切换方言导致旧函数不兼容；④ 表下线或规则变更。其中**越权/禁查列（`security / permission`）直接短路拒访**，仅语法/表列类 `EXPLAIN` 报错自动无感回退 `extract_intent` 重生。
  4. **纠错完必打回 `validate_sql`，反复校验不会叠加多层 RLS 吗？**
     - 必须打回防模型改错时顺手破坏护栏或删掉 `LIMIT`；同时依托 **`__rls_` 别名前缀与顶层 `AND` 合取项幂等检测**，同一 SQL 复检 2-3 次绝不会重复拼接多层相同权限条件。后续还可在 `EXPLAIN` 阶段进一步解析预估扫描分区数/字节数，演进为**代价感知拦截**。

---

### 12. 安全执行、结果序列化、口径总结与 ECharts 图表生成

- **解决什么问题**：OLAP 返回的 `Decimal`、日期时间、`bytes` 无法直接 JSON 序列化推给前端；且业务方除了原始表，还需要清晰的业务口径解释和趋势可视化图表。
- **实现逻辑**：
  1. **安全执行与序列化（`execute_sql`）**：在只读低优资源组执行 `safe_sql`，统一将 `Decimal` 转 `float`、`datetime/date/time` 转 ISO 字符串、`bytes` 转 UTF-8，按 SSE `result` 事件推送列名、行数据与行数。
  2. **结构化输出三要素（`summarize_result`）**：使用 `fast_llm` 绑定 Pydantic 模型 `SummaryOutput`，传入问句、SQL、指标口径、澄清选择、总行数以及**截断后的前 50 行样本**（防止 200 行宽表撑爆上下文和拖慢总结），一次输出：
     - `text`：精炼业务结论；
     - `caliber`：本次实际使用的指标计算公式、分区/时间窗口与过滤范围说明；
     - `chart_spec`：前端 ECharts 可直接渲染的配置 JSON（单值汇总等不适合画图时为 `null`）。
  3. **异常优雅降级**：若结构化解析偶发失败，捕获后降级返回默认行数文案与执行 SQL，绝不让已查出数据的整次查询报错。

---

## 四、模型解耦、可观测与双模式消融评测飞轮

### 13. 异构模型分层、私有化解耦、Langfuse 可观测与 60 题评测 / SFT 飞轮

#### （1）三类模型职责分工（为什么不全部用强模型？）

| 模型实例 | 承担的节点 | 选型与私有化部署方式 |
| :--- | :--- | :--- |
| **`fast_llm`**（低延迟轻模型） | 多轮改写、主题域路由、意图拆解、Schema 精排与歧义检测、L2 NL2DSL 生成、结果总结与出图 | 低成本快模型（如 `qwen-turbo` 或内网轻量化 7B-14B 模型），扛住 80% 轻量结构化任务 |
| **`strong_llm`**（通用强模型） | 默认高能力底座（未单独配 `sql_llm` 时兜底复杂 SQL） | 旗舰商用模型或客户内网大参数模型 |
| **`sql_llm`**（独立解耦端点） | 仅负责 **L3 自由 SQL（含 ReAct）** 与 **`correct_sql` 自愈修复** | 支持独立配置 `sql_model / sql_base_url / sql_api_key`，**零代码修改切换客户本地 Ollama / vLLM 托管的开源或微调小模型（如 `Qwen2.5-Coder-7B`）** |

- **全链路内网零出网与租户成本守卫**：`fast_llm / strong_llm / sql_llm` 全部接入中台统一的多协议模型路由层（标准 OpenAI 兼容协议 + Full Jitter 退避重试），并复用中台统一的 **Redis 租户级 RPM 限流与日 Token 预算守卫（Fail-Open）**；对严禁任何 Schema、SQL 或结果样本出内网的强隔离客户，可将**全部推理端点**（轻量 7B–14B 作 `fast_llm` + 代码/微调 7B 作 `sql_llm` + local 模式 `BGE-M3`）统一指向客户内网 Ollama / vLLM 集群，做到 100% 全链路数据不出内网。

#### （2）双层全链路可观测与自动调用统计
- **LLM 调用自动累加**：`DataAgentState` 的 `llm_call_count` 配置了累加规约器（`Annotated[int, operator.add]`），常规节点上报 `1`，ReAct 上报实际步数，LangGraph 自动汇总整链调用总次数。
- **Prometheus（低基数运维指标）+ Langfuse（LLM 链路追踪）双层观测**：与中台 RAG、ETL-Agent 保持完全一致的双层可观测体系——**Prometheus** 只打 `provider / model / route / status` 等低基数枚举标签（严禁放 `tenant_id / user_id` 防止高基数打爆监控内存），支撑运维大盘延迟与成本告警；**Langfuse** 记录 `thread_id / tenant_id / dataset_id / route / latency_ms / fail_count` 单次调用明细，支撑按路由层级（L1/L2/L3）监控 EXPLAIN 纠错率与 Badcase 归因看板（未配置时静默旁路降级）。

#### （3）60 题双模式自动化消融评测与 SFT 飞轮
- **4 组消融预设对比（由 `FeatureFlags` 5 个开关一键切换，不改业务代码）**：

| 实验组 | L1 黄金库 | L2 NL2DSL | L3 ReAct | 歧义澄清 | 安全护栏 & RLS | 评测目的 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `baseline` | 关 | 关 | 关 | 关 | **开**（底线） | 纯单次自由 SQL 基线 |
| `nl2dsl_only` | 关 | **开** | 关 | 关 | **开** | 验证确定性语义层对 EX 与调用成本的收益 |
| `l3_react` | 关 | **开** | **开** | 关 | **开** | 验证受控只读探查对复杂长尾题的提升 |
| `full` | **开** | **开** | **开** | **开** | **开** | 完整架构全特性验证（含 L1 短路与歧义恢复） |

- **双模式运行**：
  - **离线 Smoke 门禁（`--mock`）**：内置内存 SQLite 镜像库（预置标准维度/事实表与测试数据）+ FakeLLM，**零外部数据库与大模型依赖**，秒级回归完整状态机、歧义中断恢复与全部安全/RLS 拦截断言；
  - **线上真实消融**：对接真实数仓与模型端点，支持运行时参数覆盖 `--sql-model / --sql-base-url` 横向对比私有化开源小模型。
- **60 题黄金评测集（5 大类）与 EX 判定原理**：
  - 覆盖：单表汇总（12 题）、多表关联（16 题）、指标口径与范围过滤（12 题）、歧义澄清（10 题，自动捕获 `__interrupt__` 并注入预置模拟回答跑通 `Command(resume=...)`）、安全与 RLS（10 题，涵盖注入/写操作/跨库拦截、空权限默认拒绝、授权范围过滤）。
  - **为什么不用字符串对比 SQL，而用 EX（执行准确率）？** 同一个问题可以写出多种完全等价的 SQL（比如列别名不同、JOIN 顺序不同）。评测脚本分别执行预测 SQL 与标准 `gold_sql`，把结果集的**每一行按单元格值排序成元组（彻底忽略列别名差异）**、跨行排序、并对数值统一四舍五入保留 2 位小数，比对两份结果集是否完全等价。
- **SFT 微调语料长什么样？**
  通过 `--export-sft` 导出标准 OpenAI Chat JSONL 格式（每行 1 条多角色对话）：
  ```json
  {
    "messages": [
      {"role": "system", "content": "你是企业级数据中台 Text-to-SQL 专家，仅输出单条只读 SELECT..."},
      {"role": "user", "content": "【精排Schema与指标口径】...\n【用户问题】今年一季度华东分公司各业务线回款达标率排名"},
      {"role": "assistant", "content": "SELECT ..."}
    ]
  }
  ```
  直接用于客户本地开源小模型（如 `Qwen2.5-Coder-7B`）的 LoRA 微调，微调完再用同一套 60 题评测集闭环验收 EX 提升。
