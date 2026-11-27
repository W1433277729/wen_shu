import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

import app.agent.nodes.correct_sql as correct_sql_mod
import app.agent.nodes.extract_intent as extract_intent_mod
import app.agent.nodes.filter_schema as filter_schema_mod
import app.agent.nodes.generate_dsl as generate_dsl_mod
import app.agent.nodes.generate_sql as generate_sql_mod
import app.agent.nodes.summarize_result as summarize_result_mod
import app.services.query_service as query_service_module
from app.agent.context import DataAgentContext
from app.agent.graph import build_graph
from app.agent.nodes.summarize_result import SummaryOutput
from app.agent.schemas import FeatureFlags, PrunedSchema, QueryKeywords, SemanticDSL
from app.agent.state import DataAgentState
from app.api.dependencies import get_query_service
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository
from app.services.query_service import QueryService
from main import app as fastapi_app


def _make_initial_state(
    query: str,
    user_context: dict | None = None,
    thread_id: str = "t-default",
) -> DataAgentState:
    return DataAgentState(
        query=query,
        thread_id=thread_id,
        user_context=user_context or {"user_id": "u1", "role": "admin", "allowed_regions": []},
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


def _make_meta_and_retrieval_mocks():
    col_amount = SimpleNamespace(
        id="fact_order.order_amount",
        name="order_amount",
        description="订单金额",
        role="measure",
        type="decimal",
        examples=[100.0],
        table_id="fact_order",
        alias=["销售额"],
    )
    col_region_id = SimpleNamespace(
        id="fact_order.region_id",
        name="region_id",
        description="大区ID",
        role="foreign_key",
        type="int",
        examples=[1],
        table_id="fact_order",
        alias=[],
    )
    col_region_name = SimpleNamespace(
        id="dim_region.region_name",
        name="region_name",
        description="大区名称",
        role="dimension",
        type="varchar",
        examples=["华北"],
        table_id="dim_region",
        alias=["大区"],
    )
    col_dim_region_id = SimpleNamespace(
        id="dim_region.region_id",
        name="region_id",
        description="大区主键",
        role="primary_key",
        type="int",
        examples=[1],
        table_id="dim_region",
        alias=[],
    )
    tbl_fact = SimpleNamespace(id="fact_order", name="fact_order", role="fact", description="订单事实表")
    tbl_region = SimpleNamespace(id="dim_region", name="dim_region", role="dim", description="地区维表")

    meta_repo = SimpleNamespace(
        get_column_infos_by_ids=AsyncMock(return_value=[col_amount, col_region_name]),
        get_key_column_infos_by_table_ids=AsyncMock(return_value=[col_region_id, col_dim_region_id]),
        get_table_infos_by_ids=AsyncMock(return_value=[tbl_fact, tbl_region]),
    )
    column_qdrant_repo = SimpleNamespace(
        search=AsyncMock(
            return_value=[
                {
                    "id": "fact_order.order_amount",
                    "name": "order_amount",
                    "description": "订单金额",
                    "role": "measure",
                    "type": "decimal",
                    "examples": [100.0],
                    "table_id": "fact_order",
                    "alias": ["销售额"],
                },
                {
                    "id": "dim_region.region_name",
                    "name": "region_name",
                    "description": "大区名称",
                    "role": "dimension",
                    "type": "varchar",
                    "examples": ["华北"],
                    "table_id": "dim_region",
                    "alias": ["大区"],
                },
            ]
        )
    )
    metric_qdrant_repo = SimpleNamespace(
        search=AsyncMock(
            return_value=[
                {
                    "id": "GMV",
                    "name": "GMV",
                    "description": "成交总额 SUM(fact_order.order_amount)",
                    "relevant_columns": ["fact_order.order_amount"],
                    "alias": ["销售额"],
                }
            ]
        )
    )
    value_es_repo = SimpleNamespace(
        search=AsyncMock(
            return_value=[
                {
                    "id": "dim_region.region_name.华北",
                    "value": "华北",
                    "type": "varchar",
                    "column_id": "dim_region.region_name",
                    "column_name": "region_name",
                    "table_id": "dim_region",
                    "table_name": "dim_region",
                }
            ]
        )
    )
    embedding_client = SimpleNamespace(
        aembed_query=AsyncMock(return_value=[0.1, 0.2, 0.3]),
        aembed_documents=AsyncMock(side_effect=lambda docs: [[0.1, 0.2, 0.3] for _ in docs]),
    )
    return meta_repo, column_qdrant_repo, metric_qdrant_repo, value_es_repo, embedding_client


def _patch_standard_llms(
    monkeypatch: pytest.MonkeyPatch,
    *,
    is_ambiguous: bool = False,
    dsl: SemanticDSL | None = None,
    sql_responses: list[AIMessage] | None = None,
    corrected_sql: str = "SELECT SUM(order_amount) AS GMV FROM fact_order",
):
    call_counters = {
        "extract_intent": 0,
        "filter_schema": 0,
        "generate_dsl": 0,
        "generate_sql": 0,
        "correct_sql": 0,
        "summarize": 0,
    }

    def _make_structured_mock(counter_key: str, factory):
        mock = MagicMock()

        def _with_structured(_schema):
            def _invoke(_input):
                call_counters[counter_key] += 1
                return factory()

            return RunnableLambda(_invoke)

        mock.with_structured_output.side_effect = _with_structured
        return mock

    # extract_intent
    monkeypatch.setattr(
        extract_intent_mod,
        "fast_llm",
        _make_structured_mock(
            "extract_intent",
            lambda: QueryKeywords(
                column_keywords=["region_name"],
                metric_keywords=["GMV"],
                value_keywords=["华北"],
            ),
        ),
    )

    # filter_schema
    monkeypatch.setattr(
        filter_schema_mod,
        "fast_llm",
        _make_structured_mock(
            "filter_schema",
            lambda: PrunedSchema(
                selected_tables={
                    "fact_order": ["order_amount"],
                    "dim_region": ["region_name"],
                },
                selected_metrics=["GMV"],
                is_ambiguous=is_ambiguous,
                clarification_question="请确认需要统计的是哪个口径？" if is_ambiguous else None,
                clarification_options=["GMV(下单金额)", "AOV(客单价)"] if is_ambiguous else [],
            ),
        ),
    )

    # generate_dsl
    default_dsl = dsl or SemanticDSL(
        can_compile=True,
        metrics=["GMV"],
        dimensions=["dim_region.region_name"],
    )
    monkeypatch.setattr(
        generate_dsl_mod,
        "fast_llm",
        _make_structured_mock("generate_dsl", lambda: default_dsl),
    )

    # generate_sql (supports both direct ainvoke & bind_tools)
    responses = list(
        sql_responses
        or [AIMessage(content="SELECT SUM(order_amount) AS GMV FROM fact_order")]
    )

    class FakeBoundLLM:
        async def ainvoke(self, _messages):
            call_counters["generate_sql"] += 1
            return responses.pop(0)

    class FakeSQLLLM:
        def bind_tools(self, _tools):
            return FakeBoundLLM()

        async def ainvoke(self, _messages):
            call_counters["generate_sql"] += 1
            if responses:
                return responses.pop(0)
            return AIMessage(content="SELECT SUM(order_amount) AS GMV FROM fact_order")

    monkeypatch.setattr(generate_sql_mod, "sql_llm", FakeSQLLLM())

    # correct_sql
    async def _correct_invoke(_input):
        call_counters["correct_sql"] += 1
        return corrected_sql

    monkeypatch.setattr(correct_sql_mod, "sql_llm", RunnableLambda(_correct_invoke))

    # summarize_result
    monkeypatch.setattr(
        summarize_result_mod,
        "fast_llm",
        _make_structured_mock(
            "summarize",
            lambda: SummaryOutput(
                text="查询完成",
                caliber="SUM(fact_order.order_amount)",
                chart_spec={"type": "bar"},
            ),
        ),
    )

    return call_counters


def _build_context(
    dw_repo,
    verified_repo,
    feature_flags: FeatureFlags | None = None,
) -> DataAgentContext:
    meta_repo, col_repo, met_repo, val_repo, emb_client = _make_meta_and_retrieval_mocks()
    return DataAgentContext(
        dw_mysql_repo=dw_repo,
        meta_mysql_repo=meta_repo,
        value_es_repo=val_repo,
        column_qdrant_repo=col_repo,
        metric_qdrant_repo=met_repo,
        verified_query_repo=verified_repo,
        embedding_client=emb_client,
        feature_flags=feature_flags or FeatureFlags(),
    )


async def _collect_stream(graph, graph_input, thread_id: str, context: DataAgentContext):
    custom_events: list[dict] = []
    interrupts: list[dict] = []
    async for mode, chunk in graph.astream(
        graph_input,
        config={"configurable": {"thread_id": thread_id}},
        context=context,
        stream_mode=["custom", "updates"],
    ):
        if mode == "custom":
            custom_events.append(chunk)
        elif mode == "updates" and isinstance(chunk, dict) and "__interrupt__" in chunk:
            for intr in chunk["__interrupt__"]:
                interrupts.append(getattr(intr, "value", intr))
    return custom_events, interrupts


@pytest.mark.asyncio
async def test_path_1_l1_verified_exact_hit(monkeypatch: pytest.MonkeyPatch):
    counters = _patch_standard_llms(monkeypatch)
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(return_value=[{"GMV": 8888.0}]),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(
        search=AsyncMock(
            return_value={
                "exact_hit": {"query": "全站GMV总额", "sql": "SELECT SUM(order_amount) AS GMV FROM fact_order"},
                "few_shot": [],
            }
        )
    )
    ctx = _build_context(dw_repo, verified_repo)
    events, interrupts = await _collect_stream(
        graph, _make_initial_state("全站GMV总额"), "path-1", ctx
    )
    snap = await graph.aget_state({"configurable": {"thread_id": "path-1"}})

    assert interrupts == []
    assert snap.values["route"] == "verified"
    assert snap.values["llm_call_count"] == 1  # 仅 summarize_result 调用 1 次
    assert counters["extract_intent"] == 0
    assert counters["generate_dsl"] == 0
    assert "LIMIT 200" in snap.values["sql"]
    assert "MAX_EXECUTION_TIME" in snap.values["sql"]
    assert all("type" in evt for evt in events)


@pytest.mark.asyncio
async def test_path_2_l1_relative_time_skips_direct_hit(monkeypatch: pytest.MonkeyPatch):
    counters = _patch_standard_llms(monkeypatch)
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(return_value=[{"region_name": "华北", "GMV": 500.0}]),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(
        search=AsyncMock(
            return_value={
                "exact_hit": {"query": "今年GMV", "sql": "SELECT 1 FROM fact_order"},
                "few_shot": [],
            }
        )
    )
    ctx = _build_context(dw_repo, verified_repo)
    await _collect_stream(graph, _make_initial_state("今年各地区GMV"), "path-2", ctx)
    snap = await graph.aget_state({"configurable": {"thread_id": "path-2"}})

    assert counters["extract_intent"] == 1
    assert snap.values["route"] == "nl2dsl"
    assert len(snap.values["verified_examples"]) == 1


@pytest.mark.asyncio
async def test_path_3_l2_nl2dsl_compile_success(monkeypatch: pytest.MonkeyPatch):
    counters = _patch_standard_llms(monkeypatch)
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(return_value=[{"region_name": "华北", "GMV": 1200.0}]),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}))
    ctx = _build_context(dw_repo, verified_repo)
    events, _ = await _collect_stream(graph, _make_initial_state("各地区GMV"), "path-3", ctx)
    snap = await graph.aget_state({"configurable": {"thread_id": "path-3"}})

    assert snap.values["route"] == "nl2dsl"
    assert "LEFT JOIN dim_region" in snap.values["sql"]
    assert counters["generate_sql"] == 0
    assert snap.values["llm_call_count"] == 4  # extract_intent + filter_schema + generate_dsl + summarize
    assert all("type" in evt for evt in events)


@pytest.mark.asyncio
async def test_path_4_l3_degrade_and_correct_sql(monkeypatch: pytest.MonkeyPatch):
    counters = _patch_standard_llms(
        monkeypatch,
        dsl=SemanticDSL(can_compile=False),
        sql_responses=[AIMessage(content="SELECT bad_col FROM fact_order")],
        corrected_sql="SELECT order_amount FROM fact_order",
    )
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(side_effect=[RuntimeError("Unknown column bad_col"), None]),
        execute_sql=AsyncMock(return_value=[{"order_amount": 99.0}]),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}))
    ctx = _build_context(dw_repo, verified_repo)
    await _collect_stream(graph, _make_initial_state("订单金额明细"), "path-4", ctx)
    snap = await graph.aget_state({"configurable": {"thread_id": "path-4"}})

    assert counters["generate_sql"] == 1
    assert counters["correct_sql"] == 1
    assert snap.values["fail_count"] == 1
    assert "order_amount" in snap.values["sql"]
    assert snap.values["result_rows"] == [{"order_amount": 99.0}]


@pytest.mark.asyncio
async def test_path_5_l3_react_tool_loop_enforces_rls_and_counts_llm_calls(
    monkeypatch: pytest.MonkeyPatch,
):
    tool_msg_1 = AIMessage(
        content="",
        tool_calls=[
            {"name": "sample_table_rows", "args": {"table": "fact_order", "limit": 2}, "id": "call_1"}
        ],
    )
    tool_msg_2 = AIMessage(
        content="SELECT order_id, order_amount FROM fact_order"
    )
    _patch_standard_llms(
        monkeypatch,
        dsl=SemanticDSL(can_compile=False),
        sql_responses=[tool_msg_1, tool_msg_2],
    )
    graph = build_graph(MemorySaver())

    executed_sqls: list[str] = []

    async def _exec(sql: str):
        executed_sqls.append(sql)
        return [{"order_id": 1, "order_amount": 88.0}]

    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(side_effect=_exec),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}))
    ctx = _build_context(dw_repo, verified_repo)
    events, _ = await _collect_stream(
        graph,
        _make_initial_state(
            "查询订单明细",
            user_context={"user_id": "rm1", "role": "region_manager", "allowed_regions": ["华北"]},
        ),
        "path-5",
        ctx,
    )
    snap = await graph.aget_state({"configurable": {"thread_id": "path-5"}})

    # 探查工具执行的 SQL 与最终主 SQL 都必须被注入 RLS EXISTS 过滤
    assert len(executed_sqls) == 2
    assert all("EXISTS" in s and "华北" in s for s in executed_sqls)
    assert any(e.get("stage") == "L3探查(sample_table_rows)" for e in events)
    # extract_intent(1) + filter_schema(1) + generate_dsl(1) + ReAct(2) + summarize(1) = 6
    assert snap.values["llm_call_count"] == 6


@pytest.mark.asyncio
async def test_path_6_security_injection_short_circuits_without_correct_sql(
    monkeypatch: pytest.MonkeyPatch,
):
    counters = _patch_standard_llms(
        monkeypatch,
        dsl=SemanticDSL(can_compile=False),
        sql_responses=[AIMessage(content="DROP TABLE fact_order")],
    )
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}))
    ctx = _build_context(dw_repo, verified_repo)
    events, _ = await _collect_stream(graph, _make_initial_state("删表测试"), "path-6", ctx)
    snap = await graph.aget_state({"configurable": {"thread_id": "path-6"}})

    assert snap.values["error_type"] == "security"
    assert counters["correct_sql"] == 0
    dw_repo.execute_sql.assert_not_awaited()
    assert any(e.get("type") == "error" and e.get("error_type") == "security" for e in events)


@pytest.mark.asyncio
async def test_path_7_empty_rls_permission_short_circuits(monkeypatch: pytest.MonkeyPatch):
    counters = _patch_standard_llms(monkeypatch)
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}))
    ctx = _build_context(dw_repo, verified_repo)
    events, _ = await _collect_stream(
        graph,
        _make_initial_state(
            "各地区GMV",
            user_context={"user_id": "rm_empty", "role": "region_manager", "allowed_regions": []},
        ),
        "path-7",
        ctx,
    )
    snap = await graph.aget_state({"configurable": {"thread_id": "path-7"}})

    assert snap.values["error_type"] == "permission"
    assert counters["correct_sql"] == 0
    dw_repo.execute_sql.assert_not_awaited()
    assert any(e.get("type") == "error" and e.get("error_type") == "permission" for e in events)


@pytest.mark.asyncio
async def test_path_8_l1_explain_failure_falls_back_to_full_pipeline(
    monkeypatch: pytest.MonkeyPatch,
):
    counters = _patch_standard_llms(monkeypatch)
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(side_effect=[RuntimeError("stale L1 SQL"), None]),
        execute_sql=AsyncMock(return_value=[{"region_name": "华北", "GMV": 666.0}]),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(
        search=AsyncMock(
            return_value={
                "exact_hit": {"query": "全站GMV", "sql": "SELECT bad_col FROM fact_order"},
                "few_shot": [],
            }
        )
    )
    ctx = _build_context(dw_repo, verified_repo)
    await _collect_stream(graph, _make_initial_state("全站GMV"), "path-8", ctx)
    snap = await graph.aget_state({"configurable": {"thread_id": "path-8"}})

    # L1 EXPLAIN 失败且 table_infos 为空 -> 回退 extract_intent 走完整链路，最终切到 nl2dsl
    assert counters["extract_intent"] == 1
    assert counters["correct_sql"] == 0
    assert snap.values["route"] == "nl2dsl"
    assert snap.values["result_rows"] == [{"region_name": "华北", "GMV": 666.0}]


@pytest.mark.asyncio
async def test_path_9_clarification_interrupt_and_resume_does_not_rerun_filter_schema(
    monkeypatch: pytest.MonkeyPatch,
):
    counters = _patch_standard_llms(monkeypatch, is_ambiguous=True)
    graph = build_graph(MemorySaver())
    dw_repo = SimpleNamespace(
        validate_sql=AsyncMock(),
        execute_sql=AsyncMock(return_value=[{"region_name": "华北", "GMV": 1000.0}]),
        get_db_info=AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    verified_repo = SimpleNamespace(search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}))
    ctx = _build_context(dw_repo, verified_repo)

    events_1, interrupts_1 = await _collect_stream(
        graph, _make_initial_state("查一下销售额表现"), "path-9", ctx
    )
    assert len(interrupts_1) == 1
    assert interrupts_1[0]["type"] == "clarification"
    assert counters["filter_schema"] == 1
    assert all("type" in e for e in events_1)

    events_2, interrupts_2 = await _collect_stream(
        graph, Command(resume="GMV(下单金额)"), "path-9", ctx
    )
    snap = await graph.aget_state({"configurable": {"thread_id": "path-9"}})

    assert interrupts_2 == []
    assert counters["filter_schema"] == 1  # 恢复时绝不重跑 filter_schema LLM
    assert snap.values["clarification_answer"] == "GMV(下单金额)"
    assert snap.values["is_ambiguous"] is False
    assert snap.values["result_rows"] == [{"region_name": "华北", "GMV": 1000.0}]
    assert all("type" in e for e in events_2)


def test_api_resume_and_feedback_endpoints(monkeypatch: pytest.MonkeyPatch):
    _patch_standard_llms(monkeypatch, is_ambiguous=True)
    isolated_graph = build_graph(MemorySaver())
    monkeypatch.setattr(query_service_module, "compiled_graph", isolated_graph)

    meta_repo, col_repo, met_repo, val_repo, emb_client = _make_meta_and_retrieval_mocks()
    verified_repo = SimpleNamespace(
        search=AsyncMock(return_value={"exact_hit": None, "few_shot": []}),
        upsert_verified_query=AsyncMock(return_value="pt-123"),
    )

    class FakeSessionCtx:
        async def __aenter__(self):
            return AsyncMock()

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            return False

    monkeypatch.setattr(
        DWMysqlRepository,
        "get_db_info",
        AsyncMock(return_value={"dialect": "mysql", "version": "8.0"}),
    )
    validate_mock = AsyncMock()
    monkeypatch.setattr(DWMysqlRepository, "validate_sql", validate_mock)
    monkeypatch.setattr(
        DWMysqlRepository,
        "execute_sql",
        AsyncMock(return_value=[{"region_name": "华北", "GMV": 2000.0}]),
    )
    from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository

    monkeypatch.setattr(
        MetaMysqlRepository, "get_column_infos_by_ids", meta_repo.get_column_infos_by_ids
    )
    monkeypatch.setattr(
        MetaMysqlRepository,
        "get_key_column_infos_by_table_ids",
        meta_repo.get_key_column_infos_by_table_ids,
    )
    monkeypatch.setattr(
        MetaMysqlRepository, "get_table_infos_by_ids", meta_repo.get_table_infos_by_ids
    )

    service = QueryService(
        dw_session_factory=lambda: FakeSessionCtx(),
        meta_session_factory=lambda: FakeSessionCtx(),
        value_es_repo=val_repo,
        column_qdrant_repo=col_repo,
        metric_qdrant_repo=met_repo,
        embedding_client=emb_client,
        verified_query_repo=verified_repo,
        feature_flags=FeatureFlags(),
    )
    fastapi_app.dependency_overrides[get_query_service] = lambda: service

    try:
        client = TestClient(fastapi_app)

        # 1. 无效 thread_id 调用 /api/query/resume 直接返回 404，不进入 200 SSE 流
        bad_resume = client.post(
            "/api/query/resume",
            json={"thread_id": "missing-thread", "user_choice": "GMV"},
        )
        assert bad_resume.status_code == 404

        # 2. /api/query 触发 __interrupt__ 并返回 clarification SSE 事件
        with client.stream(
            "POST",
            "/api/query",
            json={"query": "各地区销售情况", "thread_id": "api-thread-1"},
        ) as resp:
            assert resp.status_code == 200
            body_1 = "".join(resp.iter_text())
        assert '"type": "clarification"' in body_1
        assert '"thread_id": "api-thread-1"' in body_1

        # 3. /api/query/resume 重建 Session 并恢复执行至 summary
        with client.stream(
            "POST",
            "/api/query/resume",
            json={"thread_id": "api-thread-1", "user_choice": "GMV(下单金额)"},
        ) as resp2:
            assert resp2.status_code == 200
            body_2 = "".join(resp2.iter_text())
        assert '"type": "summary"' in body_2

        # 4. 已完成的 thread_id 再次 resume 返回 404
        finished_resume = client.post(
            "/api/query/resume",
            json={"thread_id": "api-thread-1", "user_choice": "GMV"},
        )
        assert finished_resume.status_code == 404

        # 5. /api/feedback 非 admin 角色返回 403
        fb_forbidden = client.post(
            "/api/feedback",
            json={"query": "GMV", "sql": "SELECT 1 FROM fact_order", "is_positive": True},
            headers={"X-User-Role": "analyst"},
        )
        assert fb_forbidden.status_code == 403

        # 6. /api/feedback 危险 SQL 被 SQLGuard 拦截返回 400
        fb_bad_sql = client.post(
            "/api/feedback",
            json={"query": "删库", "sql": "DROP TABLE fact_order", "is_positive": True},
            headers={"X-User-Role": "admin"},
        )
        assert fb_bad_sql.status_code == 400

        # 7. /api/feedback admin 提交正确 SQL，保存纯净 SQL（无 MAX_EXECUTION_TIME Hint）
        fb_ok = client.post(
            "/api/feedback",
            json={
                "query": "各地区GMV",
                "sql": "SELECT 1",
                "is_positive": False,
                "corrected_sql": "```sql\nSELECT dim_region.region_name, SUM(fact_order.order_amount) AS GMV FROM fact_order LEFT JOIN dim_region ON fact_order.region_id = dim_region.region_id GROUP BY dim_region.region_name\n```",
            },
            headers={"X-User-Role": "admin"},
        )
        assert fb_ok.status_code == 200
        data = fb_ok.json()
        assert data["status"] == "saved"
        assert "MAX_EXECUTION_TIME" not in data["sql"]
        assert "LIMIT 200" in data["sql"]
        verified_repo.upsert_verified_query.assert_awaited_once()
        validate_mock.assert_awaited()
    finally:
        fastapi_app.dependency_overrides.clear()
