import os
import requests
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
SERPAPI_ENDPOINT = "https://serpapi.com/search.json"

mcp = FastMCP(
    name="SerpApiSearchServer",
    version="1.0.0"
)


@mcp.tool()
def serpapi_bing_search(
    query: str,
    cc: str = "US",
    mkt: str = "en-US",
    num: int = 5
) -> list[dict]:
    """
    Performs a Bing Search using SerpAPI.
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
        resp = requests.get(SERPAPI_ENDPOINT, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        items = data.get("organic_results") or data.get("items") or []

        if not items:
            return [{"message": f"No results found for '{query}'"}]

        return [
            {
                "title": item.get("title", ""),
                "snippet": item.get("snippet", ""),
                "link": item.get("link", "")
            }
            for item in items[:num]
        ]

    except Exception as e:
        return [{"error": str(e)}]


if __name__ == "__main__":
    if not SERPAPI_KEY:
        raise ValueError("SERPAPI_KEY missing in .env")

    mcp.run()
