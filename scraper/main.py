# scraper/main.py

from urllib.parse import urljoin
from bs4 import BeautifulSoup

from .db import get_connection, insert_article
from .keywords import KEYWORDS
from .antaranews_client import (
    BASE_URL,
    fetch_url,
    get_listing_page_url,
)
from .parser import parse_listing_page, parse_article_page, extract_published_at


TARGET_YEAR = 2025
MAX_PAGES = 100


def get_article_year(url):
    """Fetch a single article page and return its year or None."""
    try:
        html = fetch_url(url)
        soup = BeautifulSoup(html, "html.parser")
        dt = extract_published_at(soup)
        return dt.year if dt else None
    except Exception as e:
        print(f"    [!] Year check failed for {url}: {e}")
        return None

def process_article(article_url: str, conn) -> None:
    """
    Fetch, parse, filter, and insert a single article if it matches conditions.
    """
    print(f"  [*] Fetching article: {article_url}")
    try:
        html = fetch_url(article_url)
    except Exception as e:
        print(f"  [!] Error fetching article {article_url}: {e}")
        return

    article_data = parse_article_page(html)
    # print(html[:500])

    if not article_data.get("published_at"):
        print("    [-] Skipping: no published date found")
        return

    year = article_data["published_at"].year
    if year != TARGET_YEAR:
        print(f"    [-] Skipping: year {year} != {TARGET_YEAR}")
        return

    # Prepare record for DB insert
    record = {
        "url": article_url,
        "title": article_data.get("title") or "",
        "published_at": article_data.get("published_at"),
        "content": article_data.get("content") or "",
    }

    try:
        insert_article(conn, record)
    except Exception as e:
        print(f"    [!] Error inserting article into DB: {e}")


def main():
    conn = get_connection()
    print("[*] Connected to database.")

    try:
        for search_query in KEYWORDS:
            print("\n" + "=" * 80)
            print(f"[*] Starting search for keyword: '{search_query}'")
            print("=" * 80)

            page = 1
            previous_urls = []

            while True:
                if MAX_PAGES and page > MAX_PAGES:
                    print(f"[!] Reached MAX_PAGES={MAX_PAGES}. Stopping.")
                    break

                listing_url = get_listing_page_url(page, search_query)
                print(f"[*] Fetching listing page {page}: {listing_url}")

                html = fetch_url(listing_url)
                listing_items = parse_listing_page(html)

                if not listing_items:
                    print("[!] No articles found. Stopping.")
                    break

                # last page detected
                if len(listing_items) < 40:
                    print(f"[!] Page {page} has fewer than 40 items ({len(listing_items)}). Likely last page. Stopping this keyword.")
                    # still process this page if it has 2025 items
                    # but DO NOT continue to next page
                    process_last_page_after_processing = True
                else:
                    process_last_page_after_processing = False

                # Build absolute URLs
                article_urls = [urljoin(BASE_URL, item["url"]) for item in listing_items]

                # Boundary year filtering 
                first_year = get_article_year(article_urls[0])
                last_year  = get_article_year(article_urls[-1])

                print(f"[*] Checking page {page} boundary years...")
                print(f"    First article year: {first_year}")
                print(f"    Last article year:  {last_year}")

                # If page has no 2025 content, skip it
                if first_year != 2025 and last_year != 2025:
                    print(f"    [-] Page {page} contains no 2025 content. Skipping.")
                    page += 1
                    continue

                if first_year < 2025 and last_year < 2025:
                    print(f"    [!] Page {page} shows year < 2025 ({first_year}, {last_year}). Stopping this keyword.")
                    break

                # PROCESS THE PAGE BEFORE DUPLICATE CHECK 
                print(f"[*] Processing page {page}...")
                for url in article_urls:
                    process_article(url, conn)

                if process_last_page_after_processing:
                    print("[*] Finished last page. Moving to next keyword.")
                    break

                # Duplicate detection is done after processing 
                current_urls = [item["url"] for item in listing_items]
                if page > 1 and current_urls == previous_urls:
                    print(f"[!] Page {page} for '{search_query}' is identical to previous page. No more results.")
                    break

                previous_urls = current_urls
                page += 1

    finally:
        conn.close()
        print("[*] Database connection closed.")


if __name__ == "__main__":
    main()