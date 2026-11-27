import asyncio
from typing import Optional

from sqlalchemy import text, Select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine, AsyncSession, async_sessionmaker

from app.conf.app_config import DBConfig, app_config
from app.models.mysql.table_info_mysql import TableInfoMySQL

"""
用于操作mysql数据库的客户端管理器
"""
class MysqlClientManager:
    def __init__(self, config: DBConfig):
        self.config = config
        self.client: Optional[AsyncEngine] = None  # AsyncEngine|None
        self.session_factory:Optional[async_sessionmaker] = None

    def _get_url(self):
        return f"mysql+asyncmy://{self.config.user}:{self.config.password}@{self.config.host}:{self.config.port}/{self.config.database}?charset=utf8mb4"

    # 初始化客户端
    def init_client(self):
        self.client = create_async_engine(
            self._get_url(),
            pool_size=10, # 连接池的大小，初始化创建的常驻连接数 默认是5
            max_overflow=5, # 最大临时连接数，默认是10
            pool_pre_ping=True,
            # 获取连接时，首先返回常驻连接，如果常驻连接用满了，创建临时连接返回，如果临时连接用满了， 进入等待
            # 在等待期内，有常驻连接返回，返回它，如果有临时连接释放，创建临时连接返回
        )
        self.session_factory = async_sessionmaker(
            self.client,
            autobegin=True,  # 自动开启事务 =》需要手动提交或回滚事务
            autoflush=False,  # 自动刷新（将未提交的更新刷新到暂存区 =》后面的查询可看到的）
        )

    # 关闭客户端
    async def close(self):
        await self.client.dispose()


# 创建用于操作dw库的客户端管理器对象
dw_mysql_client_manager = MysqlClientManager(app_config.db_dw)
# 创建用于操作meta库的客户端管理器对象
meta_mysql_client_manager = MysqlClientManager(app_config.db_meta)

if __name__ == '__main__':

    # 测试查询
    async def test():
        # 初始化客户端
        dw_mysql_client_manager.init_client()

        # 执行sql查询 select * from dim_customer limit 2
        # 创建会话
        # async with AsyncSession(
        #     dw_mysql_client_manager.client,
        #     autobegin=True, # 自动开启事务 =》需要手动提交或回滚事务
        #     autoflush=True, # 自动刷新（将未提交的更新刷新到暂存区 =》后面的查询可看到的）
        #
        # ) as session:
        assert dw_mysql_client_manager.session_factory  # 断言它有值 =》 就是一个可以执行的函数对象
        async with dw_mysql_client_manager.session_factory() as session:
            sql = "select * from dim_customer limit 2"
            # sql = "select customer_name from dim_customer limit 2"
            # 通过会话执行SQL
            result = await session.execute(text(sql))
            """
            result.all(): 返回[row, row]  row对象是包含当前行字段值的可遍历对象
            result.mappings().all(): 返回[RowMapping, RowMapping]  RowMapping对象是包含当前行的字段名和字段值的可遍历对象
            result.scalars().all(): 返回[value, value]  value是第一个列的值（取一列）
            """
            # 读取数据
            # rows = result.all()
            #
            # print(rows)
            # print(type(rows))
            # for row in rows:
            #     print(row, type(row))
            #     for val in row:
            #         print(val)
            #
            # print(rows[0].customer_name)

            # rows = result.mappings().all()
            # for row in rows:
            #     print(row, type(row))
            #     for key,value in row.items():
            #         print(key, value)

            rows = result.scalars().all()
            print(rows)
            for val in rows:
                print(val)



        # 关闭客户端
        await dw_mysql_client_manager.close()


    # 测试ORM的添加和查询
    # 操作meta3库中的table_info表
    async def test_orm():
        # 初始化客户端
        meta_mysql_client_manager.init_client()

        # 创建session
        assert meta_mysql_client_manager.session_factory
        async with meta_mysql_client_manager.session_factory() as session:
            # 添加一个
            table_info1 = TableInfoMySQL(
                id="dim_customer1",
                name="dim_customer1",
                role="dim",
                description="客户信息维度表1"
            )
            session.add(table_info1)

            # 添加多个
            table_info2 = TableInfoMySQL(
                id="dim_customer2",
                name="dim_customer2",
                role="dim",
                description="客户信息维度表2"
            )
            table_info3 = TableInfoMySQL(
                id="dim_customer3",
                name="dim_customer3",
                role="dim",
                description="客户信息维度表3"
            )
            session.add_all([table_info2, table_info3])

            # 提交事务
            await session.commit()

            # 查询一个
            table_info = await session.get(TableInfoMySQL, "dim_customer1")
            print(table_info, table_info.description)

            # 查询多个
            result = await session.execute(
                Select(TableInfoMySQL).limit(2)
            )  # select * from table_info limit 2
            table_infos: list[TableInfoMySQL] = result.scalars().all()
            print(table_infos)


        # 关闭客户端
        await meta_mysql_client_manager.close()

    # 测试ORM的修改和删除
    # 操作meta2库中的table_info表
    async def test_orm2():
        # 初始化客户端
        meta_mysql_client_manager.init_client()

        # 创建session
        assert meta_mysql_client_manager.session_factory
        async with meta_mysql_client_manager.session_factory() as session:
            # 更新
            table_info = await session.get(TableInfoMySQL, "dim_customer1")

            table_info.description = "aaa"   # update语句

            # 删除
            await session.delete(table_info)  # delete语句
            # 为什么delete方法是一个异步方法？ 内部要包含级联查询（依赖于当前数据的另一个表的数据）

            # 提交事务
            # await session.commit()

        # 关闭客户端
        await meta_mysql_client_manager.close()

    # asyncio.run(test())
    asyncio.run(test_orm2())