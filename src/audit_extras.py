# -*- coding: utf-8 -*-
"""导出可解释性特征 + 20 条错例归因 + 20 条盲测材料。
用法: python src/audit_extras.py
"""
import json, numpy as np, pandas as pd
from train_eval import load, make_model, X_of, SEED

def main():
    df = load()
    tr = df[df.split == "train"].reset_index(drop=True)
    te = df[df.split == "test"].reset_index(drop=True)
    y_tr = tr.label.values
    m = make_model("full"); m.fit(X_of("full", tr), y_tr)
    ct = m.named_steps["prep"]; clf = m.named_steps["clf"]
    names = []
    for name, trans, cols in ct.transformers_:
        if name == "ctx":
            names += [f"ctx::{c}" for c in cols]
        elif name == "tfidf":
            names += [f"txt::{w}" for w in trans.get_feature_names_out()]
    coef = clf.coef_[0]
    order = np.argsort(coef)
    top = pd.DataFrame({
        "feature": [names[i] for i in order[:20][::-1]] + [names[i] for i in order[-25:][::-1]],
        "coef": [round(float(coef[i]), 4) for i in order[:20][::-1]] + [round(float(coef[i]), 4) for i in order[-25:][::-1]],
        "direction": ["负向(偏常规)"] * 20 + ["正向(偏重点)"] * 25,
    })
    top.to_csv("results/top_features.csv", index=False, encoding="utf-8-sig")

    # 错例归因
    err = pd.read_csv("results/error_cases_20.csv")
    def reason(row):
        h = str(row["headline"]).lower()
        if row["outcome"] == "FN":
            if any(k in h for k in ["why ", "most ", "biggest", "what ", "case for", "lesson", "compare", "intriguing"]):
                return "评论/盘点型深度稿：缺少交易/签约/伤病等硬事件词，模型按资讯稿处理"
            if any(k in h for k in ["gift", "turns back", "class", "nigeria", "medal", "christmas"]):
                return "人物/场外故事型深度稿：标题像花絮，文本特征未覆盖"
            if any(k in h for k in ["trade", "draft", "extension", "contract", "tanking", "lottery", "preview"]):
                return "分析型稿件：标题与快讯/前瞻高度相似，只靠标题分不开"
            return "深度稿标题偏叙述性，事件词弱"
        else:
            if any(k in h for k in ["feds:", "execs:", "jenkins:", "scandal", "investigation", "gambling"]):
                return "快讯标题含调查/评论性词，被误判为深度稿"
            if any(k in h for k in ["sources:", "land", "blockbuster", "trade"]):
                return "重磅交易快讯：标题句式与深度稿相似（含 Sources / 评价性词）"
            return "快讯标题较长且带分析性措辞"
    err["attribution"] = err.apply(reason, axis=1)
    err.to_csv("results/error_cases_20_annotated.csv", index=False, encoding="utf-8-sig")

    # 盲测 20 条：从测试集分层抽取（10 正例 + 10 负例，负例覆盖 recap/preview/headlinenews）
    pos = te[te.label == 1].sample(10, random_state=SEED)
    neg = te[te.label == 0].groupby("content_type", group_keys=False).apply(
        lambda g: g.sample(10 // 3 + (1 if g.name in ("recap", "preview") else 0), random_state=SEED))
    neg = neg.head(10)
    blind = pd.concat([pos.assign(bucket="pos"), neg.assign(bucket="neg")]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    blind["blind_id"] = [f"B{i+1:02d}" for i in range(len(blind))]
    # 复用训练好的模型概率
    probs = m.predict_proba(X_of("full", blind))[:, 1]
    THR = json.load(open("results/metrics.json"))["threshold_final"]
    out = pd.DataFrame({
        "blind_id": blind["blind_id"], "headline": blind["headline"],
        "model_prob": probs.round(4), "model_suggestion": np.where(probs >= THR, "重点线索", "常规流程"),
    })
    out.to_csv("results/blind_test_20.csv", index=False, encoding="utf-8-sig")
    key = pd.DataFrame({"blind_id": blind["blind_id"], "headline": blind["headline"],
                        "true_type": blind["content_type"], "true_label": blind["label"]})
    # 答案单独保管在仓库外，绝不随 GitHub 仓库或学习通提交包分发，防止盲测失真
    key.to_csv("../.private/blind_test_answer_key_DO_NOT_OPEN.csv", index=False, encoding="utf-8-sig")
    print("top features / error attribution / blind test 20 written")
    print("positive in blind:", int(blind.label.sum()), "threshold:", THR)

if __name__ == "__main__":
    main()
