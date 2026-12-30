# -*- coding: utf-8 -*-
"""抽检 30 条样本的 NBA 归属与字段完整度（随机种子 42）"""
import random, pandas as pd
df = pd.read_csv("data/nba_news_dataset.csv")
random.seed(42)
samp = df.sample(30, random_state=42).copy()
samp["url_is_nba_section"] = samp["source_url"].str.contains("/nba/", na=False)
samp["headline_nonempty"] = samp["headline"].str.len() > 0
samp["date_valid"] = samp["published_date"].notna()
out = samp[["article_id", "headline", "published_date", "content_type", "byline_type",
            "source_url", "url_is_nba_section", "headline_nonempty", "date_valid"]]
out.to_csv("results/spot_check_30.csv", index=False, encoding="utf-8-sig")
print("抽检 30 条；URL 属 /nba/ 栏目:", int(out.url_is_nba_section.sum()),
      "；标题非空:", int(out.headline_nonempty.sum()), "；日期有效:", int(out.date_valid.sum()))
