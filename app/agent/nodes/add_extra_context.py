from datetime import datetime

from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, DateInfoState, DBInfoState
from app.core.log import logger


async def add_extra_context(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 自定义数据输出（契约 D 统一格式）
    runtime.stream_writer({"type": "stage", "stage": "添加额外上下文"})

    try:
        dw_mysql_repo = runtime.context["dw_mysql_repo"]

        # 当前日期信息对象
        today = datetime.today()
        date = today.strftime("%Y-%m-%d")
        weekday = today.strftime("%A")
        quarter = f"Q{(today.month+2)//3}"
        date_info = DateInfoState(
            date=date,
            weekday=weekday,
            quarter=quarter
        )

        # 当前数据库信息对象
        db_info_dict = await dw_mysql_repo.get_db_info()
        db_info = DBInfoState(**db_info_dict)

        logger.info(f"添加额外上下文完成：date_info={date_info}, db_info={db_info}")

        return {"date_info": date_info, "db_info": db_info}
    except Exception as e:
        logger.error(f"添加额外上下文失败：{str(e)}")
        raise