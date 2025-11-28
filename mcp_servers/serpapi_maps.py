import os
from dotenv import load_dotenv
from fastmcp import FastMCP
import requests

load_dotenv()

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")
if not SERPAPI_API_KEY:
    raise ValueError("SERPAPI_API_KEY missing in .env")

mcp = FastMCP(
    name="SerpAPIMapsServer",
    version="1.0.0"
)


@mcp.tool()
def search_google_maps(
    query: str,
    latitude: float,
    longitude: float,
    zoom: int = 13
) -> dict:
    """
    Search Google Maps using SerpAPI.
    
    Args:
        query: Search query (e.g., "hospitals in hanoi", "airports near me")
        latitude: Center point latitude
        longitude: Center point longitude
        zoom: Map zoom level (10=far, 15=close, default=13)
    
    Returns:
        Dictionary with search results including businesses, ratings, addresses.
    """
    try:
        url = "https://serpapi.com/search.json"
        params = {
            "engine": "google_maps",
            "q": query,
            "ll": f"@{latitude},{longitude},{zoom}z",
            "api_key": SERPAPI_API_KEY
        }
        
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        local_results = data.get("local_results", [])
        
        if not local_results:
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
        
        return {
            "status": "success",
            "query": query,
            "center": {"latitude": latitude, "longitude": longitude},
            "total_results": len(formatted_results),
            "results": formatted_results
        }
    
    except requests.exceptions.RequestException as e:
        return {
            "status": "error",
            "error": f"API request failed: {str(e)}",
            "results": []
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "results": []
        }


if __name__ == "__main__":
    mcp.run()