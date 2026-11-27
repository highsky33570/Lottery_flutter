import json
import random
import urllib.request
from pathlib import Path

path = Path(r"D:\Scrapping\olehdtv-html\episodes.jsonl")

rows = []
with path.open(encoding="utf-8") as f:
    for line in f:
        if line.strip():
            row = json.loads(line)
            if row.get("stream_url"):
                rows.append(row)

sample = random.sample(rows, min(10, len(rows)))

print(f"Testing {len(sample)} random streams...")
print()

for i, row in enumerate(sample, 1):
    url = row["stream_url"]

    try:
        req = urllib.request.Request(
            url,
            method="HEAD",
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(req, timeout=15) as response:
            print(
                i,
                "OK",
                response.status,
                "vod=" + str(row.get("vod_id")),
                "nid=" + str(row.get("nid")),
                url[:120]
            )

    except Exception as e:
        print(
            i,
            "FAIL",
            type(e).__name__,
            str(e)[:100],
            "vod=" + str(row.get("vod_id")),
            "nid=" + str(row.get("nid")),
            url[:120]
        )
