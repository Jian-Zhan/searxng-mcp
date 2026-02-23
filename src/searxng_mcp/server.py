"""SearXNG MCP Server with Streamable HTTP transport."""

import logging
from typing import Optional

from fastmcp import FastMCP

from .config import Config, get_config
from .models import SearchResults
from .searxng_client import (
    SearXNGClient,
    SearXNGClientError,
    SearXNGConnectionError,
    SearXNGTimeoutError,
    SearXNGResponseError,
)


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


logger = logging.getLogger(__name__)


mcp = FastMCP(name="SearXNG Search")
_config: Optional[Config] = None


def create_server(config: Optional[Config] = None) -> FastMCP:
    global _config
    if config is None:
        config = get_config()
    _config = config
    return mcp


@mcp.tool()
async def web_search(
    query: str,
    max_results: int = 10,
    categories: Optional[list[str]] = None,
    language: Optional[str] = None,
    time_range: Optional[str] = None,
) -> str:
    """Search the web using SearXNG, a privacy-focused metasearch engine.

    Returns relevant search results including titles, URLs, and content snippets.
    Supports filtering by language, categories, and time range.

    Args:
        query: The search query to execute
        max_results: Maximum number of results to return (default: 10, max: 50)
        categories: SearXNG categories to search (e.g., general, news, images, videos, files, science)
        language: ISO 639-1 language code (e.g., 'en', 'de', 'fr', 'zh')
        time_range: Filter results by time range (day, week, month, year)

    Returns:
        Formatted search results as text
    """
    config = _config or get_config()

    if max_results < 1:
        max_results = 1
    if max_results > config.max_results_limit:
        max_results = config.max_results_limit

    logger.info(f"Processing web search: query='{query}', max_results={max_results}")

    client = SearXNGClient(config)

    try:
        results = await client.search(
            query=query,
            max_results=max_results,
            categories=categories,
            language=language,
            time_range=time_range,
        )
        return _format_search_results(results)

    except SearXNGConnectionError as e:
        error_msg = (
            f"Failed to connect to SearXNG: {e}\n\n"
            f"Please ensure SearXNG is running at {config.searxng_base_url}"
        )
        logger.error(error_msg)
        return error_msg

    except SearXNGTimeoutError as e:
        error_msg = f"Search request timed out: {e}"
        logger.error(error_msg)
        return error_msg

    except SearXNGResponseError as e:
        error_msg = f"Invalid response from SearXNG: {e}"
        logger.error(error_msg)
        return error_msg

    except SearXNGClientError as e:
        error_msg = f"SearXNG client error: {e}"
        logger.error(error_msg)
        return error_msg

    except Exception as e:
        error_msg = f"Unexpected error during search: {e}"
        logger.exception(error_msg)
        return error_msg

    finally:
        await client.close()


def _format_search_results(results: SearchResults) -> str:
    if not results.results:
        return f"No results found for query: {results.query}"

    lines = [
        f"Search results for: {results.query}",
        f"Found {results.number_of_results} results\n",
    ]

    for i, result in enumerate(results.results, 1):
        lines.append(f"{i}. {result.title}")
        lines.append(f"   URL: {result.url}")

        if result.content:
            content = result.content[:300]
            if len(result.content) > 300:
                content += "..."
            lines.append(f"   {content}")

        if result.publishedDate:
            lines.append(f"   Published: {result.publishedDate}")

        if result.engines:
            lines.append(f"   Sources: {', '.join(result.engines)}")

        lines.append("")

    return "\n".join(lines)


def run_server(config: Optional[Config] = None) -> None:
    if config is None:
        config = get_config()

    create_server(config)
    setup_logging(config.log_level)

    logger.info("Starting SearXNG MCP Server")
    logger.info(f"SearXNG URL: {config.searxng_base_url}")
    logger.info(f"Server: {config.host}:{config.port}")
    logger.info(f"Base URL: {config.base_url}")
    logger.info(f"Max results limit: {config.max_results_limit}")

    mcp.run(
        transport="streamable-http",
        host=config.host,
        port=config.port,
        path=config.base_url,
    )
