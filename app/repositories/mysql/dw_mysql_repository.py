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