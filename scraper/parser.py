# scraper/parser.py

from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from dateutil import parser as date_parser
from datetime import datetime

def extract_published_at(soup):
    # 1) <meta itemprop="datePublished">
    meta = soup.find("meta", {"itemprop": "datePublished"})
    if meta and meta.get("content"):
        try:
            return date_parser.parse(meta["content"])
        except:
            pass

    # 2) <meta property="article:published_time">
    meta = soup.find("meta", {"property": "article:published_time"})
    if meta and meta.get("content"):
        try:
            return date_parser.parse(meta["content"])
        except:
            pass

    # fallback if needed
    return None

def parse_listing_page(html: str):
    """
    Parse Antara search results.
    Returns a list of dictionaries:
        [{"url": "...", "date_str": "..."}]
    """
    soup = BeautifulSoup(html, "html.parser")
    items = []

    # Each result is inside this block:
    blocks = soup.select("div.card__post.card__post-list")
    for block in blocks:
        # Extract URL
        link = block.find("a", href=True)
        if not link:
            continue

        url = link["href"]

        # Extract date text
        date_el = block.select_one("span.text-dark.text-capitalize")
        date_str = _extract_text(date_el) if date_el else None

        items.append({
            "url": url,
            "date_str": date_str,
        })

    return items

# def parse_listing_page(html: str) -> List[str]:
#     """
#     Parse a SEARCH listing page and return a list of article hrefs.

#     Strategy:
#       - Find all <a> with href containing '/news/'
#       - This filters out navigation and non-article links.
#     """
#     soup = BeautifulSoup(html, "html.parser")
#     urls: List[str] = []

#     for a in soup.find_all("a", href=True):
#         href = a["href"]
#         # Antara English news URLs typically look like /news/406987/...
#         if "/news/" in href:
#             urls.append(href)

#     # Remove duplicates while preserving order
#     seen = set()
#     unique_urls: List[str] = []
#     for u in urls:
#         if u not in seen:
#             seen.add(u)
#             unique_urls.append(u)

#     return unique_urls

def _extract_text(el) -> str:
    """
    Helper to get cleaned text from a BeautifulSoup element.
    """
    if not el:
        return ""
    return " ".join(el.get_text(strip=True, separator=" ").split())


def parse_article_page(html: str) -> Dict[str, Any]:
    """
    Parse an article page and extract:
      - title
      - author (best-effort; might be None)
      - published_at (datetime or None)
      - content (full text)
      - tags (list[str] or None, best-effort)
      - raw_html (original HTML string)
    """
    soup = BeautifulSoup(html, "html.parser")

    # --- Title ---
    # Your selector: <div class="wrap__article-detail-title"><h1>...</h1></div>
    title_el = soup.select_one("div.wrap__article-detail-title h1")
    if not title_el:
        # Fallbacks
        title_el = (
            soup.find("h1", class_="post-title")
            or soup.find("h1", class_="entry-title")
            or soup.find("h1")
        )
    title = _extract_text(title_el)

    # --- Author ---
    # Antara articles may not always expose an author clearly;
    # we keep the old heuristics as a best-effort approach.
    author_el = (
        soup.select_one(".post-author")
        or soup.select_one(".author")
        or soup.find("span", class_="author")
    )
    author = _extract_text(author_el) or None

    # --- Published date ---
    published_at = extract_published_at(soup)

    # --- Content ---
    # Your selector:
    # <div class="wrap__article-detail-content post-content"> ... </div>
    content_container = soup.select_one("div.wrap__article-detail-content.post-content")
    if not content_container:
        # Fallbacks
        content_container = (
            soup.find("div", class_="post-content")
            or soup.find("div", class_="entry-content")
            or soup.find("article")
        )

    # Replace <br> with newlines so paragraphs don't merge
    if content_container:
        for br in content_container.find_all("br"):
            br.replace_with("\n")

    paragraphs: List[str] = []
    if content_container:
        # Some Antara pages may put text directly inside the div without <p>,
        # so we first try <p> and <li> and then fallback to full text.
        ps = content_container.find_all(["p", "li"])
        if ps:
            for p in ps:
                text = _extract_text(p)
                if text:
                    paragraphs.append(text)
        else:
            # If no <p>/<li>, take the whole container text
            text = _extract_text(content_container)
            if text:
                paragraphs.append(text)

    content = "\n\n".join(paragraphs).strip()

    # --- Tags (best-effort) ---
    tags: List[str] = []
    for a in soup.select("a[rel='tag'], .post-tags a, .tags a"):
        tag_text = _extract_text(a)
        if tag_text:
            tags.append(tag_text)

    # Deduplicate tags
    tags = list(dict.fromkeys(tags)) if tags else []

    return {
        "title": title,
        "published_at": published_at,
        "content": content,
    }