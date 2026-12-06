from typing import Optional

from huggingface_hub import AsyncInferenceClient, InferenceClient
from langchain_huggingface import HuggingFaceEndpointEmbeddings

from app.conf.app_config import EmbeddingConfig, app_config


class EmbeddingClientManager:
    def __init__(self, config: EmbeddingConfig):
        self.client: Optional[HuggingFaceEndpointEmbeddings] = None
        self.config = config

    def _get_url(self):
        return f"http://{self.config.host}:{self.config.port}"

    def init(self):
        client = HuggingFaceEndpointEmbeddings(model=self.config.model)
        client.client = InferenceClient(model=self._get_url())  # 指定 API 端点 URL
        client.async_client = AsyncInferenceClient(model=self._get_url())

        self.client = client


embedding_client_manager = EmbeddingClientManager(app_config.embedding)
