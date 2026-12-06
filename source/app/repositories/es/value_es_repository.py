from dataclasses import asdict
from elasticsearch import AsyncElasticsearch

from app.entities.value_info import ValueInfo


class ValueESRepository:
    """
    Elasticsearch 数据值仓储类
    负责管理存储在 ES 中的列值数据，支持中文分词检索
    """

    index_name = "value_index"
    # 索引映射配置：定义字段类型和分词器
    index_mappings = {
        "dynamic": False,  # 关闭动态映射，仅索引显式定义的字段
        "properties": {
            "id": {"type": "keyword"},  # 主键，精确匹配
            "value": {
                "type": "text",  # 文本字段，支持全文检索
                "analyzer": "ik_max_word",  # 索引时使用 IK 最细粒度分词
                "search_analyzer": "ik_max_word",  # 搜索时使用 IK 最细粒度分词
            },
            "column_id": {"type": "keyword"},  # 列 ID，精确匹配
        },
    }

    def __init__(self, client: AsyncElasticsearch):
        # ES 异步客户端
        self.client = client

    async def ensure_index(self):
        """确保索引存在，不存在则创建"""
        if not await self.client.indices.exists(index=self.index_name):
            await self.client.indices.create(
                index=self.index_name, mappings=self.index_mappings
            )

    async def index(self, value_infos: list[ValueInfo], batch_size=20):
        """分批索引值数据"""
        for i in range(0, len(value_infos), batch_size):
            batch_value_infos = value_infos[i : i + batch_size]
            batch_operations = []
            for value_info in batch_value_infos:
                batch_operations.append(
                    {
                        "index": {
                            "_index": self.index_name,
                            "_id": value_info.id,
                        }
                    }
                )
                batch_operations.append(asdict(value_info))
            await self.client.bulk(operations=batch_operations)
    
    async def search(self, keyword:str,score_threshold:float=0.6,limit:int=20)->list[ValueInfo]:
        resp = await self.client.search(
            index = self.index_name,
            query={
                "match": {
                    "value": keyword
                }               
            },
            size=limit,
            min_score=score_threshold,
        )
        hits = resp["hits"]["hits"]
        return [ValueInfo(**hit["_source"]) for hit in hits]

     
