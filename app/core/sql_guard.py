import re
from collections.abc import Iterable

import sqlglot
from sqlglot import errors as sqlglot_errors
from sqlglot import exp

from app.agent.schemas import UserContext


class SQLSecurityError(Exception):
    """Raised when SQL violates syntax, read-only, single-statement, or allowlist rules."""


class SQLPermissionError(Exception):
    """Raised when the user context lacks row-level data permissions."""


DEFAULT_ALLOWED_TABLES: frozenset[str] = frozenset(
    {"fact_order", "dim_region", "dim_customer", "dim_product", "dim_date"}
)

_FENCE_START_RE = re.compile(r"^\s*```(?:sql)?\s*(?:\r?\n)?", re.IGNORECASE)
_FENCE_END_RE = re.compile(r"(?:\r?\n)?```\s*$")

_FORBIDDEN_NODE_NAMES: tuple[str, ...] = (
    "Insert",
    "Update",
    "Delete",
    "Drop",
    "Alter",
    "Create",
    "Truncate",
    "TruncateTable",
    "Grant",
    "Revoke",
    "Into",
    "Command",
    "Lock",
    "Kill",
    "LoadData",
    "Merge",
    "Set",
    "Use",
    "Show",
    "Describe",
)
_FORBIDDEN_AST_TYPES: tuple[type[exp.Expression], ...] = tuple(
    cls for name in _FORBIDDEN_NODE_NAMES if (cls := getattr(exp, name, None)) is not None
)

_RLS_ALIAS_PREFIX = "__rls_"


class SQLGuard:
    """AST-based SQL security validator, limiter, hint injector, and RLS gateway."""

    @staticmethod
    def clean_sql(raw_sql: str) -> str:
        """Strip Markdown SQL code fences and surrounding whitespace."""
        if not isinstance(raw_sql, str):
            raise SQLSecurityError("SQL 必须为非空字符串")
        cleaned = raw_sql.strip()
        cleaned = _FENCE_START_RE.sub("", cleaned)
        cleaned = _FENCE_END_RE.sub("", cleaned)
        cleaned = cleaned.strip()
        if not cleaned:
            raise SQLSecurityError("SQL 不能为空")
        return cleaned

    @classmethod
    def assert_readonly_single_statement(cls, raw_sql: str) -> exp.Select | exp.Union:
        """Parse SQL with MySQL dialect and verify it is a single read-only SELECT/UNION AST."""
        cleaned = cls.clean_sql(raw_sql)
        try:
            statements = sqlglot.parse(cleaned, read="mysql")
        except sqlglot_errors.SqlglotError as exc:
            raise SQLSecurityError(f"SQL 解析失败: {exc}") from exc

        if len(statements) != 1 or statements[0] is None:
            raise SQLSecurityError("仅允许执行单条 SQL 查询语句")

        root = statements[0]
        if not isinstance(root, (exp.Select, exp.Union)):
            raise SQLSecurityError(f"仅允许 SELECT 或 UNION 查询，禁止语句类型: {type(root).__name__}")

        for node in root.walk():
            if isinstance(node, _FORBIDDEN_AST_TYPES):
                raise SQLSecurityError(f"检测到禁止的非只读 SQL 节点: {type(node).__name__}")

        return root

    @staticmethod
    def _get_visible_cte_names(table: exp.Table) -> set[str]:
        """Collect CTE temporary names visible in the lexical scope of ``table``."""
        visible: set[str] = set()
        curr: exp.Expression | None = table.parent
        child_cte: exp.CTE | None = None

        while curr is not None:
            if isinstance(curr, exp.CTE):
                child_cte = curr
            with_clause = curr.args.get("with_") if isinstance(curr, exp.Expression) else None
            if isinstance(with_clause, exp.With):
                is_recursive = bool(with_clause.args.get("recursive"))
                for cte in with_clause.expressions:
                    if not isinstance(cte, exp.CTE):
                        continue
                    alias = cte.alias_or_name
                    if child_cte is cte:
                        if is_recursive and alias:
                            visible.add(alias.lower())
                        break
                    if alias:
                        visible.add(alias.lower())
                child_cte = None
            curr = curr.parent
        return visible

    @classmethod
    def _validate_tables(
        cls,
        root: exp.Expression,
        allowed_tables: Iterable[str],
    ) -> None:
        """Ensure no cross-database references and all physical tables are allowlisted."""
        allowed_set = {t.lower() for t in allowed_tables}
        for table in root.find_all(exp.Table):
            if table.catalog or table.db:
                raise SQLSecurityError(
                    f"禁止跨库或显式指定数据库前缀访问: {table.sql(dialect='mysql')}"
                )
            table_name = table.name.lower()
            if not table_name:
                raise SQLSecurityError("存在无效的表引用")
            if table_name in cls._get_visible_cte_names(table):
                continue
            if table_name not in allowed_set:
                raise SQLSecurityError(f"表 '{table.name}' 不在允许访问的白名单内")

    @staticmethod
    def _apply_limit(root: exp.Select | exp.Union, max_limit: int) -> None:
        """Ensure the root query has a LIMIT <= max_limit."""
        if max_limit <= 0:
            raise ValueError("max_limit must be a positive integer")

        limit_node = root.args.get("limit")
        if limit_node is None:
            root.set("limit", exp.Limit(expression=exp.Literal.number(max_limit)))
            return

        expr = limit_node.expression
        if isinstance(expr, exp.Literal) and not expr.is_string:
            try:
                val = int(expr.this)
                if 0 <= val <= max_limit:
                    return
            except (TypeError, ValueError):
                pass
        limit_node.set("expression", exp.Literal.number(max_limit))

    @staticmethod
    def _find_outermost_left_select(root: exp.Select | exp.Union) -> exp.Select | None:
        """Locate the outermost SELECT (or leftmost SELECT for UNION) for optimizer hints."""
        curr: exp.Expression | None = root
        while curr is not None:
            if isinstance(curr, exp.Select):
                return curr
            if isinstance(curr, (exp.Union, exp.Subquery)):
                curr = curr.this
            else:
                break
        return None

    @classmethod
    def _inject_execution_time_hint(
        cls,
        root: exp.Select | exp.Union,
        max_execution_time_ms: int,
    ) -> None:
        """Idempotently inject MySQL MAX_EXECUTION_TIME optimizer hint."""
        if max_execution_time_ms <= 0:
            raise ValueError("max_execution_time_ms must be a positive integer")

        target = cls._find_outermost_left_select(root)
        if target is None:
            return

        hint_node = target.args.get("hint")
        if isinstance(hint_node, exp.Hint):
            for existing_hint in hint_node.expressions:
                if "MAX_EXECUTION_TIME" in existing_hint.sql(dialect="mysql").upper():
                    return

        hint_expr = exp.Anonymous(
            this="MAX_EXECUTION_TIME",
            expressions=[exp.Literal.number(max_execution_time_ms)],
        )
        if isinstance(hint_node, exp.Hint):
            hint_node.append("expressions", hint_expr)
        else:
            target.set("hint", exp.Hint(expressions=[hint_expr]))

    @classmethod
    def _get_direct_tables(cls, select_node: exp.Select) -> list[exp.Table]:
        """Return base exp.Table references directly in this SELECT's FROM/JOIN clauses."""
        tables: list[exp.Table] = []
        from_clause = select_node.args.get("from_")
        if isinstance(from_clause, exp.From):
            if isinstance(from_clause.this, exp.Table):
                tables.append(from_clause.this)
            for item in from_clause.expressions:
                if isinstance(item, exp.Table):
                    tables.append(item)

        for join_clause in select_node.args.get("joins") or []:
            if isinstance(join_clause, exp.Join) and isinstance(join_clause.this, exp.Table):
                tables.append(join_clause.this)

        visible_ctes_cache: dict[int, set[str]] = {}
        direct_base_tables: list[exp.Table] = []
        for tbl in tables:
            tbl_name = tbl.name.lower()
            cte_names = visible_ctes_cache.setdefault(id(tbl), cls._get_visible_cte_names(tbl))
            if tbl_name not in cte_names:
                direct_base_tables.append(tbl)
        return direct_base_tables

    @classmethod
    def _is_injected_rls_subquery(cls, select_node: exp.Select) -> bool:
        """Identify internal __rls_* EXISTS subqueries so re-validation stays idempotent."""
        if not isinstance(select_node.parent, exp.Exists):
            return False
        direct_tables = cls._get_direct_tables(select_node)
        if not direct_tables:
            return False
        if not all(t.alias_or_name.startswith(_RLS_ALIAS_PREFIX) for t in direct_tables):
            return False
        where_clause = select_node.args.get("where")
        if not isinstance(where_clause, exp.Where):
            return False
        return any(
            isinstance(in_node, exp.In)
            and isinstance(in_node.this, exp.Column)
            and in_node.this.name.lower() == "region_name"
            for in_node in where_clause.find_all(exp.In)
        )

    @staticmethod
    def _top_level_and_conjuncts(expr: exp.Expression) -> list[str]:
        """Flatten top-level AND branches (without descending into OR/Paren) for idempotency."""
        if isinstance(expr, exp.And):
            return SQLGuard._top_level_and_conjuncts(expr.this) + SQLGuard._top_level_and_conjuncts(
                expr.expression
            )
        return [expr.sql(dialect="mysql")]

    @classmethod
    def _append_where_condition(cls, select_node: exp.Select, condition: exp.Expression) -> bool:
        """Append condition to SELECT WHERE with Paren isolation around existing predicates."""
        existing_where = select_node.args.get("where")
        if not isinstance(existing_where, exp.Where) or existing_where.this is None:
            select_node.set("where", exp.Where(this=condition))
            return True

        condition_sql = condition.sql(dialect="mysql")
        if condition_sql in cls._top_level_and_conjuncts(existing_where.this):
            return False

        left_expr = (
            existing_where.this
            if isinstance(existing_where.this, exp.Paren)
            else exp.Paren(this=existing_where.this)
        )
        select_node.set("where", exp.Where(this=exp.And(this=left_expr, expression=condition)))
        return True

    @staticmethod
    def _build_region_in_expr(table_alias: str, region_literals: list[exp.Literal]) -> exp.In:
        return exp.In(
            this=exp.Column(
                this=exp.to_identifier("region_name"),
                table=exp.to_identifier(table_alias),
            ),
            expressions=[lit.copy() for lit in region_literals],
        )

    @classmethod
    def _build_fact_order_rls_exists(
        cls, f_alias: str, region_literals: list[exp.Literal]
    ) -> exp.Exists:
        sub_select = (
            exp.select("1")
            .from_(
                exp.Table(
                    this=exp.to_identifier("dim_region"),
                    alias=exp.TableAlias(this=exp.to_identifier("__rls_dr")),
                )
            )
            .where(
                exp.And(
                    this=exp.EQ(
                        this=exp.Column(
                            this=exp.to_identifier("region_id"),
                            table=exp.to_identifier("__rls_dr"),
                        ),
                        expression=exp.Column(
                            this=exp.to_identifier("region_id"),
                            table=exp.to_identifier(f_alias),
                        ),
                    ),
                    expression=cls._build_region_in_expr("__rls_dr", region_literals),
                )
            )
        )
        return exp.Exists(this=sub_select)

    @classmethod
    def _build_dim_customer_rls_exists(
        cls, c_alias: str, region_literals: list[exp.Literal]
    ) -> exp.Exists:
        sub_select = (
            exp.select("1")
            .from_(
                exp.Table(
                    this=exp.to_identifier("fact_order"),
                    alias=exp.TableAlias(this=exp.to_identifier("__rls_fo")),
                )
            )
            .join(
                exp.Table(
                    this=exp.to_identifier("dim_region"),
                    alias=exp.TableAlias(this=exp.to_identifier("__rls_dr")),
                ),
                on=exp.EQ(
                    this=exp.Column(
                        this=exp.to_identifier("region_id"),
                        table=exp.to_identifier("__rls_fo"),
                    ),
                    expression=exp.Column(
                        this=exp.to_identifier("region_id"),
                        table=exp.to_identifier("__rls_dr"),
                    ),
                ),
                join_type="INNER",
            )
            .where(
                exp.And(
                    this=exp.EQ(
                        this=exp.Column(
                            this=exp.to_identifier("customer_id"),
                            table=exp.to_identifier("__rls_fo"),
                        ),
                        expression=exp.Column(
                            this=exp.to_identifier("customer_id"),
                            table=exp.to_identifier(c_alias),
                        ),
                    ),
                    expression=cls._build_region_in_expr("__rls_dr", region_literals),
                )
            )
        )
        return exp.Exists(this=sub_select)

    @classmethod
    def _apply_rls(
        cls,
        root: exp.Expression,
        user_context: UserContext,
    ) -> bool:
        """Push region-level RLS filters into all non-__rls_* SELECT blocks in the AST."""
        if not user_context.allowed_regions:
            raise SQLPermissionError("当前角色未配置任何大区数据权限")

        unique_regions = list(dict.fromkeys(str(r) for r in user_context.allowed_regions))
        region_literals = [exp.Literal.string(r) for r in unique_regions]

        # Snapshot SELECT nodes before mutating AST so newly injected __rls_* subqueries are skipped.
        original_selects = list(root.find_all(exp.Select))
        rls_applied = False

        for select_node in original_selects:
            if cls._is_injected_rls_subquery(select_node):
                continue

            direct_tables = cls._get_direct_tables(select_node)
            dim_region_tables = [t for t in direct_tables if t.name.lower() == "dim_region"]
            fact_order_tables = [t for t in direct_tables if t.name.lower() == "fact_order"]
            dim_customer_tables = [t for t in direct_tables if t.name.lower() == "dim_customer"]

            if dim_region_tables:
                for tbl in dim_region_tables:
                    predicate = cls._build_region_in_expr(tbl.alias_or_name, region_literals)
                    cls._append_where_condition(select_node, predicate)
                    rls_applied = True
            elif fact_order_tables:
                for tbl in fact_order_tables:
                    predicate = cls._build_fact_order_rls_exists(tbl.alias_or_name, region_literals)
                    cls._append_where_condition(select_node, predicate)
                    rls_applied = True
            elif dim_customer_tables:
                for tbl in dim_customer_tables:
                    predicate = cls._build_dim_customer_rls_exists(
                        tbl.alias_or_name, region_literals
                    )
                    cls._append_where_condition(select_node, predicate)
                    rls_applied = True

        return rls_applied

    @classmethod
    def sanitize_and_validate(
        cls,
        raw_sql: str,
        user_context: UserContext,
        enable_rls: bool = True,
        max_limit: int = 200,
        allowed_tables: set[str] | None = None,
        max_execution_time_ms: int = 5000,
        inject_hint: bool = True,
    ) -> tuple[str, bool]:
        """Sanitize, validate, limit, hint-inject, and enforce RLS on a SQL query.

        Returns:
            Tuple of ``(safe_sql, rls_applied)``.
        """
        root = cls.assert_readonly_single_statement(raw_sql)

        effective_allowed = DEFAULT_ALLOWED_TABLES if allowed_tables is None else allowed_tables
        cls._validate_tables(root, effective_allowed)

        rls_applied = False
        if enable_rls and user_context.role != "admin":
            rls_applied = cls._apply_rls(root, user_context)

        cls._apply_limit(root, max_limit)
        if inject_hint:
            cls._inject_execution_time_hint(root, max_execution_time_ms)

        return root.sql(dialect="mysql"), rls_applied
