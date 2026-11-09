from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

"""
用来操作mysql中的dw库的持久层模块
"""
class DWMysqlRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    # 查询指定表中指定字段的指定数量的值的列表
    async def get_column_values(self, table_name:str, column_name:str, limit:int=10)->list:
        if limit==0:
            sql = f"select distinct {column_name} from {table_name}"
        else:
            sql = f"select distinct {column_name} from {table_name} limit {limit}"
        result = await self.session.execute(text(sql))
        return result.scalars().all()  # [row, row] => [val, val]

    # 查询数据库的信息（名称和版本）
    async def get_db_info(self)->dict[str, str]:
        name = self.session.bind.dialect.name
        result = await self.session.execute(text("select version()"))
        # version = result.scalars().all()[0]  # [row] => [val]
        version:str = result.scalar()

        return {"dialect": name, "version": version}

    # 校验SQL语法
    async def validate_sql(self, sql: str):
        await self.session.execute(text(f"explain {sql}"))
        # raise Exception("字段名可能有问题")

    # 执行SQL
    async def execute_sql(self, sql:str)->list:
        result = await self.session.execute(text(sql))

        return [dict(item) for item in result.mappings().all()] # [rowMapping, rowMapping]  包含字段名和字段值