import asyncio
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy


START_URL = "https://www.olehdtv.com/"
OUTPUT_DIR = Path(r"F:\VPlayer\data\olehdtv-html")
HTML_DIR = OUTPUT_DIR / "html"

# Start conservatively. Once verified, increase this.
MAX_PAGES = 100

# Homepage -> category/list -> detail -> play page
MAX_DEPTH = 4


def filename_for_url(url: str) -> str:
    parsed = urlparse(url)

    path = parsed.path.strip("/") or "index"

    safe = "".join(
        c if c.isalnum() or c in "-_." else "_"
        for c in path
    )

    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]

    return f"{safe[:120]}_{digest}.html"


async def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    HTML_DIR.mkdir(parents=True, exist_ok=True)

    browser_config = BrowserConfig(
        headless=True,
        browser_type="chromium",
        text_mode=True,
    )

    deep_strategy = BFSDeepCrawlStrategy(
        max_depth=MAX_DEPTH,
        include_external=False,
        max_pages=MAX_PAGES,
    )

    run_config = CrawlerRunConfig(
        deep_crawl_strategy=deep_strategy,
        page_timeout=120000,
        wait_until="domcontentloaded",
        wait_for_images=False,
        scan_full_page=False,
        stream=True,
    )

    manifest_path = OUTPUT_DIR / "manifest.jsonl"

    success_count = 0
    failure_count = 0

    print("=" * 70)
    print("OLEHDTV catalog crawl")
    print("Start:", START_URL)
    print("Output:", OUTPUT_DIR)
    print("Max pages:", MAX_PAGES)
    print("Max depth:", MAX_DEPTH)
    print("=" * 70)

    async with AsyncWebCrawler(config=browser_config) as crawler:

        results = await crawler.arun(
            url=START_URL,
            config=run_config,
        )

        with manifest_path.open(
            "a",
            encoding="utf-8"
        ) as manifest:

            async for result in results:

                record = {
                    "url": result.url,
                    "success": result.success,
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }

                if result.success:

                    success_count += 1

                    html = result.html or ""

                    filename = filename_for_url(result.url)

                    html_path = HTML_DIR / filename

                    html_path.write_text(
                        html,
                        encoding="utf-8"
                    )

                    internal_links = [
                        link.get("href")
                        for link in result.links.get("internal", [])
                        if link.get("href")
                    ]

                    external_links = [
                        link.get("href")
                        for link in result.links.get("external", [])
                        if link.get("href")
                    ]

                    images = []

                    for image in result.media.get("images", []):
                        src = image.get("src")

                        if src:
                            images.append(src)

                    record.update({
                        "title": result.metadata.get("title"),
                        "html_file": str(html_path),
                        "html_length": len(html),
                        "internal_links": internal_links,
                        "external_links": external_links,
                        "image_urls": images,
                    })

                    print(
                        f"[OK {success_count}] "
                        f"{result.url}"
                    )

                else:

                    failure_count += 1

                    record["error"] = result.error_message

                    print(
                        f"[FAILED {failure_count}] "
                        f"{result.url}"
                    )

                manifest.write(
                    json.dumps(
                        record,
                        ensure_ascii=False
                    ) + "\n"
                )

                manifest.flush()

    print()
    print("=" * 70)
    print("CRAWL FINISHED")
    print("Successful:", success_count)
    print("Failed:", failure_count)
    print("Manifest:", manifest_path)
    print("HTML:", HTML_DIR)
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())