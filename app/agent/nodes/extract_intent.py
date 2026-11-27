from jieba.analyse import extract_tags
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import fast_llm
from app.agent.schemas import QueryKeywords
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt

_ALLOW_POS = (
    "n",
    "nr",
    "ns",
    "nt",
    "nz",
    "v",
    "vn",
    "a",
    "an",
    "eng",
    "i",
    "l",
)


def _merge_unique(primary: list[str], extra: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for item in [*primary, *extra]:
        text = str(item).strip()
        if text and text not in seen:
            seen.add(text)
            merged.append(text)
    return merged


async def extract_intent(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
) -> dict:
    """使用 jieba + fast_llm 单次结构化提取三类检索关键词。"""
    runtime.stream_writer({"type": "stage", "stage": "提取查询意图与关键词"})

    try:
        query = state["query"]
        jieba_tags: list[str] = extract_tags(query, topK=5, allowPOS=_ALLOW_POS)
        jieba_keywords = _merge_unique(jieba_tags, [query])

        prompt_template = PromptTemplate(
            template=load_prompt("extract_intent"),
            input_variables=["query"],
        )
        structured_llm = fast_llm.with_structured_output(QueryKeywords)
        chain = prompt_template | structured_llm
        extracted: QueryKeywords = await chain.ainvoke({"query": query})

        keywords_bundle = {
            "column_keywords": _merge_unique(extracted.column_keywords, jieba_keywords),
            "metric_keywords": _merge_unique(extracted.metric_keywords, jieba_keywords),
            "value_keywords": _merge_unique(extracted.value_keywords, jieba_keywords),
        }

        logger.info(f"意图与关键词提取完成: {keywords_bundle}")
        return {
            "keywords": jieba_keywords,
            "keywords_bundle": keywords_bundle,
            "llm_call_count": 1,
        }
    except Exception as exc:
        logger.error(f"提取查询意图与关键词失败：{exc}")
        raise
