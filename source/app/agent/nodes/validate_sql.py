from app.agent.context import DataAgentContext
from app.agent.state import DataAgentState
from langgraph.runtime import Runtime
from app.core.log import logger

async def validate_sql(state:DataAgentState,runtime:Runtime[DataAgentContext]):
    writer = runtime.stream_writer
    step = "校验SQL"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        sql = state["sql"]
        dw_mysql_repository = runtime.context["dw_mysql_repository"]
        try:
            await dw_mysql_repository.validate_sql(sql)
            logger.info("SQL语法正确")
            writer({"type": "progress", "step": step, "status": "success"})
            return {"error": None}
        except Exception as e:
            logger.info(f"SQL校验失败: {str(e)}")
            writer({"type": "progress", "step": step, "status": "success"})
            return {"error": f"SQL校验失败: {str(e)}"}
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise
