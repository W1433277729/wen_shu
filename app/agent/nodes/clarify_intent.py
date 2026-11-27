from langgraph.runtime import Runtime
from langgraph.types import interrupt

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from app.core.log import logger


async def clarify_intent(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
) -> dict:
    """独立的人机澄清中断节点：恢复后直接返回用户选择，不重跑上游 LLM。"""
    runtime.stream_writer({"type": "stage", "stage": "等待意图澄清"})

    question = state.get("clarification_question") or "请进一步确认您的查询口径"
    options = list(state.get("clarification_options") or [])
    logger.info(f"触发歧义澄清中断: question={question}, options={options}")

    user_choice = interrupt(
        {
            "type": "clarification",
            "question": question,
            "options": options,
        }
    )

    answer_text = str(user_choice).strip() if user_choice is not None else ""
    logger.info(f"澄清恢复，用户选择: {answer_text}")
    return {
        "clarification_answer": answer_text,
        "is_ambiguous": False,
    }
