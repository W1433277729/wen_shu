import math
from collections import deque
from dataclasses import dataclass
from typing import Any

import sqlglot
from sqlglot import exp

from app.agent.schemas import FilterCondition, SemanticDSL
from app.conf.meta_config import ColumnConfig, MetaConfig, MetricConfig
from app.conf.meta_config import meta_config as default_meta_config

_NUMERIC_BASE_TYPES = frozenset({
    "int",
    "integer",
    "tinyint",
    "smallint",
    "mediumint",
    "bigint",
    "float",
    "double",
    "decimal",
    "numeric",
    "real",
})

_SCALAR_OPS = frozenset({"=", "!=", ">", ">=", "<", "<=", "LIKE"})


class DSLCompileError(Exception):
    """Raised when a SemanticDSL cannot be safely compiled into SQL."""


@dataclass(frozen=True)
class _JoinEdge:
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    join_type: str


class SemanticDSLCompiler:
    """Deterministic NL2DSL compiler backed by MetaConfig and sqlglot AST."""

    def __init__(
        self,
        config: MetaConfig | None = None,
        fact_table: str = "fact_order",
    ) -> None:
        self.config = config or default_meta_config
        self.fact_table = fact_table

        self._tables = {table.name: table for table in self.config.tables}
        self._columns: dict[str, ColumnConfig] = {
            f"{table.name}.{col.name}": col
            for table in self.config.tables
            for col in table.columns
        }
        self._metrics: dict[str, MetricConfig] = {
            metric.name: metric for metric in self.config.metrics
        }
        self._adj = self._build_adjacency()

    def _build_adjacency(self) -> dict[str, list[_JoinEdge]]:
        adj: dict[str, list[_JoinEdge]] = {name: [] for name in self._tables}
        for join in self.config.joins:
            join_type = (join.join_type or "LEFT").upper()
            adj.setdefault(join.left_table, []).append(
                _JoinEdge(
                    from_table=join.left_table,
                    from_column=join.left_column,
                    to_table=join.right_table,
                    to_column=join.right_column,
                    join_type=join_type,
                )
            )
            adj.setdefault(join.right_table, []).append(
                _JoinEdge(
                    from_table=join.right_table,
                    from_column=join.right_column,
                    to_table=join.left_table,
                    to_column=join.left_column,
                    join_type=join_type,
                )
            )
        return adj

    @staticmethod
    def _split_column(col_ref: str) -> tuple[str, str]:
        if "." not in col_ref:
            raise DSLCompileError(f"字段格式必须为 table.column：{col_ref}")
        table_name, col_name = col_ref.split(".", 1)
        if not table_name or not col_name or "." in col_name:
            raise DSLCompileError(f"非法字段引用：{col_ref}")
        return table_name, col_name

    def _require_column(self, col_ref: str) -> tuple[str, str, ColumnConfig]:
        table_name, col_name = self._split_column(col_ref)
        col_cfg = self._columns.get(col_ref)
        if col_cfg is None:
            raise DSLCompileError(f"字段不在语义层白名单中：{col_ref}")
        return table_name, col_name, col_cfg

    @staticmethod
    def _is_numeric_type(column_type: str) -> bool:
        base_type = column_type.strip().lower().split("(")[0].split()[0]
        return base_type in _NUMERIC_BASE_TYPES

    @staticmethod
    def _to_numeric_literal(value: Any, col_ref: str) -> exp.Literal:
        if isinstance(value, bool):
            raise DSLCompileError(f"数值字段 {col_ref} 不接受布尔值过滤条件")
        if isinstance(value, (int, float)):
            if not math.isfinite(float(value)):
                raise DSLCompileError(f"数值字段 {col_ref} 过滤值必须是有限数值")
            return exp.Literal.number(value)
        if isinstance(value, str):
            text = value.strip()
            if not text:
                raise DSLCompileError(f"数值字段 {col_ref} 过滤值不能为空字符串")
            try:
                if text.lstrip("+-").isdigit():
                    return exp.Literal.number(int(text))
                parsed = float(text)
            except ValueError as exc:
                raise DSLCompileError(
                    f"数值字段 {col_ref} 无法将过滤值 {value!r} 转为数字"
                ) from exc
            if not math.isfinite(parsed):
                raise DSLCompileError(f"数值字段 {col_ref} 过滤值必须是有限数值")
            return exp.Literal.number(parsed)
        raise DSLCompileError(f"数值字段 {col_ref} 不支持过滤值类型：{type(value).__name__}")

    def _build_literal(self, value: Any, col_ref: str, col_cfg: ColumnConfig) -> exp.Literal:
        if isinstance(value, (list, dict, bool)) or value is None:
            raise DSLCompileError(f"字段 {col_ref} 过滤值类型非法：{type(value).__name__}")
        if self._is_numeric_type(col_cfg.column_type):
            return self._to_numeric_literal(value, col_ref)
        return exp.Literal.string(str(value))

    def _build_filter_expr(self, cond: FilterCondition) -> exp.Expression:
        table_name, col_name, col_cfg = self._require_column(cond.column)
        col_expr = exp.column(col_name, table=table_name)

        if cond.op == "IN":
            if not isinstance(cond.value, list) or len(cond.value) == 0:
                raise DSLCompileError(
                    f"IN 过滤条件 {cond.column} 的值必须为非空列表"
                )
            literals = [
                self._build_literal(item, cond.column, col_cfg)
                for item in cond.value
            ]
            return exp.In(this=col_expr, expressions=literals)

        if cond.op in _SCALAR_OPS:
            if isinstance(cond.value, list):
                raise DSLCompileError(
                    f"操作符 {cond.op}（字段 {cond.column}）不接受列表值"
                )
            if cond.op == "LIKE":
                if isinstance(cond.value, bool):
                    raise DSLCompileError(f"LIKE 条件 {cond.column} 不接受布尔值")
                literal = exp.Literal.string(str(cond.value))
                return exp.Like(this=col_expr, expression=literal)

            literal = self._build_literal(cond.value, cond.column, col_cfg)
            op_map = {
                "=": exp.EQ,
                "!=": exp.NEQ,
                ">": exp.GT,
                ">=": exp.GTE,
                "<": exp.LT,
                "<=": exp.LTE,
            }
            return op_map[cond.op](this=col_expr, expression=literal)

        raise DSLCompileError(f"不支持的过滤操作符：{cond.op}")

    def _find_join_plan(self, target_tables: list[str]) -> list[_JoinEdge]:
        """Compute deterministic shortest-path JOIN sequence from fact_table via BFS."""
        if self.fact_table not in self._tables:
            raise DSLCompileError(f"事实表 {self.fact_table} 不在语义层配置中")

        required = [tbl for tbl in target_tables if tbl != self.fact_table]
        if not required:
            return []

        parent: dict[str, _JoinEdge | None] = {self.fact_table: None}
        queue: deque[str] = deque([self.fact_table])
        while queue:
            current = queue.popleft()
            for edge in self._adj.get(current, []):
                if edge.to_table not in parent:
                    parent[edge.to_table] = edge
                    queue.append(edge.to_table)

        joined: set[str] = {self.fact_table}
        plan: list[_JoinEdge] = []

        for target in required:
            if target not in parent:
                raise DSLCompileError(
                    f"无法从事实表 {self.fact_table} 通过 BFS 关联到表 {target}"
                )
            path_edges: list[_JoinEdge] = []
            cursor = target
            while cursor != self.fact_table:
                edge = parent[cursor]
                assert edge is not None
                path_edges.append(edge)
                cursor = edge.from_table
            for edge in reversed(path_edges):
                if edge.to_table not in joined:
                    joined.add(edge.to_table)
                    plan.append(edge)

        return plan

    def compile(self, dsl: SemanticDSL) -> str:
        """Compile a validated SemanticDSL into standard MySQL SQL."""
        if not dsl.can_compile or len(dsl.metrics) == 0:
            raise DSLCompileError("DSL 不支持编译或缺少指标，需降级 L3")
        if dsl.limit <= 0:
            raise DSLCompileError(f"limit 必须为正整数，当前值：{dsl.limit}")

        metric_configs: list[MetricConfig] = []
        metric_exprs: list[tuple[MetricConfig, exp.Expression]] = []
        referenced_tables: list[str] = []

        def _add_table(tbl: str) -> None:
            if tbl not in self._tables:
                raise DSLCompileError(f"表不在语义层白名单中：{tbl}")
            if tbl not in referenced_tables:
                referenced_tables.append(tbl)

        for metric_name in dsl.metrics:
            metric = self._metrics.get(metric_name)
            if metric is None:
                raise DSLCompileError(f"指标不在语义层白名单中：{metric_name}")
            if not metric.formula or not metric.formula.strip():
                raise DSLCompileError(f"指标 {metric_name} 缺少计算公式 formula")
            try:
                formula_ast = sqlglot.parse_one(metric.formula, read="mysql")
            except sqlglot.errors.ParseError as exc:
                raise DSLCompileError(
                    f"指标 {metric_name} 公式解析失败：{metric.formula}"
                ) from exc

            for col_ref in metric.relevant_columns:
                tbl, _, _ = self._require_column(col_ref)
                _add_table(tbl)
            for col_node in formula_ast.find_all(exp.Column):
                if col_node.table:
                    _add_table(col_node.table)

            metric_configs.append(metric)
            metric_exprs.append((metric, formula_ast))

        parsed_dimensions: list[tuple[str, str]] = []
        seen_dims: set[str] = set()
        for dim_ref in dsl.dimensions:
            tbl, col, _ = self._require_column(dim_ref)
            _add_table(tbl)
            if dim_ref not in seen_dims:
                seen_dims.add(dim_ref)
                parsed_dimensions.append((tbl, col))

        where_exprs: list[exp.Expression] = []
        for cond in dsl.filters:
            tbl, _ = self._split_column(cond.column)
            where_exprs.append(self._build_filter_expr(cond))
            _add_table(tbl)

        order_expr: exp.Ordered | None = None
        if dsl.order_by is not None:
            if dsl.order_by in dsl.metrics:
                order_target: exp.Expression = exp.column(dsl.order_by)
            elif dsl.order_by in self._columns:
                order_tbl, order_col, _ = self._require_column(dsl.order_by)
                _add_table(order_tbl)
                order_target = exp.column(order_col, table=order_tbl)
            else:
                raise DSLCompileError(
                    f"order_by 字段 {dsl.order_by} 不在已选指标或白名单列中"
                )
            is_desc = dsl.order_dir == "DESC"
            order_expr = exp.Ordered(
                this=order_target,
                desc=is_desc,
                nulls_first=not is_desc,
            )

        join_plan = self._find_join_plan(referenced_tables)

        select_items: list[exp.Expression] = [
            exp.column(col, table=tbl) for tbl, col in parsed_dimensions
        ]
        for metric, formula_ast in metric_exprs:
            select_items.append(exp.alias_(formula_ast, metric.name))

        query = exp.select(*select_items).from_(exp.table_(self.fact_table))

        for edge in join_plan:
            query = query.join(
                exp.table_(edge.to_table),
                on=exp.EQ(
                    this=exp.column(edge.from_column, table=edge.from_table),
                    expression=exp.column(edge.to_column, table=edge.to_table),
                ),
                join_type=edge.join_type,
            )

        if where_exprs:
            combined_where = (
                exp.and_(*where_exprs) if len(where_exprs) > 1 else where_exprs[0]
            )
            query = query.where(combined_where)

        if parsed_dimensions:
            query = query.group_by(
                *(exp.column(col, table=tbl) for tbl, col in parsed_dimensions)
            )

        if order_expr is not None:
            query = query.order_by(order_expr)

        query = query.limit(dsl.limit)
        return query.sql(dialect="mysql")
