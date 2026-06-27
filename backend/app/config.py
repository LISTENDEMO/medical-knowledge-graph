from functools import lru_cache

from pydantic import Field
from pydantic import AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    neo4j_uri: str = Field(default="neo4j://127.0.0.1:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(default="neo4j123456", alias="NEO4J_PASSWORD")
    neo4j_database: str = Field(default="neo4j", alias="NEO4J_DATABASE")
    sqlite_path: str = Field(default="data/chat_history.sqlite", alias="SQLITE_PATH")

    llm_base_url: str = Field(
        default="",
        validation_alias=AliasChoices("CHAT_BASE_URL", "LLM_BASE_URL", "OPENAI_BASE_URL", "API_BASE_URL"),
    )
    llm_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("CHAT_API_KEY", "LLM_API_KEY", "OPENAI_API_KEY", "API_KEY"),
    )
    llm_model: str = Field(
        default="gpt-4o-mini",
        validation_alias=AliasChoices("CHAT_MODEL", "LLM_MODEL", "OPENAI_MODEL", "MODEL"),
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
