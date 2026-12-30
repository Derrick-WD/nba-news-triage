# -*- coding: utf-8 -*-
"""导出最终模型参数为 JSON，供网页离线推理使用"""
import json, numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from train_eval import load, make_model, X_of, SEED

df = load(); tr = df[df.split == "train"].reset_index(drop=True)
m = make_model("full"); m.fit(X_of("full", tr), tr.label.values)
ct = m.named_steps["prep"]; clf = m.named_steps["clf"]
tfidf = ct.named_transformers_["tfidf"]
scaler = ct.named_transformers_["ctx"].named_transformers_["num"]
vocab = tfidf.vocabulary_
idf = tfidf.idf_
n_txt = len(vocab)
coef = clf.coef_[0]
# ColumnTransformer 输出顺序：先 ctx 的 9 个数值列，再 tfidf
ctx_names = ["hour_sin","hour_cos","wd_sin","wd_cos","headline_chars","headline_words","has_number","has_question","has_colon"]
coef_ctx = coef[:9]; coef_txt = coef[9:9+n_txt]
assert len(coef_txt) == n_txt
tokens = [None] * len(vocab)
for _t, _i in vocab.items():
    tokens[_i] = _t
assert all(tokens) and tokens == list(tfidf.get_feature_names_out())
model = {
  "version": "v9 / sklearn LogisticRegression (TF-IDF 1-2gram + context)",
  "threshold": 0.58,
  "intercept": float(clf.intercept_[0]),
  "ctx_names": ctx_names,
  "ctx_mean": [float(x) for x in scaler.mean_],
  "ctx_scale": [float(x) for x in scaler.scale_],
  "coef_ctx": [round(float(x), 5) for x in coef_ctx],
  "tokens": tokens,
  "idf": [round(float(x), 5) for x in idf],
  "coef_txt": [round(float(x), 5) for x in coef_txt],
  "stop_words": sorted(ENGLISH_STOP_WORDS),
  "n_features": n_txt,
}
# 权重仅用于生成线上演示页，不随仓库/提交包分发（课程要求不含本地模型权重）
json.dump(model, open("../.private/model_weights.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
import os
print("model json written:", round(os.path.getsize("classifier/model_weights.json")/1024, 1), "KB; vocab", n_txt)
