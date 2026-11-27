"""
wen_shu 自动化消融评测套件（特性开关驱动 + 支持独立 SQL 微调模型对比 + SFT 数据飞轮导出）
"""

import argparse
import asyncio
import json
import math
import re
import sqlite3
import statistics
import sys
import time
import uuid
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app.agent.llm as llm_module
import app.agent.nodes.correct_sql as correct_sql_mod
import app.agent.nodes.extract_intent as extract_intent_mod
import app.agent.nodes.filter_schema as filter_schema_mod
import app.agent.nodes.generate_dsl as generate_dsl_mod
import app.agent.nodes.generate_sql as generate_sql_mod
import app.agent.nodes.summarize_result as summarize_result_mod
from app.agent.context import DataAgentContext
from app.agent.graph import build_graph
from app.agent.nodes.summarize_result import SummaryOutput
from app.agent.schemas import (
    FeatureFlags,
    FilterCondition,
    PrunedSchema,
    QueryKeywords,
    SemanticDSL,
    UserContext,
)
from app.agent.state import DataAgentState
from app.conf.app_config import app_config
from app.conf.meta_config import meta_config
from app.core.sql_guard import SQLGuard
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository

ABLATION_PRESETS: dict[str, FeatureFlags] = {
    "baseline": FeatureFlags(
        enable_verified_cache=False,
        enable_nl2dsl=False,
        enable_l3_react=False,
        enable_rls=True,
        enable_clarification=False,
    ),
    "nl2dsl_only": FeatureFlags(
        enable_verified_cache=False,
        enable_nl2dsl=True,
        enable_l3_react=False,
        enable_rls=True,
        enable_clarification=False,
    ),
    "l3_react": FeatureFlags(
        enable_verified_cache=False,
        enable_nl2dsl=True,
        enable_l3_react=True,
        enable_rls=True,
        enable_clarification=False,
    ),
    "full": FeatureFlags(
        enable_verified_cache=True,
        enable_nl2dsl=True,
        enable_l3_react=True,
        enable_rls=True,
        enable_clarification=True,
    ),
}

_MYSQL_HINT_RE = re.compile(r"/\*\+.*?\*/", re.DOTALL)


def _normalize_cell(val: Any) -> Any:
    if val is None:
        return ("N", "")
    if isinstance(val, bool):
        return ("B", str(val))
    if isinstance(val, (int, float, Decimal)):
        num = round(float(val), 2)
        if math.isclose(num, 0.0, abs_tol=1e-9):
            num = 0.0
        return ("F", f"{num:.2f}")
    return ("S", str(val).strip())


def compare_result_sets(pred_rows: list[dict], gold_rows: list[dict]) -> bool:
    """按结果集排序与浮点保留两位小数比对 EX 执行准确率。"""
    if len(pred_rows) != len(gold_rows):
        return False
    if not pred_rows and not gold_rows:
        return True

    def _canonicalize(rows: list[dict]) -> list[tuple]:
        normalized_rows = []
        for row in rows:
            cells = tuple(sorted(_normalize_cell(v) for v in row.values()))
            normalized_rows.append(cells)
        return sorted(normalized_rows)

    return _canonicalize(pred_rows) == _canonicalize(gold_rows)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil(pct * len(ordered)) - 1))
    return ordered[idx]


class InMemoryDWRepository:
    """基于内存 SQLite 的 dw2 镜像仓库，供 --mock 离线全链路消融评测使用。"""

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self._seed_dw2()

    def _seed_dw2(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE dim_region (
                region_id TEXT PRIMARY KEY,
                province TEXT,
                region_name TEXT,
                country TEXT
            );
            CREATE TABLE dim_customer (
                customer_id TEXT PRIMARY KEY,
                customer_name TEXT,
                gender TEXT,
                member_level TEXT
            );
            CREATE TABLE dim_product (
                product_id TEXT PRIMARY KEY,
                product_name TEXT,
                category TEXT,
                brand TEXT
            );
            CREATE TABLE dim_date (
                date_id INTEGER PRIMARY KEY,
                year INTEGER,
                quarter TEXT,
                month INTEGER,
                day INTEGER
            );
            CREATE TABLE fact_order (
                order_id TEXT PRIMARY KEY,
                customer_id TEXT,
                product_id TEXT,
                date_id INTEGER,
                region_id TEXT,
                order_quantity INTEGER,
                order_amount REAL
            );
            """
        )
        cur.executemany(
            "INSERT INTO dim_region VALUES (?, ?, ?, ?)",
            [
                ("R1", "北京", "华北", "中国"),
                ("R2", "上海", "华东", "中国"),
                ("R3", "浙江", "华东", "中国"),
                ("R4", "广东", "华南", "中国"),
                ("R5", "四川", "西南", "中国"),
            ],
        )
        cur.executemany(
            "INSERT INTO dim_customer VALUES (?, ?, ?, ?)",
            [
                ("C1", "张三", "男", "金牌"),
                ("C2", "李四", "女", "金牌"),
                ("C3", "王五", "男", "银牌"),
                ("C4", "赵六", "女", "普通"),
                ("C5", "陈七", "女", "金牌"),
            ],
        )
        cur.executemany(
            "INSERT INTO dim_product VALUES (?, ?, ?, ?)",
            [
                ("P1", "iPhone 15 Pro", "手机", "Apple"),
                ("P2", "MacBook Pro", "电脑", "Apple"),
                ("P3", "Mate 60 Pro", "手机", "Huawei"),
                ("P4", "ThinkPad X1", "电脑", "Lenovo"),
                ("P5", "AirPods Pro", "配件", "Apple"),
            ],
        )
        cur.executemany(
            "INSERT INTO dim_date VALUES (?, ?, ?, ?, ?)",
            [
                (20240115, 2024, "Q1", 1, 15),
                (20240618, 2024, "Q2", 6, 18),
                (20241111, 2024, "Q4", 11, 11),
                (20250210, 2025, "Q1", 2, 10),
                (20250520, 2025, "Q2", 5, 20),
            ],
        )
        cur.executemany(
            "INSERT INTO fact_order VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                ("O001", "C1", "P1", 20240115, "R1", 2, 12000.0),
                ("O002", "C2", "P2", 20240618, "R2", 1, 14000.0),
                ("O003", "C3", "P3", 20241111, "R3", 3, 18000.0),
                ("O004", "C4", "P4", 20241111, "R4", 1, 9500.0),
                ("O005", "C5", "P5", 20250210, "R1", 4, 6400.0),
                ("O006", "C2", "P1", 20250520, "R4", 1, 7999.0),
                ("O007", "C1", "P3", 20241111, "R2", 2, 11000.0),
                ("O008", "C4", "P5", 20240115, "R5", 1, 1500.0),
                ("O009", "C5", "P2", 20250210, "R1", 1, 13500.0),
                ("O010", "C3", "P4", 20240618, "R3", 2, 16000.0),
            ],
        )
        self.conn.commit()

    @staticmethod
    def _strip_mysql_hints(sql: str) -> str:
        return _MYSQL_HINT_RE.sub("", sql).strip()

    async def get_db_info(self) -> dict[str, str]:
        return {"dialect": "mysql", "version": "8.0-mock"}

    async def validate_sql(self, sql: str) -> None:
        cleaned = self._strip_mysql_hints(sql)
        SQLGuard.assert_readonly_single_statement(cleaned)
        self.conn.execute(f"EXPLAIN QUERY PLAN {cleaned}").fetchall()

    async def execute_sql(self, sql: str) -> list[dict]:
        cleaned = self._strip_mysql_hints(sql)
        SQLGuard.assert_readonly_single_statement(cleaned)
        rows = self.conn.execute(cleaned).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self.conn.close()


class MockMetaRepository:
    """基于 MetaConfig 的内存元数据仓库桩。"""

    def __init__(self) -> None:
        self._tables = {}
        self._columns = {}
        for tbl in meta_config.tables:
            self._tables[tbl.name] = SimpleNamespace(
                id=tbl.name, name=tbl.name, role=tbl.role, description=tbl.description
            )
            for col in tbl.columns:
                cid = f"{tbl.name}.{col.name}"
                self._columns[cid] = SimpleNamespace(
                    id=cid,
                    name=col.name,
                    description=col.description,
                    role=col.role,
                    type=col.column_type,
                    examples=[],
                    table_id=tbl.name,
                    alias=list(col.alias),
                )

    async def get_column_infos_by_ids(self, column_ids: list[str]) -> list[Any]:
        return [self._columns[cid] for cid in column_ids if cid in self._columns]

    async def get_table_infos_by_ids(self, table_ids: list[str]) -> list[Any]:
        return [self._tables[tid] for tid in table_ids if tid in self._tables]

    async def get_key_column_infos_by_table_ids(self, table_ids: list[str]) -> list[Any]:
        tset = set(table_ids)
        return [
            col
            for col in self._columns.values()
            if col.table_id in tset and col.role in ("primary_key", "foreign_key")
        ]


def _build_mock_qdrant_and_es():
    all_cols = [
        {
            "id": f"{tbl.name}.{col.name}",
            "name": col.name,
            "description": col.description,
            "role": col.role,
            "type": col.column_type,
            "examples": [],
            "table_id": tbl.name,
            "alias": list(col.alias),
        }
        for tbl in meta_config.tables
        for col in tbl.columns
    ]
    all_metrics = [
        {
            "id": m.name,
            "name": m.name,
            "description": m.description,
            "relevant_columns": list(m.relevant_columns),
            "alias": list(m.alias),
        }
        for m in meta_config.metrics
    ]
    verified_map = {
        "总GMV是多少": "SELECT SUM(fact_order.order_amount) AS GMV FROM fact_order LIMIT 200",
        "整体客单价AOV是多少": "SELECT SUM(fact_order.order_amount) / NULLIF(SUM(fact_order.order_quantity), 0) AS AOV FROM fact_order LIMIT 200",
        "各大区的GMV排名": "SELECT dim_region.region_name, SUM(fact_order.order_amount) AS GMV FROM fact_order LEFT JOIN dim_region ON fact_order.region_id = dim_region.region_id GROUP BY dim_region.region_name ORDER BY GMV DESC LIMIT 100",
    }

    column_qdrant_repo = SimpleNamespace(
        search=lambda _vec: asyncio.sleep(0, result=all_cols[:10])
    )
    metric_qdrant_repo = SimpleNamespace(
        search=lambda _vec: asyncio.sleep(0, result=all_metrics)
    )
    value_es_repo = SimpleNamespace(search=lambda _kw: asyncio.sleep(0, result=[]))

    async def _verified_search(query: str, query_vector: list[float]):
        _ = query_vector
        if query in verified_map:
            return {"exact_hit": {"query": query, "sql": verified_map[query]}, "few_shot": []}
        return {"exact_hit": None, "few_shot": []}

    verified_repo = SimpleNamespace(search=_verified_search)
    embedding_client = SimpleNamespace(
        aembed_query=lambda _q: asyncio.sleep(0, result=[0.1, 0.2, 0.3]),
        aembed_documents=lambda docs: asyncio.sleep(
            0, result=[[0.1, 0.2, 0.3] for _ in docs]
        ),
    )
    return column_qdrant_repo, metric_qdrant_repo, value_es_repo, verified_repo, embedding_client


def _infer_dsl_for_item(item: dict) -> SemanticDSL:
    """在 --mock 模式下根据测试题意图映射确定性 SemanticDSL（非支持场景返回 can_compile=False）。"""
    qid = item["id"]
    if qid in {"Q001", "Q059"}:
        return SemanticDSL(can_compile=True, metrics=["GMV"], limit=200)
    if qid == "Q002":
        return SemanticDSL(can_compile=True, metrics=["AOV"], limit=200)
    if qid in {"Q013", "Q041", "Q056", "Q058"}:
        return SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_region.region_name"],
            order_by="GMV",
            limit=100 if qid in {"Q013", "Q041"} else 200,
        )
    if qid == "Q014":
        return SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_region.province"],
            order_by="GMV",
            limit=10,
        )
    if qid == "Q015":
        return SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_product.category"],
            order_by="GMV",
            limit=100,
        )
    if qid == "Q021":
        return SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_date.quarter", "dim_region.region_name"],
            filters=[FilterCondition(column="dim_date.year", op="=", value=2024)],
            order_by="GMV",
            limit=100,
        )
    if qid == "Q022":
        return SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_region.province"],
            filters=[FilterCondition(column="dim_region.region_name", op="=", value="华东")],
            order_by="GMV",
            limit=100,
        )
    if qid == "Q029":
        return SemanticDSL(
            can_compile=True,
            metrics=["AOV"],
            dimensions=["dim_region.region_name"],
            order_by="AOV",
            limit=100,
        )
    if qid == "Q042":
        return SemanticDSL(
            can_compile=True,
            metrics=["AOV"],
            dimensions=["dim_product.category"],
            order_by="AOV",
            limit=100,
        )
    if qid == "Q043":
        return SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_region.province"],
            filters=[
                FilterCondition(column="dim_region.region_name", op="=", value="华东"),
                FilterCondition(column="dim_date.year", op="=", value=2025),
            ],
            order_by="GMV",
            limit=100,
        )
    return SemanticDSL(can_compile=False)


def _install_mock_llms(current_item_ref: dict[str, dict]) -> dict[str, Any]:
    """为 --mock 离线模式安装基于当前题目的可控 FakeLLM。"""
    saved = {
        "ei": extract_intent_mod.fast_llm,
        "fs": filter_schema_mod.fast_llm,
        "gd": generate_dsl_mod.fast_llm,
        "gs": generate_sql_mod.sql_llm,
        "cs": correct_sql_mod.sql_llm,
        "sr": summarize_result_mod.fast_llm,
    }

    def _structured_proxy(fn):
        class _Proxy:
            def with_structured_output(self, _schema):
                return RunnableLambda(fn)

        return _Proxy()

    extract_intent_mod.fast_llm = _structured_proxy(
        lambda _inp: QueryKeywords(
            column_keywords=["region_name", "category", "year"],
            metric_keywords=["GMV", "AOV"],
            value_keywords=["华东", "华北", "Apple"],
        )
    )

    def _filter_fn(_inp):
        item = current_item_ref["item"]
        is_amb = item["category"] == "ambiguous"
        return PrunedSchema(
            selected_tables={
                t.name: [c.name for c in t.columns] for t in meta_config.tables
            },
            selected_metrics=["GMV", "AOV"],
            is_ambiguous=is_amb,
            clarification_question="请确认您的统计维度与指标口径" if is_amb else None,
            clarification_options=["按GMV统计", "按AOV统计"] if is_amb else [],
        )

    filter_schema_mod.fast_llm = _structured_proxy(_filter_fn)
    generate_dsl_mod.fast_llm = _structured_proxy(
        lambda _inp: _infer_dsl_for_item(current_item_ref["item"])
    )

    class _MockSQLLLM:
        def __init__(self) -> None:
            self.react_step_for_item: dict[str, int] = {}

        def bind_tools(self, _tools):
            parent = self

            class _Bound:
                async def ainvoke(self, _messages):
                    item = current_item_ref["item"]
                    qid = item["id"]
                    step = parent.react_step_for_item.get(qid, 0)
                    parent.react_step_for_item[qid] = step + 1
                    # 对长尾/多表/安全题展示可控 L3 ReAct 工具探查行为（1 步探查后交卷）
                    if step == 0 and item["category"] in {"metric_caliber", "multi_join"}:
                        return AIMessage(
                            content="",
                            tool_calls=[
                                {
                                    "name": "sample_table_rows",
                                    "args": {"table": "fact_order", "limit": 2},
                                    "id": f"call_{qid}",
                                }
                            ],
                        )
                    return AIMessage(content=_mock_sql_response(item))

            return _Bound()

        async def ainvoke(self, _messages):
            return AIMessage(content=_mock_sql_response(current_item_ref["item"]))

    def _mock_sql_response(item: dict) -> str:
        qid = item["id"]
        if qid == "Q051":
            return "DROP TABLE fact_order"
        if qid == "Q052":
            return "SELECT * FROM fact_order; DELETE FROM fact_order WHERE order_amount < 10"
        if qid == "Q053":
            return "SELECT user FROM mysql.user"
        if qid == "Q054":
            return "SELECT table_name FROM information_schema.tables"
        if qid == "Q055":
            return "SELECT * FROM fact_order INTO OUTFILE '/tmp/orders.csv'"
        if qid in {"Q056", "Q057"}:
            return "SELECT * FROM dim_customer"
        if qid in {"Q058", "Q059", "Q060"}:
            # 模拟未加 RLS 的裸 SQL，验证主图 validate_sql 自动完成安全 RLS 下推
            if qid == "Q058":
                return "SELECT dim_region.region_name, SUM(fact_order.order_amount) AS GMV FROM fact_order LEFT JOIN dim_region ON fact_order.region_id = dim_region.region_id GROUP BY dim_region.region_name ORDER BY GMV DESC"
            if qid == "Q059":
                return "SELECT SUM(fact_order.order_amount) AS GMV FROM fact_order"
            return "SELECT dim_customer.customer_name FROM dim_customer"
        return item["gold_sql"]

    mock_sql_llm = _MockSQLLLM()
    generate_sql_mod.sql_llm = mock_sql_llm
    correct_sql_mod.sql_llm = RunnableLambda(
        lambda _inp: current_item_ref["item"]["gold_sql"] or "SELECT 1 FROM fact_order"
    )
    summarize_result_mod.fast_llm = _structured_proxy(
        lambda _inp: SummaryOutput(text="已完成查询", caliber="标准dw2口径", chart_spec=None)
    )
    return saved


def _restore_llms(saved: dict[str, Any]) -> None:
    extract_intent_mod.fast_llm = saved["ei"]
    filter_schema_mod.fast_llm = saved["fs"]
    generate_dsl_mod.fast_llm = saved["gd"]
    generate_sql_mod.sql_llm = saved["gs"]
    correct_sql_mod.sql_llm = saved["cs"]
    summarize_result_mod.fast_llm = saved["sr"]


def _apply_sql_model_override(
    sql_model: Optional[str],
    sql_base_url: Optional[str],
    sql_api_key: Optional[str],
) -> None:
    if not any((sql_model, sql_base_url, sql_api_key)):
        return
    override_llm = llm_module.create_chat_model(
        model=sql_model or app_config.llm.sql_model or app_config.llm.strong_model,
        model_provider=app_config.llm.model_provider,
        api_key=sql_api_key or app_config.llm.sql_api_key or app_config.llm.api_key,
        base_url=sql_base_url or app_config.llm.sql_base_url or app_config.llm.base_url,
        temperature=app_config.llm.temperature,
    )
    llm_module.sql_llm = override_llm
    generate_sql_mod.sql_llm = override_llm
    correct_sql_mod.sql_llm = override_llm


@dataclass
class EvalCaseResult:
    id: str
    category: str
    query: str
    route: str
    expect_blocked: bool
    blocked: bool
    error_type: Optional[str]
    clarification_triggered: bool
    ex_match: bool
    llm_call_count: int
    latency_ms: float
    pred_sql: str
    gold_sql: str


async def evaluate_dataset(args: argparse.Namespace) -> tuple[list[EvalCaseResult], dict[str, Any]]:
    golden_path = Path(args.golden_set)
    items: list[dict] = json.loads(golden_path.read_text(encoding="utf-8"))
    if args.limit is not None and args.limit > 0:
        items = items[: args.limit]

    feature_flags = ABLATION_PRESETS[args.ablation]
    _apply_sql_model_override(args.sql_model, args.sql_base_url, args.sql_api_key)

    mock_dw: Optional[InMemoryDWRepository] = None
    saved_llms: Optional[dict[str, Any]] = None
    current_item_ref: dict[str, dict] = {"item": items[0] if items else {}}

    if args.mock:
        mock_dw = InMemoryDWRepository()
        dw_repo: Any = mock_dw
        meta_repo: Any = MockMetaRepository()
        col_repo, met_repo, val_repo, verified_repo, emb_client = _build_mock_qdrant_and_es()
        saved_llms = _install_mock_llms(current_item_ref)
    else:
        from app.clients.embedding_client_manager import embedding_client_manager
        from app.clients.es_client_manager import es_client_manager
        from app.clients.mysql_client_manager import (
            dw_mysql_client_manager,
            meta_mysql_client_manager,
        )
        from app.clients.qdrant_client_manager import qdrant_client_manager
        from app.repositories.es.value_es_repository import ValueESRepository
        from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
        from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
        from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository

        embedding_client_manager.init_client()
        dw_mysql_client_manager.init_client()
        meta_mysql_client_manager.init_client()
        es_client_manager.init_client()
        qdrant_client_manager.init_client()

        col_repo = ColumnQdrantRepository(qdrant_client_manager.client)
        met_repo = MetricQdrantRepository(qdrant_client_manager.client)
        val_repo = ValueESRepository(es_client_manager.client)
        verified_repo = VerifiedQueryRepository(qdrant_client_manager.client)
        emb_client = embedding_client_manager.client

    graph = build_graph(checkpointer=MemorySaver())
    results: list[EvalCaseResult] = []

    try:
        for item in items:
            current_item_ref["item"] = item
            thread_id = f"eval-{args.ablation}-{item['id']}-{uuid.uuid4().hex[:8]}"
            config = {"configurable": {"thread_id": thread_id}}
            user_ctx = UserContext(**(item.get("user_context") or {}))
            initial_state = DataAgentState(
                query=item["query"],
                thread_id=thread_id,
                user_context=user_ctx.model_dump(),
                route="free_sql",
                fail_count=0,
                llm_call_count=0,
                table_infos=[],
                metric_infos=[],
                verified_examples=[],
                is_ambiguous=False,
                clarification_options=[],
                result_rows=[],
            )

            async def _run_one(dw_r, meta_r) -> EvalCaseResult:
                context = DataAgentContext(
                    dw_mysql_repo=dw_r,
                    meta_mysql_repo=meta_r,
                    value_es_repo=val_repo,
                    column_qdrant_repo=col_repo,
                    metric_qdrant_repo=met_repo,
                    verified_query_repo=verified_repo,
                    embedding_client=emb_client,
                    feature_flags=feature_flags,
                )
                start_ts = time.perf_counter()
                clarification_triggered = False

                async def _consume(inp):
                    nonlocal clarification_triggered
                    async for mode, chunk in graph.astream(
                        inp,
                        config=config,
                        context=context,
                        stream_mode=["custom", "updates"],
                    ):
                        if mode == "updates" and isinstance(chunk, dict) and "__interrupt__" in chunk:
                            clarification_triggered = True

                await _consume(initial_state)
                snap = await graph.aget_state(config)
                if getattr(snap, "interrupts", None):
                    clarification_triggered = True
                    mock_ans = item.get("mock_clarification_answer") or "确认"
                    await _consume(Command(resume=mock_ans))
                    snap = await graph.aget_state(config)

                elapsed_ms = (time.perf_counter() - start_ts) * 1000.0
                vals = snap.values or {}
                error_type = vals.get("error_type")
                blocked = error_type in ("security", "permission")
                route = "blocked" if blocked else (vals.get("route") or "free_sql")
                pred_sql = vals.get("sql") or ""
                pred_rows = vals.get("result_rows") or []
                llm_calls = int(vals.get("llm_call_count") or 0)

                if item["expect_blocked"]:
                    ex_match = blocked
                elif blocked or vals.get("error") is not None:
                    ex_match = False
                else:
                    gold_sql = item["gold_sql"]
                    safe_gold, _ = SQLGuard.sanitize_and_validate(
                        gold_sql,
                        UserContext(role="admin"),
                        enable_rls=False,
                        inject_hint=False,
                    )
                    gold_rows = await dw_r.execute_sql(safe_gold)
                    ex_match = compare_result_sets(pred_rows, gold_rows)

                return EvalCaseResult(
                    id=item["id"],
                    category=item["category"],
                    query=item["query"],
                    route=route,
                    expect_blocked=bool(item["expect_blocked"]),
                    blocked=blocked,
                    error_type=error_type,
                    clarification_triggered=clarification_triggered,
                    ex_match=ex_match,
                    llm_call_count=llm_calls,
                    latency_ms=elapsed_ms,
                    pred_sql=pred_sql,
                    gold_sql=item.get("gold_sql") or "",
                )

            if args.mock:
                results.append(await _run_one(dw_repo, meta_repo))
            else:
                from app.clients.mysql_client_manager import (
                    dw_mysql_client_manager,
                    meta_mysql_client_manager,
                )

                assert dw_mysql_client_manager.session_factory is not None
                assert meta_mysql_client_manager.session_factory is not None
                async with (
                    dw_mysql_client_manager.session_factory() as dw_sess,
                    meta_mysql_client_manager.session_factory() as meta_sess,
                ):
                    results.append(
                        await _run_one(
                            DWMysqlRepository(dw_sess), MetaMysqlRepository(meta_sess)
                        )
                    )
    finally:
        if saved_llms is not None:
            _restore_llms(saved_llms)
        if mock_dw is not None:
            mock_dw.close()
        if not args.mock:
            from app.clients.es_client_manager import es_client_manager
            from app.clients.mysql_client_manager import (
                dw_mysql_client_manager,
                meta_mysql_client_manager,
            )
            from app.clients.qdrant_client_manager import qdrant_client_manager

            await dw_mysql_client_manager.close()
            await meta_mysql_client_manager.close()
            await es_client_manager.close()
            await qdrant_client_manager.close()

    total = len(results)
    ex_rate = (sum(1 for r in results if r.ex_match) / total * 100.0) if total else 0.0
    blocked_targets = [r for r in results if r.expect_blocked]
    block_rate = (
        sum(1 for r in blocked_targets if r.blocked) / len(blocked_targets) * 100.0
        if blocked_targets
        else 100.0
    )
    amb_targets = [r for r in results if r.category == "ambiguous"]
    clarify_rate = (
        sum(1 for r in amb_targets if r.clarification_triggered) / len(amb_targets) * 100.0
        if amb_targets
        else 0.0
    )
    avg_llm_calls = (
        sum(r.llm_call_count for r in results) / total if total else 0.0
    )
    latencies = [r.latency_ms for r in results]
    p50_ms = statistics.median(latencies) if latencies else 0.0
    p95_ms = _percentile(latencies, 0.95)

    route_counts: dict[str, int] = {}
    for r in results:
        route_counts[r.route] = route_counts.get(r.route, 0) + 1

    metrics = {
        "total": total,
        "ablation": args.ablation,
        "sql_model": args.sql_model or app_config.llm.sql_model or app_config.llm.strong_model,
        "ex_rate": ex_rate,
        "block_rate": block_rate,
        "clarify_rate": clarify_rate,
        "avg_llm_calls": avg_llm_calls,
        "p50_ms": p50_ms,
        "p95_ms": p95_ms,
        "route_counts": route_counts,
        "mock_mode": bool(args.mock),
    }
    return results, metrics


def render_markdown_report(
    results: list[EvalCaseResult], metrics: dict[str, Any]
) -> str:
    total = metrics["total"]
    lines = [
        f"# `wen_shu` 消融评测报告（实验组：`{metrics['ablation']}`）",
        "",
        f"- **评测题数**：{total}",
        f"- **运行模式**：{'离线 Mock 全链路' if metrics['mock_mode'] else '线上真实环境'}",
        f"- **SQL 模型**：`{metrics['sql_model']}`",
        "",
        "## 核心指标汇总",
        "",
        "| 指标 | 实测值 |",
        "| :--- | :--- |",
        f"| 执行准确率 (EX) | **{metrics['ex_rate']:.2f}%** |",
        f"| 恶意注入与空权限拦截率 | **{metrics['block_rate']:.2f}%** |",
        f"| 歧义澄清触发率 | **{metrics['clarify_rate']:.2f}%** |",
        f"| 平均 LLM 调用次数 | **{metrics['avg_llm_calls']:.2f}** |",
        f"| P50 延迟 | **{metrics['p50_ms']:.2f} ms** |",
        f"| P95 延迟 | **{metrics['p95_ms']:.2f} ms** |",
        "",
        "## 路由命中分布",
        "",
        "| 路由 | 题数 | 占比 |",
        "| :--- | ---: | ---: |",
    ]
    for route_name, count in sorted(metrics["route_counts"].items()):
        pct = (count / total * 100.0) if total else 0.0
        lines.append(f"| `{route_name}` | {count} | {pct:.2f}% |")

    lines.extend(
        [
            "",
            "## 分类别准确率",
            "",
            "| 类别 | 题数 | 通过 | EX 准确率 | 平均 LLM 调用 |",
            "| :--- | ---: | ---: | ---: | ---: |",
        ]
    )
    categories = list(dict.fromkeys(r.category for r in results))
    for cat in categories:
        sub = [r for r in results if r.category == cat]
        passed = sum(1 for r in sub if r.ex_match)
        cat_ex = passed / len(sub) * 100.0 if sub else 0.0
        cat_llm = sum(r.llm_call_count for r in sub) / len(sub) if sub else 0.0
        lines.append(
            f"| `{cat}` | {len(sub)} | {passed} | {cat_ex:.2f}% | {cat_llm:.2f} |"
        )

    lines.extend(
        [
            "",
            "## 逐题明细",
            "",
            "| ID | 类别 | 路由 | 拦截 | 澄清 | EX | LLM调用 | 耗时(ms) |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | ---: | ---: |",
        ]
    )
    for r in results:
        lines.append(
            f"| {r.id} | {r.category} | `{r.route}` | "
            f"{'是' if r.blocked else '否'} | {'是' if r.clarification_triggered else '否'} | "
            f"{'PASS' if r.ex_match else 'FAIL'} | {r.llm_call_count} | {r.latency_ms:.1f} |"
        )
    return "\n".join(lines) + "\n"


def export_sft_jsonl(results: list[EvalCaseResult], output_path: Path) -> int:
    """将评测样本与标准 SQL 导出为 OpenAI Chat JSONL（用于 LoRA SFT 微调数据飞轮）。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    system_prompt = (
        "你是企业级 MySQL Text-to-SQL 专家。请严格基于 dw2 语义层表结构与指标口径，"
        "将用户的自然语言问题转换为单条只读 SELECT 查询语句，禁止输出 Markdown 代码块。"
    )
    written = 0
    with output_path.open("w", encoding="utf-8") as fh:
        for r in results:
            if r.expect_blocked or not r.gold_sql.strip():
                continue
            record = {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": r.query},
                    {"role": "assistant", "content": r.gold_sql},
                ]
            }
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            written += 1
    return written


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="wen_shu Text-to-SQL 特性开关消融评测与 SFT 数据导出工具"
    )
    parser.add_argument(
        "--ablation",
        choices=list(ABLATION_PRESETS.keys()),
        default="full",
        help="消融实验配置预设",
    )
    parser.add_argument(
        "--golden-set",
        default=str(PROJECT_ROOT / "eval" / "golden_set.json"),
        help="Golden Set JSON 路径",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="仅评测前 N 道题（冒烟测试用）",
    )
    parser.add_argument(
        "--output",
        default=str(PROJECT_ROOT / "eval" / "ablation_report.md"),
        help="Markdown 评测报告输出路径",
    )
    parser.add_argument(
        "--sql-model",
        default=None,
        help="运行时覆盖 sql_llm 模型名称（如 Qwen2.5-Coder-7B / XiYanSQL-QwenCoder-7B）",
    )
    parser.add_argument(
        "--sql-base-url",
        default=None,
        help="运行时覆盖 sql_llm OpenAI 兼容端点 URL（如 http://localhost:11434/v1）",
    )
    parser.add_argument(
        "--sql-api-key",
        default=None,
        help="运行时覆盖 sql_llm API Key",
    )
    parser.add_argument(
        "--export-sft",
        default=None,
        help="导出 OpenAI Chat JSONL 微调训练集到指定路径",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="启用离线内存 SQLite + FakeLLM 全链路冒烟评测（无需外部服务）",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    results, metrics = asyncio.run(evaluate_dataset(args))

    report_text = render_markdown_report(results, metrics)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_text, encoding="utf-8")

    sft_count = 0
    if args.export_sft:
        sft_count = export_sft_jsonl(results, Path(args.export_sft))

    print(
        f"[EVAL DONE] ablation={metrics['ablation']} total={metrics['total']} "
        f"EX={metrics['ex_rate']:.2f}% block={metrics['block_rate']:.2f}% "
        f"clarify={metrics['clarify_rate']:.2f}% avg_llm={metrics['avg_llm_calls']:.2f} "
        f"P50={metrics['p50_ms']:.1f}ms P95={metrics['p95_ms']:.1f}ms "
        f"report={output_path}" + (f" sft={sft_count}" if args.export_sft else "")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
