from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger


async def generate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 自定义数据输出
    runtime.stream_writer("生成SQL")

    try:

        # 进行逻辑处理
        return {}
    except Exception as e:
        logger.error(f"生成SQL失败：{str(e)}")
        raise