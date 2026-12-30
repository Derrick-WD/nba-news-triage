# -*- coding: utf-8 -*-
"""生成 docs/汇报演示稿.pdf（与 PPTX 同内容的横版 PDF）"""
import json, html, pandas as pd
from weasyprint import HTML

M = json.load(open("results/metrics.json", encoding="utf-8"))
L = pd.read_csv("results/ladder_table.csv")
ERR = pd.read_csv("results/error_cases_20_annotated.csv")
B = pd.read_csv("results/blind_test_20.csv")
E = html.escape

def lrow(k): return L[L.kind == k].iloc[0]
full, ctx, txt, dum = lrow("full"), lrow("context"), lrow("text"), lrow("dummy")

slides = []
def slide(title, body, kicker=""):
    slides.append(f'<section class="slide">{f"<div class=k>{kicker}</div>" if kicker else ""}<h2>{title}</h2>{body}</section>')

slide("NBA 新闻线索分诊分类器", """<div class="cover-sub">从一句话线索到「重点报道 / 常规流程」的分诊模型</div>
<div class="cover-meta">759 条 ESPN 公开新闻 · 时间切分 · 三档阶梯对照 · 分组审计 · 20 条盲测<br>组号 [填写组号] ｜ 成员 魏翟（P251012364） ｜ 2026-12-31</div>""")

slide("1｜岗位与任务：编辑台的分诊问题", """<ul>
<li>对标岗位：体育资讯平台 NBA 频道 新闻编辑 / 内容运营</li>
<li>线索到达编辑台：派记者做深度稿（<b>重点线索</b>）还是走快讯 / 前瞻 / 赛后（<b>常规流程</b>）</li>
<li>分析单元：1 篇 ESPN NBA 新闻条目；标签 = 公开稿件类型 story vs 其他</li>
<li>输出 = 概率 + 阈值判定，只作提示，不自动删稿 / 派稿</li>
<li>硬约束：只用线索到达时可得的信息（标题 + 排期时段）</li>
</ul>""")

slide("2｜数据与标签（DATA_CARD 摘要）", """<ul>
<li>原始采集 843 → 清洗去重后 <b>759</b>（剔除非 NBA 82、重复 2）</li>
<li>训练/开发 570（正例 168）｜锁死测试 189（正例 40）</li>
<li>正例 = story 208 条（27.4%）；负例 = headlinenews / preview / recap</li>
<li>不入模：署名（成稿后信息）、编辑 topic、任何传播数据</li>
<li>抽检 30 条（seed 42）：标题/日期 30/30 合格，28/30 URL 属 /nba/</li>
</ul>""")

slide("3｜防泄漏切分", """<ul>
<li>按时间切分：≤ 2026-12-20 训练 / > 2026-12-20 测试，锁死测试只评一次</li>
<li>TF-IDF 与标准化只在训练折拟合（Pipeline），5 折 CV 重新拟合</li>
<li>阈值在训练集 OOF 选定（0.58），不拿测试集调参</li>
<li>标题规范化去重；成稿后信息（署名）只做分组审计</li>
</ul>""")

slide("4｜三档阶梯对照（同一测试集 189 条）", f"""<table>
<tr><th>方案</th><th>阈值</th><th>Precision</th><th>Recall</th><th>Macro-F1</th><th>TN/FP/FN/TP</th></tr>
<tr><td>最笨基线（多数类）</td><td>0.50</td><td>0.000</td><td>0.000</td><td><b>0.441</b></td><td>149/0/40/0</td></tr>
<tr><td>仅上下文（时段/长度/标点）</td><td>0.53</td><td>0.821</td><td>0.800</td><td><b>0.880</b></td><td>142/7/8/32</td></tr>
<tr><td>纯文本（TF-IDF 消融）</td><td>0.54</td><td>0.897</td><td>0.650</td><td><b>0.849</b></td><td>146/3/14/26</td></tr>
<tr><td>上下文 + 文本（最终）</td><td>0.58</td><td>0.912</td><td>0.775</td><td><b>0.899</b></td><td>146/3/9/31</td></tr>
</table><p class="note">5 折 CV：0.414±0.001 ｜ 0.872±0.042 ｜ 0.914±0.022 ｜ 0.895±0.026。纯文本跨时段掉分明显（0.914→0.849），融合上下文后测试回到 0.899。</p>""")

slide("5｜阈值取舍：岗位代价决定往哪边偏", """<ul>
<li>OOF Macro-F1 最优点 <b>0.58</b>：P 0.912 / R 0.775（漏 9、误 3）</li>
<li>若 FN : FP = 5 : 1（漏掉重点线索更贵），代价最优点左移到 <b>0.25</b>：R 0.900 / P 0.643 / F1 0.832</li>
<li>策略：平时 0.58 控复核量；交易截止日 / 季后赛等大新闻周下调到 0.40–0.45 提召回</li>
</ul>""")

slide("6｜分组误差审计：谁在被漏判？", """<table>
<tr><th>子群体</th><th>n</th><th>FP 率</th><th>FN 率</th><th>Macro-F1</th></tr>
<tr><td>AP 通讯社稿</td><td>57</td><td>0.018</td><td>0.000</td><td>0.496*</td></tr>
<tr><td>Data Skrive 自动稿</td><td>33</td><td>0.000</td><td>0.000</td><td>1.000</td></tr>
<tr><td>ESPN 员工稿</td><td>9</td><td>0.000</td><td>0.286</td><td>0.750</td></tr>
<tr><td>NBA Insiders 专栏</td><td>9</td><td>0.000</td><td>0.000</td><td>1.000</td></tr>
<tr><td>具名记者稿</td><td>76</td><td>0.038</td><td>0.292</td><td>0.854</td></tr>
</table><p class="note">*AP 组全为负例，单类 F1 拉低 Macro-F1。结论：漏报集中在具名记者 / ESPN 员工的分析、评论、人物型深度稿（约 28–29%）；通讯社与自动稿几乎无误报。</p>""")

fn = ERR[ERR.outcome == "FN"].head(2); fp = ERR[ERR.outcome == "FP"].head(2)
def ex(r, tag):
    return f'<li><b>{tag}</b>｜{E(r.headline)}</li><li class="sub">→ {E(r.attribution)}</li>'
slide("7｜典型错例与归因", f"<ul>{ex(fn.iloc[0], '漏报 FN')}{ex(fn.iloc[1], '漏报 FN')}{ex(fp.iloc[0], '误报 FP')}{ex(fp.iloc[1], '误报 FP')}</ul><p class='note'>抽查 24 条（测试 12 + 开发 12）：FN 多为评论/人物/分析型深度稿，FP 多为带调查词或交易句式的快讯。</p>")

rows = "".join(f"<tr><td>{r.blind_id}</td><td>{E(r.headline)[:78]}</td><td>{r.model_suggestion}</td><td>{r.model_prob}</td></tr>" for r in B.itertuples())
slide("8｜20 条盲测：人工 vs 模型辅助", f"""<p class="note">协议：测试集分层抽 20 条匿名标题（10 正 10 负），先纯人工判断并计时，全部完成后再看模型建议；工具 docs/blind_test_tool.html 自动记录时间戳并导出 CSV。<b>此环节必须本人真实执行，不代填</b>；完成后重跑 src/build_report.py 自动填入结果。</p>
<table><tr><th>编号</th><th>匿名标题</th><th>模型建议</th><th>概率</th></tr>{rows}</table>""")

slide("9｜边界反思与人工底线", """<ul>
<li>未观测混杂：记者资历与独家、热点撞车、版面容量、球队市场、封面/视频素材</li>
<li>采样偏差：仅 ESPN 英文源、搜索相关度返回（非全量）、12 月交易稿偏多</li>
<li>标签噪声：同一事件先快讯后深度稿；部分 story 实为轻量稿</li>
<li>相关性 ≠ 因果：学的是历史编辑习惯与标题句式</li>
<li>必须人工拍板：调查/争议稿事实核查、信息源级别、伦理隐私、删稿/派稿</li>
</ul>""")

slide("10｜复现与协作", """<ul>
<li>一键复现：<code>python src/train_eval.py</code>（种子 42）；全流程 <code>bash scripts/run_all.sh</code></li>
<li>仓库：DATA_CARD / MODEL_CARD / README / src / results / docs / classifier 演示页</li>
<li>演示页 classifier/nba-news-triage-v9.html：规则分诊 + 离线模型推理（不联网）</li>
<li>GitHub：5 个 Issue + PR 记录；答辩后开修订 PR</li>
</ul>""")

HTML_DOC = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>
@page { size: 13.333in 7.5in; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; color: #14213d; }
.slide { width: 13.333in; height: 7.42in; padding: 0.55in 0.7in; position: relative; background: #fff; }
.slide + .slide { break-before: page; }
.slide:first-child { background: #14213d; color: #fff; display: flex; flex-direction: column; justify-content: center; }
.slide:first-child h2 { border: 0; color: #fff; font-size: 34pt; margin: 0 0 14px; padding: 0; }
.cover-sub { font-size: 17pt; opacity: .85; margin-bottom: 26px; }
.cover-meta { font-size: 12pt; opacity: .65; line-height: 1.9; }
h2 { font-size: 23pt; margin: 0 0 18px; padding-left: 14px; border-left: 8px solid #c8102e; }
ul { margin: 0 0 0 22px; }
li { font-size: 16pt; line-height: 1.65; margin: 9px 0; }
li.sub { font-size: 12.5pt; color: #5b6475; list-style: none; margin-left: -8px; }
table { width: 100%; border-collapse: collapse; font-size: 12.5pt; margin: 6px 0; }
th, td { border: 1px solid #d5dae3; padding: 6px 8px; text-align: left; }
th { background: #14213d; color: #fff; }
tr:nth-child(even) td { background: #f4f6fa; }
.note { font-size: 11.5pt; color: #5b6475; margin-top: 10px; line-height: 1.6; }
code { background: #f1f3f8; padding: 1px 5px; border-radius: 3px; }
</style></head><body>""" + "\n".join(slides) + "</body></html>"

open("docs/汇报演示稿.html", "w", encoding="utf-8").write(HTML_DOC)
HTML(string=HTML_DOC).write_pdf("docs/汇报演示稿.pdf")
print("slides pdf written, pages:", len(slides))
