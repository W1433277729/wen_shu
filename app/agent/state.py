import operator
from typing import Annotated, Optional, TypedDict

from app.models.es.value_info_es import ValueInfoES
from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant
from app.models.qdrant.metric_info_qdrant import MetricInfoQdrant


# 列信息封装实体
class ColumnInfoState(TypedDict):
    name: str
    type: str
    role: str
    examples: list
    description: str
    alias: list[str]


# 表信息封装实体
class TableInfoState(TypedDict):
    name: str
    role: str
    description: str
    columns: list[ColumnInfoState]


# 指标信息封装实体
class MetricInfoState(TypedDict):
    name: str
    description: str
    relevant_columns: list[str]
    alias: list[str]


# 当前日期时间的状态信息
class DateInfoState(TypedDict):
    date: str  # 年月日
    weekday: str  # 星期
    quarter: str  # 季度 Q1-Q4


# 数据库信息
class DBInfoState(TypedDict):
    version: str  # 版本号
    dialect: str  # 数据库名称


# 保存一些可变状态数据（total=False，且仅存原生 JSON 可序列化类型）
class DataAgentState(TypedDict, total=False):
    query: str  # 用户提问
    thread_id: str
    user_context: dict
    route: str  # "verified" | "nl2dsl" | "free_sql"
    keywords: list[str]  # jieba 分词列表
    keywords_bundle: dict  # {"column_keywords": [...], "metric_keywords": [...], "value_keywords": [...]}
    verified_examples: list[dict]
    dsl: Optional[dict]
    sql: str  # 生成的SQL
    error: Optional[str]  # 校验SQL失败的错误信息
    error_type: Optional[str]  # "security" | "permission" | "syntax"
    recall_columns: list[ColumnInfoQdrant]  # 召回的字段信息列表
    recall_metrics: list[MetricInfoQdrant]  # 召回的指标信息列表
    recall_values: list[ValueInfoES]  # 召回的字段值信息列表
    table_infos: list[TableInfoState]  # 带字段信息列表的表信息列表
    metric_infos: list[MetricInfoState]  # 指标信息列表
    date_info: DateInfoState  # 日期信息状态
    db_info: DBInfoState  # 数据库信息状态
    fail_count: int  # 校验失败次数
    is_ambiguous: bool
    clarification_question: Optional[str]
    clarification_options: list[str]
    clarification_answer: Optional[str]
    sql_explanation: str
    chart_spec: Optional[dict]
    result_rows: list[dict]
    llm_call_count: Annotated[int, operator.add]
