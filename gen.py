#!/usr/bin/env python3

from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


ROOT_DIR = Path(__file__).resolve().parent
README_PATH = ROOT_DIR / "README.md"
PROFILE_DIR = ROOT_DIR / "profile"
STATS_DARK_SVG_PATH = PROFILE_DIR / "stats-dark.svg"
STATS_LIGHT_SVG_PATH = PROFILE_DIR / "stats-light.svg"
LANG_DARK_SVG_PATH = PROFILE_DIR / "lang-dark.svg"
LANG_LIGHT_SVG_PATH = PROFILE_DIR / "lang-light.svg"

BLOG_RSS_URL = "https://blog.liubang.cc/index.xml"
BLOG_ARCHIVE_URL = "https://blog.liubang.cc/archives/"
BLOG_URL = "https://blog.liubang.cc/"
POST_PATH_PREFIX = "/posts/"
USER_AGENT = "liubang-profile-readme-generator/1.0"
DISPLAY_TZ = timezone(timedelta(hours=8))
MAX_POSTS = 5


def format_date(value: str) -> str:
    try:
        dt = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
        dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is not None:
        dt = dt.astimezone(DISPLAY_TZ)
    return dt.strftime("%Y-%m-%d")


def escape_markdown_text(text: str) -> str:
    collapsed = " ".join(text.split())
    return collapsed.replace("[", r"\[").replace("]", r"\]")


def parse_blog_posts(
    feed: str, limit: int = MAX_POSTS, path_prefix: str = POST_PATH_PREFIX
) -> list[dict[str, str]]:
    channel = ET.fromstring(feed).find("channel")
    if channel is None:
        raise ValueError("RSS feed is missing <channel> element")

    all_posts: list[dict[str, str]] = []
    for entry in channel.findall("item"):
        title = (entry.findtext("title") or "").strip()
        url = (entry.findtext("link") or "").strip()
        pub_date = (entry.findtext("pubDate") or "").strip()
        if not (title and url and pub_date):
            continue
        all_posts.append(
            {
                "title": escape_markdown_text(title),
                "url": url,
                "published": format_date(pub_date),
            }
        )

    if not all_posts:
        raise ValueError("No valid blog posts found in RSS feed")

    if path_prefix:
        filtered = [
            post
            for post in all_posts
            if urlparse(post["url"]).path.startswith(path_prefix)
        ]
        if filtered:
            return filtered[:limit]

    return all_posts[:limit]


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
    posts: list[dict[str, str]],
    stats_dark_version: str,
    stats_light_version: str,
    lang_dark_version: str,
    lang_light_version: str,
) -> str:
    post_lines = "\n".join(
        f"- `{post['published']}` · [{post['title']}]({post['url']})" for post in posts
    )
    return f"""# Liubang

**Distributed Storage Engineer** · Beijing · [Blog]({BLOG_URL}) · [Archives]({BLOG_ARCHIVE_URL})

Building large-scale distributed storage systems and backend infrastructure, with an emphasis on reliability, performance, and engineering simplicity.

- **Languages**: C++ (primary), Go, Java
- **Interests**: Storage architecture, distributed computing, formal methods, performance engineering

## Selected Projects
Most of my personal engineering projects live in a Bazel monorepo ([playground](https://github.com/liubang/playground)):

- **[LaserDB](https://github.com/algo-data-platform/LaserDB)** — Distributed key-value store in C++.
- **[Prism](https://github.com/liubang/playground/tree/main/cpp/pl/prism)** — C++20 vectorized OLAP query engine with rule/cost optimization and Trino-compatible SQL.
- **[SSTable](https://github.com/liubang/playground/tree/main/cpp/pl/sst)** — C++20 LSM-Tree storage engine components (block codec, bloom filter, compression, iterators).
- **[mllm](https://github.com/liubang/playground/tree/main/cpp/pl/mllm)** — Local multimodal LLM inference engine for Apple Silicon (C++20, Metal, GGUF, brpc).
- **[MiniSearch](https://github.com/liubang/playground/tree/main/cpp/pl/minisearch)** — Hybrid search service combining FAISS vector recall, BM25, RRF fusion, and reranking.
- **[Loom](https://github.com/liubang/playground/tree/main/go/pl/loom)** — Coding agent with TUI/WebUI and native SwiftUI client (Go, SwiftUI, OpenTelemetry).

## Latest Writing
{post_lines}

[View all posts →]({BLOG_ARCHIVE_URL})

## GitHub Stats
<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./profile/stats-dark.svg?v={stats_dark_version}">
    <source media="(prefers-color-scheme: light)" srcset="./profile/stats-light.svg?v={stats_light_version}">
    <img alt="GitHub Stats" src="./profile/stats-light.svg?v={stats_light_version}" height="135">
  </picture>&nbsp;&nbsp;<picture>
    <source media="(prefers-color-scheme: dark)" srcset="./profile/lang-dark.svg?v={lang_dark_version}">
    <source media="(prefers-color-scheme: light)" srcset="./profile/lang-light.svg?v={lang_light_version}">
    <img alt="Top Languages" src="./profile/lang-light.svg?v={lang_light_version}" height="135">
  </picture>
</p>
"""


def main() -> None:
    posts = fetch_blog_posts()
    content = render_readme(
        posts=posts,
        stats_dark_version=asset_version(STATS_DARK_SVG_PATH),
        stats_light_version=asset_version(STATS_LIGHT_SVG_PATH),
        lang_dark_version=asset_version(LANG_DARK_SVG_PATH),
        lang_light_version=asset_version(LANG_LIGHT_SVG_PATH),
    )
    README_PATH.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
