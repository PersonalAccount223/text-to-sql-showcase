import yaml

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, TableInfoState
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate
from app.prompt.prompt_loader import load_prompt
from app.agent.llm import llm
from langchain_core.output_parsers import JsonOutputParser
from app.core.log import logger


async def filter_table(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    step = "填充表名"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        table_infos = state["table_infos"]
        query = state["query"]
        # 从候选表和字段中选择生成 SQL 所需的上下文
        prompt = PromptTemplate(
            template=load_prompt("filter_table_info"),
            input_variables=["query", "table_infos"],
        )
        output_parser = JsonOutputParser()
        chain = prompt | llm | output_parser
        result = await chain.ainvoke(
            {
                "query": query,
                "table_infos": yaml.dump(table_infos, allow_unicode=True, sort_keys=False),
            }
        )
        filtered_table_infos: list[TableInfoState] = []
        for table_info in table_infos:
            table_name = table_info["name"]
            if table_name not in result:
                continue
            selected_columns = [
                column
                for column in table_info["columns"]
                if column["name"] in result[table_name]
            ]
            if selected_columns:
                filtered_table_infos.append({**table_info, "columns": selected_columns})

        selected_schema = {
            table["name"]: [column["name"] for column in table["columns"]]
            for table in filtered_table_infos
        }
        logger.info(f"过滤后的表和字段: {selected_schema}")
        writer({"type": "progress", "step": step, "status": "success"})
        return {"table_infos": filtered_table_infos}
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise
