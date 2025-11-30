import os
import time
import logging
import requests
from dotenv import load_dotenv
from fastmcp import FastMCP
from requests.exceptions import (
    RequestException,
    Timeout,
    ConnectionError,
    HTTPError
)

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
SERPAPI_ENDPOINT = "https://serpapi.com/search.json"

mcp = FastMCP(
    name="SerpApiSearchServer",
    version="1.0.0"
)

# Retry configuration
MAX_RETRIES = 5
INITIAL_DELAY = 1  # seconds
EXPONENTIAL_BASE = 2  # multiplier for exponential backoff
MAX_DELAY = 60  # maximum delay between retries (seconds)
TIMEOUT = 10  # request timeout in seconds

# HTTP status codes that should trigger retry
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def _should_retry(exception: Exception, status_code: int = None) -> bool:
    """
    Determine if an exception should trigger a retry.
    
    Args:
        exception: The exception that occurred
        status_code: HTTP status code (if available)
    
    Returns:
        True if retry should be attempted, False otherwise
    """
    # Retry on network errors
    if isinstance(exception, (ConnectionError, Timeout)):
        return True
    
    # Retry on specific HTTP status codes
    if status_code and status_code in RETRYABLE_STATUS_CODES:
        return True
    
    # Retry on HTTP errors (5xx server errors)
    if isinstance(exception, HTTPError):
        if status_code and status_code >= 500:
            return True
        if status_code == 429:  # Rate limit
            return True
    
    return False


def _calculate_delay(attempt: int) -> float:
    """
    Calculate exponential backoff delay.
    
    Args:
        attempt: Current attempt number (0-indexed)
    
    Returns:
        Delay in seconds
    """
    delay = INITIAL_DELAY * (EXPONENTIAL_BASE ** attempt)
    return min(delay, MAX_DELAY)


def _make_api_request(url: str, params: dict, headers: dict, attempt: int = 0) -> requests.Response:
    """
    Make API request with retry logic.
    
    Args:
        url: API endpoint URL
        params: Request parameters
        headers: Request headers
        attempt: Current attempt number (0-indexed)
    
    Returns:
        Response object
    
    Raises:
        RequestException: If all retries are exhausted
    """
    try:
        logger.info(f"SerpAPI Bing request (attempt {attempt + 1}/{MAX_RETRIES + 1}): {params.get('q', 'unknown')}")
        response = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
        
        # Check for retryable HTTP errors
        if response.status_code in RETRYABLE_STATUS_CODES:
            if attempt < MAX_RETRIES:
                delay = _calculate_delay(attempt)
                logger.warning(
                    f"Received status {response.status_code}, retrying in {delay:.2f}s "
                    f"(attempt {attempt + 1}/{MAX_RETRIES + 1})"
                )
                time.sleep(delay)
                return _make_api_request(url, params, headers, attempt + 1)
            else:
                response.raise_for_status()
        
        response.raise_for_status()
        return response
        
    except Timeout as e:
        if attempt < MAX_RETRIES and _should_retry(e):
            delay = _calculate_delay(attempt)
            logger.warning(
                f"Request timeout, retrying in {delay:.2f}s "
                f"(attempt {attempt + 1}/{MAX_RETRIES + 1})"
            )
            time.sleep(delay)
            return _make_api_request(url, params, headers, attempt + 1)
        raise
        
    except ConnectionError as e:
        if attempt < MAX_RETRIES and _should_retry(e):
            delay = _calculate_delay(attempt)
            logger.warning(
                f"Connection error, retrying in {delay:.2f}s "
                f"(attempt {attempt + 1}/{MAX_RETRIES + 1})"
            )
            time.sleep(delay)
            return _make_api_request(url, params, headers, attempt + 1)
        raise
        
    except HTTPError as e:
        status_code = e.response.status_code if e.response else None
        if attempt < MAX_RETRIES and _should_retry(e, status_code):
            delay = _calculate_delay(attempt)
            logger.warning(
                f"HTTP error {status_code}, retrying in {delay:.2f}s "
                f"(attempt {attempt + 1}/{MAX_RETRIES + 1})"
            )
            time.sleep(delay)
            return _make_api_request(url, params, headers, attempt + 1)
        raise


@mcp.tool()
def serpapi_bing_search(
    query: str,
    cc: str = "US",
    mkt: str = "en-US",
    num: int = 5
) -> list[dict]:
    """
    Performs a Bing Search using SerpAPI with automatic retry logic.
    
    This function implements exponential backoff retry for:
    - Network errors (ConnectionError, Timeout)
    - Server errors (5xx status codes)
    - Rate limiting (429 status code)
    
    Args:
        query: Search query
        cc: Country code (default: "US")
        mkt: Market code (default: "en-US")
        num: Maximum number of results to return (default: 5)
    
    Returns:
        List of dictionaries with search results. On error, returns list with error dict.
    """
    params = {
        "engine": "bing",
        "q": query,
        "cc": cc,
        "mkt": mkt,
        "api_key": SERPAPI_KEY,
        "first": 1
    }

    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        response = _make_api_request(SERPAPI_ENDPOINT, params, headers)
        data = response.json()
        
        # Check for API-level errors in response
        if "error" in data:
            error_msg = data.get("error", "Unknown API error")
            logger.error(f"SerpAPI error: {error_msg}")
            return [{"error": f"SerpAPI error: {error_msg}"}]

        items = data.get("organic_results") or data.get("items") or []

        if not items:
            logger.info(f"No results found for query: {query}")
            return [{"message": f"No results found for '{query}'"}]

        results = [
            {
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "link": item.get("link", "")
            }
            for item in items[:num]
        ]
        
        logger.info(f"Successfully retrieved {len(results)} results for query: {query}")
        return results

    except Timeout as e:
        logger.error(f"Request timeout after {MAX_RETRIES + 1} attempts: {str(e)}")
        return [{"error": f"Request timeout after {MAX_RETRIES + 1} attempts: {str(e)}"}]
    
    except ConnectionError as e:
        logger.error(f"Connection error after {MAX_RETRIES + 1} attempts: {str(e)}")
        return [{"error": f"Connection error after {MAX_RETRIES + 1} attempts: {str(e)}"}]
    
    except HTTPError as e:
        status_code = e.response.status_code if e.response else None
        logger.error(f"HTTP error {status_code} after {MAX_RETRIES + 1} attempts: {str(e)}")
        return [{"error": f"HTTP error {status_code} after {MAX_RETRIES + 1} attempts: {str(e)}"}]
    
    except RequestException as e:
        logger.error(f"API request failed after {MAX_RETRIES + 1} attempts: {str(e)}")
        return [{"error": f"API request failed after {MAX_RETRIES + 1} attempts: {str(e)}"}]
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return [{"error": f"Unexpected error: {str(e)}"}]


if __name__ == "__main__":
    if not SERPAPI_KEY:
        raise ValueError("SERPAPI_KEY missing in .env")

    mcp.run()
