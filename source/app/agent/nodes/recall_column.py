from app.entities.column_info import ColumnInfo

from app.agent.llm import llm
from langchain_core.output_parsers import JsonOutputParser
from app.prompt.prompt_loader import load_prompt
from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate
from app.core.log import logger


async def recall_column(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    step = "召回字段信息"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        keywords = state["keywords"]
        query = state["query"]
        column_qdrant_repository = runtime.context["column_qdrant_repository"]
        embedding_client = runtime.context["embedding_client"]
        # 借助LLM扩展关键词
        prompt = PromptTemplate(
            template=load_prompt("extend_keywords_for_column_recall"),
            input_variables=["query"],
        )
        output_parser = JsonOutputParser()
        chain = prompt | llm | output_parser
        result = await chain.ainvoke({"query": query})
        keywords = set(keywords + result)

        # 从Qdrant中检索字段信息
        column_info_map:dict[str, ColumnInfo] = {}
        for keyword in keywords:
            embedding = await embedding_client.aembed_query(keyword)
            current_column_infos:list[ColumnInfo] = await column_qdrant_repository.search(embedding)
            for column_info in current_column_infos:
                column_info_map[column_info.id] = column_info
        retrieved_column_infos = list(column_info_map.values())
        logger.info(f"召回到的字段信息:{list(column_info_map.keys())}")
        writer({"type": "progress", "step": step, "status": "success"})
        return {"retrieved_column_infos":retrieved_column_infos}
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise
