#!/usr/bin/env python3

from datetime import datetime
from email.utils import parsedate_to_datetime
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


ROOT_DIR = Path(__file__).resolve().parent
README_PATH = ROOT_DIR / "README.md"
STATS_SVG_PATH = ROOT_DIR / "profile" / "stats.svg"
LANG_SVG_PATH = ROOT_DIR / "profile" / "lang.svg"

BLOG_RSS_URL = "https://blog.liubang.cc/index.xml"
BLOG_ARCHIVE_URL = "https://blog.liubang.cc/archives/"
BLOG_URL = "https://blog.liubang.cc/"
GITHUB_URL = "https://github.com/liubang"
USER_AGENT = "liubang-profile-readme-generator/1.0"
MAX_POSTS = 5


def format_date(value: str) -> str:
    try:
        return parsedate_to_datetime(value).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
        return datetime.fromisoformat(normalized).strftime("%Y-%m-%d")


def escape_markdown_text(text: str) -> str:
    collapsed = " ".join(text.split())
    return collapsed.replace("[", r"\[").replace("]", r"\]")


def parse_blog_posts(feed: str, limit: int = MAX_POSTS) -> list[dict[str, str]]:
    channel = ET.fromstring(feed).find("channel")
    if channel is None:
        raise ValueError("RSS feed is missing <channel> element")

    posts: list[dict[str, str]] = []
    for entry in channel.findall("item"):
        title = (entry.findtext("title") or "").strip()
        url = (entry.findtext("link") or "").strip()
        pub_date = (entry.findtext("pubDate") or "").strip()
        if not (title and url and pub_date):
            continue
        posts.append(
            {
                "title": escape_markdown_text(title),
                "url": url,
                "published": format_date(pub_date),
            }
        )
        if len(posts) >= limit:
            break

    if not posts:
        raise ValueError("No valid blog posts found in RSS feed")
    return posts


def fetch_blog_posts(
    rss_url: str = BLOG_RSS_URL, limit: int = MAX_POSTS
) -> list[dict[str, str]]:
    req = Request(rss_url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=15) as response:
        feed = response.read().decode("utf-8")
    return parse_blog_posts(feed, limit=limit)


def asset_version(path: Path) -> str:
    if not path.is_file():
        return "1"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def render_readme(
    posts: list[dict[str, str]], stats_version: str, lang_version: str
) -> str:
    post_lines = "\n".join(
        f"- {post['published']} [{post['title']}]({post['url']})" for post in posts
    )
    return f"""# Liubang

Distributed Storage Engineer

I focus on building distributed storage systems and backend infrastructure, with an emphasis on reliability, performance, and engineering simplicity.
My work is centered on large-scale systems, and I am particularly interested in the design and implementation of distributed storage and distributed computing platforms.

## About Me
- Focus: distributed storage, distributed computing, backend infrastructure, and performance engineering
- Primary language: C++, with Go and Java as secondary tools
- Interests: system design, storage architecture, reliability engineering, and performance optimization

## Latest Blog Posts
{post_lines}

[View all posts]({BLOG_ARCHIVE_URL})

## Elsewhere
- GitHub: <{GITHUB_URL}>
- Blog: <{BLOG_URL}>

## Stats
![Stats](./profile/stats.svg?v={stats_version})
![Lang](./profile/lang.svg?v={lang_version})
"""


def main() -> None:
    posts = fetch_blog_posts()
    content = render_readme(
        posts=posts,
        stats_version=asset_version(STATS_SVG_PATH),
        lang_version=asset_version(LANG_SVG_PATH),
    )
    README_PATH.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
