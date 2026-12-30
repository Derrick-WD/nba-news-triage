# -*- coding: utf-8 -*-
"""生成 DATA_CARD.md、MODEL_CARD.md、README.md、docs/REFORMS自查清单.md"""
import json, pandas as pd

M = json.load(open("results/metrics.json", encoding="utf-8"))
S = json.load(open("data/dataset_summary.json", encoding="utf-8"))
L = pd.read_csv("results/ladder_table.csv")
G = pd.read_csv("results/group_audit.csv")
T = pd.read_csv("results/threshold_tradeoff.csv")
E = pd.read_csv("results/error_cases_20_annotated.csv")
B = pd.read_csv("results/blind_test_20.csv")

def lrow(kind): return L[L.kind == kind].iloc[0]

OBS = {
    ("署名来源 byline_type", "AP"): "AP 通讯社稿几乎全为 recap（负例），1 条误报、无漏报",
    ("署名来源 byline_type", "DataSkrive"): "Data Skrive 自动前瞻稿，33 条全部正确归为常规",
    ("署名来源 byline_type", "ESPN_news_services"): "ESPN 新闻服务供稿，样本少",
    ("署名来源 byline_type", "ESPN_staff"): "ESPN 员工稿漏报 2/7（28.6%），机构署名分析稿召回偏低",
    ("署名来源 byline_type", "NBA_Insiders"): "NBA Insiders 专栏 9 条全部识别正确",
    ("署名来源 byline_type", "named_reporter"): "具名记者稿：漏报 7/24（29.2%）、误报 2/50（3.8%），主要错误来源",
    ("标题长度", "短(<=45)"): "短标题多为前瞻/快讯，样本仅 7 条且全为负例",
    ("标题长度", "中(46-70)"): "中等长度组漏报 5/18（27.8%），分析型标题集中",
    ("标题长度", "长(>70)"): "长标题组略好，漏报 4/22（18.2%）",
    ("发布日类型", "工作日"): "工作日稿量大，漏报 9/36（25.0%）",
    ("发布日类型", "周末"): "周末样本仅 22 条（正例 4 条），结论不稳",
}

full, ctx, txt, dum = lrow("full"), lrow("context"), lrow("text"), lrow("dummy")
thr = M["threshold_final"]

DATA_CARD = f"""# DATA_CARD.md（数据集说明卡）

> 复制自课程模板并逐项填实；本文件描述 `data/nba_news_dataset.csv`（脱敏版）。

## 1. 基本信息
- **项目名称与组号**：NBA 新闻线索分诊分类器 · 组号：**[填写组号]**
- **对标招聘岗位与决策场景**：体育资讯平台 NBA 频道「新闻编辑 / 内容运营」——线索到达编辑台时，判断这条线索应派记者做**深度稿/重点报道**，还是走**快讯 / 赛前前瞻 / 赛后战报**的常规流程。
- **分析单元（一行代表什么）**：1 篇 ESPN NBA 新闻条目（标题 + 发布时间 + 署名 + 稿件类型）。
- **样本量（清洗去重后）**：总计 **{S['total_valid']}** 条（单人组：[填写姓名代号]：{S['total_valid']} 条；训练/开发集 {S['train']} 条、锁死测试集 {S['test']} 条）。

## 2. 数据来源与采集时间窗
- **公开来源平台与范围**：ESPN 公开搜索接口 `site.web.api.espn.com/apis/search/v2`，检索词 24 组（NBA / NBA trade / NBA injury / NBA draft / NBA playoffs / NBA rumors / NBA contract / NBA coach / NBA roster / NBA preview + Lakers、Warriors、Celtics、Knicks、Bucks、Nuggets、Thunder、Spurs、Suns、Mavericks、Heat、Bulls、Rockets、Timberwolves），仅保留 ESPN 站内板块归属 NBA 的图文条目；不含任何非公开或付费数据。
- **内容发布时间范围**：{S['date_min']} 至 {S['date_max']}。
- **采集时间**：2026-12-30。
- **稳定观察窗规则**：本任务的标签是「稿件类型」（编辑部的编发决策，发布时即确定），**不使用传播量/互动指标**，因此不涉及传播观察窗；已剔除 2026-12-20 之后与之前混排的可能编辑中内容（测试集为 12-21 至 12-30 的条目）。所有特征均为发布时刻已知信息。
- **抽检核验方式**：`src/spot_check.py`，随机种子 42，抽检 30 条回查：标题非空 30/30、日期有效 30/30、URL 属 ESPN `/nba/` 栏目 28/30（另 2 条为跨栏目 NBA 文章，按标题+NBA 实体词保留）。明细见 `results/spot_check_30.csv`。

## 3. 清洗、去重与脱敏规则
- **原始采集条数 → 清洗去重后条数**：843 → **{S['total_valid']}**（剔除：非 NBA / 其他联盟 82 条、标题重复 2 条）。
- **去重口径**：`article_id` 去重 + 标题小写去标点后完全相同去重。
- **隐私脱敏**：记者署名仅保留类型（AP / DataSkrive / ESPN_staff / NBA_Insiders / ESPN_news_services / named_reporter），不保留真名；不含读者昵称、用户 ID 或联系方式。URL 仅保留公开原文链接。
- **标签平衡**：正例（重点线索）{S['content_type_dist']['story']} 条（27.4%），负例 {S['total_valid'] - S['content_type_dist']['story']} 条（72.6%）；训练集正例 {S['train_pos']} 条，测试集正例 {S['test_pos']} 条。

## 4. 字段清单与获取时间点（防目标泄漏核心表）

| 字段名 | 角色 | 数据类型 | 业务含义 | 获取时间点 |
|---|---|---|---|---|
| article_id | 核验溯源 | 字符串 | ESPN 文章编号 | 采集时生成 |
| headline | X 特征（文本） | 文本 | 新闻标题 | 发布前（线索标题） |
| published_hour / weekday | X 特征 | 数值 | 发布时段与星期 | 发布前（排期已知） |
| headline_chars / headline_words | X 特征 | 数值 | 标题长度与词数 | 发布前 |
| has_number / has_question / has_colon | X 特征 | 0/1 | 标题是否含数字/问号/冒号 | 发布前 |
| byline_type | **仅审计分组，不入模** | 类别 | 署名来源（通讯社/自动稿/记者） | 成稿后（发布时），线索到达时未知，故不进入 X |
| content_type | **y 标签依据（禁入 X）** | 类别 | 稿件类型 story/headlinenews/preview/recap | 发布后（编辑部决定） |
| label | **y 标签** | 0/1 | 1=重点线索（story），0=常规流程 | 由 content_type 派生 |
| split | 切分标记 | 字符串 | train（≤2026-12-20）/ test（>2026-12-20） | 按时间生成 |
| source_url | 核验溯源 | 字符串 | 公开发布链接 | 采集时生成 |

> 未使用的发布后字段：ESPN `type` 之外，接口还返回 images / contributors / topics，均未进入 X。没有点赞、评论、转发、完播等传播指标被使用或需要。

## 5. 标签（y）构造方法
- **类别定义**：`1` = 重点线索（ESPN 稿件类型 `story`，编辑部投入记者做深度稿/分析稿/专题）；`0` = 常规流程（`headlinenews` 快讯、`preview` 赛前前瞻、`recap` 赛后战报）。
- **正负例比例**：正例 {S['content_type_dist']['story']} 条（27.4%），负例 {S['total_valid'] - S['content_type_dist']['story']} 条（72.6%）。
- **打标方式**：平台元数据衍生类（非人工再标）：直接读取 ESPN 文章对象的 `type` 字段（编辑部公开的稿件形态）。
  - 无需人工一致率；为验证口径稳定性，`src/spot_check.py` 随机抽 30 条核对标题、日期、栏目归属（见上）。
  - 边界说明：`story` 与 `headlinenews` 在少数稿件上存在编辑口径摆动（同一事件先快讯后深度），这属于标签噪声，已在错例章记录。

## 6. 已知缺失、采样偏差与使用限制
- **缺失值**：清洗后核心字段无缺失；`byline` 仅 1 条为空，已并入 none，且不参与建模。
- **采样偏差**： ESPN 搜索接口按相关度返回（每查询最多约 100 条），非 ESPN 全量；12 月（交易与圣诞赛程密集）样本偏多，可能高估「交易类深度稿」的比例；仅覆盖英文 ESPN，未覆盖中文媒体与社交媒体线索。
- **生存者偏差**：已删除/未推荐的内容采不到；无法覆盖被编辑部放弃的线索（无标签）。
- **禁止用途**：不得据此自动决定删稿、降权或替代编辑判断；不得将「稿件形态概率」当作新闻价值或真实性的因果判断；不得跨语言/跨平台直接套用。

---
数据文件：`data/nba_news_dataset.csv`（脱敏）；原始采集留档：`data/raw_espn_articles.jsonl`。
"""

MODEL_CARD = f"""# MODEL_CARD.md（模型说明卡）

## 1. 模型概览与适用边界
- **模型名称与版本**：NBA 新闻线索分诊模型 v1.0（TF-IDF + 逻辑回归，答辩后修订版见 PR 记录）。
- **对标岗位与决策**：NBA 频道新闻编辑在「线索到达编辑台」时，辅助判断是否派记者做深度稿（重点线索）或走快讯/前瞻/战报的常规流程。
- **输入 / 输出**：输入 = 标题文本 + 发布前可得元数据（时段、星期、标题长度与标点）；输出 = 重点线索概率 + 阈值判定（0.58）+ 供人工复核的提示。
- **明确禁止用途**：严禁当作新闻真实性/价值大小的因果规律；严禁跳过编辑人工把关直接决定删稿、立项或派稿；不得跨语种、跨平台直接迁移。

## 2. 数据切分与防泄漏说明
- **切分方式**：按时间切分（`published_date <= 2026-12-20` 训练/开发，`> 2026-12-20` 锁死测试）。
- **开发调试集 / 最终锁死测试集条数**：开发集 **{S['train']}** 条（正例 {S['train_pos']}）；锁死测试集 **{S['test']}** 条（正例 {S['test_pos']}）。
- **防泄漏核查**：
  - TF-IDF 词表、标准化参数只在训练集拟合（Pipeline 内完成，CV 每折重新拟合）；
  - 标题去重 + 近重复检查（标题规范化后完全相同去除）；
  - 阈值在训练集 OOF 上选定，测试集只评一次；
  - 实习生/署名（byline）、编辑 topic 等成稿后才有的信息不入模，只用于分组审计；
  - 任何传播量（阅读、互动）均未使用。

## 3. 阶梯对照结果（同一测试集，{S['test']} 条）

| 方案档位 | 特征说明 | 阈值 | Precision | Recall | Macro-F1 | 命中情况（分子/分母） |
|---|---|---|---|---|---|---|
| 最笨基线（多数类） | 全猜常规流程 | 0.50 | {dum.test_precision:.3f} | {dum.test_recall:.3f} | {dum.test_macro_f1:.3f} | 40 条正例命中 0 条；负例 149 条全对 |
| 仅上下文基线 | 时段、星期、标题长度、标点形式 | {ctx.threshold:.2f} | {ctx.test_precision:.3f} | {ctx.test_recall:.3f} | {ctx.test_macro_f1:.3f} | 正例 40 命中 {int(ctx.tp)}；误报 {int(ctx.fp)}/149 |
| 纯文本（消融） | TF-IDF 1-2gram + LR | {txt.threshold:.2f} | {txt.test_precision:.3f} | {txt.test_recall:.3f} | {txt.test_macro_f1:.3f} | 正例 40 命中 {int(txt.tp)}；误报 {int(txt.fp)}/149 |
| **上下文 + 文本（最终方案）** | 上下文 9 维 + TF-IDF | **{thr:.2f}** | **{full.test_precision:.3f}** | **{full.test_recall:.3f}** | **{full.test_macro_f1:.3f}** | 正例 40 命中 {int(full.tp)}；误报 {int(full.fp)}/149 |

- **混淆矩阵（最终方案）**：TN={M['confusion_final']['tn']}，FP={M['confusion_final']['fp']}，FN={M['confusion_final']['fn']}，TP={M['confusion_final']['tp']}。
- **交叉验证稳定性（5 折，训练集内）**：最笨基线 {dum.cv_macro_f1_mean:.3f}±{dum.cv_macro_f1_std:.3f}；仅上下文 {ctx.cv_macro_f1_mean:.3f}±{ctx.cv_macro_f1_std:.3f}；纯文本 {txt.cv_macro_f1_mean:.3f}±{txt.cv_macro_f1_std:.3f}；最终方案 {full.cv_macro_f1_mean:.3f}±{full.cv_macro_f1_std:.3f}。
- **阈值选择与业务代价**：阈值由训练集 OOF 的 Macro-F1 最优点选定（0.58）。若以「漏掉重点线索代价为误报的 5 倍」计算（岗位场景：漏派稿可能丢失独家，误报只多花一次人工确认），代价最小点会左移到约 0.25，召回升至 {T.loc[T.threshold==0.25,'recall'].iloc[0]:.3f}、Macro-F1 降至 {T.loc[T.threshold==0.25,'macro_f1'].iloc[0]:.3f}。两套取舍见 `results/threshold_tradeoff.csv`，当前上线默认 0.58，人工可在复核台上手动下调。

## 4. 分组算法审计（Algorithmic Auditing）

| 审计维度 | 子群体 | 样本数 | 误报率（FP） | 漏报率（FN） | Macro-F1 | 发现与解释 |
|---|---|---|---|---|---|---|
""" + "\n".join(
    f"| {r.dimension} | {r.group} | {r.n} | {r.fp_rate:.3f} | {r.fn_rate:.3f} | {r.macro_f1:.3f} | {OBS.get((r.dimension, r.group), '小样本，仅作参考') if r.fn_rate or r.fp_rate else (OBS.get((r.dimension, r.group), '小样本，仅作参考'))} |"
    for _, r in G.iterrows()
) + f"""

> 结论：漏报集中在**具名记者与 ESPN 员工撰写的分析/人物/评论型深度稿**（FN 约 28%–29%），模型依赖「硬事件词 + 标题句式」识别深度稿；对 AP 通讯社和自动前瞻稿几乎无误报。标题中等长度与工作日组错误率更高，但差异与样本量（短标题仅 7 条、周末正例仅 4 条）相比不足以判为系统性偏差，仅作观察。

## 5. 纯人工 vs 模型辅助盲测（20 条匿名样本）
- **实验设置**：从锁死测试集分层抽 20 条（10 正 10 负），匿名编号 B01–B20，去掉稿件类型与署名；执行人先独立人工判断并计时，全部完成后再查看模型建议（阈值 {thr:.2f}）并记录是否改判。工具：`docs/blind_test_tool.html`（离线，自动记录每条用时与时间戳，导出 CSV）。
- **结果对比**：**待本人执行后填入**（见 `results/blind_test_record.csv` 模板字段：blind_id, human_choice, human_seconds, model_suggestion, model_prob, changed_after_model, judged_at）。执行后把 CSV 放回 results/ 即可运行 `src/build_report.py` 重生成报告；请同时打印工具页面的时间戳 PDF 作为原始打分凭证。
- **典型案例**：待填；工具会把「看模型后改判」逐条记为 1，用于统计盲信偏差 / 人工纠偏。真值答案单独保管在仓库外，**不随仓库或提交包分发**。

## 6. 典型误判归因与未观测混杂因素
- **误报 / 漏报总结（测试集 12 条 + 训练集 OOF 12 条，共 24 条全部归类，见 results/error_cases_20_annotated.csv）**：
""" + "\n".join(f"  - {k}：{int(v)} 条" for k, v in E.groupby("attribution").size().sort_values(ascending=False).items()) + f"""

- **没采到的关键变量**：记者资历与独家资源、当期是否有更大热点撞车、编辑排期与版面容量、球队市场大小、封面图与视频素材可得性、突发新闻的时效窗口。
- **人工把关节点**：涉争议/调查性稿件的事实核查、伦理与隐私边界（如涉未成年人、场外调查）、重大交易与伤病的信息源核验（是否官方/Shams 级别）、以及是否值得投入记者的商业判断。

## 7. 一键复现与依赖声明
- **一键复现命令**：`python src/train_eval.py`（另可 `python src/build_dataset.py` 从原始 jsonl 重建数据集；全流程 `bash scripts/run_all.sh`）
- **随机种子**：42
- **主要依赖**：Python 3.11、scikit-learn 1.9、pandas、numpy（见 requirements.txt）。未使用任何大模型或商用 API。
"""

with open("DATA_CARD.md", "w", encoding="utf-8") as f: f.write(DATA_CARD)
with open("MODEL_CARD.md", "w", encoding="utf-8") as f: f.write(MODEL_CARD)
print("DATA_CARD.md / MODEL_CARD.md written")
