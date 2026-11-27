import re
from pathlib import Path
from collections import Counter

HTML_DIR = Path(r"D:\Scrapping\olehdtv-html\html")

files = list(
    HTML_DIR.glob("index.php_vod_detail_id_*.html_*.html")
)

pattern = re.compile(
    r'<li[^>]*class=["\'][^"\']*\bactive\b[^"\']*["\'][^>]*>'
    r'\s*<a[^>]*href=["\']/index\.php/vod/type/id/(\d+)\.html["\'][^>]*>'
    r'(.*?)</a>',
    re.I | re.S,
)

def clean(value):
    return re.sub(r"<[^>]+>", "", value).strip()

counts = Counter()
missing = []

for path in files:
    page = path.read_text(
        encoding="utf-8",
        errors="ignore",
    )

    matches = pattern.findall(page)

    unique = []
    for category_id, category_name in matches:
        item = (category_id, clean(category_name))
        if item not in unique:
            unique.append(item)

    if unique:
        counts[unique[0]] += 1
    else:
        m = re.search(
            r"index\.php_vod_detail_id_(\d+)",
            path.name,
        )
        missing.append(m.group(1) if m else path.name)

print("=" * 60)
print("CATEGORY AUDIT")
print("=" * 60)
print("TOTAL DETAIL HTML:", len(files))
print("CATEGORY FOUND:   ", sum(counts.values()))
print("CATEGORY MISSING: ", len(missing))
print()

for (category_id, category_name), count in sorted(
    counts.items(),
    key=lambda x: int(x[0][0]),
):
    print(
        f"{category_id:>2}  "
        f"{category_name:<15} "
        f"{count}"
    )

if missing:
    print()
    print("FIRST MISSING IDs:")
    print(", ".join(missing[:30]))

print("=" * 60)
