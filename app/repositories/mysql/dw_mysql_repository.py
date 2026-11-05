from sqlalchemy.ext.asyncio import AsyncSession

"""
用来操作mysql中的dw库的持久层模块
"""
class DWMysqlRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

