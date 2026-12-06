from app.entities.column_info import ColumnInfo
from app.agent.context import DataAgentContext
from app.agent.state import (
    ColumnInfoState,
    DataAgentState,
    MetricInfoState,
    TableInfoState,
)
from langgraph.runtime import Runtime
from app.core.log import logger


async def merge_retrieved_info(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
):
    writer = runtime.stream_writer
    step = "合并检索信息"
    writer({"type": "progress", "step": step, "status": "running"})
    try:
        result = await _merge_retrieved_info(state, runtime)
        writer({"type": "progress", "step": step, "status": "success"})
        return result
    except Exception as e:
        logger.error(f"{step}失败:{e}")
        writer({"type": "progress", "step": step, "status": "error"})
        writer({"type": "error", "message": f"{step}失败:{e}"})
        raise


async def _merge_retrieved_info(
    state: DataAgentState, runtime: Runtime[DataAgentContext]
):

    retrieved_column_infos = state["retrieved_column_infos"]
    retrieved_metric_infos = state["retrieved_metric_infos"]
    retrieved_value_infos = state["retrieved_value_infos"]

    meta_mysql_repository = runtime.context["meta_mysql_repository"]

    # 处理表信息
    # 将指标信息的相关字段信息添加到字段信息中
    retrieved_column_infos_map: dict[str, ColumnInfo] = {
        retrieved_column_info.id: retrieved_column_info
        for retrieved_column_info in retrieved_column_infos
    }
    for retrieved_metric_info in retrieved_metric_infos:
        for relevant_column in retrieved_metric_info.relevant_columns:
            if relevant_column not in retrieved_column_infos_map:
                column_info: ColumnInfo = (
                    await meta_mysql_repository.get_column_info_by_id(relevant_column)
                )
                retrieved_column_infos_map[relevant_column] = column_info

    # 将字段取值加入到其所属字段的examples中
    for retrieved_value_info in retrieved_value_infos:
        # 取值检索结果本身包含：具体的取值内容(value)，以及该取值归属的字段ID(column_id)
        value = retrieved_value_info.value
        column_id = retrieved_value_info.column_id
        # 该取值所属的字段可能既不在“字段检索结果”中，也未通过“指标检索结果”被补充进来，
        # 此时需要单独按column_id去元数据库中查询该字段的完整信息，
        # 确保后续能拿到该字段的ColumnInfo对象（内含examples列表）来挂载取值
        if column_id not in retrieved_column_infos_map:
            column_info: ColumnInfo = await meta_mysql_repository.get_column_info_by_id(
                column_id
            )
            retrieved_column_infos_map[column_id] = column_info
        # 避免重复添加同一个取值：只有当value不在该字段现有的examples中时才追加，
        # 这样examples最终是该字段下去重后的取值示例集合
        if value not in retrieved_column_infos_map[column_id].examples:
            retrieved_column_infos_map[column_id].examples.append(value)

    # 按照表对字段信息进行分组，整理成目标格式 -> table_infos:list[TableInfoState]
    table_to_columns_map: dict[str, list[ColumnInfo]] = {}
    for column_info in retrieved_column_infos_map.values():
        table_id = column_info.table_id
        if table_id not in table_to_columns_map:
            table_to_columns_map[table_id] = []
        table_to_columns_map[table_id].append(column_info)

    # 强制为每个表添加主外键字段
    for table_id in table_to_columns_map.keys():
        key_columns = await meta_mysql_repository.get_key_columns_by_table_id(table_id)
        column_ids = [column_info.id for column_info in table_to_columns_map[table_id]]
        for key_column in key_columns:
            if key_column.id not in column_ids:
                table_to_columns_map[table_id].append(key_column)

    # 整理成目标格式 -> table_infos:list[TableInfoState]
    table_infos: list[TableInfoState] = []
    for table_id, column_infos in table_to_columns_map.items():
        table_info = await meta_mysql_repository.get_table_info_by_id(table_id)
        columns = [
            ColumnInfoState(
                name=column_info.name,
                type=column_info.type,
                role=column_info.role,
                description=column_info.description,
                alias=column_info.alias,
                examples=column_info.examples,
            )
            for column_info in column_infos
        ]
        table_info_state = TableInfoState(
            name=table_info.name,
            role=table_info.role,
            description=table_info.description,
            columns=columns,
        )
        table_infos.append(table_info_state)

    # 处理指标信息 -> metric_infos:list[MetricInfoState]
    metric_infos: list[MetricInfoState] = [
        MetricInfoState(
            name=retrieved_metric_info.name,
            description=retrieved_metric_info.description,
            alias=retrieved_metric_info.alias,
            revelant_columns=retrieved_metric_info.relevant_columns,
        )
        for retrieved_metric_info in retrieved_metric_infos
    ]

    logger.info(
        f"合并召回信息: 表信息-{[table_info['name'] for table_info in table_infos]},指标信息-{[metric_info['name'] for metric_info in metric_infos]}"
    )
    return {"table_infos": table_infos, "metric_infos": metric_infos}
