# -*- coding: utf-8 -*-
"""清洗、去重、脱敏并切分数据集。
- 输入: data/raw_espn_articles.jsonl
- 输出: data/nba_news_dataset.csv, data/dataset_summary.json
- 标签: y=1 重点线索（ESPN 稿件类型 story，需派记者做深度稿/重点报道）；y=0 常规流程（headlinenews / preview / recap）
- 切分: 按发布时间切分（<= 2026-12-20 为训练/开发集，> 2026-12-20 为锁死测试集）
"""
import json, re, csv
from collections import Counter
from datetime import datetime

CUTOFF = "2026-12-20"
KEEP_TYPES = {"story", "headlinenews", "preview", "recap"}

# NBA 归属判定：优先看 ESPN 栏目 URL；非 NBA 栏目（NFL/MLB/NHL/博彩等）直接剔除；
# 跨栏目文章需标题或 topic 命中 NBA 实体词表才保留。
OTHER_LEAGUE_URL = ("/nfl/", "/mlb/", "/nhl/", "/wnba/", "/espn/betting", "/soccer/", "/college-")
NBA_HINT = [
    "nba", "basketball", "lakers", "warriors", "celtics", "knicks", "bucks", "nuggets",
    "thunder", "spurs", "suns", "mavericks", "mavs", "heat", "bulls", "rockets",
    "timberwolves", "clippers", "nets", "76ers", "sixers", "grizzlies", "pelicans",
    "hawks", "hornets", "pistons", "pacers", "magic", "wizards", "raptors", "jazz",
    "trail blazers", "blazers", "kings", "cavaliers", "cavs", "golden state",
    "lebron", "curry", "durant", "doncic", "jokic", "giannis", "wembanyama", "tatum",
    "embiid", "anthony davis", "draymond", "kyrie", "harden", "kawhi", "lillard",
    "booker", "zion", "morant", "cunningham", "gilgeous-alexander", "banchero",
    "butler", "sabonis", "porzingis", "billups", "jarrett allen",
]

def is_nba(r):
    url = (r.get("url") or "").lower()
    if any(x in url for x in OTHER_LEAGUE_URL):
        return False
    if "/nba/" in url:
        return True
    hay = (r.get("headline", "") + " " + " ".join(r.get("topics") or [])).lower()
    return any(re.search(r"\b" + re.escape(k) + r"\b", hay) for k in NBA_HINT)

def norm_title(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()

def byline_type(b):
    b = (b or "").strip()
    low = b.lower()
    if not low:
        return "none"
    if low in ("ap", "associated press"):
        return "AP"
    if "data skrive" in low:
        return "DataSkrive"
    if "espn staff" in low or low == "espn":
        return "ESPN_staff"
    if "espn news services" in low:
        return "ESPN_news_services"
    if "nba insiders" in low:
        return "NBA_Insiders"
    return "named_reporter"

def main():
    rows = []
    seen_id, seen_title = set(), set()
    drop = Counter()
    with open("data/raw_espn_articles.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("type") not in KEEP_TYPES:
                drop["type"] += 1; continue
            if not r.get("headline") or not r.get("date"):
                drop["empty"] += 1; continue
            if not is_nba(r):
                drop["non_nba_or_other_league"] += 1; continue
            aid = r["article_id"]
            nt = norm_title(r["headline"])
            if aid in seen_id:
                drop["dup_id"] += 1; continue
            if nt in seen_title:
                drop["dup_title"] += 1; continue
            seen_id.add(aid); seen_title.add(nt)
            dt = datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
            h = r["headline"]
            words = re.findall(r"[A-Za-z0-9'\-]+", h)
            rows.append({
                "article_id": aid,
                "headline": " ".join(h.split()),
                "published_date": dt.strftime("%Y-%m-%d"),
                "published_hour": dt.hour,
                "weekday": dt.weekday(),
                "byline_type": byline_type(r.get("byline")),
                "n_contributors": len(r.get("contributors") or []),
                "n_topics": len(r.get("topics") or []),
                "headline_chars": len(h),
                "headline_words": len(words),
                "has_number": int(bool(re.search(r"\d", h))),
                "has_question": int("?" in h),
                "has_colon": int(":" in h),
                "label": 1 if r["type"] == "story" else 0,
                "content_type": r["type"],
                "split": "train" if dt.strftime("%Y-%m-%d") <= CUTOFF else "test",
                "source_url": r.get("url", ""),
            })
    rows.sort(key=lambda x: (x["published_date"], x["article_id"]))
    cols = list(rows[0].keys())
    with open("data/nba_news_dataset.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

    tr = [r for r in rows if r["split"] == "train"]; te = [r for r in rows if r["split"] == "test"]
    summary = {
        "total_valid": len(rows),
        "dropped": dict(drop),
        "train": len(tr), "train_pos": sum(r["label"] for r in tr),
        "test": len(te), "test_pos": sum(r["label"] for r in te),
        "cutoff": CUTOFF,
        "content_type_dist": dict(Counter(r["content_type"] for r in rows)),
        "train_type_dist": dict(Counter(r["content_type"] for r in tr)),
        "test_type_dist": dict(Counter(r["content_type"] for r in te)),
        "byline_dist": dict(Counter(r["byline_type"] for r in rows)),
        "date_min": rows[0]["published_date"], "date_max": rows[-1]["published_date"],
    }
    json.dump(summary, open("data/dataset_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
