from app.entities.column_info import ColumnInfo
from qdrant_client.models import Distance, PointStruct, VectorParams
from qdrant_client import AsyncQdrantClient

from app.conf.app_config import app_config
class ColumnQdrantRepository:
    collection_name = "my_collection"
    def __init__(self, client: AsyncQdrantClient):
        self.client = client

    async def ensure_collection(self):
        # 先删除旧集合（如果存在），避免维度不匹配
        if await self.client.collection_exists("my_collection"):
            await self.client.delete_collection("my_collection")

        await self.client.create_collection(
            collection_name="my_collection",
            vectors_config=VectorParams(size=app_config.qdrant.embedding_size, distance=Distance.COSINE),
        )

    async def upsert(self, ids: list[str], vectors: list[list[float]], payloads: list[dict]):
        # Logic to upsert points into the Qdrant collection
        points:list[PointStruct] = [
            {
                "id": id_,
                "vector": vector,
                "payload": payload,
            }
            for id_, vector, payload in zip(ids, vectors, payloads)
        ]
        await self.client.upsert(
            collection_name="my_collection",
            points=points,
        )
    
    async def search(self, embdding:list[float], score_threshold:float = 0.6, limit:int = 10) -> list[ColumnInfo]:
        result = await self.client.query_points(
            collection_name=self.collection_name,
            query=embdding,
            limit=limit,
            with_payload=True,
            score_threshold=score_threshold
        )
        return [ColumnInfo(**point.payload) for point in result.points if point.payload]