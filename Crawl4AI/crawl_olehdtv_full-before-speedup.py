import asyncio
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig


# ============================================================
# CONFIGURATION
# ============================================================

BASE_URL = "https://www.olehdtv.com"
START_URL = BASE_URL + "/"

OUTPUT_DIR = Path(r"D:\Scrapping\olehdtv-html")
HTML_DIR = OUTPUT_DIR / "html"

MANIFEST_FILE = OUTPUT_DIR / "manifest.jsonl"
VIDEOS_FILE = OUTPUT_DIR / "videos.jsonl"
EPISODES_FILE = OUTPUT_DIR / "episodes.jsonl"
CATEGORIES_FILE = OUTPUT_DIR / "categories.json"
FAILED_FILE = OUTPUT_DIR / "failed.jsonl"
STATE_FILE = OUTPUT_DIR / "crawl-state.json"

# Be conservative with the source server.
REQUEST_DELAY = 1.0
PAGE_TIMEOUT = 120000
MAX_RETRIES = 3

# Known MacCMS category IDs discovered from the site.
CATEGORY_IDS = [1, 2, 3, 4, 5, 6, 13, 14]

CATEGORY_NAMES = {
    1: "电影",
    2: "连续剧",
    3: "综艺",
    4: "动漫",
    5: "午夜影院",
    6: "VIP蓝光影院",
    13: "体育直播",
    14: "短剧",
}


# ============================================================
# HELPERS
# ============================================================

def now_iso():
    return datetime.now(timezone.utc).isoformat()


def ensure_directories():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    HTML_DIR.mkdir(parents=True, exist_ok=True)


def append_jsonl(path, data):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")


def save_json(path, data):
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_state():
    if not STATE_FILE.exists():
        return {
            "completed_urls": [],
            "detail_urls": [],
            "play_urls": [],
            "started_at": now_iso(),
        }

    try:
        with STATE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        print("WARNING: Could not read crawl-state.json")
        print("Starting with a new in-memory state.")

        return {
            "completed_urls": [],
            "detail_urls": [],
            "play_urls": [],
            "started_at": now_iso(),
        }


def save_state(completed_urls, detail_urls, play_urls):
    data = {
        "completed_urls": sorted(completed_urls),
        "detail_urls": sorted(detail_urls),
        "play_urls": sorted(play_urls),
        "updated_at": now_iso(),
    }

    save_json(STATE_FILE, data)


def normalize_url(url):
    if not url:
        return None

    url = url.strip()

    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("/"):
        url = urljoin(BASE_URL, url)
    elif not url.startswith(("http://", "https://")):
        url = urljoin(BASE_URL + "/", url)

    parsed = urlparse(url)

    if parsed.netloc.lower() not in {
        "www.olehdtv.com",
        "olehdtv.com",
    }:
        return url

    return parsed._replace(fragment="").geturl()


def safe_filename(url):
    parsed = urlparse(url)

    path = parsed.path.strip("/")

    if not path:
        path = "index"

    path = path.replace("/", "_")

    path = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        path,
    )

    digest = hashlib.sha1(
        url.encode("utf-8")
    ).hexdigest()[:12]

    return f"{path}_{digest}.html"


def save_html(url, html):
    filename = safe_filename(url)
    path = HTML_DIR / filename

    path.write_text(
        html or "",
        encoding="utf-8",
        errors="ignore",
    )

    return str(path)


def unique(items):
    result = []
    seen = set()

    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)

    return result


def extract_title(html):
    match = re.search(
        r"<title[^>]*>(.*?)</title>",
        html,
        flags=re.I | re.S,
    )

    if not match:
        return None

    title = re.sub(r"<[^>]+>", "", match.group(1))
    return title.strip()


def extract_meta_description(html):
    patterns = [
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']',
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            html,
            flags=re.I | re.S,
        )

        if match:
            return match.group(1).strip()

    return None


def extract_vod_id(url):
    match = re.search(
        r"/vod/(?:detail|play)/id/(\d+)",
        url,
        flags=re.I,
    )

    if match:
        return match.group(1)

    return None


def extract_sid_nid(url):
    match = re.search(
        r"/vod/play/id/(\d+)/sid/(\d+)/nid/(\d+)",
        url,
        flags=re.I,
    )

    if not match:
        return None, None, None

    return (
        match.group(1),
        int(match.group(2)),
        int(match.group(3)),
    )


def extract_detail_urls(html):
    matches = re.findall(
        r'''href=["']([^"']*/index\.php/vod/detail/id/\d+\.html[^"']*)["']''',
        html,
        flags=re.I,
    )

    return unique(
        normalize_url(x)
        for x in matches
    )


def extract_play_urls(html):
    matches = re.findall(
        r'''href=["']([^"']*/index\.php/vod/play/id/\d+/sid/\d+/nid/\d+\.html[^"']*)["']''',
        html,
        flags=re.I,
    )

    return unique(
        normalize_url(x)
        for x in matches
    )


def extract_poster_urls(html):
    found = []

    patterns = [
        r'''data-original=["']([^"']+)["']''',
        r'''data-src=["']([^"']+)["']''',
        r'''background-image\s*:\s*url\(["']?([^)"']+)''',
    ]

    for pattern in patterns:
        for value in re.findall(
            pattern,
            html,
            flags=re.I,
        ):
            value = value.strip()

            if "/upload/vod/" in value:
                found.append(value)

    return unique(found)


def extract_player_data(html):
    """
    Extract the MacCMS player_aaaa JSON object.

    We only save the URL/reference.
    We do NOT request the media URL.
    """

    match = re.search(
        r"var\s+player_aaaa\s*=\s*(\{.*?\})\s*</script>",
        html,
        flags=re.I | re.S,
    )

    if not match:
        return None

    raw = match.group(1).strip()

    try:
        return json.loads(raw)
    except Exception:
        # Fallback extraction if the object isn't strict JSON.
        data = {}

        fields = [
            "url",
            "url_next",
            "from",
            "server",
            "note",
            "id",
            "sid",
            "nid",
            "encrypt",
        ]

        for field in fields:
            m = re.search(
                rf'"{field}"\s*:\s*(".*?"|\d+)',
                raw,
                flags=re.S,
            )

            if not m:
                continue

            value = m.group(1)

            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]

            value = value.replace("\\/", "/")

            data[field] = value

        return data or None


def extract_episode_name(html):
    # Common MacCMS play page text.
    match = re.search(
        r'class=["\'][^"\']*play_vlist_now[^"\']*["\'][^>]*>.*?([^<>]+)</p>',
        html,
        flags=re.I | re.S,
    )

    if match:
        text = re.sub(
            r"<[^>]+>",
            "",
            match.group(1),
        ).strip()

        if text:
            return text

    # Another useful source is the page title.
    title = extract_title(html)

    if title:
        title = title.split(" - ")[0].strip()
        return title

    return None


def extract_basic_metadata(html):
    metadata = {}

    year = re.search(
        r'/vod/search/year/([^"/]+)\.html',
        html,
        flags=re.I,
    )

    area = re.search(
        r'/vod/search/area/([^"/]+)\.html',
        html,
        flags=re.I,
    )

    director = re.search(
        r'导演[：:]\s*</?[^>]*>?\s*([^<]+)',
        html,
        flags=re.I,
    )

    actors = re.search(
        r'主演[：:]\s*</?[^>]*>?\s*([^<]+)',
        html,
        flags=re.I,
    )

    if year:
        metadata["year"] = year.group(1)

    if area:
        metadata["area"] = area.group(1)

    if director:
        metadata["director"] = director.group(1).strip()

    if actors:
        metadata["actors"] = actors.group(1).strip()

    return metadata


def page_type(url):
    if "/vod/type/" in url:
        return "category"

    if "/vod/detail/" in url:
        return "detail"

    if "/vod/play/" in url:
        return "play"

    return "other"


# ============================================================
# CRAWLER
# ============================================================

async def fetch_page(crawler, url, run_config):
    for attempt in range(1, MAX_RETRIES + 1):

        print()
        print(
            f"[FETCH] attempt={attempt}/{MAX_RETRIES} "
            f"url={url}"
        )

        try:
            result = await crawler.arun(
                url=url,
                config=run_config,
            )

            if result.success:
                return result

            error = result.error_message or "Unknown crawl error"

            print(
                f"[FAILED] attempt={attempt} "
                f"error={error}"
            )

        except Exception as exc:
            error = str(exc)

            print(
                f"[EXCEPTION] attempt={attempt} "
                f"error={error}"
            )

        if attempt < MAX_RETRIES:
            await asyncio.sleep(
                REQUEST_DELAY * attempt
            )

    append_jsonl(
        FAILED_FILE,
        {
            "url": url,
            "timestamp": now_iso(),
            "error": error,
        },
    )

    return None


async def main():
    ensure_directories()

    state = load_state()

    completed_urls = set(
        state.get("completed_urls", [])
    )

    detail_urls = set(
        state.get("detail_urls", [])
    )

    play_urls = set(
        state.get("play_urls", [])
    )

    browser_config = BrowserConfig(
        headless=True,
        browser_type="chromium",
        text_mode=True,
    )

    run_config = CrawlerRunConfig(
        page_timeout=PAGE_TIMEOUT,
        wait_until="domcontentloaded",
        wait_for_images=False,
        scan_full_page=False,
    )

    categories = []

    for category_id in CATEGORY_IDS:
        categories.append(
            {
                "id": category_id,
                "name": CATEGORY_NAMES.get(
                    category_id,
                    str(category_id),
                ),
                "url": (
                    f"{BASE_URL}/index.php/vod/type/"
                    f"id/{category_id}.html"
                ),
            }
        )

    save_json(
        CATEGORIES_FILE,
        categories,
    )

    print("=" * 70)
    print("OLEHDTV FULL CATALOG COLLECTOR")
    print("=" * 70)
    print(f"Output: {OUTPUT_DIR}")
    print(f"Previously completed: {len(completed_urls)}")
    print(f"Known detail URLs: {len(detail_urls)}")
    print(f"Known play URLs: {len(play_urls)}")
    print("=" * 70)

    async with AsyncWebCrawler(
        config=browser_config
    ) as crawler:

                # ----------------------------------------------------
        # PHASE 1
        # Discover /vod/show/ catalog pages, pagination,
        # and every video detail URL.
        # ----------------------------------------------------

        print()
        print("PHASE 1: FULL CATALOG DISCOVERY")
        print()

        # First crawl the main type pages.
        type_urls = [
            category["url"]
            for category in categories
        ]

        show_urls = set()

        for index, url in enumerate(type_urls, start=1):

            print(f"[TYPE {index}/{len(type_urls)}] {url}")

            # We intentionally fetch type pages again even if they were
            # completed by an older crawl. The new crawler needs their
            # /vod/show/ links.
            result = await fetch_page(
                crawler,
                url,
                run_config,
            )

            if not result:
                continue

            html = result.html or ""
            html_file = save_html(url, html)

            # Keep any detail URLs directly visible on the type page.
            discovered_details = extract_detail_urls(html)

            for detail_url in discovered_details:
                detail_urls.add(detail_url)

            # Discover catalog/subcategory pages.
            hrefs = re.findall(
                r'''href=["']([^"']+)["']''',
                html,
                flags=re.I,
            )

            for href in hrefs:
                candidate = normalize_url(href)

                if not candidate:
                    continue

                if "/index.php/vod/show/" in candidate:
                    show_urls.add(candidate)

            append_jsonl(
                MANIFEST_FILE,
                {
                    "timestamp": now_iso(),
                    "type": "category",
                    "url": url,
                    "title": extract_title(html),
                    "html_file": html_file,
                    "html_length": len(html),
                    "detail_urls_found": len(discovered_details),
                },
            )

            completed_urls.add(url)

            save_state(
                completed_urls,
                detail_urls,
                play_urls,
            )

            print(
                f"[TYPE OK] "
                f"details={len(discovered_details)} "
                f"show_pages={len(show_urls)} "
                f"total_details={len(detail_urls)}"
            )

            await asyncio.sleep(REQUEST_DELAY)

        print()
        print(
            f"Discovered {len(show_urls)} initial /vod/show/ URLs"
        )
        print()

        # Crawl show pages. Each page can reveal:
        #   1. video detail URLs
        #   2. additional show/subcategory URLs
        #   3. pagination URLs such as /page/2.html
        show_queue = sorted(show_urls)
        seen_show_urls = set()

        show_counter = 0

        while show_queue:

            url = show_queue.pop(0)

            if url in seen_show_urls:
                continue

            seen_show_urls.add(url)
            show_counter += 1

            print()
            print(
                f"[SHOW {show_counter}] "
                f"queue={len(show_queue)} "
                f"details={len(detail_urls)}"
            )
            print(url)

            # Do not trust old completed state for show pages.
            # They may have been processed by an earlier crawler
            # that did not follow pagination.
            result = await fetch_page(
                crawler,
                url,
                run_config,
            )

            if not result:
                continue

            html = result.html or ""
            html_file = save_html(url, html)

            discovered_details = extract_detail_urls(html)

            for detail_url in discovered_details:
                detail_urls.add(detail_url)

            hrefs = re.findall(
                r'''href=["']([^"']+)["']''',
                html,
                flags=re.I,
            )

            newly_queued = 0

            for href in hrefs:
                candidate = normalize_url(href)

                if not candidate:
                    continue

                # Follow only canonical show pages and their pagination.
                # Examples allowed:
                #   /index.php/vod/show/id/606.html
                #   /index.php/vod/show/id/606/page/2.html
                #
                # Do NOT follow filter combinations such as:
                #   /area/...
                #   /year/...
                #   /lang/...
                #   /letter/...
                #   /by/...

                candidate_path = urlparse(candidate).path

                canonical_show = re.search(
                    r"/index\.php/vod/show/id/\d+(?:/page/\d+)?\.html$",
                    candidate_path,
                    flags=re.I,
                )

                if not canonical_show:
                    continue

                # Avoid search pages and unrelated URLs.
                if urlparse(candidate).netloc.lower() not in {
                    "www.olehdtv.com",
                    "olehdtv.com",
                }:
                    continue

                if (
                    candidate not in seen_show_urls
                    and candidate not in show_queue
                ):
                    show_queue.append(candidate)
                    newly_queued += 1

            append_jsonl(
                MANIFEST_FILE,
                {
                    "timestamp": now_iso(),
                    "type": "show",
                    "url": url,
                    "title": extract_title(html),
                    "html_file": html_file,
                    "html_length": len(html),
                    "detail_urls_found": len(discovered_details),
                    "show_urls_queued": newly_queued,
                },
            )

            completed_urls.add(url)

            save_state(
                completed_urls,
                detail_urls,
                play_urls,
            )

            print(
                f"[SHOW OK] "
                f"found={len(discovered_details)} "
                f"new_show_urls={newly_queued} "
                f"total_details={len(detail_urls)}"
            )

            await asyncio.sleep(REQUEST_DELAY)


        # ----------------------------------------------------
        # PHASE 2
        # Crawl every discovered video detail page
        # ----------------------------------------------------

        print()
        print("PHASE 2: VIDEO DETAILS")
        print()

        detail_list = sorted(detail_urls)

        for index, url in enumerate(
            detail_list,
            start=1,
        ):

            print(
                f"[DETAIL {index}/{len(detail_list)}]"
            )

            if url in completed_urls:
                print(f"[SKIP] {url}")
                continue

            result = await fetch_page(
                crawler,
                url,
                run_config,
            )

            if not result:
                continue

            html = result.html or ""

            html_file = save_html(
                url,
                html,
            )

            vod_id = extract_vod_id(url)

            posters = extract_poster_urls(html)

            discovered_plays = extract_play_urls(html)

            for play_url in discovered_plays:
                play_urls.add(play_url)

            video_record = {
                "vod_id": vod_id,
                "url": url,
                "title": extract_title(html),
                "description": extract_meta_description(html),
                "poster_urls": posters,
                "play_urls": discovered_plays,
                "metadata": extract_basic_metadata(html),
                "html_file": html_file,
                "collected_at": now_iso(),
            }

            append_jsonl(
                VIDEOS_FILE,
                video_record,
            )

            append_jsonl(
                MANIFEST_FILE,
                {
                    "timestamp": now_iso(),
                    "type": "detail",
                    "url": url,
                    "vod_id": vod_id,
                    "html_file": html_file,
                    "play_urls_found": len(
                        discovered_plays
                    ),
                    "poster_urls_found": len(posters),
                },
            )

            completed_urls.add(url)

            save_state(
                completed_urls,
                detail_urls,
                play_urls,
            )

            print(
                f"[DETAIL OK] "
                f"id={vod_id} "
                f"plays={len(discovered_plays)} "
                f"posters={len(posters)} "
                f"total_plays={len(play_urls)}"
            )

            await asyncio.sleep(REQUEST_DELAY)

        # ----------------------------------------------------
        # PHASE 3
        # Crawl play pages and extract playback references
        # ----------------------------------------------------

        print()
        print("PHASE 3: PLAY PAGES")
        print()

        play_list = sorted(play_urls)

        for index, url in enumerate(
            play_list,
            start=1,
        ):

            print(
                f"[PLAY {index}/{len(play_list)}]"
            )

            if url in completed_urls:
                print(f"[SKIP] {url}")
                continue

            result = await fetch_page(
                crawler,
                url,
                run_config,
            )

            if not result:
                continue

            html = result.html or ""

            html_file = save_html(
                url,
                html,
            )

            vod_id, sid, nid = extract_sid_nid(url)

            player = extract_player_data(html)

            stream_url = None
            player_from = None
            player_server = None

            if player:
                stream_url = player.get("url")
                player_from = player.get("from")
                player_server = player.get("server")

            episode_record = {
                "vod_id": vod_id,
                "sid": sid,
                "nid": nid,
                "name": extract_episode_name(html),
                "play_url": url,
                "stream_url": stream_url,
                "player": player_from,
                "server": player_server,
                "player_data": player,
                "html_file": html_file,
                "collected_at": now_iso(),
            }

            append_jsonl(
                EPISODES_FILE,
                episode_record,
            )

            append_jsonl(
                MANIFEST_FILE,
                {
                    "timestamp": now_iso(),
                    "type": "play",
                    "url": url,
                    "vod_id": vod_id,
                    "sid": sid,
                    "nid": nid,
                    "stream_url_found": bool(
                        stream_url
                    ),
                    "html_file": html_file,
                },
            )

            completed_urls.add(url)

            save_state(
                completed_urls,
                detail_urls,
                play_urls,
            )

            if stream_url:
                print(
                    f"[PLAY OK] "
                    f"id={vod_id} "
                    f"sid={sid} "
                    f"nid={nid} "
                    f"stream=YES"
                )
            else:
                print(
                    f"[PLAY WARNING] "
                    f"id={vod_id} "
                    f"sid={sid} "
                    f"nid={nid} "
                    f"stream=NOT FOUND"
                )

            await asyncio.sleep(REQUEST_DELAY)

    # --------------------------------------------------------
    # FINISHED
    # --------------------------------------------------------

    save_state(
        completed_urls,
        detail_urls,
        play_urls,
    )

    print()
    print("=" * 70)
    print("CRAWL FINISHED")
    print("=" * 70)
    print(f"Completed URLs : {len(completed_urls)}")
    print(f"Video details  : {len(detail_urls)}")
    print(f"Play pages     : {len(play_urls)}")
    print()
    print(f"Categories : {CATEGORIES_FILE}")
    print(f"Videos     : {VIDEOS_FILE}")
    print(f"Episodes   : {EPISODES_FILE}")
    print(f"Manifest   : {MANIFEST_FILE}")
    print(f"Failures   : {FAILED_FILE}")
    print(f"State      : {STATE_FILE}")
    print(f"HTML       : {HTML_DIR}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())