from app.repositories.mysql.meta.mappers.column_metric_mapper import ColumnMetricMapper
from app.entities.column_metric import ColumnMetric
from app.repositories.mysql.meta.mappers.metric_info_mapper import MetricInfoMapper
from app.entities.metric_info import MetricInfo
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, text
from app.entities.column_info import ColumnInfo
from app.entities.table_info import TableInfo
from app.repositories.mysql.meta.mappers.column_info_mapper import ColumnInfoMapper
from app.repositories.mysql.meta.mappers.table_info_mapper import TableInfoMapper
from app.models.column_info_mysql import ColumnInfoMySQL
from app.models.table_info_mysql import TableInfoMySQL
from app.models.metric_info_mysql import MetricInfoMySQL
from app.models.column_metric_mysql import ColumnMetricMySQL


class MetaMySQLRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def clear_all_data(self):
        """清空所有元数据表"""
        await self.session.execute(delete(ColumnMetricMySQL))
        await self.session.execute(delete(MetricInfoMySQL))
        await self.session.execute(delete(ColumnInfoMySQL))
        await self.session.execute(delete(TableInfoMySQL))

    def save_table_infos(self, table_infos: list[TableInfo]):
        self.session.add_all(
            [TableInfoMapper.to_model(table_info) for table_info in table_infos]
        )

    def save_column_infos(self, column_infos: list[ColumnInfo]):
        self.session.add_all(
            [ColumnInfoMapper.to_model(column_info) for column_info in column_infos]
        )

    def save_metric_infos(self, metric_infos: list[MetricInfo]):
        self.session.add_all(
            [MetricInfoMapper.to_model(metric_info) for metric_info in metric_infos]
        )

    def save_column_metric_infos(self, column_metric_infos: list[ColumnMetric]):
        self.session.add_all(
            [
                ColumnMetricMapper.to_model(column_metric_info)
                for column_metric_info in column_metric_infos
            ]
        )

    async def get_column_info_by_id(self, column_id: str) -> ColumnInfo | None:
        column_info: ColumnInfoMySQL | None = await self.session.get(
            ColumnInfoMySQL, column_id
        )
        if column_info:
            return ColumnInfoMapper.to_entity(column_info)
        else:
            return None

    async def get_table_info_by_id(self, id: str):
        table_info: TableInfoMySQL | None = await self.session.get(TableInfoMySQL, id)
        if table_info:
            return TableInfoMapper.to_entity(table_info)
        else:
            return None

    async def get_key_columns_by_table_id(self, table_id: str):
        """获取指定表的主外键字段"""
        sql = "select * from column_info where table_id = :table_id and role in ('primary_key', 'foreign_key')"
        result = await self.session.execute(text(sql), {"table_id": table_id})
        return [ColumnInfo(**row._mapping) for row in result.fetchall()]
