from typing import Any, Optional

import yaml
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from app.agent.context import DataAgentContext
from app.agent.llm import fast_llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


class SummaryOutput(BaseModel):
    text: str = Field(description="数据结论文字总结")
    caliber: str = Field(description="本次查询使用的业务口径与计算说明")
    chart_spec: Optional[dict[str, Any]] = Field(
        default=None, description="可选的 ECharts 配置 JSON 对象"
    )


async def summarize_result(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
) -> dict:
    """使用 fast_llm 生成业务口径说明、数据结论与 ECharts 图表配置。"""
    runtime.stream_writer({"type": "stage", "stage": "生成结论与图表"})

    query = state.get("query") or ""
    sql = state.get("sql") or ""
    metric_infos = state.get("metric_infos") or []
    result_rows = state.get("result_rows") or []
    clarification_answer = state.get("clarification_answer") or "无"

    try:
        prompt_template = PromptTemplate(
            template=load_prompt("summarize_result"),
            input_variables=[
                "query",
                "sql",
                "metric_infos",
                "clarification_answer",
                "row_count",
                "result_rows",
            ],
        )
        structured_llm = fast_llm.with_structured_output(SummaryOutput)
        chain = prompt_template | structured_llm
        summary: SummaryOutput = await chain.ainvoke(
            {
                "query": query,
                "sql": sql,
                "metric_infos": yaml.dump(
                    metric_infos, allow_unicode=True, sort_keys=False
                ),
                "clarification_answer": clarification_answer,
                "row_count": len(result_rows),
                "result_rows": yaml.dump(
                    result_rows[:50], allow_unicode=True, sort_keys=False
                ),
            }
        )
        payload = {
            "type": "summary",
            "text": summary.text,
            "caliber": summary.caliber,
            "chart_spec": summary.chart_spec,
        }
        runtime.stream_writer(payload)
        logger.info("生成结论与图表完成")
        return {
            "sql_explanation": summary.caliber,
            "chart_spec": summary.chart_spec,
            "llm_call_count": 1,
        }
    except Exception as exc:
        logger.warning(f"结构化总结失败，降级返回默认结论：{exc}")
        fallback_text = (
            f"查询完成，共返回 {len(result_rows)} 条记录。"
            if result_rows
            else "查询完成，未找到符合条件的数据。"
        )
        fallback_caliber = f"执行 SQL：{sql}"
        runtime.stream_writer(
            {
                "type": "summary",
                "text": fallback_text,
                "caliber": fallback_caliber,
                "chart_spec": None,
            }
        )
        return {
            "sql_explanation": fallback_caliber,
            "chart_spec": None,
            "llm_call_count": 1,
        }
