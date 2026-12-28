import hashlib
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RAG_", env_file=".env", extra="ignore"
    )

    database: SecretStr = SecretStr("sqlite:///.local/rag.db")
    embedder: Literal["hash", "ollama", "openai"] = "hash"
    generator: Literal["extract", "ollama", "openai"] = "extract"
    reranker: Literal["lexical", "cross_encoder", "off"] = "lexical"
    embed_model: str = "bge-m3"
    chat_model: str = "qwen3:4b"
    embed_url: str = "http://127.0.0.1:11434"
    chat_url: str = "http://127.0.0.1:11434"
    embed_key: SecretStr = SecretStr("")
    chat_key: SecretStr = SecretStr("")
    cross_model: str = "BAAI/bge-reranker-v2-m3"
    cross_device: str = "cpu"
    dimensions: int = Field(384, ge=32, le=2000)
    top_candidates: int = Field(36, ge=5, le=150)
    rerank_n: int = Field(18, ge=1, le=80)
    chunk_chars: int = Field(1150, ge=160, le=4000)
    overlap: int = Field(130, ge=0, le=800)
    context_chars: int = Field(9000, ge=500, le=40000)
    min_cosine: float = Field(0.22, ge=-1, le=1)
    min_coverage: float = Field(0.4, ge=0, le=1)
    timeout: float = Field(45, gt=0, le=300)
    inline_worker: bool = True
    pg_read_role: bool = False
    docs: bool = True
    cache_seconds: int = Field(0, ge=0, le=3600)
    mmr_weight: float = Field(1.0, ge=0.01, le=1.0)
    lease_seconds: int = Field(180, ge=15, le=3600)
    attempts: int = Field(3, ge=1, le=8)
    max_requests: int = Field(120, ge=1, le=1000000)
    log_level: Literal["INFO", "WARNING", "ERROR", "DEBUG"] = "INFO"
    vlm_backend: Literal["local", "gemini"] = "gemini"
    vlm_model: str = ""
    gemini_api_key: SecretStr = SecretStr("")
    gemini_api_keys: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def check(self):
        if self.overlap * 2 >= self.chunk_chars:
            raise ValueError("overlap must be less than half a chunk")
        if self.rerank_n > self.top_candidates or self.chunk_chars > self.context_chars:
            raise ValueError("invalid retrieval or context budget")
        if self.lease_seconds <= self.timeout:
            raise ValueError("lease_seconds must exceed the HTTP timeout")
        for endpoint in (self.embed_url, self.chat_url):
            url = urlparse(endpoint)
            if (
                url.scheme not in ("http", "https")
                or not url.hostname
                or url.username
                or url.password
                or url.query
                or url.fragment
            ):
                raise ValueError(
                    "Provider URLs must contain a trusted HTTP(S) origin and optional path"
                )
            if url.scheme == "http" and url.hostname not in (
                "localhost",
                "127.0.0.1",
                "::1",
                "ollama",
                "host.docker.internal",
            ):
                raise ValueError("Use HTTPS outside local development")
        return self

    @property
    def profile(self) -> str:
        name = "ngram-v1" if self.embedder == "hash" else self.embed_model
        rls = self.pg_read_role and self.database.get_secret_value().startswith(
            "postgres"
        )
        return hashlib.sha256(
            f"{self.embedder}:{name}:{self.dimensions}:{rls}".encode()
        ).hexdigest()
