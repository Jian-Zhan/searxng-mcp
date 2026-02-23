"""SearXNG HTTP client for performing web searches."""

import logging
from typing import Any, Optional

import httpx

from .config import Config
from .models import SearchResult, SearchResults

logger = logging.getLogger(__name__)


class SearXNGClientError(Exception):
    """Base exception for SearXNG client errors."""
    pass


class SearXNGConnectionError(SearXNGClientError):
    """Raised when connection to SearXNG fails."""
    pass


class SearXNGTimeoutError(SearXNGClientError):
    """Raised when request to SearXNG times out."""
    pass


class SearXNGResponseError(SearXNGClientError):
    """Raised when SearXNG returns an invalid response."""
    pass


class SearXNGClient:
    """Async HTTP client for SearXNG search API.

    Provides methods to perform web searches against a SearXNG instance
    and parse the results into structured data.
    """

    def __init__(self, config: Config):
        """Initialize the SearXNG client.

        Args:
            config: Configuration object with SearXNG settings
        """
        self.config = config
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None:
            headers = {
                "User-Agent": "SearXNG-MCP/0.1.0",
                "Accept": "application/json",
            }
            
            auth = None
            if self.config.searxng_username and self.config.searxng_password:
                auth = (self.config.searxng_username, self.config.searxng_password)
                logger.debug("Using HTTP Basic Auth for SearXNG")
            
            self._client = httpx.AsyncClient(
                timeout=self.config.searxng_timeout,
                follow_redirects=True,
                auth=auth,
                headers=headers,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client connection."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def search(
        self,
        query: str,
        max_results: int = 10,
        categories: Optional[list[str]] = None,
        language: Optional[str] = None,
        time_range: Optional[str] = None,
    ) -> SearchResults:
        """Perform a web search using SearXNG.

        Args:
            query: The search query string
            max_results: Maximum number of results to return
            categories: Optional list of SearXNG categories to search
            language: Optional ISO 639-1 language code
            time_range: Optional time range filter (day, week, month, year)

        Returns:
            SearchResults object containing the search results

        Raises:
            SearXNGConnectionError: If connection to SearXNG fails
            SearXNGTimeoutError: If the request times out
            SearXNGResponseError: If SearXNG returns an invalid response
        """
        client = await self._get_client()

        # Build request parameters
        params: dict[str, Any] = {
            "q": query,
            "format": "json",
        }

        if categories:
            params["categories"] = ",".join(categories)

        if language:
            params["language"] = language

        if time_range:
            params["time_range"] = time_range

        url = f"{self.config.searxng_base_url.rstrip('/')}/search"

        # Add SearXNG token if configured
        if self.config.searxng_token:
            params["token"] = self.config.searxng_token

        logger.info(f"Searching SearXNG: {url}")
        logger.debug(f"Params: {params}")
        logger.debug(f"Auth configured: {bool(self.config.searxng_username)}")

        try:
            response = await client.get(url, params=params)
            response.raise_for_status()

        except httpx.ConnectError as e:
            raise SearXNGConnectionError(
                f"Failed to connect to SearXNG at {self.config.searxng_base_url}"
            ) from e

        except httpx.TimeoutException as e:
            raise SearXNGTimeoutError(
                f"Request to SearXNG timed out after {self.config.searxng_timeout}s"
            ) from e

        except httpx.HTTPStatusError as e:
            raise SearXNGResponseError(
                f"SearXNG returned HTTP {e.response.status_code}: {e.response.text}"
            ) from e

        try:
            data = response.json()
        except Exception as e:
            raise SearXNGResponseError(f"Failed to parse SearXNG response: {e}") from e

        # Parse results
        results: list[SearchResult] = []

        raw_results = data.get("results", [])
        for item in raw_results[:max_results]:
            result = SearchResult(
                title=item.get("title", ""),
                url=item.get("url", ""),
                content=item.get("content", ""),
                publishedDate=item.get("publishedDate"),
                engines=item.get("engines", []),
            )
            results.append(result)

        return SearchResults(
            query=query,
            results=results,
            number_of_results=data.get("number_of_results", len(results)),
        )
