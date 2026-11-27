from unittest.mock import AsyncMock, MagicMock

import pytest
import sqlglot
from sqlglot import exp

from app.agent.schemas import UserContext
from app.core.sql_guard import (
    DEFAULT_ALLOWED_TABLES,
    SQLGuard,
    SQLPermissionError,
    SQLSecurityError,
)
from app.repositories.mysql.dw_mysql_repository import DWMysqlRepository


def _admin() -> UserContext:
    return UserContext(user_id="u_admin", role="admin", allowed_regions=[])


def _region_mgr(regions: list[str]) -> UserContext:
    return UserContext(user_id="u_mgr", role="region_manager", allowed_regions=regions)


def test_markdown_fence_cleaning_and_instance_or_class_call():
    raw_sql = """
    ```sql
    SELECT order_id, order_amount FROM fact_order
    ```
    """
    sql_cls, rls_cls = SQLGuard.sanitize_and_validate(raw_sql, _admin())
    sql_inst, rls_inst = SQLGuard().sanitize_and_validate(raw_sql, _admin())

    assert rls_cls is False
    assert rls_inst is False
    assert sql_cls == sql_inst
    assert "```" not in sql_cls
    assert "MAX_EXECUTION_TIME(5000)" in sql_cls
    assert "LIMIT 200" in sql_cls


@pytest.mark.parametrize(
    "bad_sql",
    [
        "SELECT * FROM fact_order; DROP TABLE fact_order",
        "SELECT * FROM fact_order; SELECT * FROM dim_region",
        ";",
        "   ",
    ],
)
def test_rejects_multi_statement_or_empty_sql(bad_sql: str):
    with pytest.raises(SQLSecurityError):
        SQLGuard.sanitize_and_validate(bad_sql, _admin())


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DELETE FROM fact_order WHERE order_id = 1",
        "DROP TABLE fact_order",
        "UPDATE fact_order SET order_amount = 0",
        "INSERT INTO fact_order (order_id) VALUES (1)",
        "ALTER TABLE fact_order ADD COLUMN x INT",
        "CREATE TABLE evil (id INT)",
        "TRUNCATE TABLE fact_order",
        "GRANT ALL PRIVILEGES ON *.* TO 'root'@'%'",
        "SELECT order_id INTO evil_copy FROM fact_order",
        "SELECT * FROM fact_order INTO OUTFILE '/tmp/dump.csv'",
        "CALL some_proc()",
        "SELECT * FROM fact_order FOR UPDATE",
    ],
)
def test_rejects_non_readonly_statements_and_ast_nodes(bad_sql: str):
    with pytest.raises(SQLSecurityError):
        SQLGuard.sanitize_and_validate(bad_sql, _admin())


@pytest.mark.parametrize(
    "bad_sql",
    [
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM meta2.table_info",
        "SELECT * FROM dw2.fact_order",
        "SELECT * FROM mysql.user",
        "WITH c AS (SELECT * FROM information_schema.columns) SELECT * FROM c",
    ],
)
def test_rejects_cross_database_access(bad_sql: str):
    with pytest.raises(SQLSecurityError):
        SQLGuard.sanitize_and_validate(bad_sql, _admin())


def test_rejects_unknown_table_and_respects_custom_allowed_tables():
    assert "fact_order" in DEFAULT_ALLOWED_TABLES
    with pytest.raises(SQLSecurityError):
        SQLGuard.sanitize_and_validate("SELECT * FROM secret_payroll", _admin())

    with pytest.raises(SQLSecurityError):
        SQLGuard.sanitize_and_validate(
            "SELECT * FROM dim_region",
            _admin(),
            allowed_tables={"fact_order"},
        )

    safe_sql, _ = SQLGuard.sanitize_and_validate(
        "SELECT * FROM custom_tbl",
        _admin(),
        allowed_tables={"custom_tbl"},
    )
    assert "custom_tbl" in safe_sql


def test_auto_limit_clamp_and_execution_time_hint():
    sql_no_limit, _ = SQLGuard.sanitize_and_validate("SELECT order_id FROM fact_order", _admin())
    assert "LIMIT 200" in sql_no_limit
    assert "MAX_EXECUTION_TIME(5000)" in sql_no_limit

    sql_over_limit, _ = SQLGuard.sanitize_and_validate(
        "SELECT order_id FROM fact_order LIMIT 9999",
        _admin(),
        max_limit=200,
    )
    assert "LIMIT 200" in sql_over_limit
    assert "9999" not in sql_over_limit

    sql_small_limit, _ = SQLGuard.sanitize_and_validate(
        "SELECT order_id FROM fact_order LIMIT 15",
        _admin(),
        max_limit=200,
    )
    assert "LIMIT 15" in sql_small_limit


def test_union_hint_on_left_select_and_rls_on_all_branches():
    raw_sql = (
        "SELECT region_id FROM fact_order "
        "UNION ALL "
        "SELECT region_id FROM dim_region"
    )
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(raw_sql, _region_mgr(["华东"]))

    assert rls_applied is True
    assert safe_sql.count("MAX_EXECUTION_TIME(5000)") == 1
    assert safe_sql.startswith("SELECT /*+ MAX_EXECUTION_TIME(5000) */")
    assert "LIMIT 200" in safe_sql

    parsed = sqlglot.parse_one(safe_sql, read="mysql")
    assert isinstance(parsed, exp.Union)
    left_select = parsed.this
    right_select = parsed.expression
    assert isinstance(left_select, exp.Select)
    assert isinstance(right_select, exp.Select)
    assert "EXISTS" in left_select.sql(dialect="mysql")
    assert "dim_region.region_name IN ('华东')" in right_select.sql(dialect="mysql")


def test_idempotent_repeated_calls_do_not_duplicate_hint_or_rls():
    raw_sql = "SELECT order_id FROM fact_order WHERE order_amount > 100"
    ctx = _region_mgr(["华东", "华南"])

    once_sql, rls_1 = SQLGuard.sanitize_and_validate(raw_sql, ctx)
    twice_sql, _ = SQLGuard.sanitize_and_validate(once_sql, ctx)

    assert rls_1 is True
    assert twice_sql.count("MAX_EXECUTION_TIME") == 1
    assert twice_sql.count("__rls_dr") == once_sql.count("__rls_dr")
    assert once_sql == twice_sql


def test_inject_hint_false_skips_hint():
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(
        "SELECT order_id FROM fact_order",
        _admin(),
        inject_hint=False,
    )
    assert rls_applied is False
    assert "MAX_EXECUTION_TIME" not in safe_sql
    assert "LIMIT 200" in safe_sql


def test_non_admin_empty_allowed_regions_raises_permission_error():
    with pytest.raises(SQLPermissionError, match="未配置任何大区数据权限"):
        SQLGuard.sanitize_and_validate(
            "SELECT * FROM fact_order",
            _region_mgr([]),
        )

    # Even querying static public dimension table must fail when role has empty allowed_regions
    with pytest.raises(SQLPermissionError, match="未配置任何大区数据权限"):
        SQLGuard.sanitize_and_validate(
            "SELECT * FROM dim_date",
            UserContext(user_id="u_analyst", role="analyst", allowed_regions=[]),
        )


def test_or_condition_wrapped_in_parentheses_before_rls_and():
    raw_sql = "SELECT order_id FROM fact_order f WHERE f.order_amount > 100 OR f.order_quantity > 5"
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(raw_sql, _region_mgr(["华北"]))

    assert rls_applied is True
    parsed = sqlglot.parse_one(safe_sql, read="mysql")
    where_expr = parsed.args["where"].this
    assert isinstance(where_expr, exp.And)
    assert isinstance(where_expr.this, exp.Paren)
    assert isinstance(where_expr.this.this, exp.Or)
    assert "(f.order_amount > 100 OR f.order_quantity > 5) AND EXISTS" in safe_sql


def test_dim_region_alias_rls_injection():
    raw_sql = "SELECT r.region_id, r.region_name FROM dim_region AS r"
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(raw_sql, _region_mgr(["西南", "华东"]))

    assert rls_applied is True
    assert "r.region_name IN ('西南', '华东')" in safe_sql
    assert "__rls_dr" not in safe_sql


def test_fact_order_select_region_id_group_by_uses_unambiguous_exists():
    raw_sql = (
        "SELECT region_id, SUM(order_amount) AS gmv "
        "FROM fact_order "
        "GROUP BY region_id"
    )
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(raw_sql, _region_mgr(["华东"]))

    assert rls_applied is True
    assert "INNER JOIN" not in safe_sql
    assert "EXISTS(SELECT 1 FROM dim_region AS __rls_dr WHERE __rls_dr.region_id = fact_order.region_id AND __rls_dr.region_name IN ('华东'))" in safe_sql


def test_dim_customer_standalone_rls_injection():
    raw_sql = "SELECT c.customer_id, c.customer_name FROM dim_customer c"
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(raw_sql, _region_mgr(["华南"]))

    assert rls_applied is True
    assert (
        "EXISTS(SELECT 1 FROM fact_order AS __rls_fo "
        "INNER JOIN dim_region AS __rls_dr ON __rls_fo.region_id = __rls_dr.region_id "
        "WHERE __rls_fo.customer_id = c.customer_id AND __rls_dr.region_name IN ('华南'))"
    ) in safe_sql


def test_cte_subquery_rls_injection_and_cte_name_allowed():
    raw_sql = (
        "WITH regional_sales AS ("
        "  SELECT region_id, SUM(order_amount) AS total_amt FROM fact_order GROUP BY region_id"
        ") "
        "SELECT rs.region_id, rs.total_amt FROM regional_sales rs"
    )
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(raw_sql, _region_mgr(["华东"]))

    assert rls_applied is True
    parsed = sqlglot.parse_one(safe_sql, read="mysql")
    cte_select = parsed.args["with_"].expressions[0].this
    assert "EXISTS" in cte_select.sql(dialect="mysql")
    # Outer SELECT queries the CTE only, should not inject fact_order predicate into outer WHERE
    assert parsed.args.get("where") is None


def test_admin_and_disable_rls_and_static_tables():
    admin_sql, admin_rls = SQLGuard.sanitize_and_validate(
        "SELECT * FROM fact_order",
        _admin(),
    )
    assert admin_rls is False
    assert "__rls_" not in admin_sql

    disabled_sql, disabled_rls = SQLGuard.sanitize_and_validate(
        "SELECT * FROM fact_order",
        _region_mgr([]),
        enable_rls=False,
    )
    assert disabled_rls is False
    assert "__rls_" not in disabled_sql

    static_sql, static_rls = SQLGuard.sanitize_and_validate(
        "SELECT d.date_id, p.product_name FROM dim_date d JOIN dim_product p ON 1 = 1",
        _region_mgr(["华东"]),
    )
    assert static_rls is False
    assert "__rls_" not in static_sql


def test_rls_literal_escaping_prevents_quote_injection():
    safe_sql, rls_applied = SQLGuard.sanitize_and_validate(
        "SELECT region_id FROM dim_region",
        _region_mgr(["华东' OR '1'='1"]),
    )
    assert rls_applied is True
    # Re-parse to confirm the injected string remains a single literal value inside IN
    parsed = sqlglot.parse_one(safe_sql, read="mysql")
    in_expr = parsed.args["where"].this
    assert isinstance(in_expr, exp.In)
    assert len(in_expr.expressions) == 1
    assert isinstance(in_expr.expressions[0], exp.Literal)
    assert in_expr.expressions[0].this == "华东' OR '1'='1"


@pytest.mark.asyncio
async def test_dw_mysql_repository_executes_guarded_sql_and_blocks_unsafe():
    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.all.return_value = [{"order_id": 1}]
    mock_session.execute.return_value = mock_result

    repo = DWMysqlRepository(mock_session)
    guarded_sql, _ = SQLGuard.sanitize_and_validate("SELECT order_id FROM fact_order", _admin())

    await repo.validate_sql(guarded_sql)
    executed_explain_text = str(mock_session.execute.call_args_list[0].args[0])
    assert executed_explain_text == f"explain {guarded_sql}"

    rows = await repo.execute_sql(guarded_sql)
    executed_query_text = str(mock_session.execute.call_args_list[1].args[0])
    assert executed_query_text == guarded_sql
    assert rows == [{"order_id": 1}]

    with pytest.raises(SQLSecurityError):
        await repo.validate_sql("DROP TABLE fact_order")

    with pytest.raises(SQLSecurityError):
        await repo.execute_sql("SELECT 1; DELETE FROM fact_order")
