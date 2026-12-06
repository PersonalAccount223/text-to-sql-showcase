from app.entities.value_info import ValueInfo
from app.agent.llm import llm
from langchain_core.output_parsers import JsonOutputParser
from app.prompt.prompt_loader import load_prompt
from langchain_core.prompts import PromptTemplate
from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from langgraph.runtime import Runtime
from app.core.log import logger

async def recall_value(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    step = "召回值"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        query = state["query"]
        keywords = state["keywords"]
        value_es_repository = runtime.context["value_es_repository"]

        #借助LLM扩展关键词
        prompt = PromptTemplate(
            template=load_prompt("extend_keywords_for_value_recall"),
            input_variables=["query"],
        )
        output_parser = JsonOutputParser()
        chain = prompt | llm | output_parser
        result = await chain.ainvoke({"query": query})
        keywords = set(keywords + result)

        #根据关键词召回字段取值
        value_info_map:dict[str, ValueInfo] = {}
        for keyword in keywords:
            current_value_infos:list[ValueInfo] = await value_es_repository.search(keyword)
            for current_value_info in current_value_infos:
                value_info_map[current_value_info.id] = current_value_info
        retrieved_value_infos = list(value_info_map.values())
        logger.info(f"召回到的值信息:{list(value_info_map.keys())}")
        writer({"type": "progress", "step": step, "status": "success"})
        return {"retrieved_value_infos":retrieved_value_infos}
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise

