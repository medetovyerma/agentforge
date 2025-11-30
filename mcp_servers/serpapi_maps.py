import os
import time
import logging
from dotenv import load_dotenv
from fastmcp import FastMCP
import requests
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

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY") or os.getenv("SERPAPI_KEY")
if not SERPAPI_API_KEY:
    raise ValueError("SERPAPI_API_KEY missing in .env")

mcp = FastMCP(
    name="SerpAPIMapsServer",
    version="1.0.0"
)

# Retry configuration
# Optimized for MCP: fewer retries and shorter delays to avoid MCP timeout
MAX_RETRIES = 3  # Reduced from 5 to 3 for faster failure in MCP context
INITIAL_DELAY = 0.5  # Reduced from 1 to 0.5 seconds
EXPONENTIAL_BASE = 2  # multiplier for exponential backoff
MAX_DELAY = 10  # Reduced from 60 to 10 seconds to avoid long waits
TIMEOUT = 10  # Reduced from 15 to 10 seconds per request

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


def _make_api_request(url: str, params: dict, attempt: int = 0) -> requests.Response:
    """
    Make API request with retry logic.
    
    Args:
        url: API endpoint URL
        params: Request parameters
        attempt: Current attempt number (0-indexed)
    
    Returns:
        Response object
    
    Raises:
        RequestException: If all retries are exhausted
    """
    try:
        logger.info(f"SerpAPI Maps request (attempt {attempt + 1}/{MAX_RETRIES + 1}): {params.get('q', 'unknown')}")
        response = requests.get(url, params=params, timeout=TIMEOUT)
        
        # Check for retryable HTTP errors
        if response.status_code in RETRYABLE_STATUS_CODES:
            if attempt < MAX_RETRIES:
                delay = _calculate_delay(attempt)
                logger.warning(
                    f"Received status {response.status_code}, retrying in {delay:.2f}s "
                    f"(attempt {attempt + 1}/{MAX_RETRIES + 1})"
                )
                time.sleep(delay)
                return _make_api_request(url, params, attempt + 1)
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
            return _make_api_request(url, params, attempt + 1)
        raise
        
    except ConnectionError as e:
        if attempt < MAX_RETRIES and _should_retry(e):
            delay = _calculate_delay(attempt)
            logger.warning(
                f"Connection error, retrying in {delay:.2f}s "
                f"(attempt {attempt + 1}/{MAX_RETRIES + 1})"
            )
            time.sleep(delay)
            return _make_api_request(url, params, attempt + 1)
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
            return _make_api_request(url, params, attempt + 1)
        raise


@mcp.tool()
def search_google_maps(
    query: str,
    latitude: float,
    longitude: float,
    zoom: int = 13
) -> dict:
    """
    Search Google Maps using SerpAPI with automatic retry logic.
    
    This function implements exponential backoff retry for:
    - Network errors (ConnectionError, Timeout)
    - Server errors (5xx status codes)
    - Rate limiting (429 status code)
    
    Args:
        query: Search query (e.g., "hospitals in hanoi", "airports near me")
        latitude: Center point latitude
        longitude: Center point longitude
        zoom: Map zoom level (10=far, 15=close, default=13)
    
    Returns:
        Dictionary with search results including businesses, ratings, addresses.
        On error, returns dict with "status": "error" and error details.
    """
    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_maps",
        "q": query,
        "ll": f"@{latitude},{longitude},{zoom}z",
        "api_key": SERPAPI_API_KEY
    }
    
    try:
        response = _make_api_request(url, params)
        data = response.json()
        
        # Check for API-level errors in response
        if "error" in data:
            error_msg = data.get("error", "Unknown API error")
            logger.error(f"SerpAPI error: {error_msg}")
            return {
                "status": "error",
                "error": f"SerpAPI error: {error_msg}",
                "results": []
            }
        
        local_results = data.get("local_results", [])
        
        if not local_results:
            logger.info(f"No results found for query: {query}")
            return {
                "status": "no_results",
                "message": f"No results found for '{query}'",
                "results": []
            }
        
        formatted_results = []
        for item in local_results[:15]:  # Top-15 locations
            coords = item.get("gps_coordinates", {})
            formatted_results.append({
                "name": item.get("title", ""),
                "type": item.get("type", "unknown"),
                "address": item.get("address", ""),
                "coordinates": {
                    "latitude": coords.get("latitude"),
                    "longitude": coords.get("longitude")
                },
                "rating": item.get("rating"),
                "reviews": item.get("reviews", 0),
                "status": item.get("open_state", "unknown"),
                "hours": item.get("hours", ""),
                "phone": item.get("phone", ""),
                "website": item.get("website", "")
            })
        
        logger.info(f"Successfully retrieved {len(formatted_results)} results for query: {query}")
        return {
            "status": "success",
            "query": query,
            "center": {"latitude": latitude, "longitude": longitude},
            "total_results": len(formatted_results),
            "results": formatted_results
        }
    
    except Timeout as e:
        logger.error(f"Request timeout after {MAX_RETRIES + 1} attempts: {str(e)}")
        return {
            "status": "error",
            "error": f"Request timeout after {MAX_RETRIES + 1} attempts: {str(e)}",
            "results": []
        }
    
    except ConnectionError as e:
        logger.error(f"Connection error after {MAX_RETRIES + 1} attempts: {str(e)}")
        return {
            "status": "error",
            "error": f"Connection error after {MAX_RETRIES + 1} attempts: {str(e)}",
            "results": []
        }
    
    except HTTPError as e:
        status_code = e.response.status_code if e.response else None
        logger.error(f"HTTP error {status_code} after {MAX_RETRIES + 1} attempts: {str(e)}")
        return {
            "status": "error",
            "error": f"HTTP error {status_code} after {MAX_RETRIES + 1} attempts: {str(e)}",
            "results": []
        }
    
    except RequestException as e:
        logger.error(f"API request failed after {MAX_RETRIES + 1} attempts: {str(e)}")
        return {
            "status": "error",
            "error": f"API request failed after {MAX_RETRIES + 1} attempts: {str(e)}",
            "results": []
        }
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "error": f"Unexpected error: {str(e)}",
            "results": []
        }


if __name__ == "__main__":
    mcp.run()
