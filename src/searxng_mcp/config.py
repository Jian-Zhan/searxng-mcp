"""Configuration management for SearXNG MCP server.

All configuration is loaded from environment variables.
"""

from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """Configuration for SearXNG MCP server.

    All settings can be configured via environment variables.

    Attributes:
        searxng_base_url: Base URL of the SearXNG instance
        searxng_username: Optional username for HTTP Basic Auth
        searxng_password: Optional password for HTTP Basic Auth
        searxng_timeout: Request timeout in seconds
        max_results_limit: Maximum number of results allowed per query
        log_level: Logging verbosity level
        host: Server host address
        port: Server port
        base_url: Base URL path for the MCP server
    """

    # SearXNG settings
    searxng_base_url: str = Field(
        default="http://127.0.0.1:8888",
        description="Base URL of the SearXNG instance"
    )
    searxng_username: Optional[str] = Field(
        default=None,
        description="Username for HTTP Basic Auth (optional)"
    )
    searxng_password: Optional[str] = Field(
        default=None,
        description="Password for HTTP Basic Auth (optional)"
    )
    searxng_token: Optional[str] = Field(
        default=None,
        description="SearXNG secret token (if configured in engines)"
    )
    searxng_timeout: int = Field(
        default=10,
        gt=0,
        description="Request timeout in seconds"
    )
    max_results_limit: int = Field(
        default=50,
        gt=0,
        le=100,
        description="Maximum number of results allowed per query"
    )

    # Server settings
    host: str = Field(
        default="0.0.0.0",
        description="Server host address"
    )
    port: int = Field(
        default=3000,
        ge=1,
        le=65535,
        description="Server port"
    )
    base_url: str = Field(
        default="/searxng-mcp",
        description="Base URL path for the MCP server"
    )

    # Logging
    log_level: str = Field(
        default="INFO",
        description="Logging verbosity level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base_url starts with / and does not end with /."""
        if not v.startswith("/"):
            v = "/" + v
        if v.endswith("/") and len(v) > 1:
            v = v.rstrip("/")
        return v

    model_config = {
        "env_prefix": "",
        "case_sensitive": False,
        "extra": "ignore",
    }


def get_config() -> Config:
    """Get configuration instance from environment variables."""
    return Config()


# Global config instance
config = get_config()
