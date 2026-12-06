from app.core.log import logger
from app.entities.metric_info import MetricInfo
from app.agent.llm import llm
from langchain_core.output_parsers import JsonOutputParser
from app.prompt.prompt_loader import load_prompt
from langchain_core.prompts import PromptTemplate
from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from langgraph.runtime import Runtime

async def recall_metric(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    step = "召回指标信息"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        query = state["query"]
        keywords = state["keywords"]
        embedding_client = runtime.context["embedding_client"]
        metric_qdrant_repository = runtime.context["metric_qdrant_repository"]

        #借助llm扩展关键词
        prompt = PromptTemplate(
            template=load_prompt("extend_keywords_for_metric_recall"),
            input_variables=["query"],
        )
        output_parser = JsonOutputParser()
        chain = prompt | llm | output_parser
        result = await chain.ainvoke({"query": query})
        keywords = set(keywords + result)

        #根据关键词检索指标信息
        metric_info_map:dict[str, MetricInfo] = {}
        for keyword in keywords:
            embedding = await embedding_client.aembed_query(keyword)
            current_metric_infos:list[MetricInfo] = await metric_qdrant_repository.search(embedding)
            for metric_info in current_metric_infos:
                metric_info_map[metric_info.id] = metric_info
        retrieved_metric_infos = list(metric_info_map.values())
        logger.info(f"召回到的指标信息:{list(metric_info_map.keys())}")
        writer({"type": "progress", "step": step, "status": "success"})
        return {"retrieved_metric_infos":retrieved_metric_infos}
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise
    
