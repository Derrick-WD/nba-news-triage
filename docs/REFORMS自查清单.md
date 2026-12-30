# REFORMS 精简自查清单（课程适配版）· 自检记录

> 对照课程下发的 10 项自查条目，逐项给出本项目的核查结果。✅=已完成且有证据；🟡=需本人补最后一步（已备工具）。

| # | 条目 | 状态 | 证据 / 说明 |
|---|---|---|---|
| 1 | 目标与岗位对齐：MODEL_CARD 写清岗位、具体决定、禁止用途，不夸大因果 | ✅ | MODEL_CARD.md §1、§6；报告第九章 |
| 2 | 数据来源与偏差透明：平台、时间窗、观察窗、抽检、偏差 | ✅ | DATA_CARD.md §2、§6；`results/spot_check_30.csv`（30 条抽检） |
| 3 | 分析单元与标签清楚：一行代表什么、正负例、打标规则可核查 | ✅ | DATA_CARD.md §1、§5；759 条，正例 208（27.4%） |
| 4 | 零目标泄漏：字段表核对，无预测时刻之后的数据入 X | ✅ | DATA_CARD.md §4；`src/train_eval.py` CTX_NUM 仅发布前字段，byline 只做审计分组 |
| 5 | 切分防泄漏：按时间/分组切分，近重复已排查 | ✅ | 时间切分 2026-12-20；标题规范化去重；近重复见 §6 说明 |
| 6 | 预处理隔离与锁死测试集：拟合只在训练集，调参在开发集 | ✅ | Pipeline 每折独立拟合；阈值用训练 OOF；测试集仅评一次 |
| 7 | 基线对照与完整指标：三档同测试集 + 混淆矩阵 + P/R/Macro-F1 + 分子分母 + 阈值理由 | ✅ | `results/ladder_table.csv`、`confusion_matrix.csv`、`threshold_tradeoff.csv` |
| 8 | 算法审计与人机盲测：≥1 维度分组误差；20 条盲测如实记录（≥1 例盲信/纠偏） | 🟡 分组审计✅ / 盲测待本人执行 | `results/group_audit.csv`（署名来源/标题长度/发布日 3 维度）；盲测工具 `docs/blind_test_tool.html` 与样本 `results/blind_test_20.csv` 已备，**必须由本人真实完成并导出 CSV/PDF 凭证**，不得代填 |
| 9 | 一键复现与依赖锁：README 一条命令复算，固定种子，注明依赖 | ✅ | `python src/train_eval.py`；seed 42；requirements.txt |
| 10 | 隐私与凭证脱敏：无 API Key、Cookie、账号密码、联系方式；无大目录 | ✅ | 署名仅保留类型；无 `.venv/node_modules`；仓库仅代码与公开数据（< 6 MB） |

## 复核备注
- 已知边界：仅 ESPN 英文源、按相关度采样（非全量）；标签为稿件类型而非传播量；3 条纯英文/跨栏目样本已在抽检中标注。
- 盲测完成后：把 `results/blind_test_record.csv` 放入 `results/`，运行 `python src/build_report.py`，报告第八章与 PPT 第 8 页会自动填入人工 vs 模型对比与改判案例，同时把第 8 项状态改为 ✅。
