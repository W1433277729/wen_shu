import yaml
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import sql_llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


async def correct_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """根据 EXPLAIN 错误信息校正 SQL（重试上限由图条件边 fail_count < 3 控制）。"""
    runtime.stream_writer({"type": "stage", "stage": "校正SQL"})

    try:
        query = state["query"]
        table_infos = state.get("table_infos") or []
        metric_infos = state.get("metric_infos") or []
        date_info = state.get("date_info") or {}
        db_info = state.get("db_info") or {}
        sql = state.get("sql") or ""
        error = state.get("error") or ""

        prompt_template = PromptTemplate(
            template=load_prompt("correct_sql"),
            input_variables=[
                "query",
                "table_infos",
                "metric_infos",
                "date_info",
                "db_info",
                "sql",
                "error",
            ],
        )
        output_parser = StrOutputParser()
        chain = prompt_template | sql_llm | output_parser
        corrected_sql: str = await chain.ainvoke(
            {
                "query": query,
                "table_infos": yaml.dump(table_infos, allow_unicode=True, sort_keys=False),
                "metric_infos": yaml.dump(metric_infos, allow_unicode=True, sort_keys=False),
                "date_info": yaml.dump(date_info, allow_unicode=True, sort_keys=False),
                "db_info": yaml.dump(db_info, allow_unicode=True, sort_keys=False),
                "sql": sql,
                "error": error,
            }
        )

        logger.info(f"校正SQL完成：{corrected_sql}")
        return {"sql": corrected_sql.strip(), "llm_call_count": 1}
    except Exception as e:
        logger.error(f"校正SQL失败：{str(e)}")
        raise
