from functools import lru_cache
from typing import Optional

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    sqlserver_connection_string: SecretStr = Field(
        ...,
        alias="SQLSERVER_CONNECTION_STRING",
        description="ODBC connection string used by pyodbc to reach SQL Server.",
    )
    sqlserver_connect_timeout: int = Field(
        5,
        alias="SQLSERVER_CONNECT_TIMEOUT",
        ge=1,
        description="Connection timeout for SQL Server in seconds.",
    )
    sqlserver_query_timeout: int = Field(
        10,
        alias="SQLSERVER_QUERY_TIMEOUT",
        ge=1,
        description="Query timeout for SQL Server in seconds.",
    )
    sqlserver_pool_size: int = Field(
        15,
        alias="SQLSERVER_POOL_SIZE",
        ge=1,
        le=100,
        description="Maximum number of active SQL Server connections in the pool.",
    )
    sqlserver_max_overflow: int = Field(
        5,
        alias="SQLSERVER_MAX_OVERFLOW",
        ge=0,
        le=100,
        description="Number of extra SQL Server connections allowed beyond the pool size.",
    )
    cache_ttl_seconds: int = Field(
        300,
        alias="CACHE_TTL_SECONDS",
        ge=0,
        description="TTL for candidate lookup cache in seconds; 0 disables caching.",
    )
    rate_limit_candidate_sync: str = Field(
        "10/minute",
        alias="RATE_LIMIT_CANDIDATE_SYNC",
        description="Rate limit for candidate sync endpoint (e.g., '10/minute', '100/hour').",
    )

    supabase_url: str = Field(..., alias="SUPABASE_URL", description="Supabase project URL.")
    supabase_service_key: SecretStr = Field(
        ...,
        alias="SUPABASE_SERVICE_KEY",
        description="Supabase service role key with insert permissions.",
    )
    supabase_table: str = Field(
        "auto_apply_cand",
        alias="SUPABASE_TABLE",
        description="Supabase table name to receive candidate records.",
    )

    log_level: str = Field("INFO", alias="LOG_LEVEL", description="Application log level.")
    log_json: bool = Field(
        False,
        alias="LOG_JSON",
        description="Emit logs in JSON format when True; otherwise plain text.",
    )

    allowed_origins: Optional[str] = Field(
        None,
        alias="ALLOWED_ORIGINS",
        description="Comma-separated list of CORS origins.",
    )

    model_config = SettingsConfigDict(env_file=(".env",), env_file_encoding="utf-8", extra="ignore")

    @field_validator("supabase_url")
    @classmethod
    def validate_supabase_url(cls, value: str) -> str:
        if not value.lower().startswith(("http://", "https://")):
            raise ValueError("SUPABASE_URL must start with http:// or https://")
        return value.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()

