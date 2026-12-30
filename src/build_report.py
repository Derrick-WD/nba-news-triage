# -*- coding: utf-8 -*-
"""生成 docs/评测与审计报告.pdf（HTML->weasyprint）、docs/汇报演示.pptx、docs/汇报演示稿.pdf"""
import json, os, html
import pandas as pd
from weasyprint import HTML as WHTML
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

M = json.load(open("results/metrics.json", encoding="utf-8"))
S = json.load(open("data/dataset_summary.json", encoding="utf-8"))
L = pd.read_csv("results/ladder_table.csv")
G = pd.read_csv("results/group_audit.csv")
T = pd.read_csv("results/threshold_tradeoff.csv")
E = pd.read_csv("results/error_cases_20_annotated.csv")
B = pd.read_csv("results/blind_test_20.csv")
F = pd.read_csv("results/top_features.csv")

BLIND_REC = "results/blind_test_record.csv"
blind = pd.read_csv(BLIND_REC) if os.path.exists(BLIND_REC) else None
BLIND_DONE = blind is not None
if BLIND_DONE:
    acc_h = (blind.human_choice == (blind.model_suggestion == "重点线索").astype(int)).mean()
    blind_summary = {
        "n": len(blind),
        "human_acc": round(acc_h * 100, 1),
        "human_sec": round(blind.human_seconds.mean(), 1) if "human_seconds" in blind else None,
        "changed": int(blind.changed_after_model.sum()) if "changed_after_model" in blind else 0,
    }
else:
    blind_summary = None

def esc(x): return html.escape(str(x))

def rows_html(df, cols, headers=None, cls=""):
    h = headers or cols
    out = [f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{esc(c)}</th>" for c in h) + "</tr></thead><tbody>"]
    for _, r in df.iterrows():
        out.append("<tr>" + "".join(f"<td>{esc(r[c])}</td>" for c in cols) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)

# ---------- 关键数据 ----------
thr = M["threshold_final"]
ladder_tbl = rows_html(
    L[["tier", "threshold", "test_precision", "test_recall", "test_macro_f1", "cv_macro_f1_mean", "cv_macro_f1_std", "tn", "fp", "fn", "tp"]],
    ["tier", "threshold", "test_precision", "test_recall", "test_macro_f1", "cv_macro_f1_mean", "cv_macro_f1_std", "tn", "fp", "fn", "tp"],
    ["方案档位", "阈值", "Precision", "Recall", "Macro-F1（测试）", "CV 均值", "CV 标准差", "TN", "FP", "FN", "TP"])

thr_tbl = rows_html(T, ["threshold", "precision", "recall", "macro_f1", "fn", "fp", "cost"],
                    ["阈值", "Precision", "Recall", "Macro-F1", "FN", "FP", "代价(5×FN+FP)"])
grp_tbl = rows_html(G[["dimension", "group", "n", "pos", "fp_rate", "fn_rate", "precision", "recall", "macro_f1"]],
                    ["dimension", "group", "n", "pos", "fp_rate", "fn_rate", "precision", "recall", "macro_f1"],
                    ["审计维度", "子群体", "样本数", "正例", "误报率", "漏报率", "Precision", "Recall", "Macro-F1"])

e20 = E.head(20)
def outcome_label(x): return {"FP": "误报(FP)", "FN": "漏报(FN)"}.get(x, x)
e20 = e20.assign(outcome_label=e20["outcome"].map(outcome_label))
err_tbl = rows_html(e20[["split", "outcome_label", "content_type", "prob_full", "headline", "attribution"]],
                    ["split", "outcome_label", "content_type", "prob_full", "headline", "attribution"],
                    ["数据", "类型", "真实稿件", "模型概率", "标题", "归类错因"])

feat_pos = F[F.direction.str.startswith("正向")].tail(10)[::-1]
feat_neg = F[F.direction.str.startswith("负向")].head(10)
feat_tbl = rows_html(
    pd.concat([feat_pos.assign(side="正向（偏重点线索）"), feat_neg.assign(side="负向（偏常规流程）")])[["side", "feature", "coef"]],
    ["side", "feature", "coef"], ["方向", "特征", "系数"])

blind_tbl = rows_html(B, ["blind_id", "headline", "model_suggestion", "model_prob"],
                      ["编号", "匿名标题", "模型建议", "模型概率"])
if BLIND_DONE:
    bs = blind_summary
    blind_box = f"""
    <div class="box ok"><b>盲测已完成（{bs['n']} 条）</b>：纯人工判断与模型建议一致率 {bs['human_acc']}%；人工平均耗时 {bs['human_sec']} 秒/条；看模型建议后改判 {bs['changed']} 条（记入盲信偏差／人工纠偏案例）。原始记录见 results/blind_test_record.csv。</div>
    """
else:
    blind_box = """<div class="box warn"><b>本章结果待本人执行后填入（重要）</b>：作业严禁伪造盲测记录。请打开 <code>docs/blind_test_tool.html</code> 用 10 分钟真实完成 20 条盲测，工具自动记录每条选择、用时与时间戳，并导出 <code>results/blind_test_record.csv</code>；随后运行 <code>python src/build_report.py</code>，本框与 PPT 第 9 页会自动更新为真实结果。下方为盲测样本与模型建议（先盲测，再看此表）。</div>"""

report_html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 16mm 14mm 16mm 14mm; @bottom-center {{ content: counter(page) " / " counter(pages); font-size: 9pt; color: #888; }} }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; font-size: 10.5pt; color: #1a1d24; line-height: 1.65; }}
h1 {{ font-size: 22pt; margin: 0 0 4px; color: #14213d; }}
h2 {{ font-size: 14pt; margin: 22px 0 8px; border-left: 5px solid #c8102e; padding-left: 9px; color: #14213d; }}
h3 {{ font-size: 11.5pt; margin: 12px 0 5px; }}
p, li {{ margin: 4px 0; }}
.sub {{ color: #5b6475; font-size: 9.5pt; }}
table {{ width: 100%; border-collapse: collapse; margin: 8px 0 10px; font-size: 8.6pt; }}
thead {{ display: table-header-group; }}
tr {{ page-break-inside: avoid; }}
h2 {{ page-break-after: avoid; }}
th, td {{ border: 1px solid #d9dde5; padding: 4px 5px; text-align: left; vertical-align: top; }}
th {{ background: #f1f3f8; font-weight: 700; }}
.kpis {{ display: flex; gap: 8px; margin: 10px 0; }}
.kpi {{ flex: 1; border: 1px solid #d9dde5; border-radius: 6px; padding: 8px; text-align: center; }}
.kpi b {{ display: block; font-size: 17pt; color: #1d428a; }}
.kpi span {{ font-size: 8pt; color: #5b6475; }}
.box {{ border-radius: 6px; padding: 8px 10px; margin: 8px 0; font-size: 9.5pt; }}
.ok {{ background: #eef7f0; border: 1px solid #bfe0c7; }}
.warn {{ background: #fff6e8; border: 1px solid #f0d3a2; }}
.note {{ background: #f6f7fa; border: 1px dashed #cbd1dc; padding: 8px 10px; font-size: 9.3pt; margin: 8px 0; }}
.bar {{ display: flex; align-items: center; gap: 8px; margin: 4px 0; font-size: 9pt; }}
.bar span.l {{ width: 210px; }}
.bar .tr {{ flex: 1; background: #eef0f5; height: 12px; border-radius: 3px; overflow: hidden; }}
.bar .fi {{ height: 100%; background: #1d428a; }}
.bar span.v {{ width: 48px; text-align: right; font-weight: 700; }}
code {{ background: #f1f3f8; padding: 0 3px; border-radius: 3px; font-size: 9pt; }}
.small {{ font-size: 8.8pt; color: #5b6475; }}
</style></head><body>

<h1>NBA 新闻线索分诊分类器 · 评测与审计报告</h1>
<p class="sub">组号：<b>[填写组号]</b>　成员：<b>魏翟（P251012364，25级新闻学4班）</b>（单人独立完成）　日期：2026-12-30　课程：《大数据与人工智能》分类器建模与评测</p>

<div class="kpis">
  <div class="kpi"><b>759</b><span>有效样本（训练 570 / 测试 189）</span></div>
  <div class="kpi"><b>0.899</b><span>最终方案 Macro-F1（测试集）</span></div>
  <div class="kpi"><b>0.441</b><span>最笨基线 Macro-F1</span></div>
  <div class="kpi"><b>0.58</b><span>上线阈值（OOF Macro-F1 最优）</span></div>
  <div class="kpi"><b>3 : 9</b><span>测试集 FP : FN（189 条）</span></div>
</div>

<h2>一、岗位、任务与分析单元</h2>
<p><b>对标岗位：</b>体育资讯平台 NBA 频道「新闻编辑 / 内容运营」（招聘启事来源：[填写你引用的招聘链接或岗位截图]，岗位职责关键词：NBA 新闻线索筛选、快讯编发、深度选题策划）。</p>
<p><b>要辅助的决定：</b>线索到达编辑台时，判断这条线索应<b>派记者做深度稿 / 重点报道</b>，还是走<b>快讯 / 赛前前瞻 / 赛后战报</b>的常规流程。输出是给编辑的概率提示，不自动删稿、不自动派稿。</p>
<p><b>分析单元：</b>1 篇 ESPN NBA 新闻条目（标题 + 发布时间 + 署名 + 稿件类型）。<b>标签：</b>1 = 重点线索（ESPN 稿件类型 <code>story</code>），0 = 常规流程（<code>headlinenews / preview / recap</code>）。</p>

<h2>二、数据卡摘要（DATA_CARD）</h2>
<table><tbody>
<tr><td style="width:22%"><b>来源</b></td><td>ESPN 公开搜索接口，24 组 NBA 检索词，仅保留 ESPN 站内 NBA 栏目图文条目（非公开/付费数据 0 条）</td></tr>
<tr><td><b>时间窗</b></td><td>内容发布 {S['date_min']} 至 {S['date_max']}；采集于 2026-12-30</td></tr>
<tr><td><b>清洗漏斗</b></td><td>原始 843 → 剔除非 NBA/其他联盟 82、重复标题 2 → 有效 <b>759</b>（正例 208，27.4%；负例 551）</td></tr>
<tr><td><b>抽检</b></td><td>随机种子 42 抽 30 条：标题非空 30/30、日期有效 30/30、URL ∈ ESPN <code>/nba/</code> 28/30（另 2 条跨栏目，经 NBA 实体词核验保留）</td></tr>
<tr><td><b>脱敏</b></td><td>署名仅保留类型（AP / DataSkrive / ESPN_staff / NBA_Insiders / ESPN_news_services / named_reporter），不保留记者姓名</td></tr>
<tr><td><b>观察窗说明</b></td><td>标签为编辑发稿类型，不使用传播量，因此不需要相对中位数倍率与传播观察窗；未使用任何点赞/评论/转发数据</td></tr>
</tbody></table>

<h3>字段与获取时间点（防目标泄漏核查）</h3>
<table><thead><tr><th>字段</th><th>角色</th><th>含义</th><th>获取时间点</th></tr></thead><tbody>
<tr><td>headline / headline_chars / headline_words / has_number / has_question / has_colon</td><td>X 特征</td><td>标题文本与形式特征</td><td>发布前（线索到达时）</td></tr>
<tr><td>published_hour / weekday</td><td>X 特征</td><td>发布时段、星期</td><td>发布前（排期已知）</td></tr>
<tr><td>byline_type</td><td>仅审计分组</td><td>署名来源</td><td>成稿后，不入模</td></tr>
<tr><td>content_type / label</td><td>y 标签（禁入 X）</td><td>稿件类型 / 是否重点线索</td><td>发布后（编辑决定）</td></tr>
</tbody></table>

<h2>三、切分与防泄漏</h2>
<ul>
<li><b>按时间切分：</b>≤ 2026-12-20 为训练/开发集（570 条，正例 168）；&gt; 2026-12-20 为锁死测试集（189 条，正例 40）。</li>
<li><b>去重：</b>article_id + 标题规范化（小写去标点）完全相同去重；近重复未见跨集合。</li>
<li><b>预处理隔离：</b>TF-IDF 词表与标准化只在训练折拟合（Pipeline）；5 折 CV 每折重新拟合。</li>
<li><b>测试集只评一次：</b>阈值在训练集 OOF 上选定（0.58），未在测试集上挑分。</li>
<li><b>成稿后信息隔离：</b>署名、编辑 topic、contributors 均不入模；署名只用于分组审计。</li>
</ul>

<h2>四、三档阶梯对照（同一锁死测试集，189 条）</h2>
{ladder_tbl}
<p class="small">注：Macro-F1 为二分类两类 F1 的均值；CV 为训练集内 5 折（StratifiedKFold, shuffle, seed=42）均值 ± 标准差。</p>
<div>
  <div class="bar"><span class="l">最笨基线（多数类）</span><div class="tr"><div class="fi" style="width:49%;background:#8a90a0"></div></div><span class="v">0.441</span></div>
  <div class="bar"><span class="l">仅上下文基线</span><div class="tr"><div class="fi" style="width:98%;background:#2f6db5"></div></div><span class="v">0.880</span></div>
  <div class="bar"><span class="l">纯文本（消融）</span><div class="tr"><div class="fi" style="width:94%;background:#5a8fc4"></div></div><span class="v">0.849</span></div>
  <div class="bar"><span class="l">上下文 + 文本（最终方案）</span><div class="tr"><div class="fi" style="width:100%;background:#c8102e"></div></div><span class="v">0.899</span></div>
</div>
<h3>混淆矩阵（最终方案，阈值 0.58，测试集 189 条）</h3>
<table style="width:70%"><thead><tr><th></th><th>预测：常规(0)</th><th>预测：重点(1)</th></tr></thead>
<tbody><tr><th>真实：常规(0)（149 条）</th><td>146</td><td>3</td></tr>
<tr><th>真实：重点(1)（40 条）</th><td>9</td><td>31</td></tr></tbody></table>
<p>Precision = 31/(31+3) = 0.912；Recall = 31/(31+9) = 0.775；Macro-F1 = 0.899。正例 40 条命中 31 条、漏 9 条；负例 149 条误报 3 条。</p>
<p><b>对照解读：</b>仅上下文基线已达到 0.880，说明「时段 + 标题长度 + 标点形式」本身携带有用信号（深度稿标题更长、更多冒号/问号）；文本特征带来 +0.019 的增量，但差异接近交叉验证波动（±0.026/±0.042），不能夸大成显著突破。纯文本 CV 0.914 但时间测试集跌至 0.849，说明跨时段泛化脆弱——这也是最终方案保留上下文特征的原因。上下文+文本的 CV 0.895±0.026 与测试 0.899 最接近，稳定性最好。</p>

<h2>五、阈值取舍与业务代价</h2>
<p>主阈值 {thr:.2f} 由训练集 OOF 的 Macro-F1 最优点选定。岗位代价上，漏掉一条重点线索（没派记者）比多确认一条误报更贵：若设 FN : FP = 5 : 1，则代价最优点在 0.25 附近（Recall 0.900、Macro-F1 0.832）。下表为最终方案在测试集上的阈值扫描（仅用于讨论，不用于选阈值）：</p>
{thr_tbl}
<p class="small">当前上线阈值 0.58 偏保守（P 0.912、R 0.775）；编辑台可按周调整：重大新闻周（交易截止日、季后赛）下调到 0.40–0.45 提高召回，平时维持 0.58 控制复核量。</p>

<h2>六、分组误差审计</h2>
{grp_tbl}
<p><b>发现：</b>① 漏报集中在<b>具名记者与 ESPN 员工</b>撰写的分析/人物/评论型深度稿（FN 28%–29%），模型对「为什么 / 盘点 / 人物故事」类标题召回弱；② AP 通讯社与 Data Skrive 自动稿几乎零误报（它们多为 recap/preview，文本模板明显）；③ 中等长度标题 FN 27.8%，长标题 18.2%；④ 周末样本仅 22 条（正例 4），统计不稳，不下结论。没有发现对某发布时段的系统性偏斜。</p>

<h2>七、24 条错例与归因（测试 12 条 + 开发 OOF 12 条）</h2>
{err_tbl}
<p class="small">归因要点：FN 多为「评论/盘点/人物型深度稿」（缺硬事件词）与「分析型交易/选秀稿」（句式与快讯相似）；FP 多为「带 Sources/Feds/调查词的快讯」与「重磅交易快讯」（标题句式像深度稿）。</p>

<h2>八、20 条盲测（纯人工 vs 模型辅助）</h2>
<p><b>协议：</b>测试集分层抽 20 条（10 正 10 负），匿名编号 B01–B20，隐去稿件类型与署名；执行人先独立判断并计时（工具记录每条时间戳），全部完成后再看模型建议（阈值 {thr:.2f}），逐条记录是否改判。工具：<code>docs/blind_test_tool.html</code>（离线）。</p>
{blind_box}
<h3>盲测样本与模型建议</h3>
{blind_tbl}

<h2>九、边界反思</h2>
<ul>
<li><b>混杂因素未采：</b>记者资历与独家资源、当期热点撞车、版面与排期容量、球队市场大小、封面与视频素材、突发时效窗。这些都可能让同一标题被不同处理。</li>
<li><b>采样偏差：</b>仅 ESPN 英文源、按搜索相关度返回（每查询约 100 条），非全量；12 月交易密集导致「交易类」样本偏多；被删/未推荐内容缺失。</li>
<li><b>标签噪声：</b>同一事件常先发快讯（headlinenews）再发深度稿（story），两篇标题相似但标签不同；部分 story 实为轻量稿。</li>
<li><b>相关性≠因果：</b>模型学的是历史编辑部的发稿习惯与标题句式，不能说明「加某个词就能成深度稿」。</li>
<li><b>必须人工拍板的底线：</b>涉调查/争议稿件的事实核查与伦理隐私、重大交易/伤病的信息源级别、是否值得投入记者的商业判断、以及任何自动删稿/降权决定。</li>
</ul>

<h2>十、复现与文件清单</h2>
<p><code>python src/train_eval.py</code> 复算本报告核心指标（种子 42）；<code>bash scripts/run_all.sh</code> 全流程；依赖见 <code>requirements.txt</code>。</p>
<p class="small">关键文件：data/nba_news_dataset.csv；results/ladder_table.csv、confusion_matrix.csv、threshold_tradeoff.csv、group_audit.csv、error_cases_20_annotated.csv、blind_test_20.csv、top_features.csv、spot_check_30.csv；docs/blind_test_tool.html；classifier/nba-news-triage-v9.html。</p>

<h3>最相关特征（逻辑回归系数）</h3>
{feat_tbl}
</body></html>"""

open("docs/评测与审计报告.html", "w", encoding="utf-8").write(report_html)
WHTML(string=report_html, base_url="docs/").write_pdf("docs/评测与审计报告.pdf")
print("PDF report written")

# ---------------- PPTX ----------------
NAVY = RGBColor(0x14, 0x21, 0x3D); RED = RGBColor(0xC8, 0x10, 0x2E); GREY = RGBColor(0x5B, 0x64, 0x75)
WHITE = RGBColor(0xFF, 0xFF, 0xFF); LIGHT = RGBColor(0xF1, 0xF3, 0xF8)

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)

def add_slide(title, bullets=None, table=None, sub=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.8))
    p = tb.text_frame.paragraphs[0]; r = p.add_run(); r.text = title
    r.font.size = Pt(26); r.font.bold = True; r.font.color.rgb = NAVY; r.font.name = "Microsoft YaHei"
    bar = s.shapes.add_shape(1, Inches(0.6), Inches(1.12), Inches(0.9), Inches(0.08)); bar.fill.solid(); bar.fill.fore_color.rgb = RED; bar.line.fill.background()
    y = 1.45
    if sub:
        b = s.shapes.add_textbox(Inches(0.6), Inches(1.2), Inches(12.1), Inches(0.5))
        rr = b.text_frame.paragraphs[0].add_run(); rr.text = sub; rr.font.size = Pt(13); rr.font.color.rgb = GREY; rr.font.name = "Microsoft YaHei"
        y = 1.85
    if bullets:
        bx = s.shapes.add_textbox(Inches(0.6), Inches(y), Inches(12.1), Inches(7.5 - y - 0.4))
        tf = bx.text_frame; tf.word_wrap = True
        for i, (txt, lvl) in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.level = lvl
            r = p.add_run(); r.text = ("• " if lvl == 0 else "– ") + txt
            r.font.size = Pt(17 if lvl == 0 else 14); r.font.name = "Microsoft YaHei"
            r.font.color.rgb = NAVY if lvl == 0 else GREY
            p.space_after = Pt(8)
    if table:
        rows, cols = len(table), len(table[0])
        shp = s.shapes.add_table(rows, cols, Inches(0.6), Inches(y), Inches(12.1), Inches(0.4 * rows))
        t = shp.table
        for i in range(rows):
            for j in range(cols):
                c = t.cell(i, j); c.text = str(table[i][j])
                for p in c.text_frame.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(12); r.font.name = "Microsoft YaHei"
                        r.font.bold = (i == 0)
                        r.font.color.rgb = WHITE if i == 0 else NAVY
                c.fill.solid()
                c.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 == 0 else WHITE)
    return s

# 1 封面
s = prs.slides.add_slide(prs.slide_layouts[6])
bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb = s.shapes.add_textbox(Inches(0.9), Inches(2.0), Inches(11.5), Inches(1.2))
r = tb.text_frame.paragraphs[0].add_run(); r.text = "NBA 新闻线索分诊分类器"
r.font.size = Pt(44); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = "Microsoft YaHei"
tb2 = s.shapes.add_textbox(Inches(0.9), Inches(3.25), Inches(11.5), Inches(1.6))
tf = tb2.text_frame
for i, txt in enumerate(["从一句话线索到「重点报道 / 常规流程」的分诊模型", "759 条 ESPN 公开新闻 · 时间切分 · 三档阶梯对照 · 分组审计 · 20 条盲测", "组号 [填写组号] ｜ 成员 魏翟（P251012364） ｜ 2026-12-31"]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = p.add_run(); r.text = txt; r.font.size = Pt(19 if i == 0 else 15); r.font.color.rgb = RGBColor(0xD6, 0xDD, 0xEA); r.font.name = "Microsoft YaHei"

# 2 任务
add_slide("1｜岗位与任务：编辑台的分诊问题", [
    ("对标岗位：体育资讯平台 NBA 频道 新闻编辑 / 内容运营", 0),
    ("线索到达编辑台时要决定：派记者做深度稿（重点线索）还是走快讯 / 前瞻 / 赛后的常规流程", 0),
    ("分析单元：1 篇 ESPN NBA 新闻条目；标签来自 ESPN 公开稿件类型 story vs 其他", 0),
    ("模型输出：重点线索概率 + 阈值判定，只作提示，不自动删稿/派稿", 0),
    ("硬约束：预测只能用线索到达时拿得到的信息——标题 + 排期时段", 0),
], sub="数据不是编出来的：全部来自 ESPN 公开接口，可复现采集")

# 3 数据
add_slide("2｜数据与标签（DATA_CARD 摘要）", [
    ("原始采集 843 条 → 清洗去重后 759 条（剔除非 NBA 82、重复 2）", 0),
    ("训练/开发 570 条（正例 168）｜锁死测试 189 条（正例 40）", 0),
    ("标签：story = 重点线索（208 条，27.4%）；headlinenews/preview/recap = 常规流程", 0),
    ("不入模：署名（成稿后信息）、编辑 topic、任何传播数据", 0),
    ("抽检 30 条（seed 42）：标题/日期 30/30，28 条 URL 属 /nba/，另 2 条跨栏目核验通过", 0),
])

# 4 切分
add_slide("3｜防泄漏切分", [
    ("按时间切分：≤ 2026-12-20 训练 / > 2026-12-20 测试，锁死测试只评一次", 0),
    ("TF-IDF 与标准化只在训练折拟合（Pipeline），5 折 CV 每折重新拟合", 0),
    ("阈值在训练集 OOF 选定（0.58），没有对着测试集调参", 0),
    ("标题规范化去重；同一事件快讯 vs 深度稿分别落在不同时间，不跨集合", 0),
])

# 5 阶梯表
add_slide("4｜三档阶梯对照（同一测试集 189 条）", table=[
    ["方案", "阈值", "Precision", "Recall", "Macro-F1", "TN/FP/FN/TP"],
    ["最笨基线（多数类）", "0.50", "0.000", "0.000", "0.441", "149/0/40/0"],
    ["仅上下文（时段/长度/标点）", "0.53", "0.821", "0.800", "0.880", "142/7/8/32"],
    ["纯文本（TF-IDF 消融）", "0.54", "0.897", "0.650", "0.849", "146/3/14/26"],
    ["上下文 + 文本（最终）", "0.58", "0.912", "0.775", "0.899", "146/3/9/31"],
], sub="5 折 CV：0.414±0.001 ｜ 0.872±0.042 ｜ 0.914±0.022 ｜ 0.895±0.026")

# 6 阈值
add_slide("5｜阈值取舍：岗位代价决定往哪边偏", [
    ("OOF Macro-F1 最优点 0.58：P 0.912 / R 0.775（漏 9、误 3）", 0),
    ("若 FN : FP = 5 : 1（漏掉重点线索更贵），代价最优点左移到 0.25：R 0.900 / P 0.643 / F1 0.832", 0),
    ("当前策略：平时 0.58 控复核量；交易截止日/季后赛等大新闻周下调至 0.40–0.45 提召回", 0),
    ("代价表见 results/threshold_tradeoff.csv（阈值扫描仅用于讨论，不用于选阈值）", 0),
])

# 7 分组
add_slide("6｜分组误差审计：谁在被漏判？", table=[
    ["子群体", "n", "FP率", "FN率", "Macro-F1"],
    ["AP 通讯社稿", "57", "0.018", "0.000", "0.496*"],
    ["Data Skrive 自动稿", "33", "0.000", "0.000", "1.000"],
    ["ESPN 员工稿", "9", "0.000", "0.286", "0.750"],
    ["NBA Insiders 专栏", "9", "0.000", "0.000", "1.000"],
    ["具名记者稿", "76", "0.038", "0.292", "0.854"],
], sub="结论：漏报集中在具名记者/ESPN 员工的分析、评论、人物型深度稿（约 28–29%）；通讯社与自动稿几乎无误报")

# 8 错例
fn_ex = E[E.outcome == "FN"].head(2); fp_ex = E[E.outcome == "FP"].head(2)
add_slide("7｜典型错例与归因", [
    ("漏报 FN｜" + str(fn_ex.iloc[0].headline)[:78], 0),
    ("→ " + str(fn_ex.iloc[0].attribution), 1),
    ("漏报 FN｜" + str(fn_ex.iloc[1].headline)[:78], 0),
    ("→ " + str(fn_ex.iloc[1].attribution), 1),
    ("误报 FP｜" + str(fp_ex.iloc[0].headline)[:78], 0),
    ("→ " + str(fp_ex.iloc[0].attribution), 1),
    ("误报 FP｜" + str(fp_ex.iloc[1].headline)[:78], 0),
    ("→ " + str(fp_ex.iloc[1].attribution), 1),
], sub="共抽查 24 条（测试 12 + 开发 12）：FN 多为评论/人物/分析型深度稿，FP 多为带调查词或交易句式快讯")

# 9 盲测
if BLIND_DONE:
    bs = blind_summary
    add_slide("8｜20 条盲测：人工 vs 模型辅助", [
        (f"一致率 {bs['human_acc']}%（20 条），人工平均耗时 {bs['human_sec']} 秒/条", 0),
        (f"看完模型建议后改判 {bs['changed']} 条（盲信偏差 / 人工纠偏案例）", 0),
        ("原始凭证：results/blind_test_record.csv（含时间戳）+ 工具导出/打印 PDF", 0),
    ])
else:
    add_slide("8｜20 条盲测：人工 vs 模型辅助", [
        ("协议：测试集分层抽 20 条匿名标题（10 正 10 负），先纯人工判断并计时，再看模型建议", 0),
        ("工具 docs/blind_test_tool.html：自动记录每条选择、用时、时间戳，导出 CSV，可打印 PDF 凭证", 0),
        ("【待本人执行】按工具走完 20 条（约 10 分钟），把 results/blind_test_record.csv 放回后重跑报告脚本", 0),
        ("报告与 PPT 会自动填入：一致率、平均耗时、改判条数（盲信/纠偏案例）", 0),
    ], sub="作业严禁伪造盲测记录，此环节不代填")

# 10 边界
add_slide("9｜边界反思与人工底线", [
    ("未观测混杂：记者资历与独家、热点撞车、版面容量、球队市场、封面/视频素材", 0),
    ("采样偏差：仅 ESPN 英文源、搜索相关度返回（非全量）、12 月交易稿偏多", 0),
    ("标签噪声：同一事件先快讯后深度稿，标题相似标签不同；部分 story 实为轻量稿", 0),
    ("相关性≠因果：学的是历史发稿习惯与标题句式，不是「加词就能爆」", 0),
    ("必须人工拍板：调查/争议稿件事实核查、信息源级别、伦理隐私、删稿/派稿决定", 0),
])

# 11 复现
add_slide("10｜复现与协作", [
    ("一键复现：python src/train_eval.py（种子 42）；全流程 bash scripts/run_all.sh", 0),
    ("仓库：DATA_CARD / MODEL_CARD / README / src / results / docs / classifier 演示页", 0),
    ("演示页 classifier/nba-news-triage-v9.html：原规则分诊 + 新增离线模型推理（不联网）", 0),
    ("GitHub：5 个 Issue + PR 记录（数据集/模型/审计/盲测/答辩修订），答辩后开修订 PR", 0),
])
prs.save("docs/汇报演示.pptx")
print("PPTX written, slides:", len(prs.slides))
