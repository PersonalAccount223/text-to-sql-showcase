import jieba.analyse

from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from langgraph.runtime import Runtime
from app.core.log import logger


async def extract_keywords(state: DataAgentState, runtime: Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    writer({"type": "progress", "step": "抽取关键词", "status": "running"})
    try:
        query = state["query"]
        # 对查询进行分词，只提取指定词性的词
        allow_pos = (
            "n",  # 普通名词
            "nr",  # 人名
            "ns",  # 地名
            "nt",  # 机构名
            "nz",  # 其他专有名词
            "v",  # 动词
            "vn",  # 名动词
            "a",  # 形容词
            "an",  # 名形词
            "eng",  # 英文
            "i",  # 成语
            "l",  # 常用固定短语
        )

        keywords = jieba.analyse.extract_tags(query, allowPOS=allow_pos)
        keywords = list(set(keywords + [query]))
        writer({"type": "progress", "step": "抽取关键词", "status": "success"})
        logger.info(f"抽取到的keywords:{keywords}")

        return {"keywords": keywords}
    except Exception as e:
        logger.error(f"抽取关键词失败:{e}")
        writer({"type": "progress", "step": "抽取关键词", "status": "error"})
        writer({"type": "error", "message": f"抽取关键词失败:{e}"})
        raise
