from app.entities.metric_info import MetricInfo
from dataclasses import asdict
from pathlib import Path
import uuid

from langchain_huggingface import HuggingFaceEndpointEmbeddings
from omegaconf import OmegaConf
from app.core.log import logger
from app.conf.meta_config import MetaConfig
from app.entities.column_info import ColumnInfo
from app.entities.column_metric import ColumnMetric
from app.entities.table_info import TableInfo
from app.entities.value_info import ValueInfo
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.dw.dw_mysql_repository import DWMySQLRepository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMySQLRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository

class MetaKnowledgeService:
    """元数据知识服务，负责从配置文件构建和同步表、列元数据信息"""

    def __init__(
        self,
        meta_mysql_repository: MetaMySQLRepository,
        dw_mysql_repository: DWMySQLRepository,
        column_qdrant_repository: ColumnQdrantRepository,
        embedding_client: HuggingFaceEndpointEmbeddings,
        value_es_repository: ValueESRepository,
        metric_qdrant_repository: MetricQdrantRepository,
    ):
        """初始化元数据知识服务

        Args:
            meta_mysql_repository: 元数据MySQL仓储
            dw_mysql_respository: 数仓MySQL仓储
            column_qdrant_repository: 列Qdrant仓储
        """
        self.meta_mysql_repository: MetaMySQLRepository = meta_mysql_repository
        self.dw_mysql_respository: DWMySQLRepository = dw_mysql_repository
        self.column_qdrant_repository: ColumnQdrantRepository = column_qdrant_repository
        self.embedding_client: HuggingFaceEndpointEmbeddings = embedding_client
        self.value_es_repository: ValueESRepository = value_es_repository
        self.metric_qdrant_repository: MetricQdrantRepository = metric_qdrant_repository

    async def _save_tables_to_metadb(self, meta_config: MetaConfig) -> list[ColumnInfo]:
        table_infos: list[TableInfo] = []
        column_infos: list[ColumnInfo] = []

        for table in meta_config.tables:
            # 创建表信息实体
            table_info = TableInfo(
                id=table.name,
                name=table.name,
                role=table.role,
                description=table.description,
            )
            table_infos.append(table_info)

            # 遍历表中的列配置，从数据仓库查询列的类型和示例值
            for column in table.columns:
                # 从数据仓库查询列的数据类型
                column_types = await self.dw_mysql_respository.get_column_types(
                    table.name, column.name
                )
                # 从数据仓库查询列的示例值
                column_values = await self.dw_mysql_respository.get_column_values(
                    table.name, column.name
                )
                # 创建列信息实体
                column_info = ColumnInfo(
                    id=f"{table.name}.{column.name}",
                    name=column.name,
                    type=column_types[column.name],
                    role=column.role,
                    examples=column_values,
                    description=column.description,
                    alias=column.alias,
                    table_id=table.name,
                )
                column_infos.append(column_info)

        # 在事务中批量保存表和列的元数据信息
        async with self.meta_mysql_repository.session.begin():
            self.meta_mysql_repository.save_table_infos(table_infos)
            self.meta_mysql_repository.save_column_infos(column_infos)

        return column_infos

    async def _save_columns_to_qdrant(self, column_infos: list[ColumnInfo]):
        await self.column_qdrant_repository.ensure_collection()
        points: list[dict] = []
        for column_info in column_infos:
            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": column_info.name,
                    "payload": asdict(column_info),
                }
            )

            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": column_info.description,
                    "payload": asdict(column_info),
                }
            )

            for alia in column_info.alias:
                points.append(
                    {
                        "id": uuid.uuid4(),
                        "embedding_text": alia,
                        "payload": asdict(column_info),
                    }
                )

        # 生成向量嵌入
        embedding_texts = [point["embedding_text"] for point in points]
        embedding_batch_size = 30  # 每批次处理的文本数量
        embeddings = []
        for i in range(0, len(embedding_texts), embedding_batch_size):
            batch_texts = embedding_texts[i : i + embedding_batch_size]
            batch_embeddings = await self.embedding_client.aembed_documents(batch_texts)
            embeddings.extend(batch_embeddings)
        ids = [point["id"] for point in points]
        payloads = [point["payload"] for point in points]
        await self.column_qdrant_repository.upsert(ids, embeddings, payloads)

    async def _save_values_to_es(self, meta_config: MetaConfig):
        await self.value_es_repository.ensure_index()
        value_infos: list[ValueInfo] = []
        for table in meta_config.tables:
            for column in table.columns:
                if column.sync:
                    current_column_values = (
                        await self.dw_mysql_respository.get_column_values(
                            table.name, column.name, limit=100000
                        )
                    )
                    current_values_infos = [
                        ValueInfo(
                            id=f"{table.name}.{column.name}.{current_column_value}",
                            value=current_column_value,
                            column_id=f"{table.name}.{column.name}",
                        )
                        for current_column_value in current_column_values
                    ]
                    value_infos.extend(current_values_infos)

        await self.value_es_repository.index(value_infos)

    async def _save_metrics_to_metadb(self, meta_config: MetaConfig)-> list[MetricInfo]:         
        metric_infos:list[MetricInfo] = []
        column_metrics:list[ColumnMetric] = []

        for metric in meta_config.metrics:
            metric_info = MetricInfo(
                id=metric.name,
                name=metric.name,
                description=metric.description,
                relevant_columns=metric.relevant_columns,
                alias=metric.alias,
            )
            metric_infos.append(metric_info)
            for column in metric.relevant_columns:
                column_metric = ColumnMetric(
                    metric_id=metric.name,
                    column_id=column,
                )
                column_metrics.append(column_metric)
        async with self.meta_mysql_repository.session.begin():
            self.meta_mysql_repository.save_metric_infos(metric_infos)
            self.meta_mysql_repository.save_column_metric_infos(column_metrics)
        
        return metric_infos

                
    async def _save_metrics_to_qdrant(self, metric_infos: list[MetricInfo]) :
        await self.metric_qdrant_repository.ensure_collection()
        points: list[dict] = []
        for metric_info in metric_infos:
            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": metric_info.name,
                    "payload": asdict(metric_info),
                }
            )

            points.append(
                {
                    "id": uuid.uuid4(),
                    "embedding_text": metric_info.description,
                    "payload": asdict(metric_info),
                }
            )

            for alia in metric_info.alias:
                points.append(
                    {
                        "id": uuid.uuid4(),
                        "embedding_text": alia,
                        "payload": asdict(metric_info),
                    }
                )

        # 生成向量嵌入
        embedding_texts = [point["embedding_text"] for point in points]
        embedding_batch_size = 30  # 每批次处理的文本数量
        embeddings = []
        for i in range(0, len(embedding_texts), embedding_batch_size):
            batch_texts = embedding_texts[i : i + embedding_batch_size]
            batch_embeddings = await self.embedding_client.aembed_documents(batch_texts)
            embeddings.extend(batch_embeddings)
        ids = [point["id"] for point in points]
        payloads = [point["payload"] for point in points]
        await self.metric_qdrant_repository.upsert(ids, embeddings, payloads)

    async def build(self, config_path: Path):
        """从配置文件构建元数据知识库

        Args:
            config_path: 配置文件路径
        """
        # 清空旧数据，避免主键冲突
        async with self.meta_mysql_repository.session.begin():
            await self.meta_mysql_repository.clear_all_data()
            logger.info("已清空旧的元数据")

        # 加载配置文件并与结构化Schema合并
        context = OmegaConf.load(config_path)
        schema = OmegaConf.structured(MetaConfig)
        meta_config: MetaConfig = OmegaConf.to_object(OmegaConf.merge(schema, context))
        # 遍历配置中的表信息，构建元数据并同步到数据库
        if meta_config.tables:
            # 2.1 保存表和列的元数据信息到meta数据库中
            column_infos = await self._save_tables_to_metadb(meta_config)
            logger.info("保存表和列的元数据信息到meta数据库中")

            # 2.2对字段信息建立向量索引
            await self._save_columns_to_qdrant(column_infos)
            logger.info("对字段信息建立向量索引")   

            # 2.3 对指定的维度字段取值建立全文索引
            await self._save_values_to_es(meta_config)
            logger.info("对指定的维度字段取值建立全文索引")

        # 3. 根据配置文件同步指定的指标信息
        if meta_config.metrics:
            # 3.1 保存指标信息到meta数据库中
            metric_infos = await self._save_metrics_to_metadb(meta_config)
            logger.info("保存指标信息到meta数据库中")

            #3.2 对指标信息建立向量索引
            await self._save_metrics_to_qdrant(metric_infos)
            logger.info("对指标信息建立向量索引")