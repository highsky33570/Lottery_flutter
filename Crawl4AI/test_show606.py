import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

async def main():
    url = "https://www.olehdtv.com/index.php/vod/show/id/606.html"

    browser_config = BrowserConfig(
        headless=True,
        browser_type="chromium",
        text_mode=True,
    )

    run_config = CrawlerRunConfig(
        page_timeout=120000,
        wait_until="domcontentloaded",
        wait_for_images=False,
        scan_full_page=False,
    )

    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(
            url=url,
            config=run_config,
        )

        print("SUCCESS:", result.success)

        if result.success:
            html = result.html or ""

            with open(
                r"F:\Crawl4AI\show606.html",
                "w",
                encoding="utf-8",
            ) as f:
                f.write(html)

            print("HTML LENGTH:", len(html))
            print("SAVED: F:\\Crawl4AI\\show606.html")
        else:
            print("ERROR:", result.error_message)

if __name__ == "__main__":
    asyncio.run(main())