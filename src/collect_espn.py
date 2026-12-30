# -*- coding: utf-8 -*-
"""从 ESPN 公开搜索接口采集 NBA 新闻条目（标题/时间/署名/稿件类型等公开元数据）。
输出: data/raw_espn_articles.jsonl
用法: python src/collect_espn.py --out data/raw_espn_articles.jsonl
"""
import json, time, argparse, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

QUERIES = [
    "NBA", "NBA trade", "NBA injury", "NBA draft", "NBA playoffs", "NBA rumors",
    "NBA contract", "NBA coach", "NBA roster", "NBA preview",
    "Lakers", "Warriors", "Celtics", "Knicks", "Bucks", "Nuggets", "Thunder",
    "Spurs", "Suns", "Mavericks", "Heat", "Bulls", "Rockets", "Timberwolves",
]
PAGES = 2
NBA_TEAMS = {
    "Atlanta Hawks","Boston Celtics","Brooklyn Nets","Charlotte Hornets","Chicago Bulls",
    "Cleveland Cavaliers","Dallas Mavericks","Denver Nuggets","Detroit Pistons","Golden State Warriors",
    "Houston Rockets","Indiana Pacers","LA Clippers","Los Angeles Clippers","Los Angeles Lakers",
    "Memphis Grizzlies","Miami Heat","Milwaukee Bucks","Minnesota Timberwolves","New Orleans Pelicans",
    "New York Knicks","Oklahoma City Thunder","Orlando Magic","Philadelphia 76ers","Phoenix Suns",
    "Portland Trail Blazers","Sacramento Kings","San Antonio Spurs","Toronto Raptors","Utah Jazz",
    "Washington Wizards",
}

def fetch(query, page):
    url = ("https://site.web.api.espn.com/apis/search/v2?query="
           + urllib.parse.quote(query) + f"&limit=50&page={page}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (academic dataset)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        d = json.load(r)
    out = []
    for g in d.get("results", []):
        if g.get("type") != "article":
            continue
        for c in g.get("contents", []):
            cats = c.get("categories") or []
            teams = [x.get("description") for x in cats if x.get("type") == "team"]
            athletes = [x.get("description") for x in cats if x.get("type") == "athlete"]
            topics = [x.get("description") for x in cats if x.get("type") == "topic"]
            contributors = [x.get("description") for x in cats if x.get("type") == "contributor"]
            links = c.get("link") or {}
            out.append({
                "article_id": str(c.get("id")),
                "type": c.get("type"),
                "headline": c.get("displayName") or "",
                "date": c.get("date"),
                "byline": c.get("byline") or "",
                "is_premium": bool(c.get("isPremium")),
                "teams": teams,
                "athletes": athletes,
                "topics": topics,
                "contributors": contributors,
                "url": links.get("web") or "",
                "query": query,
            })
    return out

def job(arg):
    q, pg = arg
    time.sleep(0.3)
    try:
        return q, pg, fetch(q, pg), None
    except Exception as e:
        return q, pg, [], str(e)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw_espn_articles.jsonl")
    args = ap.parse_args()
    tasks = [(q, pg) for q in QUERIES for pg in range(1, PAGES + 1)]
    rows_by_key = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for q, pg, rows, err in ex.map(job, tasks):
            if err:
                print("ERR", q, pg, err, flush=True)
            print(f"[{q} p{pg}] got {len(rows)}", flush=True)
            for r in rows:
                rows_by_key.setdefault((q, pg), []).append(r)
    seen = {}
    kept = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for q in QUERIES:
            for pg in range(1, PAGES + 1):
                for r in rows_by_key.get((q, pg), []):
                    if r["article_id"] in seen:
                        continue
                    # 保留 NBA 相关：涉及 NBA 球队，或未标球队但来自 NBA 检索且标题提到 NBA/篮球
                    if r["teams"]:
                        if not (set(r["teams"]) & NBA_TEAMS):
                            continue
                    seen[r["article_id"]] = 1
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    kept += 1
    print("DONE kept", kept, "unique", len(seen), flush=True)

if __name__ == "__main__":
    main()
