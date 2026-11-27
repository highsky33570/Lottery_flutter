import json
import re
import shutil
import urllib.request
from pathlib import Path

EPISODES = Path(r"D:\Scrapping\olehdtv-html\episodes.jsonl")

def extract_player_data(html):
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


# These are ONLY the 14 records previously confirmed as Redis errors.
targets = {
    ("19987", "1", "14"),
    ("19987", "1", "15"),
    ("19987", "1", "16"),
    ("19987", "1", "17"),
    ("19987", "1", "18"),
    ("19987", "1", "19"),
    ("19987", "1", "2"),
    ("19987", "1", "20"),
    ("19987", "1", "21"),
    ("19987", "1", "22"),
    ("19987", "1", "23"),
    ("19987", "1", "24"),
    ("20181", "1", "45"),
    ("20181", "1", "5"),
}

rows = []

with EPISODES.open("r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            rows.append(json.loads(line))

found_targets = 0
recovered = 0
failed = []

for row in rows:
    key = (
        str(row.get("vod_id")),
        str(row.get("sid")),
        str(row.get("nid")),
    )

    if key not in targets:
        continue

    found_targets += 1
    play_url = row.get("play_url")

    print(f"Retrying {key}: {play_url}")

    try:
        req = urllib.request.Request(
            play_url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(req, timeout=30) as response:
            html = response.read().decode("utf-8", "ignore")

        if "MISCONF Redis" in html:
            print("  FAIL - Redis error still present")
            failed.append((key, "Redis error"))
            continue

        player = extract_player_data(html)

        if not player:
            print("  FAIL - player_aaaa not found")
            failed.append((key, "player_aaaa missing"))
            continue

        stream_url = player.get("url")

        if not stream_url:
            print("  FAIL - player URL missing")
            failed.append((key, "player URL missing"))
            continue

        row["stream_url"] = stream_url
        row["player"] = player.get("from")
        row["server"] = player.get("server")

        recovered += 1

        print("  RECOVERED:", stream_url[:120])

    except Exception as e:
        print("  FAIL -", type(e).__name__, str(e))
        failed.append((key, str(e)))


# Only rewrite after all retries are finished.
temp = EPISODES.with_suffix(".jsonl.recovery-temp")

with temp.open("w", encoding="utf-8", newline="\n") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

temp.replace(EPISODES)

print()
print("=" * 60)
print("TARGET RECORDS FOUND:", found_targets)
print("RECOVERED:", recovered)
print("FAILED:", len(failed))

if failed:
    print()
    print("FAILED RECORDS:")
    for item in failed:
        print(item)

print("=" * 60)
