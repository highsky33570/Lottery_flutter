import json
from pathlib import Path

root = Path(r"C:\Scrapping\278250")

g = json.load(open(root / "games.json", encoding="utf-8"))
print("GROUPS:")
for grp in g["data"]:
    codes = [x["code"] for x in grp["games"][:8]]
    more = "..." if len(grp["games"]) > 8 else ""
    print(f"  {grp['groupId']:4} {grp['groupName']}: {len(grp['games'])} -> {codes}{more}")

for code in ["FCSSQ", "JISUSSC", "YGSSC", "CJDLT"]:
    p = root / "draws" / f"{code}.jsonl"
    print("==== DRAW", code, "sizeMB", round(p.stat().st_size / 1e6, 2), "exists", p.exists())
    if not p.exists():
        continue
    with p.open(encoding="utf-8") as f:
        line = f.readline()
    print(json.dumps(json.loads(line), ensure_ascii=False, indent=2)[:1000])

for kind in ["miss", "forecast", "liveUrl"]:
    p = root / kind / "FCSSQ.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    print("====", kind, "FCSSQ top keys", list(d.keys()))
    print(json.dumps(d, ensure_ascii=False)[:700])
    print()

arts = sorted((root / "articles").glob("*.json"))
print("articles files", len(arts))
for a in arts[:8]:
    print(" ", a.name, a.stat().st_size)

hot = json.loads((root / "site" / "hot.json").read_text(encoding="utf-8"))
print("HOT keys", hot.keys() if isinstance(hot, dict) else type(hot))
print(json.dumps(hot, ensure_ascii=False)[:900])

s = json.load(open(root / "summary.json", encoding="utf-8"))
totals = s.get("draw_totals", {})
print("total draws sum", sum(v["total"] for v in totals.values()))
print("phases", s["phases_done"])
print("game_count", s["game_count"])

# Types distribution
flat = json.load(open(root / "games_flat.json", encoding="utf-8"))
from collections import Counter

print("types", Counter(x["type"] for x in flat))
print("groups", Counter(x["group_name"] for x in flat))
