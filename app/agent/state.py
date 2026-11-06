from typing import TypedDict

from app.models.qdrant.column_info_qdrant import ColumnInfoQdrant


# 保存一些可变状态数据
class DataAgentState(TypedDict):
    query: str # 用户提问
    keywords: list[str] # 分词列表
    sql: str # 生成的SQL
    error: str # 校验SQL失败的错误信息
    recall_columns: list[ColumnInfoQdrant] # 召回的字段信息列表
