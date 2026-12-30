# -*- coding: utf-8 -*-
"""生成离线盲测工具 docs/blind_test_tool.html（人工先判 → 再看模型建议 → 导出带时间戳的 CSV）"""
import json, pandas as pd, html

df = pd.read_csv("results/blind_test_20.csv")
rows = [{"id": r.blind_id, "h": r.headline, "m": r.model_suggestion, "p": float(r.model_prob)}
        for r in df.itertuples()]
data_js = json.dumps(rows, ensure_ascii=False)

HTML = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NBA 新闻线索分诊 · 20 条盲测工具</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif;background:#f4f5f7;color:#14161a;line-height:1.7;padding:24px}
.wrap{max-width:920px;margin:0 auto}
h1{font-size:22px;margin-bottom:6px}
.sub{color:#6a7080;font-size:13px;margin-bottom:16px}
.bar{display:flex;gap:14px;flex-wrap:wrap;background:#fff;border:1px solid #e6e6ea;border-radius:10px;padding:12px 16px;margin-bottom:14px;font-size:13px}
.bar b{color:#1d428a}
.card{background:#fff;border:1px solid #e6e6ea;border-radius:10px;padding:14px 16px;margin-bottom:10px}
.bid{font-size:12px;color:#8a90a0;font-weight:700}
.hl{font-size:16px;font-weight:700;margin:4px 0 10px}
.btns{display:flex;gap:10px}
.btn{border:1px solid #d8dbe2;background:#fff;border-radius:8px;padding:7px 16px;font-size:13.5px;cursor:pointer;font-weight:700}
.btn:hover{border-color:#1d428a;color:#1d428a}
.btn.sel{background:#1d428a;border-color:#1d428a;color:#fff}
.btn.sel.no{background:#6a7080;border-color:#6a7080}
.done{color:#1e7b34;font-weight:700;font-size:12.5px;margin-top:6px;display:none}
.finish{display:block;width:100%;padding:13px;border:0;border-radius:10px;background:#c8102e;color:#fff;font-size:15px;font-weight:800;cursor:pointer;margin:14px 0}
.finish:disabled{background:#c9ccd4;cursor:not-allowed}
table{width:100%;border-collapse:collapse;font-size:12.5px;background:#fff;margin-top:12px}
th,td{border:1px solid #e6e6ea;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#fafafc;color:#6a7080}
.ok{color:#1e7b34;font-weight:700}.bad{color:#b0102a;font-weight:700}
.phase2{display:none}
.tools{display:flex;gap:10px;margin-top:12px}
.tools button{padding:9px 18px;border-radius:8px;border:1px solid #1d428a;background:#fff;color:#1d428a;font-weight:700;cursor:pointer}
.note{font-size:12px;color:#6a7080;margin-top:10px}
</style></head><body><div class="wrap">
<h1>NBA 新闻线索分诊 · 20 条盲测</h1>
<div class="sub">任务：判断每条标题属于「重点线索（值得派记者做深度稿/重点报道）」还是「常规流程（快讯 / 赛前前瞻 / 赛后战报）」。<b>先凭人工独立判断，全部完成后才能看到模型建议。</b></div>
<div class="bar"><span>已判断：<b id="cnt">0</b>/20</span><span>开始时间：<b id="t0">—</b></span><span>已用：<b id="el">0</b> 秒</span></div>
<div id="cards"></div>
<button class="finish" id="finish" disabled>完成人工判断，查看模型建议并记录复核</button>
<div class="phase2" id="p2">
  <h2 style="font-size:17px;margin:10px 0 6px">复核：人工 vs 模型建议</h2>
  <div class="sub">下方列出你的人工判断与模型建议。若你看了模型建议后认为需要改判，请勾选「改判」——这会如实记录为一次受模型影响的改判（盲信或纠偏）。</div>
  <table id="rev"></table>
  <div class="tools">
    <button id="exp">导出 CSV 记录</button>
    <button onclick="window.print()">打印 / 另存为 PDF 凭证</button>
  </div>
  <div class="note" id="stamp"></div>
</div>
<script>
const DATA = __DATA__;
const start = new Date();
document.getElementById('t0').textContent = fmt(start);
function fmt(d){const p=n=>String(n).padStart(2,'0');return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds());}
const state = {}; // id -> {choice, ms, at}
const cards = document.getElementById('cards');
DATA.forEach((d,i)=>{
  const el=document.createElement('div'); el.className='card';
  el.innerHTML=`<div class="bid">${d.id}</div><div class="hl">${esc(d.h)}</div>
    <div class="btns"><button class="btn" data-k="1">重点线索</button><button class="btn no" data-k="0">常规流程</button></div>
    <div class="done">已记录</div>`;
  cards.appendChild(el);
  el.querySelectorAll('.btn').forEach(b=>b.addEventListener('click',()=>{
    el.querySelectorAll('.btn').forEach(x=>x.classList.remove('sel'));
    b.classList.add('sel');
    state[d.id]={choice:+b.dataset.k, at:new Date(), ms:(state[d.id]?state[d.id].acc||0:0)};
    // 若重复修改同一题，仍按最后一次时间计算
    el.querySelector('.done').style.display='block';
    update();
  }));
});
function esc(s){return s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
setInterval(()=>{document.getElementById('el').textContent=Math.round((new Date()-start)/1000);},500);
function update(){
  const n=Object.keys(state).length; document.getElementById('cnt').textContent=n;
  document.getElementById('finish').disabled = n<DATA.length;
}
document.getElementById('finish').addEventListener('click',()=>{
  document.getElementById('finish').style.display='none';
  document.getElementById('p2').style.display='block';
  const tb=document.getElementById('rev');
  tb.innerHTML='<tr><th>编号</th><th>人工判断</th><th>模型建议</th><th>概率</th><th>一致?</th><th>看模型后改判</th></tr>';
  DATA.forEach(d=>{
    const s=state[d.id]; const agree=(+ (d.m==='重点线索')===s.choice);
    tb.innerHTML+=`<tr><td>${d.id}</td><td>${s.choice===1?'重点线索':'常规流程'}</td><td>${d.m} (${d.p.toFixed(2)})</td><td>${d.p.toFixed(2)}</td><td class="${agree?'ok':'bad'}">${agree?'一致':'不一致'}</td><td><input type="checkbox" data-chg="${d.id}"></td></tr>`;
  });
  document.getElementById('stamp').textContent='完成人工判断时间：'+fmt(new Date());
});
document.getElementById('exp').addEventListener('click',()=>{
  const end=new Date(); const rows=[['blind_id','headline','human_choice','human_seconds','model_suggestion','model_prob','changed_after_model','judged_at']];
  DATA.forEach(d=>{const s=state[d.id]; const chg=document.querySelector(`input[data-chg="${d.id}"]`); rows.push([d.id,d.h.replace(/"/g,'""'),s.choice,s.ms? (s.ms/1000).toFixed(1):'',d.m,d.p.toFixed(3),(chg&&chg.checked)?1:0,s.at.toISOString()]);});
  let csv='\\ufeff'+rows.map(r=>r.map(x=>`"${String(x).replace(/"/g,'""')}"`).join(',')).join('\\n');
  const blob=new Blob([csv],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='blind_test_record.csv'; a.click();
  const meta=document.createElement('div'); meta.style.marginTop='10px';
  meta.textContent='开始 '+start.toISOString()+' / 结束 '+end.toISOString();
  document.getElementById('stamp').appendChild(meta);
});
</script></div></body></html>"""
HTML = HTML.replace("__DATA__", data_js)
open("docs/blind_test_tool.html", "w", encoding="utf-8").write(HTML)
print("docs/blind_test_tool.html written, items:", len(rows))
