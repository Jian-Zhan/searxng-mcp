"""Entry point for SearXNG MCP Server."""

from .config import get_config
from .server import run_server, setup_logging


def main() -> None:
    """Main entry point for the SearXNG MCP server."""
    config = get_config()
    setup_logging(config.log_level)
    run_server(config)


if __name__ == "__main__":
    main()
