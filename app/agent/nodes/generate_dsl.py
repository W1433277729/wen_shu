import yaml
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.compiler.dsl_compiler import DSLCompileError, SemanticDSLCompiler
from app.agent.context import DataAgentContext
from app.agent.llm import fast_llm
from app.agent.schemas import FeatureFlags, SemanticDSL
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt


async def generate_dsl(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
) -> dict:
    """L2 语义层 NL2DSL：生成 SemanticDSL 并尝试确定性编译，失败则降级 L3。"""
    runtime.stream_writer({"type": "stage", "stage": "语义层NL2DSL编译"})

    raw_flags = runtime.context.get("feature_flags")
    feature_flags = (
        raw_flags
        if isinstance(raw_flags, FeatureFlags)
        else FeatureFlags(**(raw_flags or {}))
    )
    if not feature_flags.enable_nl2dsl:
        runtime.stream_writer(
            {"type": "stage", "stage": "语义路由", "route": "free_sql"}
        )
        return {"route": "free_sql", "dsl": None}

    try:
        query = state["query"]
        table_infos = state.get("table_infos") or []
        metric_infos = state.get("metric_infos") or []
        date_info = state.get("date_info") or {}
        db_info = state.get("db_info") or {}
        clarification_answer = state.get("clarification_answer") or "无"

        prompt_template = PromptTemplate(
            template=load_prompt("generate_dsl"),
            input_variables=[
                "query",
                "table_infos",
                "metric_infos",
                "date_info",
                "db_info",
                "clarification_answer",
            ],
        )
        structured_llm = fast_llm.with_structured_output(SemanticDSL)
        chain = prompt_template | structured_llm
        dsl_obj: SemanticDSL = await chain.ainvoke(
            {
                "query": query,
                "table_infos": yaml.dump(
                    table_infos, allow_unicode=True, sort_keys=False
                ),
                "metric_infos": yaml.dump(
                    metric_infos, allow_unicode=True, sort_keys=False
                ),
                "date_info": yaml.dump(date_info, allow_unicode=True, sort_keys=False),
                "db_info": yaml.dump(db_info, allow_unicode=True, sort_keys=False),
                "clarification_answer": clarification_answer,
            }
        )
        dsl_dict = dsl_obj.model_dump()

        if not dsl_obj.can_compile:
            logger.info("SemanticDSL 标记 can_compile=False，降级 L3 free_sql")
            runtime.stream_writer(
                {"type": "stage", "stage": "语义路由", "route": "free_sql"}
            )
            return {"route": "free_sql", "dsl": dsl_dict, "llm_call_count": 1}

        compiled_sql = SemanticDSLCompiler().compile(dsl_obj)
        logger.info(f"L2 NL2DSL 编译成功: {compiled_sql}")
        runtime.stream_writer(
            {"type": "stage", "stage": "语义路由", "route": "nl2dsl"}
        )
        return {
            "route": "nl2dsl",
            "dsl": dsl_dict,
            "sql": compiled_sql,
            "llm_call_count": 1,
        }
    except DSLCompileError as exc:
        logger.info(f"L2 NL2DSL 编译降级 L3: {exc}")
        runtime.stream_writer(
            {"type": "stage", "stage": "语义路由", "route": "free_sql"}
        )
        return {
            "route": "free_sql",
            "dsl": locals().get("dsl_dict"),
            "llm_call_count": 1,
        }
    except Exception as exc:
        logger.warning(f"NL2DSL 阶段异常，降级 L3 free_sql: {exc}")
        runtime.stream_writer(
            {"type": "stage", "stage": "语义路由", "route": "free_sql"}
        )
        return {"route": "free_sql", "dsl": None, "llm_call_count": 1}
