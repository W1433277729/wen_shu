from sqlalchemy.ext.asyncio import AsyncSession

"""
用来操作mysql中的Meta库的持久层模块
"""


class MetaMysqlRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

