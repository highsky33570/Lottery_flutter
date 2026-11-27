import json
import re
from pathlib import Path

SOURCE = Path(r"D:\Scrapping\olehdtv-html\videos-repaired-preview.jsonl")
HTML_DIR = Path(r"D:\Scrapping\olehdtv-html\html")
OUTPUT = Path(r"D:\Scrapping\olehdtv-html\videos-clean.jsonl")

INVALID_IDS = {
    "11134", "11139", "11140", "11141",
    "11142", "11147", "11149", "11154",
}

CATEGORY_NAMES = {
    "1": "电影",
    "2": "连续剧",
    "3": "综艺",
    "4": "动漫",
    "5": "午夜影院",
    "6": "VIP蓝光影院",
    "13": "体育直播",
    "14": "短剧",
}

# Index detail HTML once.
html_index = {}

for path in HTML_DIR.glob(
    "index.php_vod_detail_id_*.html_*.html"
):
    m = re.search(
        r"index\.php_vod_detail_id_(\d+)",
        path.name,
    )
    if m:
        html_index[m.group(1)] = path

category_pattern = re.compile(
    r'<li[^>]*class=["\'][^"\']*\bactive\b[^"\']*["\'][^>]*>'
    r'\s*<a[^>]*href=["\']/index\.php/vod/type/id/(\d+)\.html["\']',
    re.I | re.S,
)

total_input = 0
written = 0
excluded = 0
category_missing = 0
counts = {}

with SOURCE.open("r", encoding="utf-8") as src, \
     OUTPUT.open("w", encoding="utf-8", newline="\n") as out:

    for line in src:
        if not line.strip():
            continue

        row = json.loads(line)
        total_input += 1

        vod_id = str(row.get("vod_id"))

        # Exclude the 8 verified System Error records.
        if vod_id in INVALID_IDS:
            excluded += 1
            continue

        category_id = None
        category_name = None

        html_path = html_index.get(vod_id)

        if html_path:
            page = html_path.read_text(
                encoding="utf-8",
                errors="ignore",
            )

            match = category_pattern.search(page)

            if match:
                category_id = match.group(1)
                category_name = CATEGORY_NAMES.get(
                    category_id
                )

        if category_id is None:
            category_missing += 1
        else:
            counts[category_id] = (
                counts.get(category_id, 0) + 1
            )

        # Put category at top level for easier VPlayer import.
        final_row = {
            "vod_id": row.get("vod_id"),
            "category_id": (
                int(category_id)
                if category_id is not None
                else None
            ),
            "category_name": category_name,

            "title": row.get("title"),
            "poster_url": row.get("poster_url"),
            "description": row.get("description"),

            "metadata": row.get("metadata", {}),

            "play_urls": row.get("play_urls", []),

            "source_url": row.get("url"),
            "collected_at": row.get("collected_at"),
        }

        out.write(
            json.dumps(
                final_row,
                ensure_ascii=False,
            ) + "\n"
        )

        written += 1

print("=" * 60)
print("FINAL VIDEO DATASET")
print("=" * 60)
print("INPUT RECORDS:     ", total_input)
print("VALID WRITTEN:     ", written)
print("SYSTEM ERRORS SKIP:", excluded)
print("CATEGORY MISSING:  ", category_missing)
print()

for cid in sorted(counts, key=int):
    print(
        f"CATEGORY {cid:>2} "
        f"{CATEGORY_NAMES.get(cid, '?'):<12} "
        f"{counts[cid]}"
    )

print()
print("OUTPUT:")
print(OUTPUT)
print("=" * 60)
