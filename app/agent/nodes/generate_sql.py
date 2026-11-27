from typing import Any

import yaml
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import sql_llm
from app.agent.schemas import FeatureFlags, UserContext
from app.agent.state import DataAgentState
from app.agent.tools.sql_explore_tools import build_sql_explore_tools
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt

MAX_REACT_STEPS = 4


def _extract_message_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and "text" in block:
                parts.append(str(block["text"]))
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts).strip()
    return str(content).strip()


async def generate_sql(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    """L3 SQL 生成节点：支持单次生成或 max_steps=4 的受控只读 ReAct 探查循环。"""
    runtime.stream_writer({"type": "stage", "stage": "生成SQL"})

    try:
        query = state["query"]
        table_infos = state.get("table_infos") or []
        metric_infos = state.get("metric_infos") or []
        date_info = state.get("date_info") or {}
        db_info = state.get("db_info") or {}
        verified_examples = state.get("verified_examples") or []
        clarification_answer = state.get("clarification_answer") or "无"

        raw_flags = runtime.context.get("feature_flags")
        feature_flags = (
            raw_flags
            if isinstance(raw_flags, FeatureFlags)
            else FeatureFlags(**(raw_flags or {}))
        )
        user_ctx = UserContext(**(state.get("user_context") or {}))

        prompt_template = PromptTemplate(
            template=load_prompt("generate_sql"),
            input_variables=[
                "query",
                "table_infos",
                "metric_infos",
                "verified_examples",
                "clarification_answer",
                "date_info",
                "db_info",
            ],
        )
        rendered_prompt = prompt_template.format(
            query=query,
            table_infos=yaml.dump(table_infos, allow_unicode=True, sort_keys=False),
            metric_infos=yaml.dump(metric_infos, allow_unicode=True, sort_keys=False),
            verified_examples=yaml.dump(
                verified_examples, allow_unicode=True, sort_keys=False
            ),
            clarification_answer=clarification_answer,
            date_info=yaml.dump(date_info, allow_unicode=True, sort_keys=False),
            db_info=yaml.dump(db_info, allow_unicode=True, sort_keys=False),
        )

        if not feature_flags.enable_l3_react:
            response = await sql_llm.ainvoke([HumanMessage(content=rendered_prompt)])
            sql = _extract_message_text(getattr(response, "content", response))
            logger.info(f"生成SQL完成（单次模式）：{sql}")
            return {"sql": sql, "route": "free_sql", "llm_call_count": 1}

        dw_mysql_repo = runtime.context["dw_mysql_repo"]
        tools = build_sql_explore_tools(
            dw_mysql_repo=dw_mysql_repo,
            user_context=user_ctx,
            enable_rls=feature_flags.enable_rls,
        )
        tool_map = {t.name: t for t in tools}
        bound_llm = sql_llm.bind_tools(tools)

        messages: list[Any] = [HumanMessage(content=rendered_prompt)]
        actual_steps = 0
        final_sql = ""

        for _ in range(MAX_REACT_STEPS - 1):
            response = await bound_llm.ainvoke(messages)
            actual_steps += 1
            tool_calls = getattr(response, "tool_calls", None) or []
            if not tool_calls:
                final_sql = _extract_message_text(getattr(response, "content", response))
                break

            messages.append(response)
            for tc in tool_calls:
                tool_name = tc.get("name", "") if isinstance(tc, dict) else getattr(tc, "name", "")
                tool_args = tc.get("args", {}) if isinstance(tc, dict) else getattr(tc, "args", {})
                tool_id = tc.get("id", "") if isinstance(tc, dict) else getattr(tc, "id", "")
                runtime.stream_writer({"type": "stage", "stage": f"L3探查({tool_name})"})

                tool_obj = tool_map.get(tool_name)
                if tool_obj is None:
                    tool_output = f"未知探查工具: {tool_name}"
                else:
                    tool_output = str(await tool_obj.ainvoke(tool_args))

                messages.append(ToolMessage(content=tool_output, tool_call_id=tool_id))

        if not final_sql:
            messages.append(
                HumanMessage(
                    content="已达到探查步骤上限，请停止调用工具并立即输出最终一条完整的 MySQL SELECT SQL 纯文本。"
                )
            )
            final_resp = await sql_llm.ainvoke(messages)
            actual_steps += 1
            final_sql = _extract_message_text(getattr(final_resp, "content", final_resp))

        logger.info(f"生成SQL完成（L3 ReAct, steps={actual_steps}）：{final_sql}")
        return {
            "sql": final_sql,
            "route": "free_sql",
            "llm_call_count": actual_steps,
        }
    except Exception as e:
        logger.error(f"生成SQL失败：{str(e)}")
        raise
