# scraper/antaranews_client.py

from typing import Optional
import time
import requests
from urllib.parse import quote_plus


BASE_URL = "https://en.antaranews.com"


USER_AGENT = (
    "Mozilla/5.0 (compatible; AntaraNewsScraper/1.0; +https://example.com/contact)"
)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://en.antaranews.com/",
    "Connection": "keep-alive",
})


def fetch_url(url: str, *, sleep_seconds: float = 1.0) -> str:
    """
    Fetch the given URL and return the HTML text.
    Raises an exception for non-2xx status codes.
    """
    resp = SESSION.get(url, timeout=30)
    resp.raise_for_status()

    # Be polite; avoid hammering the server
    if sleep_seconds:
        time.sleep(sleep_seconds)

    return resp.text


def get_listing_page_url(page: int, search_query: str) -> str:
    """
    Construct the URL for a SEARCH results page, using:
      https://en.antaranews.com/search?q=free+meal+program
      https://en.antaranews.com/search?q=free+meal+program&page=2

    Build the search URL for a given query and page:
      page 1: /search?q=...
      page N: /search?q=...&page=N
    """
    q = quote_plus(search_query)
    if page == 1:
        return f"{BASE_URL}/search?q={q}"
    return f"{BASE_URL}/search?q={q}&page={page}"
