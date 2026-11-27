import inspect
import json
import warnings
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.dialects import mysql

import app.services.query_service as query_service_module
from app.agent.context import DataAgentContext
from app.agent.graph import compiled_graph
from app.api.dependencies import (
    get_dw_session_factory,
    get_meta_session_factory,
    get_query_service,
)
from app.api.schemas.query_schema import QuerySchema
from app.conf.app_config import app_config
from app.conf.meta_config import ColumnConfig, MetricConfig, TableConfig
from app.models.es.value_info_es import ValueInfoES
from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.column_metric_mysql import ColumnMetricMySQL
from app.models.mysql.metric_info_mysql import MetricInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.meta_mysql_repository import MetaMysqlRepository
from app.services.meta_knowledge_service import MetaKnowledgeService
from app.services.query_service import QueryService
from main import app as fastapi_app


class TrackingAsyncSession:
    """记录异步上下文进入/退出状态以验证流式 Session 生命周期的测试桩。"""

    def __init__(self, name: str):
        self.name = name
        self.is_open = False
        self.enter_count = 0
        self.exit_count = 0
        self.exit_exc_types: list[type | None] = []

    async def __aenter__(self):
        self.is_open = True
        self.enter_count += 1
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.is_open = False
        self.exit_count += 1
        self.exit_exc_types.append(exc_type)
        return False


class TrackingSessionFactory:
    def __init__(self, name: str):
        self.name = name
        self.sessions: list[TrackingAsyncSession] = []

    def __call__(self) -> TrackingAsyncSession:
        session = TrackingAsyncSession(self.name)
        self.sessions.append(session)
        return session


def _build_query_service(
    dw_factory: TrackingSessionFactory,
    meta_factory: TrackingSessionFactory,
) -> QueryService:
    return QueryService(
        dw_session_factory=dw_factory,
        meta_session_factory=meta_factory,
        value_es_repo=MagicMock(),
        column_qdrant_repo=MagicMock(),
        metric_qdrant_repo=MagicMock(),
        embedding_client=MagicMock(),
    )


@pytest.mark.asyncio
async def test_streaming_session_stays_open_during_consumption_and_closes_on_completion(
    monkeypatch: pytest.MonkeyPatch,
):
    dw_factory = TrackingSessionFactory("dw")
    meta_factory = TrackingSessionFactory("meta")
    observed_session_states: list[tuple[bool, bool]] = []

    async def fake_astream(state, context, stream_mode="custom"):
        dw_sess = context["dw_mysql_repo"].session
        meta_sess = context["meta_mysql_repo"].session
        observed_session_states.append((dw_sess.is_open, meta_sess.is_open))
        yield {"stage": "阶段一"}
        observed_session_states.append((dw_sess.is_open, meta_sess.is_open))
        yield {"stage": "阶段二"}

    monkeypatch.setattr(query_service_module.compiled_graph, "astream", fake_astream)

    service = _build_query_service(dw_factory, meta_factory)
    chunks: list[str] = []
    async for item in service.search("华北地区GMV"):
        assert len(dw_factory.sessions) == 1
        assert len(meta_factory.sessions) == 1
        assert dw_factory.sessions[0].is_open is True
        assert meta_factory.sessions[0].is_open is True
        chunks.append(item)

    assert len(chunks) == 2
    assert observed_session_states == [(True, True), (True, True)]
    assert dw_factory.sessions[0].enter_count == 1
    assert dw_factory.sessions[0].exit_count == 1
    assert dw_factory.sessions[0].is_open is False
    assert meta_factory.sessions[0].enter_count == 1
    assert meta_factory.sessions[0].exit_count == 1
    assert meta_factory.sessions[0].is_open is False


@pytest.mark.asyncio
async def test_streaming_session_closes_on_exception(monkeypatch: pytest.MonkeyPatch):
    dw_factory = TrackingSessionFactory("dw")
    meta_factory = TrackingSessionFactory("meta")

    async def failing_astream(state, context, stream_mode="custom"):
        assert context["dw_mysql_repo"].session.is_open is True
        assert context["meta_mysql_repo"].session.is_open is True
        yield {"stage": "开始"}
        raise RuntimeError("模拟图执行异常")

    monkeypatch.setattr(query_service_module.compiled_graph, "astream", failing_astream)

    service = _build_query_service(dw_factory, meta_factory)
    chunks = [item async for item in service.search("异常测试")]

    assert len(chunks) == 2
    error_payload = json.loads(chunks[1].removeprefix("data: ").strip())
    assert "模拟图执行异常" in error_payload["error"]

    assert dw_factory.sessions[0].exit_count == 1
    assert dw_factory.sessions[0].is_open is False
    assert dw_factory.sessions[0].exit_exc_types == [RuntimeError]
    assert meta_factory.sessions[0].exit_count == 1
    assert meta_factory.sessions[0].is_open is False
    assert meta_factory.sessions[0].exit_exc_types == [RuntimeError]


@pytest.mark.asyncio
async def test_streaming_session_closes_on_early_generator_close(
    monkeypatch: pytest.MonkeyPatch,
):
    dw_factory = TrackingSessionFactory("dw")
    meta_factory = TrackingSessionFactory("meta")

    async def multi_chunk_astream(state, context, stream_mode="custom"):
        yield {"stage": "chunk-1"}
        yield {"stage": "chunk-2"}

    monkeypatch.setattr(query_service_module.compiled_graph, "astream", multi_chunk_astream)

    service = _build_query_service(dw_factory, meta_factory)
    gen = service.search("提前关闭测试")

    first = await gen.__anext__()
    assert "chunk-1" in first
    assert dw_factory.sessions[0].is_open is True
    assert meta_factory.sessions[0].is_open is True

    await gen.aclose()

    assert dw_factory.sessions[0].exit_count == 1
    assert dw_factory.sessions[0].is_open is False
    assert meta_factory.sessions[0].exit_count == 1
    assert meta_factory.sessions[0].is_open is False


def test_fastapi_streaming_dependency_lifecycle_via_testclient(
    monkeypatch: pytest.MonkeyPatch,
):
    dw_factory = TrackingSessionFactory("dw")
    meta_factory = TrackingSessionFactory("meta")
    in_stream_open_flags: list[tuple[bool, bool]] = []

    async def fake_astream(state, context, stream_mode="custom"):
        in_stream_open_flags.append(
            (
                context["dw_mysql_repo"].session.is_open,
                context["meta_mysql_repo"].session.is_open,
            )
        )
        yield {"type": "stage", "stage": "完成"}

    monkeypatch.setattr(query_service_module.compiled_graph, "astream", fake_astream)
    fastapi_app.dependency_overrides[get_dw_session_factory] = lambda: dw_factory
    fastapi_app.dependency_overrides[get_meta_session_factory] = lambda: meta_factory

    try:
        client = TestClient(fastapi_app)
        with client.stream("POST", "/api/query", json={"query": "各地区销售额"}) as response:
            assert response.status_code == 200
            body = "".join(response.iter_text())

        assert "完成" in body
        assert in_stream_open_flags == [(True, True)]
        assert len(dw_factory.sessions) == 1
        assert len(meta_factory.sessions) == 1
        assert dw_factory.sessions[0].is_open is False
        assert dw_factory.sessions[0].exit_count == 1
        assert meta_factory.sessions[0].is_open is False
        assert meta_factory.sessions[0].exit_count == 1
    finally:
        fastapi_app.dependency_overrides.clear()


def test_query_schema_defaults_and_optional_fields():
    s1 = QuerySchema(query="销售额")
    s2 = QuerySchema(query="利润")

    assert s1.thread_id is None
    assert s1.user_role == "admin"
    assert s1.allowed_regions == []
    s1.allowed_regions.append("华北")
    assert s2.allowed_regions == []

    s3 = QuerySchema(
        query="华东销量",
        thread_id="thread-001",
        user_role="region_manager",
        allowed_regions=["华东", "华南"],
    )
    assert s3.thread_id == "thread-001"
    assert s3.user_role == "region_manager"
    assert s3.allowed_regions == ["华东", "华南"]


def test_query_router_parses_headers_and_merges_body():
    captured_calls: list[dict] = []

    class StubQueryService:
        async def search(
            self,
            query: str,
            thread_id=None,
            user_role: str = "admin",
            allowed_regions=None,
        ):
            captured_calls.append(
                {
                    "query": query,
                    "thread_id": thread_id,
                    "user_role": user_role,
                    "allowed_regions": allowed_regions,
                }
            )
            yield "data: {}\n\n"

    fastapi_app.dependency_overrides[get_query_service] = lambda: StubQueryService()
    try:
        client = TestClient(fastapi_app)

        # Header 优先覆盖默认或请求体字段（支持逗号分隔与 URL 编码中文）
        resp1 = client.post(
            "/api/query",
            json={"query": "GMV", "thread_id": "t-1"},
            headers={
                "X-User-Role": "region_manager",
                "X-Allowed-Regions": "%E5%8D%8E%E5%8C%97, %E5%8D%8E%E4%B8%9C , ",
            },
        )
        assert resp1.status_code == 200

        # ASCII Header 也能正常解析
        resp1b = client.post(
            "/api/query",
            json={"query": "GMV"},
            headers={
                "X-User-Role": "analyst",
                "X-Allowed-Regions": "north, south",
            },
        )
        assert resp1b.status_code == 200

        # 无 Header 时回退至请求体字段
        resp2 = client.post(
            "/api/query",
            json={
                "query": "AOV",
                "user_role": "analyst",
                "allowed_regions": ["华南"],
            },
        )
        assert resp2.status_code == 200

        assert captured_calls == [
            {
                "query": "GMV",
                "thread_id": "t-1",
                "user_role": "region_manager",
                "allowed_regions": ["华北", "华东"],
            },
            {
                "query": "GMV",
                "thread_id": None,
                "user_role": "analyst",
                "allowed_regions": ["north", "south"],
            },
            {
                "query": "AOV",
                "thread_id": None,
                "user_role": "analyst",
                "allowed_regions": ["华南"],
            },
        ]
    finally:
        fastapi_app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_meta_mysql_repo_batch_queries_handle_empty_and_non_empty():
    session = AsyncMock()
    repo = MetaMysqlRepository(session)

    # 空列表直接返回 []，绝不执行带 IN () 的 SQL
    assert await repo.get_column_infos_by_ids([]) == []
    assert await repo.get_table_infos_by_ids([]) == []
    assert await repo.get_key_column_infos_by_table_ids([]) == []
    session.execute.assert_not_awaited()

    col = ColumnInfoMySQL(
        id="fact_order.order_amount",
        name="order_amount",
        type="decimal",
        role="measure",
        examples=[100],
        description="订单金额",
        alias=["销售额"],
        table_id="fact_order",
    )
    tbl = TableInfoMySQL(
        id="fact_order",
        name="fact_order",
        role="fact",
        description="订单事实表",
    )
    key_col = ColumnInfoMySQL(
        id="fact_order.region_id",
        name="region_id",
        type="int",
        role="foreign_key",
        examples=[1],
        description="地区ID",
        alias=[],
        table_id="fact_order",
    )

    def _make_execute_result(items):
        scalars_mock = MagicMock()
        scalars_mock.all.return_value = items
        result_mock = MagicMock()
        result_mock.scalars.return_value = scalars_mock
        return result_mock

    session.execute.side_effect = [
        _make_execute_result([col]),
        _make_execute_result([tbl]),
        _make_execute_result([key_col]),
    ]

    cols = await repo.get_column_infos_by_ids(
        ["fact_order.order_amount", "fact_order.order_amount"]
    )
    tables = await repo.get_table_infos_by_ids(["fact_order"])
    keys = await repo.get_key_column_infos_by_table_ids(["fact_order", "fact_order"])

    assert cols == [col]
    assert tables == [tbl]
    assert keys == [key_col]
    assert session.execute.await_count == 3

    compiled_stmts = [
        str(call.args[0].compile(dialect=mysql.dialect()))
        for call in session.execute.await_args_list
    ]
    assert "column_info.id IN" in compiled_stmts[0]
    assert "table_info.id IN" in compiled_stmts[1]
    assert "column_info.table_id IN" in compiled_stmts[2]
    assert "column_info.`role` IN" in compiled_stmts[2]


@pytest.mark.asyncio
async def test_meta_mysql_repo_save_methods_are_async_and_use_merge():
    session = AsyncMock()
    session.add_all = MagicMock()
    repo = MetaMysqlRepository(session)

    for method_name in (
        "save_table_infos",
        "save_column_infos",
        "save_metric_infos",
        "save_column_metrics",
    ):
        assert inspect.iscoroutinefunction(getattr(repo, method_name))

    t1 = TableInfoMySQL(id="t1", name="t1", role="fact", description="d1")
    c1 = ColumnInfoMySQL(
        id="t1.c1",
        name="c1",
        type="int",
        role="dimension",
        examples=[1],
        description="d",
        alias=[],
        table_id="t1",
    )
    m1 = MetricInfoMySQL(
        id="GMV",
        name="GMV",
        description="desc",
        relevant_columns=["t1.c1"],
        alias=[],
    )
    cm1 = ColumnMetricMySQL(column_id="t1.c1", metric_id="GMV")

    await repo.save_table_infos([t1])
    await repo.save_column_infos([c1])
    await repo.save_metric_infos([m1])
    await repo.save_column_metrics([cm1])

    assert session.merge.await_count == 4
    merged_objs = [call.args[0] for call in session.merge.await_args_list]
    assert merged_objs == [t1, c1, m1, cm1]
    session.add_all.assert_not_called()


@pytest.mark.asyncio
async def test_meta_knowledge_service_awaits_all_save_methods_without_warning():
    meta_session = AsyncMock()
    meta_repo = MetaMysqlRepository(meta_session)

    dw_repo = MagicMock()
    dw_repo.get_column_values = AsyncMock(return_value=["华北", "华东"])

    service = MetaKnowledgeService(
        dw_mysql_repo=dw_repo,
        meta_mysql_repo=meta_repo,
        value_es_repo=MagicMock(),
        column_qdrant_repo=MagicMock(),
        metric_qdrant_repo=MagicMock(),
        embedding_client=MagicMock(),
    )

    tables = [
        TableConfig(
            name="dim_region",
            role="dim",
            description="地区维度表",
            columns=[
                ColumnConfig(
                    name="region_name",
                    column_type="varchar",
                    role="dimension",
                    description="大区名称",
                    alias=["大区"],
                    sync=True,
                )
            ],
        )
    ]
    metrics = [
        MetricConfig(
            name="GMV",
            description="成交总额",
            relevant_columns=["fact_order.order_amount"],
            alias=["销售额"],
        )
    ]

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        saved_columns = await service._save_table_infos_to_meta(tables)
        saved_metrics = await service.save_metric_infos_to_meta(metrics)

    unawaited_warnings = [
        w for w in caught if "was never awaited" in str(w.message)
    ]
    assert unawaited_warnings == []
    assert len(saved_columns) == 1
    assert len(saved_metrics) == 1
    # 1 table + 1 column + 1 metric + 1 column_metric = 4次 merge
    assert meta_session.merge.await_count == 4


@pytest.mark.asyncio
async def test_value_es_repository_uses_app_config_index_name():
    assert ValueESRepository.index_name == app_config.es.index_name
    assert ValueESRepository.index_name != "data-agent_value_index2"

    es_client = MagicMock()
    es_client.indices = SimpleNamespace(
        exists=AsyncMock(return_value=False),
        delete=AsyncMock(),
        create=AsyncMock(),
    )
    es_client.bulk = AsyncMock()
    es_client.search = AsyncMock(
        return_value={
            "hits": {
                "hits": [
                    {
                        "_source": {
                            "id": "dim_region.region_name.华北",
                            "value": "华北",
                            "type": "varchar",
                            "column_id": "dim_region.region_name",
                            "column_name": "region_name",
                            "table_id": "dim_region",
                            "table_name": "dim_region",
                        }
                    }
                ]
            }
        }
    )

    repo = ValueESRepository(es_client)
    assert repo.index_name == app_config.es.index_name

    await repo.insert_value_infos(
        [
            ValueInfoES(
                id="dim_region.region_name.华北",
                value="华北",
                type="varchar",
                column_id="dim_region.region_name",
                column_name="region_name",
                table_id="dim_region",
                table_name="dim_region",
            )
        ]
    )
    es_client.indices.create.assert_awaited_once()
    assert es_client.indices.create.await_args.kwargs["index"] == app_config.es.index_name

    results = await repo.search("华北")
    assert len(results) == 1
    assert es_client.search.await_args.kwargs["index"] == app_config.es.index_name


def test_main_and_graph_importable():
    assert fastapi_app is not None
    assert compiled_graph is not None
    ctx = DataAgentContext(
        dw_mysql_repo=MagicMock(),
        meta_mysql_repo=MagicMock(),
        value_es_repo=MagicMock(),
        column_qdrant_repo=MagicMock(),
        metric_qdrant_repo=MagicMock(),
        embedding_client=MagicMock(),
    )
    assert "dw_mysql_repo" in ctx
