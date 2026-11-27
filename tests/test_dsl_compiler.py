from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import sqlglot
from qdrant_client import models
from sqlglot import exp

from app.agent.compiler.dsl_compiler import DSLCompileError, SemanticDSLCompiler
from app.agent.schemas import FilterCondition, SemanticDSL
from app.conf.meta_config import (
    ColumnConfig,
    JoinConfig,
    MetaConfig,
    MetricConfig,
    TableConfig,
    meta_config,
)
from app.repositories.qdrant.verified_query_repository import VerifiedQueryRepository
from app.scripts.build_verified_queries import (
    build_verified_queries,
    load_verified_queries,
)


def _parse_single_select(sql: str) -> exp.Select:
    statements = sqlglot.parse(sql, read="mysql")
    assert len(statements) == 1
    assert isinstance(statements[0], exp.Select)
    return statements[0]


def test_meta_config_extended_fields_and_descriptions() -> None:
    assert len(meta_config.joins) == 4
    metrics_by_name = {m.name: m for m in meta_config.metrics}
    assert "GMV" in metrics_by_name
    assert "AOV" in metrics_by_name
    assert metrics_by_name["GMV"].formula == "SUM(fact_order.order_amount)"
    assert metrics_by_name["GMV"].default_time_column == "dim_date.date_id"
    assert "计算公式" in metrics_by_name["GMV"].description
    assert (
        metrics_by_name["AOV"].formula
        == "SUM(fact_order.order_amount) / NULLIF(SUM(fact_order.order_quantity), 0)"
    )
    assert "计算公式" in metrics_by_name["AOV"].description


def test_global_aggregation_without_group_by() -> None:
    compiler = SemanticDSLCompiler()
    dsl = SemanticDSL(can_compile=True, metrics=["GMV"], dimensions=[], limit=1)
    sql = compiler.compile(dsl)
    ast = _parse_single_select(sql)

    assert ast.args.get("group") is None
    assert "GROUP BY" not in sql.upper()
    assert "JOIN" not in sql.upper()
    assert "SUM(fact_order.order_amount) AS GMV" in sql


def test_single_metric_single_dimension() -> None:
    compiler = SemanticDSLCompiler()
    dsl = SemanticDSL(
        can_compile=True,
        metrics=["AOV"],
        dimensions=["dim_region.region_name"],
        limit=50,
    )
    sql = compiler.compile(dsl)
    ast = _parse_single_select(sql)

    assert "LEFT JOIN dim_region ON fact_order.region_id = dim_region.region_id" in sql
    assert "GROUP BY dim_region.region_name" in sql
    assert "NULLIF(SUM(fact_order.order_quantity), 0)" in sql
    assert "AS AOV" in sql
    assert ast.args.get("group") is not None


def test_multi_dimension_across_three_tables_join() -> None:
    compiler = SemanticDSLCompiler()
    dsl = SemanticDSL(
        can_compile=True,
        metrics=["GMV"],
        dimensions=[
            "dim_region.region_name",
            "dim_product.category",
            "dim_customer.member_level",
        ],
        limit=100,
    )
    sql = compiler.compile(dsl)
    ast = _parse_single_select(sql)

    joined_tables = [j.this.name for j in ast.args.get("joins", [])]
    assert joined_tables == ["dim_region", "dim_product", "dim_customer"]
    assert len(set(joined_tables)) == 3


def test_bfs_multi_hop_three_dimension_tables() -> None:
    custom_config = MetaConfig(
        tables=[
            TableConfig(
                name="fact_order",
                role="fact",
                description="fact",
                columns=[
                    ColumnConfig("order_amount", "float", "measure", "amt", [], False),
                    ColumnConfig("channel_id", "varchar(20)", "foreign_key", "ch", [], False),
                ],
            ),
            TableConfig(
                name="dim_channel",
                role="dim",
                description="channel",
                columns=[
                    ColumnConfig("channel_id", "varchar(20)", "primary_key", "id", [], False),
                    ColumnConfig("city_id", "varchar(20)", "foreign_key", "city", [], False),
                ],
            ),
            TableConfig(
                name="dim_city",
                role="dim",
                description="city",
                columns=[
                    ColumnConfig("city_id", "varchar(20)", "primary_key", "id", [], False),
                    ColumnConfig("province_id", "varchar(20)", "foreign_key", "prov", [], False),
                ],
            ),
            TableConfig(
                name="dim_province",
                role="dim",
                description="province",
                columns=[
                    ColumnConfig("province_id", "varchar(20)", "primary_key", "id", [], False),
                    ColumnConfig("province_name", "varchar(50)", "dimension", "name", [], True),
                ],
            ),
        ],
        metrics=[
            MetricConfig(
                name="GMV",
                description="GMV",
                relevant_columns=["fact_order.order_amount"],
                alias=[],
                formula="SUM(fact_order.order_amount)",
            )
        ],
        joins=[
            JoinConfig("fact_order", "channel_id", "dim_channel", "channel_id", "LEFT"),
            JoinConfig("dim_channel", "city_id", "dim_city", "city_id", "LEFT"),
            JoinConfig("dim_city", "province_id", "dim_province", "province_id", "LEFT"),
        ],
    )
    compiler = SemanticDSLCompiler(config=custom_config)
    dsl = SemanticDSL(
        can_compile=True,
        metrics=["GMV"],
        dimensions=["dim_province.province_name"],
        limit=20,
    )
    sql = compiler.compile(dsl)
    ast = _parse_single_select(sql)

    joined_tables = [j.this.name for j in ast.args.get("joins", [])]
    assert joined_tables == ["dim_channel", "dim_city", "dim_province"]


def test_degrade_when_can_compile_false() -> None:
    compiler = SemanticDSLCompiler()
    dsl = SemanticDSL(can_compile=False, metrics=["GMV"])
    with pytest.raises(DSLCompileError):
        compiler.compile(dsl)


def test_degrade_when_no_metrics() -> None:
    compiler = SemanticDSLCompiler()
    dsl = SemanticDSL(
        can_compile=True,
        metrics=[],
        dimensions=["dim_region.region_name"],
    )
    with pytest.raises(DSLCompileError):
        compiler.compile(dsl)


def test_degrade_unknown_metric_dimension_filter_and_order_by() -> None:
    compiler = SemanticDSLCompiler()

    with pytest.raises(DSLCompileError):
        compiler.compile(SemanticDSL(can_compile=True, metrics=["UNKNOWN_METRIC"]))

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                dimensions=["dim_region.nonexistent"],
            )
        )

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                filters=[FilterCondition(column="bad_col", op="=", value="x")],
            )
        )

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                order_by="AOV",
            )
        )


def test_degrade_filter_in_empty_list_and_non_list() -> None:
    compiler = SemanticDSLCompiler()

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                filters=[FilterCondition(column="dim_region.region_name", op="IN", value=[])],
            )
        )

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                filters=[FilterCondition(column="dim_region.region_name", op="IN", value="华东")],
            )
        )


def test_degrade_scalar_operator_with_list_value() -> None:
    compiler = SemanticDSLCompiler()

    for op in ("=", "!=", ">", ">=", "<", "<=", "LIKE"):
        with pytest.raises(DSLCompileError):
            compiler.compile(
                SemanticDSL(
                    can_compile=True,
                    metrics=["GMV"],
                    filters=[
                        FilterCondition(
                            column="dim_region.region_name",
                            op=op,  # type: ignore[arg-type]
                            value=["华东", "华南"],
                        )
                    ],
                )
            )


def test_degrade_numeric_column_with_non_numeric_value() -> None:
    compiler = SemanticDSLCompiler()

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                filters=[
                    FilterCondition(
                        column="dim_date.year",
                        op="=",
                        value="2024 OR 1=1",
                    )
                ],
            )
        )

    with pytest.raises(DSLCompileError):
        compiler.compile(
            SemanticDSL(
                can_compile=True,
                metrics=["GMV"],
                filters=[
                    FilterCondition(
                        column="fact_order.order_amount",
                        op=">",
                        value="nan",
                    )
                ],
            )
        )


def test_order_by_metric_alias_and_column() -> None:
    compiler = SemanticDSLCompiler()

    sql_alias = compiler.compile(
        SemanticDSL(
            can_compile=True,
            metrics=["GMV", "AOV"],
            dimensions=["dim_region.region_name"],
            order_by="GMV",
            order_dir="DESC",
            limit=10,
        )
    )
    assert "ORDER BY GMV DESC" in sql_alias
    assert "LIMIT 10" in sql_alias

    sql_col = compiler.compile(
        SemanticDSL(
            can_compile=True,
            metrics=["GMV"],
            dimensions=["dim_date.year"],
            order_by="dim_date.year",
            order_dir="ASC",
            limit=20,
        )
    )
    assert "ORDER BY dim_date.year ASC" in sql_col
    assert "LIMIT 20" in sql_col


def test_in_like_and_range_filters_ast_compilation() -> None:
    compiler = SemanticDSLCompiler()
    dsl = SemanticDSL(
        can_compile=True,
        metrics=["GMV"],
        dimensions=["dim_region.region_name"],
        filters=[
            FilterCondition(
                column="dim_region.region_name",
                op="IN",
                value=["华东", "华南"],
            ),
            FilterCondition(
                column="dim_product.product_name",
                op="LIKE",
                value="%手机%",
            ),
            FilterCondition(
                column="dim_date.year",
                op=">=",
                value="2024",
            ),
            FilterCondition(
                column="fact_order.order_amount",
                op=">",
                value=100.5,
            ),
        ],
        limit=50,
    )
    sql = compiler.compile(dsl)
    ast = _parse_single_select(sql)

    assert "dim_region.region_name IN ('华东', '华南')" in sql
    assert "dim_product.product_name LIKE '%手机%'" in sql
    assert "dim_date.year >= 2024" in sql
    assert "fact_order.order_amount > 100.5" in sql
    assert len(ast.args.get("joins", [])) == 3


def test_sql_injection_escaped_as_literal() -> None:
    compiler = SemanticDSLCompiler()
    payload = "华东' OR '1'='1'; DROP TABLE fact_order; --"
    dsl = SemanticDSL(
        can_compile=True,
        metrics=["GMV"],
        dimensions=["dim_region.region_name"],
        filters=[
            FilterCondition(
                column="dim_region.region_name",
                op="=",
                value=payload,
            )
        ],
    )
    sql = compiler.compile(dsl)
    ast = _parse_single_select(sql)

    where_expr = ast.args["where"].this
    assert isinstance(where_expr, exp.EQ)
    assert isinstance(where_expr.expression, exp.Literal)
    assert where_expr.expression.this == payload
    assert list(ast.find_all(exp.Drop)) == []


def test_normalize_query() -> None:
    assert VerifiedQueryRepository.normalize_query("  2024年，华东大区 GMV 是多少？！ ") == (
        "2024年华东大区gmv是多少"
    )
    assert VerifiedQueryRepository.normalize_query("Hello, World! （测试）") == "helloworld测试"


@pytest.mark.asyncio
async def test_verified_query_repo_exact_hit_skips_vector_search() -> None:
    mock_client = AsyncMock()
    expected_payload = {
        "id": "abc",
        "query": "总GMV是多少？",
        "normalized_query": "总gmv是多少",
        "sql": "SELECT SUM(fact_order.order_amount) AS GMV FROM fact_order LIMIT 1",
        "description": "全局 GMV",
    }
    mock_client.scroll.return_value = ([SimpleNamespace(payload=expected_payload)], None)

    repo = VerifiedQueryRepository(mock_client)
    result = await repo.search(query=" 总 GMV 是多少？ ", query_vector=[0.1, 0.2], top_k=3)

    assert result["exact_hit"] == expected_payload
    assert result["few_shot"] == []
    mock_client.scroll.assert_awaited_once()
    scroll_kwargs = mock_client.scroll.await_args.kwargs
    cond = scroll_kwargs["scroll_filter"].must[0]
    assert cond.key == "normalized_query"
    assert cond.match.value == "总gmv是多少"
    mock_client.query_points.assert_not_awaited()


@pytest.mark.asyncio
async def test_verified_query_repo_miss_falls_back_to_few_shot() -> None:
    mock_client = AsyncMock()
    mock_client.scroll.return_value = ([], None)
    mock_client.query_points.return_value = SimpleNamespace(
        points=[
            SimpleNamespace(
                payload={
                    "query": "各大区的GMV排名",
                    "normalized_query": "各大区的gmv排名",
                    "sql": "SELECT dim_region.region_name, SUM(fact_order.order_amount) AS GMV FROM fact_order LEFT JOIN dim_region ON fact_order.region_id = dim_region.region_id GROUP BY dim_region.region_name ORDER BY GMV DESC LIMIT 100",
                    "description": "按大区统计 GMV",
                },
                score=0.89,
            )
        ]
    )

    repo = VerifiedQueryRepository(mock_client)
    result = await repo.search(
        query="哪个大区销售额最高",
        query_vector=[0.5, 0.5],
        top_k=3,
        score_threshold=0.78,
    )

    assert result["exact_hit"] is None
    assert len(result["few_shot"]) == 1
    assert result["few_shot"][0]["score"] == 0.89
    mock_client.query_points.assert_awaited_once()
    qp_kwargs = mock_client.query_points.await_args.kwargs
    assert qp_kwargs["score_threshold"] == 0.78
    assert qp_kwargs["limit"] == 3


@pytest.mark.asyncio
async def test_verified_query_repo_ensure_collection_and_idempotent_upsert() -> None:
    mock_client = AsyncMock()
    mock_client.collection_exists.return_value = False

    repo = VerifiedQueryRepository(mock_client)
    await repo.ensure_collection()

    mock_client.create_collection.assert_awaited_once()
    mock_client.create_payload_index.assert_awaited_once_with(
        collection_name=VerifiedQueryRepository.collection_name,
        field_name="normalized_query",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )

    id1 = await repo.upsert_verified_query(
        query="总GMV是多少？",
        sql="SELECT SUM(fact_order.order_amount) AS GMV FROM fact_order LIMIT 1",
        description="desc",
        vector=[0.1, 0.2],
    )
    id2 = await repo.upsert_verified_query(
        query="总 gmv 是多少!",
        sql="SELECT SUM(fact_order.order_amount) AS GMV FROM fact_order LIMIT 1",
        description="desc",
        vector=[0.1, 0.2],
    )
    assert id1 == id2
    assert mock_client.upsert.await_count == 2


@pytest.mark.asyncio
async def test_verified_queries_yaml_and_build_script() -> None:
    yaml_path = Path(__file__).parents[1] / "conf" / "verified_queries.yaml"
    items = load_verified_queries(yaml_path)
    assert len(items) == 20
    for item in items:
        assert item["query"].strip()
        assert item["description"].strip()
        _parse_single_select(item["sql"])

    mock_client = AsyncMock()
    mock_client.collection_exists.return_value = True
    repo = VerifiedQueryRepository(mock_client)

    mock_embedding = AsyncMock()
    mock_embedding.aembed_documents.side_effect = lambda texts: [[0.1, 0.2] for _ in texts]

    written = await build_verified_queries(
        repo=repo,
        embedding_client=mock_embedding,
        yaml_path=yaml_path,
        batch_size=10,
    )
    assert written == 20
    assert mock_embedding.aembed_documents.await_count == 2
    assert mock_client.upsert.await_count == 20
