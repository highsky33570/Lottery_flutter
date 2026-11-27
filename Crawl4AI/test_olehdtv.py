import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

async def main():
    url = "https://www.olehdtv.com/"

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
            config=run_config
        )

        print("=" * 60)
        print("SUCCESS:", result.success)
        print("URL:", result.url)

        if result.success:
            html = result.html or ""

            print("HTML LENGTH:", len(html))
            print("TITLE:", result.metadata.get("title"))
            print("INTERNAL LINKS:", len(result.links.get("internal", [])))
            print("EXTERNAL LINKS:", len(result.links.get("external", [])))

            print("\nFIRST 1000 CHARACTERS:")
            print(html[:1000])
        else:
            print("ERROR:", result.error_message)

        print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())