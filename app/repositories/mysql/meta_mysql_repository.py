from typing import Any, Sequence

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.mysql.column_info_mysql import ColumnInfoMySQL
from app.models.mysql.column_metric_mysql import ColumnMetricMySQL
from app.models.mysql.metric_info_mysql import MetricInfoMySQL
from app.models.mysql.table_info_mysql import TableInfoMySQL

"""
用来操作mysql中的Meta库的持久层模块
"""


class MetaMysqlRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def _merge_all(self, objects: Sequence[Any]) -> None:
        """幂等合并并写入一批 ORM 对象。"""
        for obj in objects:
            await self.session.merge(obj)

    # 向table_info表中幂等合并多条数据
    async def save_table_infos(self, table_infos: list[TableInfoMySQL]) -> None:
        await self._merge_all(table_infos)

    # 向column_info表中幂等合并多条数据
    async def save_column_infos(self, column_infos: list[ColumnInfoMySQL]) -> None:
        await self._merge_all(column_infos)

    # 向metric_info表中幂等合并多条数据
    async def save_metric_infos(self, metric_infos: list[MetricInfoMySQL]) -> None:
        await self._merge_all(metric_infos)

    # 向column_metric表中幂等合并多条数据
    async def save_column_metrics(self, column_metrics: list[ColumnMetricMySQL]) -> None:
        await self._merge_all(column_metrics)

    # 根据字段id查询对应的字段信息
    async def get_column_info_by_id(self, column_id: str) -> ColumnInfoMySQL:
        return await self.session.get(ColumnInfoMySQL, column_id)

    # 批量根据字段id列表查询字段信息列表
    async def get_column_infos_by_ids(self, column_ids: list[str]) -> list[ColumnInfoMySQL]:
        if not column_ids:
            return []
        unique_ids = list(dict.fromkeys(column_ids))
        result = await self.session.execute(
            select(ColumnInfoMySQL).where(ColumnInfoMySQL.id.in_(unique_ids))
        )
        return list(result.scalars().all())

    # 获取表信息对象
    async def get_table_info_by_id(self, table_id: str) -> TableInfoMySQL:
        return await self.session.get(TableInfoMySQL, table_id)

    # 批量根据表id列表查询表信息列表
    async def get_table_infos_by_ids(self, table_ids: list[str]) -> list[TableInfoMySQL]:
        if not table_ids:
            return []
        unique_ids = list(dict.fromkeys(table_ids))
        result = await self.session.execute(
            select(TableInfoMySQL).where(TableInfoMySQL.id.in_(unique_ids))
        )
        return list(result.scalars().all())

    # 获取指定表的主键和外键字段信息列表
    async def get_key_column_infos_by_table_id(self, table_id: str) -> list[ColumnInfoMySQL]:
        result = await self.session.execute(
            Select(ColumnInfoMySQL)
            .where(ColumnInfoMySQL.table_id == table_id)
            .where(ColumnInfoMySQL.role.in_(["primary_key", "foreign_key"]))
        )

        return result.scalars().all()  # [row, row] => [info, info]

    # 批量获取多个表的主键和外键字段信息列表
    async def get_key_column_infos_by_table_ids(self, table_ids: list[str]) -> list[ColumnInfoMySQL]:
        if not table_ids:
            return []
        unique_ids = list(dict.fromkeys(table_ids))
        result = await self.session.execute(
            select(ColumnInfoMySQL)
            .where(ColumnInfoMySQL.table_id.in_(unique_ids))
            .where(ColumnInfoMySQL.role.in_(["primary_key", "foreign_key"]))
        )
        return list(result.scalars().all())
