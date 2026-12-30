# NBA 新闻线索分诊分类器（大数据与人工智能 · 分类器建模与评测）

> 组号：**[填写组号]** ｜ 成员：**魏翟（P251012364，25级新闻学4班）**（单人独立完成）｜ 对标岗位：体育资讯平台 NBA 频道 新闻编辑 / 内容运营（招聘来源见 `docs/学习通文本框填报稿.md`）

**一句话**：给定一条 NBA 新闻标题与发布前元数据，判断它应该被当作**重点线索**（值得派记者做深度稿/分析稿）还是**常规流程**（快讯 / 赛前前瞻 / 赛后战报），为编辑台的线索分诊提供可复核的概率提示。

- **数据**：ESPN 公开新闻条目，清洗去重后 **759 条**（训练/开发 570 / 锁死测试 189），标签取自公开稿件类型 `story` vs `headlinenews/preview/recap`。
- **结果**（锁死测试集）：最笨基线 Macro-F1 **0.441** → 仅上下文 **0.880** → 上下文+文本 **0.899**（Precision 0.912 / Recall 0.775，阈值 0.58）。5 折 CV：0.895±0.026。
- **可交互演示（选做加分项，已部署）**：<https://ad36b710c30628df2.app.workbuddy.host/?sharecode=G3ZHZIGFDE> —— 上半区为课堂评测模型（英文标题 → 重点线索概率，可离线复算、附特征贡献），下半区为规则分诊与联网核验演示。演示权重由 `src/export_web_model.py` + `src/make_v9.py` 从数据现场复算生成，**不随仓库分发本地模型权重**。

## 1. 一键复现

```bash
pip install -r requirements.txt
python src/train_eval.py        # 一条命令复算报告核心指标：阶梯表、混淆矩阵、P/R/Macro-F1、分组审计、错例
```

完整重跑（从原始采集到全部结果）：

```bash
bash scripts/run_all.sh
# 依次执行：
# python src/collect_espn.py    # 联网采集（需联网；提交包不含原始未脱敏采集）
# python src/build_dataset.py   # 清洗/去重/脱敏/时间切分 -> data/nba_news_dataset.csv
# python src/train_eval.py      # 三档阶梯对照 + 阈值 + CV + 分组审计 -> results/
# python src/audit_extras.py    # 特征解释 + 24 条错例归因 + 盲测 20 条抽样
# python src/spot_check.py      # 30 条抽检
# python src/make_blind_tool.py # 生成 docs/blind_test_tool.html
# python src/build_cards.py     # 重新生成 DATA_CARD.md / MODEL_CARD.md
# python src/build_report.py    # 重新生成 评测与审计报告.pdf / 汇报演示.pptx
```

固定随机种子 **42**；无 API Key、无付费依赖；复用 `data/nba_news_dataset.csv` 即可完全离线复现全部指标。

## 2. 仓库结构

```
├─ DATA_CARD.md            # 数据集说明卡（按课程模板填实）
├─ MODEL_CARD.md           # 模型说明卡（指标 / 审计 / 盲测 / 边界）
├─ README.md               # 本文件（面向外部读者的作品集首页）
├─ requirements.txt
├─ .gitignore
├─ data/
│  ├─ nba_news_dataset.csv        # 脱敏后的分析表（759 条，含 split）
│  └─ dataset_summary.json
├─ src/                    # 全部脚本（采集 / 构建 / 评估 / 审计 / 报告 / 演示导出）
├─ results/                # 结果表（阶梯对照、混淆矩阵、分组审计、24 条错例归因、盲测样本…）
├─ docs/
│  ├─ 评测与审计报告.pdf / .html
│  ├─ 汇报演示.pptx / 汇报演示稿.pdf / .html
│  ├─ blind_test_tool.html         # 20 条盲测离线工具（先人工、后看模型）
│  ├─ REFORMS自查清单.md
│  ├─ 学习通文本框填报稿.md        # 按课程模板逐项填好 + 现场抽问速答
│  └─ pr_notes/                    # 5 个 Issue / PR 自我复查稿
└─ scripts/
   ├─ run_all.sh                   # 一键全流程
   ├─ create_github_issues.sh      # 用 GitHub API 创建 5 个真实 Issue
   └─ finalize_submission.sh       # 填入组号并生成学习通提交压缩包
```

## 3. 关键结果

| 档位 | 阈值 | Precision | Recall | Macro-F1 | 测试集混淆矩阵（TN / FP / FN / TP） |
|---|---|---|---|---|---|
| 最笨基线（多数类） | 0.50 | 0.000 | 0.000 | 0.441 | 149 / 0 / 40 / 0 |
| 仅上下文基线（时段/星期/标题长度/标点） | 0.53 | 0.821 | 0.800 | 0.880 | 142 / 7 / 8 / 32 |
| 纯文本（TF-IDF，消融） | 0.54 | 0.897 | 0.650 | 0.849 | 146 / 3 / 14 / 26 |
| **上下文 + 文本（最终方案）** | **0.58** | **0.912** | **0.775** | **0.899** | **146 / 3 / 9 / 31** |

- 5 折 CV（训练集内）：0.414±0.001 / 0.872±0.042 / 0.914±0.022 / 0.895±0.026。
- 说明：纯文本在随机 5 折上更好（0.914）但在时间切分测试集掉到 0.849，说明跨时段泛化脆弱；加入上下文后测试集回到 0.899，且误报仅 3 条。
- 阈值：0.58 由训练集 OOF 的 Macro-F1 最优点选出；若按「漏报代价 = 5×误报」的岗位权重，代价最优点在 0.25（Recall 0.900、Precision 0.643、Macro-F1 0.832）。详见 `results/threshold_tradeoff.csv`。

## 4. 防泄漏与切分（硬边界）

- 预测时刻可用字段（X）：标题文本；发布时段、星期、标题长度/词数、是否含数字/问号/冒号。
- **不入模**：署名（byline，成稿后才有，只用于分组审计）、编辑 topic、contributors、任何传播数据。
- 标签 y：ESPN 公开稿件类型 `story`（重点线索）vs `headlinenews/preview/recap`（常规流程），只用于打标，绝不进 X。
- 切分：**按时间**，`<= 2026-12-20` 训练/开发（570 条），`> 2026-12-20` 锁死测试（189 条）；TF-IDF/标准化只在训练折拟合；测试集只评一次。

## 5. 20 条盲测（唯一需要本人执行的环节，约 10 分钟）

作业要求保留「原始打分凭证」，不能代填。步骤：

1. 用浏览器打开 `docs/blind_test_tool.html`（离线，无网络请求）。
2. 对 20 条匿名标题逐条选「重点线索 / 常规流程」，工具自动记录每条用时与时间戳。
3. 全部选完后点「完成人工判断，查看模型建议并记录复核」；如被模型影响而改判，勾选「改判」。
4. 点「导出 CSV 记录」保存为 `results/blind_test_record.csv`；再点「打印 / 另存为 PDF」留一份**带时间戳的原始打分凭证**（课程要求）。
5. 运行 `python src/build_report.py` 与 `python src/build_slides_pdf.py`，真实盲测结果自动写入报告与演示稿；再把 `results/blind_test_record.csv` 放进提交包。

> 匿名样本见 `results/blind_test_20.csv`；真值答案由 `src/audit_extras.py` 单独写到仓库外的 `.private/`，**不随 GitHub 仓库或学习通提交包分发**，防止盲测失真。

## 6. GitHub 协作留痕

**已建仓并推送**：<https://github.com/Derrick-WD/nba-news-triage>（公开，默认分支 `main`）。

- 真实 Issue：`#1` 数据采集与防泄漏、`#2` 阶梯对照与阈值、`#3` 分组审计与错例归因、`#4` 20 条盲测、`#5` 答辩后修订（留空模板）。
- 已合并 PR（描述均含 `Closes #N` 与单人组自我复查）：`#6` `feature/data-clean-and-split` → <https://github.com/Derrick-WD/nba-news-triage/pull/6>、`#7` `feature/ladder-model` → <https://github.com/Derrick-WD/nba-news-triage/pull/7>、`#8` `feature/audit-and-errors` → <https://github.com/Derrick-WD/nba-news-triage/pull/8>、`#9` `feature/blind-test` → <https://github.com/Derrick-WD/nba-news-triage/pull/9>。

如需在自己账号重建仓库，可用以下一键脚本（需 PAT，见下方权限说明）：

```bash
export GITHUB_TOKEN="<你的 PAT>"
bash scripts/create_github_repo.sh nba-news-triage public
```

或手动在 GitHub 创建空仓库后推送：

```bash
git remote add origin https://github.com/<你的账号>/nba-news-triage.git
git push -u origin main
export GITHUB_TOKEN="<你的 PAT>" GITHUB_REPO="<你的账号>/nba-news-triage"
bash scripts/create_github_issues.sh     # 按 docs/pr_notes/ 创建 5 个真实 Issue
```

- 5 个 Issue 与 PR 描述稿在 `docs/pr_notes/`：数据集清洗、模型训练、审计与错例、盲测、答辩修订；每份均含**单人组 PR 自我复查与取舍理由**。
- 为每个已推送的功能分支创建真实 PR，在描述中写 `Closes #N` 关联对应 Issue；答辩后（12-31 之后）按课堂真实意见开 `feature/post-defense-revision` 修订 PR 合入终版，并把链接填入学习通文本框。
- 作业严禁伪造 PR 或评审意见，Issue #5 保留为答辩后填写模板。
- **PAT 权限**：细粒度 token 需 `Administration=读写`（建仓）、`Contents=读写`、`Issues=读写`、`Pull requests=读写`、`Metadata=只读`；经典 token 勾选 `repo` 全权限即可。

## 7. 提交清单（学习通压缩包 `[组号]_NBA新闻分诊_分类器建模与评测.zip`）

1. 可运行源代码（`src/`、`scripts/`、`requirements.txt`）、`DATA_CARD.md`、`MODEL_CARD.md`、`README.md`
2. 脱敏分析表与结果表（`data/nba_news_dataset.csv`、`results/*.csv`）
3. `docs/评测与审计报告.pdf`（含阶梯对照、混淆矩阵、分组审计、24 条错例归因、盲测凭证位置、边界清单）
4. `docs/汇报演示.pptx` 及 `docs/汇报演示稿.pdf`
5. `docs/学习通文本框填报稿.md`（含现场抽问速答）与 `docs/REFORMS自查清单.md`
6. 本人真实完成盲测后导出的 `results/blind_test_record.csv` 与时间戳 PDF 凭证

合规检查：不含 API Key、Cookie、密码、未脱敏采集、盲测真值答案、本地模型权重、`.venv/node_modules/.git` 等无关大目录。
