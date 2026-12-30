# -*- coding: utf-8 -*-
"""把训练好的离线模型嵌入 v8 页面，生成 v9（规则分诊 + 离线模型演示）"""
import json

v8 = open("/workspace/nba-classifier-v8.html", encoding="utf-8").read()
model = json.load(open("../.private/model_weights.json", encoding="utf-8"))

CSS = """
/* ===== v9: 离线实验模型区块 ===== */
.lab-panel{background:#fff;border:1px solid #E6E6EA;border-radius:18px;padding:24px 26px;box-shadow:0 10px 30px rgba(20,33,61,.07);margin-bottom:18px}
.lab-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:10px;margin-bottom:6px}
.lab-tag{font-size:11px;font-weight:800;letter-spacing:1px;color:#fff;background:#1D428A;padding:3px 10px;border-radius:999px}
.lab-head h2{font-size:19px;font-weight:900;color:#14213D}
.lab-desc{font-size:13px;color:#6A7080;margin-bottom:14px;line-height:1.7}
.lab-row{display:flex;gap:10px;flex-wrap:wrap}
#labTitle{flex:1;min-width:260px;height:48px;padding:0 14px;border:1.5px solid #DDE1E8;border-radius:12px;font-size:14px;font-family:inherit;outline:none}
#labTitle:focus{border-color:#1D428A}
#labBtn{height:48px;padding:0 24px;border:0;border-radius:12px;background:#14213D;color:#fff;font-weight:800;letter-spacing:1px;cursor:pointer;font-family:inherit}
#labBtn:hover{background:#1D428A}
.lab-hint{font-size:12px;color:#8A90A0;margin-top:10px}
.lab-hint a{color:#1D428A;cursor:pointer;text-decoration:underline}
.lab-out{margin-top:16px;border-top:1px dashed #DDE1E8;padding-top:14px}
.lab-top{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.lab-prob{font-size:30px;font-weight:900;color:#14213D;line-height:1}
.lab-verdict{font-size:14px;font-weight:800;padding:5px 12px;border-radius:8px;color:#fff}
.lab-verdict.pos{background:#C8102E}.lab-verdict.neg{background:#5A6B93}
.lab-meta{font-size:12.5px;color:#6A7080}
.lab-terms{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.lab-term{font-size:12px;padding:3px 9px;border-radius:7px;border:1px solid #E6E6EA;background:#FAFAFC}
.lab-term.p{color:#B0102A;border-color:#F0C7CE;background:#FFF5F6}
.lab-term.n{color:#1D428A;border-color:#CAD7EC;background:#F4F8FF}
.lab-warn{font-size:12px;color:#8A6A28;background:#FFF8E8;border:1px solid #F0DDB0;border-radius:8px;padding:6px 10px;margin-top:10px;display:none}
.lab-foot{font-size:11.5px;color:#8A90A0;margin-top:10px;line-height:1.6}
"""

HTML_BLOCK = """
  <section class="lab-panel" id="labPanel">
    <div class="lab-head"><span class="lab-tag">实验模型 · 离线</span><h2>英文标题 → 重点线索概率</h2></div>
    <p class="lab-desc">课堂评测模型（TF-IDF + 逻辑回归，时间切分测试集 Macro-F1 <b>0.899</b>）。只用标题与发布前元数据，<b>不联网、可离线复算</b>；与下方中文线索分诊相互独立（下方为编辑规则演示，非评测模型）。</p>
    <div class="lab-row">
      <input id="labTitle" placeholder="输入一条英文 NBA 标题，例如：Sources: Warriors land Anthony Davis, ship Draymond Green to Wizards">
      <button id="labBtn" type="button">预测</button>
    </div>
    <p class="lab-hint">示例：<a id="labEg">Sources: Warriors land Anthony Davis, ship Draymond Green to Wizards</a> ｜ <a id="labEg2">Lakers beat Celtics behind LeBron's 30 points</a></p>
    <div class="lab-out" id="labOut" style="display:none">
      <div class="lab-top">
        <div class="lab-prob" id="labProb">0.000</div>
        <div class="lab-verdict" id="labVerdict">—</div>
        <div class="lab-meta" id="labMeta"></div>
      </div>
      <div class="lab-terms" id="labTerms"></div>
      <div class="lab-warn" id="labWarn">概率接近阈值，建议编辑人工复核。</div>
      <div class="lab-foot" id="labFoot"></div>
    </div>
  </section>
"""

JS_BLOCK = """
<script id="labModelScript">
(function(){
  var M = __MODEL_JSON__;
  var vocab = {}; M.tokens.forEach(function(t,i){ vocab[t]=i; });
  var stop = {}; M.stop_words.forEach(function(w){ stop[w]=true; });
  function sigmoid(z){ return 1/(1+Math.exp(-z)); }
  function predict(title){
    var raw = String(title||'').trim();
    if(!raw) return null;
    var low = raw.toLowerCase();
    var toks = (low.match(/[a-z0-9_]{2,}/g)||[]).filter(function(t){ return !stop[t]; });
    var grams = toks.slice();
    for(var i=0;i<toks.length-1;i++) grams.push(toks[i]+' '+toks[i+1]);
    var tf = {};
    grams.forEach(function(g){ if(g in vocab) tf[g]=(tf[g]||0)+1; });
    var x = new Float64Array(M.tokens.length), norm = 0;
    for(var g in tf){ var idx=vocab[g]; var v=(1+Math.log(tf[g]))*M.idf[idx]; x[idx]=v; norm+=v*v; }
    norm = Math.sqrt(norm)||1;
    var logit = M.intercept, contrib = [];
    for(var i=0;i<x.length;i++){ if(x[i]){ var c=(x[i]/norm)*M.coef_txt[i]; logit+=c; contrib.push([M.tokens[i],c]); } }
    var d = new Date();
    var hour = d.getHours(), wd = (d.getDay()+6)%7;
    var words = (raw.match(/[A-Za-z0-9'\\-]+/g)||[]).length;
    var ctx = [Math.sin(2*Math.PI*hour/24), Math.cos(2*Math.PI*hour/24),
               Math.sin(2*Math.PI*wd/7), Math.cos(2*Math.PI*wd/7),
               raw.length, words, /\\d/.test(raw)?1:0, /\\?/.test(raw)?1:0, /:/.test(raw)?1:0];
    for(var j=0;j<9;j++){ logit += ((ctx[j]-M.ctx_mean[j])/M.ctx_scale[j])*M.coef_ctx[j]; }
    var p = sigmoid(logit);
    contrib.sort(function(a,b){ return Math.abs(b[1])-Math.abs(a[1]); });
    return {p:p, thr:M.threshold, contrib:contrib.slice(0,8), hour:hour, wd:wd, words:words};
  }
  var titleEl = document.getElementById('labTitle'), btn = document.getElementById('labBtn'), out = document.getElementById('labOut');
  function render(title){
    var r = predict(title);
    if(!r) return;
    out.style.display='block';
    document.getElementById('labProb').textContent = r.p.toFixed(3);
    var v = document.getElementById('labVerdict');
    var pos = r.p >= r.thr;
    v.textContent = pos ? '判定：重点线索（值得深度跟进）' : '判定：常规流程（快讯 / 前瞻 / 战报）';
    v.className = 'lab-verdict ' + (pos?'pos':'neg');
    document.getElementById('labMeta').textContent = '阈值 ' + r.thr + ' ｜ 发布时段 ' + r.hour + ' 时（星期 ' + (r.wd+1) + '）｜ 标题 ' + r.words + ' 词';
    document.getElementById('labTerms').innerHTML = r.contrib.map(function(c){
      var cls = c[1]>0?'p':'n'; var sign = c[1]>0?'+':'';
      var name = c[0].replace(/&/g,'&amp;').replace(/</g,'&lt;');
      return '<span class="lab-term '+cls+'">'+name+' '+sign+c[1].toFixed(3)+'</span>';
    }).join('');
    document.getElementById('labWarn').style.display = Math.abs(r.p-r.thr)<0.08 ? 'block' : 'none';
    document.getElementById('labFoot').textContent = '模型：TF-IDF(1-2gram, '+M.tokens.length+' 词) + 9 维上下文逻辑回归 ｜ 参数文件 classifier/model_weights.json ｜ 阈值来自训练集 OOF Macro-F1 最优点';
  }
  btn.addEventListener('click', function(){ render(titleEl.value); });
  titleEl.addEventListener('keydown', function(e){ if(e.key==='Enter'){ render(titleEl.value); } });
  document.getElementById('labEg').addEventListener('click', function(){ titleEl.value='Sources: Warriors land Anthony Davis, ship Draymond Green to Wizards'; render(titleEl.value); });
  document.getElementById('labEg2').addEventListener('click', function(){ titleEl.value="Lakers beat Celtics behind LeBron's 30 points"; render(titleEl.value); });
})();
</script>
"""

html_out = v8.replace("</style>", CSS + "</style>")
html_out = html_out.replace('<main class="wrap">', '<main class="wrap">\n' + HTML_BLOCK)
html_out = html_out.replace("</body>", JS_BLOCK.replace("__MODEL_JSON__", json.dumps(model, ensure_ascii=False, separators=(",", ":"))) + "\n</body>")
# 副标题注明两种模式
html_out = html_out.replace("先评级 · 再核验 · 旧事另作时效评级", "规则分诊（S/A/B/C/D）· 离线模型推理（实验）· 联网核验")
open("../.private/nba-news-triage-v9.html", "w", encoding="utf-8").write(html_out)
open("/workspace/nba-classifier-v9.html", "w", encoding="utf-8").write(html_out)
print("v9 written:", len(html_out), "bytes")
