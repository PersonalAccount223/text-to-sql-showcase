import yaml

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from langgraph.runtime import Runtime
from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState, TableInfoState
from langgraph.runtime import Runtime
from langchain_core.prompts import PromptTemplate
from app.prompt.prompt_loader import load_prompt
from app.agent.llm import llm
from langchain_core.output_parsers import JsonOutputParser
from app.core.log import logger

async def filter_metric(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    step = "过滤指标"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        metric_infos = state["metric_infos"]
        query = state["query"]

        # 借助LLM扩展关键词
        prompt = PromptTemplate(
            template=load_prompt("filter_metric_info"),
            input_variables=["query", "metric_infos"],
        )
        output_parser = JsonOutputParser()
        chain = prompt | llm | output_parser
        result = await chain.ainvoke(
            {
                "query": query,
                "metric_infos": yaml.dump(metric_infos, allow_unicode=True, sort_keys=False),
            }
        )
        metric_infos = [
            metric_info
            for metric_info in metric_infos
            if metric_info["name"] in result
        ]
        logger.info(
            f"过滤后的指标: {[metric_info['name'] for metric_info in metric_infos]}"
        )
        writer({"type": "progress", "step": step, "status": "success"})
        return {"metric_infos": metric_infos}
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise
