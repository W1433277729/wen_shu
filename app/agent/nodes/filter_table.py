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
1. 使用大模型对表和字段信息进行过滤,产生的是包含需要的字段名和表名的一个集合：
    {表名1:[字段名， 字段名2]，表名2:[字段名3， 字段名4]}
2. 对table_infos中的表信息和字段信息进行过滤
3. 返回过滤后的table_infos
"""
async def filter_table(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    # 自定义数据输出
    runtime.stream_writer({"stage": "过滤表和字段"})

    try:
        table_infos = state["table_infos"]
        query = state["query"]

        # 1. 使用大模型对表和字段信息进行过滤,产生的是包含需要的字段名和表名的一个集合：
        #     {表名1:[字段名， 字段名2]，表名2:[字段名3， 字段名4]}
        prompt_template = PromptTemplate(
            template=load_prompt("filter_table_info"),
            input_variables=["query","table_infos"]
        )
        output_parser = JsonOutputParser()
        chain = prompt_template | llm | output_parser
        result: dict[str, list[str]] = await chain.ainvoke({
            "query": query,
            "table_infos": yaml.dump(table_infos, allow_unicode=True, sort_keys=False)
        }) # {表名1:[字段名， 字段名2]，表名2:[字段名3， 字段名4]}

        # 2. 对table_infos中的表信息和字段信息进行过滤
        # 问题：在遍历数组过程删除数组元素，会漏掉被删除元素的下一个元素
        # 解决：遍历浅拷贝的数组
        for table_info in table_infos[:]:
            table_name = table_info["name"]
            if table_name not in result:
                table_infos.remove(table_info)  # 过滤表信息
            else:
                columns = table_info["columns"]
                for column in columns[:]:
                    column_name = column["name"]
                    if column_name not in result[table_name]:
                        columns.remove(column)  # 过滤字段信息

        logger.info(f"过滤表和字段信息完成：{table_infos}")
        # 3. 返回过滤后的table_infos
        return {"table_infos": table_infos}
    except Exception as e:
        logger.error(f"过滤表和字段失败：{str(e)}")
        raise