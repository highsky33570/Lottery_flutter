import json
import re
import html as html_lib
from pathlib import Path
from urllib.parse import unquote

SOURCE = Path(r"D:\Scrapping\olehdtv-html\videos.jsonl")
OUTPUT = Path(r"D:\Scrapping\olehdtv-html\videos-repaired-preview.jsonl")
HTML_DIR = Path(r"D:\Scrapping\olehdtv-html\html")


def clean_text(value):
    if value is None:
        return None

    value = html_lib.unescape(value)
    value = re.sub(r"<[^>]+>", "", value)
    value = value.replace("\xa0", " ")
    value = re.sub(r"\s+", " ", value).strip()

    return value or None


def find_detail_html(vod_id):
    matches = list(
        HTML_DIR.glob(
            f"index.php_vod_detail_id_{vod_id}.html_*.html"
        )
    )

    return matches[0] if matches else None


def extract_title(page):
    # Best source: actual detail-page heading.
    m = re.search(
        r'<h2[^>]*class=["\'][^"\']*\btitle\b[^"\']*["\'][^>]*>'
        r'.*?</script>\s*(.*?)</h2>',
        page,
        re.I | re.S,
    )

    if m:
        value = clean_text(m.group(1))
        if value:
            return value

    # Header title is another clean source.
    m = re.search(
        r'<span[^>]*class=["\'][^"\']*\bhd_tit\b[^"\']*["\'][^>]*>'
        r'(.*?)</span>',
        page,
        re.I | re.S,
    )

    if m:
        value = clean_text(m.group(1))
        if value:
            return value

    # Last fallback: clean SEO <title>.
    m = re.search(r"<title>(.*?)</title>", page, re.I | re.S)

    if m:
        value = clean_text(m.group(1))
        if value:
            value = re.sub(
                r"_超清欧乐影院.*$",
                "",
                value,
            ).strip()
            return value or None

    return None


def extract_primary_poster(page, vod_id):
    # Target the main detail poster, not recommendation cards.
    patterns = [
        rf'<a[^>]*class=["\'][^"\']*vodlist_thumb[^"\']*["\'][^>]*'
        rf'dids=["\']{re.escape(str(vod_id))}["\'][^>]*'
        rf'data-original=["\']([^"\']+)["\']',

        rf'<a[^>]*dids=["\']{re.escape(str(vod_id))}["\'][^>]*'
        rf'class=["\'][^"\']*vodlist_thumb[^"\']*["\'][^>]*'
        rf'data-original=["\']([^"\']+)["\']',

        r'<div[^>]*class=["\'][^"\']*bgi_box[^"\']*["\'][^>]*>.*?'
        r'background-image\s*:\s*url\(([^)]+)\)',
    ]

    for pattern in patterns:
        m = re.search(pattern, page, re.I | re.S)

        if m:
            value = html_lib.unescape(m.group(1))
            value = value.strip(" \"'")
            if value:
                return value

    return None


def extract_year(page):
    m = re.search(
        r'年份：</span>\s*<a[^>]*>(.*?)</a>',
        page,
        re.I | re.S,
    )
    return clean_text(m.group(1)) if m else None


def extract_area(page):
    m = re.search(
        r'地区：</span>\s*<a[^>]*>(.*?)</a>',
        page,
        re.I | re.S,
    )
    return clean_text(m.group(1)) if m else None


def extract_type(page):
    m = re.search(
        r'类型：</span>\s*(.*?)(?:<span[^>]*class=["\']split_line)',
        page,
        re.I | re.S,
    )
    return clean_text(m.group(1)) if m else None


def extract_permission(page):
    m = re.search(
        r'权限：</span>\s*<span[^>]*>(.*?)</span>',
        page,
        re.I | re.S,
    )
    return clean_text(m.group(1)) if m else None


def extract_status(page):
    m = re.search(
        r'<span>状态：</span>\s*'
        r'<span[^>]*class=["\'][^"\']*data_style[^"\']*["\'][^>]*>'
        r'(.*?)</span>',
        page,
        re.I | re.S,
    )
    return clean_text(m.group(1)) if m else None


def extract_people(page, label, url_part):
    pattern = (
        rf'<li[^>]*class=["\'][^"\']*data[^"\']*["\'][^>]*>'
        rf'\s*<span>{re.escape(label)}：</span>'
        rf'(.*?)</li>'
    )

    m = re.search(pattern, page, re.I | re.S)

    if not m:
        return []

    block = m.group(1)

    people = []

    for href, text in re.findall(
        r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
        block,
        re.I | re.S,
    ):
        if url_part not in href:
            continue

        value = clean_text(text)

        if value and value not in people:
            people.append(value)

    return people


def extract_description(page):
    # Prefer full plot description.
    m = re.search(
        r'<div[^>]*class=["\'][^"\']*content_desc\s+full_text[^"\']*'
        r'["\'][^>]*>\s*<span>(.*?)</span>',
        page,
        re.I | re.S,
    )

    if m:
        value = clean_text(m.group(1))
        if value:
            return value

    # Visible description fallback.
    m = re.search(
        r'<div[^>]*class=["\'][^"\']*content_desc\s+context[^"\']*'
        r'["\'][^>]*>\s*<span>(.*?)</span>',
        page,
        re.I | re.S,
    )

    if m:
        value = clean_text(m.group(1))
        if value:
            return value

    # Meta description as final fallback.
    m = re.search(
        r'<meta[^>]*name=["\']description["\'][^>]*'
        r'content=["\']([^"\']*)["\']',
        page,
        re.I | re.S,
    )

    return clean_text(m.group(1)) if m else None


def extract_rating(page):
    m = re.search(
        r'<span[^>]*class=["\'][^"\']*star_tips[^"\']*["\'][^>]*>'
        r'(.*?)</span>',
        page,
        re.I | re.S,
    )

    return clean_text(m.group(1)) if m else None


total = 0
html_found = 0
html_missing = 0
titles = 0
posters = 0
years = 0
areas = 0
directors = 0
actors_count = 0
descriptions = 0
ratings = 0


with SOURCE.open("r", encoding="utf-8") as src, \
     OUTPUT.open("w", encoding="utf-8", newline="\n") as out:

    for line in src:
        if not line.strip():
            continue

        row = json.loads(line)
        total += 1

        vod_id = str(row.get("vod_id"))
        html_path = find_detail_html(vod_id)

        if not html_path:
            html_missing += 1
            row["metadata_repair_status"] = "html_missing"
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            continue

        html_found += 1

        page = html_path.read_text(
            encoding="utf-8",
            errors="ignore",
        )

        title = extract_title(page)
        poster = extract_primary_poster(page, vod_id)
        year = extract_year(page)
        area = extract_area(page)
        vod_type = extract_type(page)
        permission = extract_permission(page)
        status = extract_status(page)

        actor_list = extract_people(
            page,
            "主演",
            "/actor/",
        )

        director_list = extract_people(
            page,
            "导演",
            "/director/",
        )

        description = extract_description(page)
        rating = extract_rating(page)

        if title:
            titles += 1

        if poster:
            posters += 1

        if year:
            years += 1

        if area:
            areas += 1

        if director_list:
            directors += 1

        if actor_list:
            actors_count += 1

        if description:
            descriptions += 1

        if rating:
            ratings += 1

        # Preserve important existing crawl fields.
        repaired = {
            "vod_id": row.get("vod_id"),
            "url": row.get("url"),

            "title": title or row.get("title"),

            # Keep one authoritative poster for VPlayer.
            "poster_url": poster,

            "description": description or row.get("description"),

            "metadata": {
                "year": year,
                "area": area,
                "type": vod_type,
                "status": status,
                "permission": permission,
                "rating": rating,
                "director": director_list,
                "actors": actor_list,
            },

            "play_urls": row.get("play_urls", []),

            # Keep provenance/audit information.
            "html_file": str(html_path),
            "collected_at": row.get("collected_at"),
            "metadata_repair_status": "repaired",
        }

        out.write(
            json.dumps(
                repaired,
                ensure_ascii=False,
            ) + "\n"
        )


print("=" * 60)
print("METADATA REPAIR PREVIEW COMPLETE")
print("=" * 60)
print("TOTAL VIDEOS:       ", total)
print("HTML FOUND:         ", html_found)
print("HTML MISSING:       ", html_missing)
print("TITLE FOUND:        ", titles)
print("PRIMARY POSTER:     ", posters)
print("YEAR FOUND:         ", years)
print("AREA FOUND:         ", areas)
print("DIRECTOR FOUND:     ", directors)
print("ACTORS FOUND:       ", actors_count)
print("DESCRIPTION FOUND:  ", descriptions)
print("RATING FOUND:       ", ratings)
print()
print("OUTPUT:")
print(OUTPUT)
print("=" * 60)
