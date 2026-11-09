from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger



# 利用explain对查询SQL进行语法校验（表名、字段名，关键字）
async def validate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):


    # 自定义数据输出
    runtime.stream_writer({"stage": "校验SQL"})

    try:
        sql = state["sql"]
        dw_mysql_repo = runtime.context["dw_mysql_repo"]

        await dw_mysql_repo.validate_sql(sql)
        logger.info("校验SQL完成")
        # 进行逻辑处理
        return {"error": None} # 自动跳转到执行节点
    except Exception as e:
        logger.error(f"校验SQL失败：{str(e)}")
        return {"error": f"校验SQL失败：{str(e)}", "fail_count": state["fail_count"]+1}  # 自动跳转到校正的节点