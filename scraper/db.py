# scraper/db.py

import os
from typing import Dict, Any
from dotenv import load_dotenv
import psycopg2

# Load .env so we can use DATABASE_URL
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    """
    Create and return a new PostgreSQL connection using DATABASE_URL.
    """
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not set. Please define it in your .env file."
        )
    return psycopg2.connect(DATABASE_URL)

def insert_article(conn, article):
    sql = """
        INSERT INTO news_articles (
            url,
            title,
            published_at,
            content
        )
        VALUES (
            %(url)s,
            %(title)s,
            %(published_at)s,
            %(content)s
        )
        ON CONFLICT (url) DO NOTHING;
    """

    try:
        with conn.cursor() as cur:
            cur.execute(sql, article)
        conn.commit()

    except Exception as e:
        conn.rollback()
        print(f"    [!] DB insert error: {e}")
        
# def insert_article(conn, article):
#     sql = """
#         INSERT INTO news_articles (
#             source,
#             url,
#             title,
#             author,
#             published_at,
#             content,
#             tags,
#             matched_keywords,
#             is_match,
#             raw_html
#         )
#         VALUES (
#             %(source)s,
#             %(url)s,
#             %(title)s,
#             %(author)s,
#             %(published_at)s,
#             %(content)s,
#             %(tags)s,
#             %(matched_keywords)s,
#             %(is_match)s,
#             %(raw_html)s
#         )
#         ON CONFLICT (url) DO NOTHING;
#     """

#     try:
#         with conn.cursor() as cur:
#             cur.execute(sql, article)
#         conn.commit()

#     except Exception as e:
#         # Roll back the *failed* transaction so next operations work
#         conn.rollback()
#         print(f"    [!] DB insert error: {e}")