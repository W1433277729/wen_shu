import re

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.log import logger
from app.core.sql_guard import SQLGuard, SQLSecurityError

_SAFE_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

"""
用来操作mysql中的dw库的持久层模块
"""


class DWMysqlRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    # 查询指定表中指定字段的指定数量的值的列表
    async def get_column_values(self, table_name: str, column_name: str, limit: int = 10) -> list:
        if not _SAFE_IDENTIFIER_RE.match(table_name) or not _SAFE_IDENTIFIER_RE.match(column_name):
            raise SQLSecurityError(f"非法的表名或字段名: {table_name}.{column_name}")
        if limit == 0:
            sql = f"select distinct {column_name} from {table_name}"
        else:
            sql = f"select distinct {column_name} from {table_name} limit {int(limit)}"
        try:
            result = await self.session.execute(text(sql))
            return result.scalars().all()  # [row, row] => [val, val]
        except Exception as exc:
            logger.error(f"查询字段枚举值失败 ({table_name}.{column_name}): {exc}")
            raise

    # 查询数据库的信息（名称和版本）
    async def get_db_info(self) -> dict[str, str]:
        name = self.session.bind.dialect.name
        result = await self.session.execute(text("select version()"))
        # version = result.scalars().all()[0]  # [row] => [val]
        version: str = result.scalar()

        return {"dialect": name, "version": version}

    @staticmethod
    def _ensure_guarded_readonly_sql(sql: str) -> str:
        """基础只读与单语句兜底校验，直接返回传入的已护栏 SQL（不做二次改写）。"""
        SQLGuard.assert_readonly_single_statement(sql)
        return sql.strip()

    # 校验SQL语法
    async def validate_sql(self, sql: str):
        try:
            guarded_sql = self._ensure_guarded_readonly_sql(sql)
        except SQLSecurityError as exc:
            logger.warning(f"validate_sql 拦截非法 SQL: {exc}")
            raise

        try:
            await self.session.execute(text(f"explain {guarded_sql}"))
        except Exception as exc:
            logger.error(f"validate_sql 执行 EXPLAIN 失败: {exc} | SQL={guarded_sql}")
            raise

    # 执行SQL
    async def execute_sql(self, sql: str) -> list:
        try:
            guarded_sql = self._ensure_guarded_readonly_sql(sql)
        except SQLSecurityError as exc:
            logger.warning(f"execute_sql 拦截非法 SQL: {exc}")
            raise

        try:
            result = await self.session.execute(text(guarded_sql))
            return [dict(item) for item in result.mappings().all()]  # [rowMapping, rowMapping] 包含字段名和字段值
        except Exception as exc:
            logger.error(f"execute_sql 执行查询失败: {exc} | SQL={guarded_sql}")
            raise