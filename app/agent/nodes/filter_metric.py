import yaml
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langgraph.runtime import Runtime

from app.agent.context import DataAgentContext
from app.agent.llm import llm
from app.agent.state import DataAgentState
from app.core.log import logger
from app.prompt.prompt_loader import load_prompt

"""
1. 使用大模型对指标进行过滤,产生的是包含需要的指标名的列表：
    [指标名1， 指标名2]
2. 对metric_infos中的指标信息进行过滤
3. 返回过滤后的metric_infos 
"""
async def filter_metric(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 自定义数据输出
    runtime.stream_writer({"stage": "过滤指标"})

    try:
        metric_infos = state["metric_infos"]
        query = state["query"]

        # 1. 使用大模型对指标进行过滤,产生的是包含需要的指标名的列表：
        #     [指标名1， 指标名2]
        prompt_template = PromptTemplate(
            template=load_prompt("filter_metric_info"),
            input_variables=["query","metric_infos"]
        )
        output_parser = JsonOutputParser()
        chain = prompt_template | llm | output_parser
        result: list[str] = await chain.ainvoke({
            "query": query,
            "metric_infos": yaml.dump(metric_infos, allow_unicode=True, sort_keys=False)
        }) # [指标名1， 指标名2]

        # 2. 对metric_infos中的指标信息进行过滤
        for metric_info in metric_infos[:]:
            metric_name = metric_info["name"]
            if metric_name not in result:
                metric_infos.remove(metric_info)  # 过滤指标信息

        logger.info(f"过滤指标完成：{metric_infos}")
        # 3. 返回过滤后的table_infos
        return {"metric_infos": metric_infos}
    except Exception as e:
        logger.error(f"过滤指标失败：{str(e)}")
        raise