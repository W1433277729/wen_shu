from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger


async def execute_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 自定义数据输出
    runtime.stream_writer({"stage": "执行SQL"})

    try:
        sql = state["sql"]
        dw_mysql_repo = runtime.context["dw_mysql_repo"]
        # 去dw库执行sql查询得到列表， 并输出到外部
        result:list = await dw_mysql_repo.execute_sql(sql)
        runtime.stream_writer({"result": result})
        return {}
    except Exception as e:
        logger.error(f"执行SQL失败：{str(e)}")
        raise