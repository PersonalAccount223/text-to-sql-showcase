from app.repositories.qdrant.metric_qdrant_repository import MetricQdrantRepository
import argparse
import asyncio
from pathlib import Path
from app.clients.qdrant_client_manager import qdrant_client_manager
from app.clients.embedding_client_manager import embedding_client_manager
from app.core.log import logger
from app.repositories.es.value_es_repository import ValueESRepository
from app.repositories.mysql.meta.meta_mysql_repository import MetaMySQLRepository
from app.repositories.mysql.dw.dw_mysql_repository import DWMySQLRepository
from app.repositories.qdrant.column_qdrant_repository import ColumnQdrantRepository
from app.services.meta_knowledge_service import MetaKnowledgeService
from app.clients.mysql_client_manager import meta_mysql_client_manager
from app.clients.mysql_client_manager import dw_mysql_client_manager
from app.clients.es_client_manager import es_client_manager


async def build(config_path: str = None):
    """构建元数据知识库的主函数

    Args:
        config_path: 配置文件路径
    """
    logger.info("Starting to build meta knowledge...")

    # 初始化元数据库和数据仓库的MySQL客户端管理器
    meta_mysql_client_manager.init()
    dw_mysql_client_manager.init()
    await qdrant_client_manager.init()
    embedding_client_manager.init()
    es_client_manager.init()

    # 创建数据库会话上下文，自动管理连接的开启和关闭
    async with meta_mysql_client_manager.session_factory() as meta_session, dw_mysql_client_manager.session_factory() as dw_session:
        # 创建元数据和数据仓库的Repository实例
        meta_mysql_repository = MetaMySQLRepository(meta_session)
        dw_mysql_repository = DWMySQLRepository(dw_session)
        column_qdrant_repository = ColumnQdrantRepository(qdrant_client_manager.client)
        value_es_repository = ValueESRepository(es_client_manager.client)
        metric_qdrant_repository = MetricQdrantRepository(qdrant_client_manager.client)

        # 创建元数据知识服务实例并执行构建
        meta_knowledge_service = MetaKnowledgeService(
            meta_mysql_repository=meta_mysql_repository,
            dw_mysql_repository=dw_mysql_repository,
            column_qdrant_repository=column_qdrant_repository,
            embedding_client=embedding_client_manager.client,
            value_es_repository=value_es_repository,
            metric_qdrant_repository=metric_qdrant_repository,
        )
        await meta_knowledge_service.build(Path(config_path))

    # 关闭数据库客户端连接
    await meta_mysql_client_manager.close()
    await dw_mysql_client_manager.close()
    await qdrant_client_manager.close()
    # embedding_client_manager 不需要关闭（基于 HTTP）
    await es_client_manager.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="构建问数元数据与检索索引")
    parser.add_argument("-c", "--conf", required=True, help="元数据 YAML 配置路径")
    args = parser.parse_args()
    asyncio.run(build(Path(args.conf)))
