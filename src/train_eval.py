# -*- coding: utf-8 -*-
"""三档阶梯对照 + 阈值选择 + 5 折稳定性 + 分组审计 + 错例导出。
一键复现: python src/train_eval.py
输入: data/nba_news_dataset.csv
输出: results/*.csv, results/metrics.json
"""
import json, warnings
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (confusion_matrix, precision_score, recall_score,
                             f1_score, precision_recall_fscore_support)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")
SEED = 42
COST_FN, COST_FP = 5, 1   # 漏掉重点线索代价 : 误报代价

def load():
    df = pd.read_csv("data/nba_news_dataset.csv")
    df["hour_sin"] = np.sin(2 * np.pi * df["published_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["published_hour"] / 24)
    df["wd_sin"] = np.sin(2 * np.pi * df["weekday"] / 7)
    df["wd_cos"] = np.cos(2 * np.pi * df["weekday"] / 7)
    return df

# 仅使用“发布前 / 到达编辑台那一刻”可得的信息：
# 发布时段、星期、标题长度与标点形式。署名(byline)、编辑 topic、contributor 属成稿后信息，
# 不入模，只在分组审计中作为分组维度检验偏差。
CTX_NUM = ["hour_sin", "hour_cos", "wd_sin", "wd_cos",
           "headline_chars", "headline_words", "has_number", "has_question", "has_colon"]
CTX_CAT = []

def ctx_block():
    return ColumnTransformer([("num", StandardScaler(), CTX_NUM)])

def make_model(kind):
    if kind == "dummy":
        return DummyClassifier(strategy="most_frequent")
    if kind == "context":
        return Pipeline([("prep", ctx_block()),
                         ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEED))])
    if kind == "text":
        return Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=8000,
                                                   sublinear_tf=True, stop_words="english")),
                         ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEED))])
    if kind == "full":
        ct = ColumnTransformer([
            ("ctx", ctx_block(), CTX_NUM),
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=8000,
                                      sublinear_tf=True, stop_words="english"), "headline"),
        ])
        return Pipeline([("prep", ct),
                         ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEED))])
    raise ValueError(kind)

def metrics(y, p, thr=0.5):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    prec, rec, f1, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
    pm, rm, fm, _ = precision_recall_fscore_support(y, pred, average="macro", zero_division=0)
    return dict(tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
                precision=round(prec, 4), recall=round(rec, 4),
                macro_precision=round(pm, 4), macro_recall=round(rm, 4), macro_f1=round(fm, 4))

def pick_threshold(y, p):
    """在训练集 OOF 概率上选阈值：最大化 Macro-F1，平局取更接近 0.5 者。
    另返回按业务代价(FN:FP=5:1)最小化的阈值，供报告中做代价对照。"""
    best_f1, best_thr, best_cost, cost_thr = -1, 0.5, None, 0.5
    for thr in np.arange(0.05, 0.96, 0.01):
        pred = (p >= thr).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        f1 = f1_score(y, pred, average="macro", zero_division=0)
        if f1 > best_f1 + 1e-12 or (abs(f1 - best_f1) <= 1e-12 and abs(thr - 0.5) < abs(best_thr - 0.5)):
            best_f1, best_thr = f1, round(float(thr), 2)
        cost = COST_FN * fn + COST_FP * fp
        if best_cost is None or cost < best_cost:
            best_cost, cost_thr = cost, round(float(thr), 2)
    return best_thr, cost_thr

def X_of(kind, d):
    return d["headline"] if kind == "text" else d

def cv_metrics(kind, df_tr, folds=5):
    y = df_tr["label"].values
    skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=SEED)
    f1s, oof = [], np.zeros(len(df_tr))
    for tr_idx, va_idx in skf.split(df_tr, y):
        m = make_model(kind)
        m.fit(X_of(kind, df_tr.iloc[tr_idx]), y[tr_idx])
        p = m.predict_proba(X_of(kind, df_tr.iloc[va_idx]))[:, 1] if kind != "dummy" else np.zeros(len(va_idx))
        if kind == "dummy":
            p = np.full(len(va_idx), 0.0)
        oof[va_idx] = p
        pred = (p >= 0.5).astype(int)
        f1s.append(f1_score(y[va_idx], pred, average="macro", zero_division=0))
    oof = np.asarray(oof)
    return float(np.mean(f1s)), float(np.std(f1s)), oof

def main():
    df = load()
    tr = df[df["split"] == "train"].reset_index(drop=True)
    te = df[df["split"] == "test"].reset_index(drop=True)
    y_tr, y_te = tr["label"].values, te["label"].values

    rows, oof_store, test_probs = [], {}, {}
    for kind, name in [("dummy", "最笨基线（多数类）"),
                       ("context", "仅上下文基线"),
                       ("text", "纯文本（消融）"),
                       ("full", "上下文 + 文本（最终方案）")]:
        cv_mean, cv_std, oof = cv_metrics(kind, tr)
        if kind == "dummy":
            thr, cost_thr = 0.5, 0.5
        else:
            thr, cost_thr = pick_threshold(y_tr, oof)
        m = make_model(kind)
        m.fit(X_of(kind, tr), y_tr)
        p_te = m.predict_proba(X_of(kind, te))[:, 1] if kind != "dummy" else np.zeros(len(te))
        res05 = metrics(y_te, p_te, 0.5)
        res = metrics(y_te, p_te, thr)
        rows.append({
            "tier": name, "kind": kind, "threshold": thr, "cost_threshold": cost_thr,
            "cv_macro_f1_mean": round(cv_mean, 4), "cv_macro_f1_std": round(cv_std, 4),
            "test_macro_f1@0.5": res05["macro_f1"], "test_precision@0.5": res05["precision"], "test_recall@0.5": res05["recall"],
            "test_macro_f1": res["macro_f1"], "test_precision": res["precision"], "test_recall": res["recall"],
            "tn": res["tn"], "fp": res["fp"], "fn": res["fn"], "tp": res["tp"],
        })
        oof_store[kind] = oof
        test_probs[kind] = p_te
        print(f"{name}: thr={thr} CV-F1={cv_mean:.3f}±{cv_std:.3f} "
              f"test P={res['precision']:.3f} R={res['recall']:.3f} MacroF1={res['macro_f1']:.3f} "
              f"CM(tn,fp,fn,tp)=({res['tn']},{res['fp']},{res['fn']},{res['tp']})", flush=True)

    ladder = pd.DataFrame(rows)
    ladder.to_csv("results/ladder_table.csv", index=False, encoding="utf-8-sig")

    # 混淆矩阵（最终方案）
    best = ladder[ladder["kind"] == "full"].iloc[0]
    cm = pd.DataFrame([[best["tn"], best["fp"]], [best["fn"], best["tp"]]],
                      index=["真实:常规(0)", "真实:重点(1)"], columns=["预测:常规(0)", "预测:重点(1)"])
    cm.to_csv("results/confusion_matrix.csv", encoding="utf-8-sig")

    # 阈值-代价对照表（最终方案，测试集，仅用于报告讨论，不用于选阈值）
    m_full = make_model("full"); m_full.fit(X_of("full", tr), y_tr)
    p_full = m_full.predict_proba(X_of("full", te))[:, 1]
    tr_rows = []
    for t in [0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6]:
        r = metrics(y_te, p_full, t)
        tr_rows.append(dict(threshold=t, precision=r["precision"], recall=r["recall"],
                            macro_f1=r["macro_f1"], fn=r["fn"], fp=r["fp"],
                            cost=COST_FN * r["fn"] + COST_FP * r["fp"]))
    pd.DataFrame(tr_rows).to_csv("results/threshold_tradeoff.csv", index=False, encoding="utf-8-sig")

    # 测试集逐条预测
    pred_te = pd.DataFrame({
        "article_id": te["article_id"], "headline": te["headline"], "published_date": te["published_date"],
        "byline_type": te["byline_type"], "content_type": te["content_type"], "label": y_te,
        "prob_full": test_probs["full"].round(4), "prob_context": test_probs["context"].round(4),
        "prob_text": test_probs["text"].round(4),
        "pred_full": (test_probs["full"] >= best["threshold"]).astype(int),
    })
    pred_te["outcome"] = np.where((pred_te.label == 1) & (pred_te.pred_full == 1), "TP",
                          np.where((pred_te.label == 0) & (pred_te.pred_full == 1), "FP",
                          np.where((pred_te.label == 1) & (pred_te.pred_full == 0), "FN", "TN")))
    pred_te.to_csv("results/predictions_test.csv", index=False, encoding="utf-8-sig")

    # 分组审计（最终方案、最终阈值）
    pred = pred_te["pred_full"].values
    def grp_stats(sub):
        y, pr = sub["label"].values, sub["pred_full"].values
        tn, fp, fn, tp = confusion_matrix(y, pr, labels=[0, 1]).ravel()
        prec = tp / (tp + fp) if (tp + fp) else 0
        rec = tp / (tp + fn) if (tp + fn) else 0
        fpr = fp / (fp + tn) if (fp + tn) else 0
        fnr = fn / (fn + tp) if (fn + tp) else 0
        return dict(n=len(sub), pos=int(sub["label"].sum()), tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
                    fp_rate=round(fpr, 3), fn_rate=round(fnr, 3), precision=round(prec, 3), recall=round(rec, 3),
                    macro_f1=round(f1_score(y, pr, average="macro", zero_division=0), 3))
    groups = []
    for g, sub in pred_te.groupby("byline_type"):
        groups.append(dict(dimension="署名来源 byline_type", group=g, **grp_stats(sub)))
    # 标题长度分组
    pred_te["len_bucket"] = pd.cut(pred_te["headline"].str.len(), [0, 45, 70, 200], labels=["短(<=45)", "中(46-70)", "长(>70)"])
    for g, sub in pred_te.groupby("len_bucket", observed=True):
        groups.append(dict(dimension="标题长度", group=str(g), **grp_stats(sub)))
    # 发布日（周内/周末）
    pred_te["is_weekend"] = pd.to_datetime(pred_te["published_date"]).dt.weekday >= 5
    for g, sub in pred_te.groupby("is_weekend"):
        groups.append(dict(dimension="发布日类型", group="周末" if g else "工作日", **grp_stats(sub)))
    audit = pd.DataFrame(groups)
    audit.to_csv("results/group_audit.csv", index=False, encoding="utf-8-sig")

    # 测试集错误案例
    errs = pred_te[pred_te.outcome.isin(["FP", "FN"])].sort_values("prob_full", ascending=False)
    errs.to_csv("results/error_cases.csv", index=False, encoding="utf-8-sig")

    # 保存训练集 OOF 预测，供错例抽查（开发集）使用
    oof_df = pd.DataFrame({"article_id": tr["article_id"], "headline": tr["headline"],
                           "content_type": tr["content_type"], "label": y_tr,
                           "prob_oof_full": np.round(oof_store["full"], 4)})
    oof_df.to_csv("results/predictions_train_oof.csv", index=False, encoding="utf-8-sig")

    # 20 条错例清单：测试集全部错误 + 开发集 OOF 中置信度最高的同向错误
    te_err = pred_te[pred_te.outcome.isin(["FP", "FN"])].copy()
    te_err["split"] = "test"
    oof_pred = (oof_df["prob_oof_full"] >= best["threshold"]).astype(int)
    oof_df["outcome"] = np.where((oof_df.label == 1) & (oof_pred == 1), "TP",
                        np.where((oof_df.label == 0) & (oof_pred == 1), "FP",
                        np.where((oof_df.label == 1) & (oof_pred == 0), "FN", "TN")))
    dev_err = oof_df[oof_df.outcome.isin(["FP", "FN"])].copy()
    dev_err["split"] = "train_oof"
    dev_err["prob_full"] = dev_err["prob_oof_full"]
    cols_common = ["article_id", "headline", "content_type", "label", "prob_full", "outcome", "split"]
    err20 = pd.concat([te_err[cols_common], dev_err[cols_common]]).head(24)
    err20.to_csv("results/error_cases_20.csv", index=False, encoding="utf-8-sig")

    out = dict(
        seed=SEED, cost_fn=COST_FN, cost_fp=COST_FP,
        n_total=int(len(df)), n_train=int(len(tr)), n_test=int(len(te)),
        pos_train=int(y_tr.sum()), pos_test=int(y_te.sum()),
        cutoff="2026-12-20", threshold_final=float(best["threshold"]),
        ladder=ladder.to_dict(orient="records"),
        confusion_final=dict(tn=int(best["tn"]), fp=int(best["fp"]), fn=int(best["fn"]), tp=int(best["tp"])),
        macro_f1_final=float(best["test_macro_f1"]),
        n_errors=int(len(errs)), n_fp=int((pred_te.outcome == "FP").sum()), n_fn=int((pred_te.outcome == "FN").sum()),
    )
    json.dump(out, open("results/metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\nSaved results/*.csv, results/metrics.json")

if __name__ == "__main__":
    main()
