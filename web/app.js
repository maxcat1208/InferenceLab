"use strict";
const $=id=>document.getElementById(id);
const routes=["paired","topk","prefix","replay","routing","speculative","benchmark","scheduler"];
const initial=()=>[["11110000","11001100"],{k:2,scores:[9,7,7,2]}, {pages:"ABCX",cap:4},0];
const models=initial();
let english=false, tab=4;
const t=(cn,en)=>english?en:cn;
const svg=(path,w=20)=>'<svg width="'+w+'" height="'+w+'" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>';
const icons=["M3 5h7v6H3zM14 5h7v6h-7zM3 15h7v5H3zM14 15h7v5h-7z","M4 5h16M4 12h10M4 19h5M20 10v10m-3-3 3 3 3-3","M4 4h16v6H4zM4 14h16v6H4zM7 7h2m-2 10h2","M4 6h10l4 4m2-7v7h-7M20 18H10l-4-4m-2 7v-7h7"];
function btn(key,label,on=false,extra=""){
  return '<button data-key="'+key+'" class="btn '+(on?'active':'')+'" '+extra+'>'+label+'</button>';
}
function choose(key,values,val){
  return '<div class="set">'+values.map((v,i)=>'<button data-key="'+key+'-'+i+'" aria-pressed="'+(v===val)+'">'+v+'</button>').join('')+'</div>';
}
function stats(label,big,line,grid,extra=""){
  return '<aside class="outputs" aria-live="polite"><div><div class="caption">'+label+'</div><div class="big">'+big+'</div>'+line+'</div><div class="outputgrid">'+grid.map(([a,b])=>'<div><span>'+a+'</span><b class="num">'+b+'</b></div>').join('')+'</div>'+(extra?'<p>'+extra+'</p>':'')+'</aside>';
}
function board(markup,metrics){
  $('work').innerHTML='<div class="board">'+markup+'</div>'+metrics;
}
function intro(title,hint,note,cli){
  $('title').textContent=title;$('hint').textContent=hint;
  $('note').innerHTML='<strong>'+t('如何解读','Interpretation')+'</strong>　'+note;
  $('cmd').innerHTML='<span>'+(tab===0?t('仓库根目录 · 仅复现默认样例','From the repository root · Default CSVs only'):t('仓库根目录 · 运行示例','Run from the repository root'))+'</span><code>python -B experiments/'+cli+'</code>';
}
function paired(){
  let [a,b]=models[0],up=0,down=0,cell='';
  const ids=Array.from({length:8},(_,i)=>i);
  const count=x=>Array.from(x,Number).reduce((s,i)=>s+i,0);
  const scores=[count(a),count(b)];
  let h='<div class="pairgrid"><div></div>'+ids.map(i=>'<div class="id">Q'+(i+1)+'</div>').join('');
  for(const [r,s] of [a,b].entries()){
    const row=r?'B':'A';
    h+='<div class="label">'+row+'</div>';
    for(const i of ids){
      const ok=s[i]==='1';
      h+='<button class="cell '+(ok?'pass':'')+'" data-key="cell-'+r+'-'+i+'" aria-label="'+row+' Q'+(i+1)+' '+(ok?t('答对','correct'):t('答错','wrong'))+'" aria-pressed="'+ok+'">'+(ok?'✓':'×')+'</button>';
    }
  }
  h+='<div class="label">Δ</div>';
  for(const i of ids){
    const d=+b[i]-a[i];up+=d===1;down+=d===-1;
    h+='<div class="cell delta '+(d>0?'gain':d<0?'loss':'')+'">'+(d>0?'+1':d<0?'−1':'·')+'</div>';
  }
  const flips=up+down;
  h+='</div><div class="legend"><span><i class="dot plus"></i>'+t('错 → 对','Gained')+'</span><span><i class="dot minus"></i>'+t('对 → 错','Lost')+'</span><span><i class="dot"></i>'+t('得分未变','Unchanged')+'</span></div>';
  const fmt=n=>(n>0?'+':'')+n;
  const bar='<div class="bar"><span class="wins" style="width:'+up*12.5+'%"></span><span class="losses" style="width:'+down*12.5+'%"></span><span class="same" style="width:'+(8-flips)*12.5+'%"></span></div>';
  board(h,stats(t('逐题翻转率','Item flip rate'),flips*12.5+'%',bar,[[t('A 轮得分','Run A'),scores[0]+'/8'],[t('B 轮得分','Run B'),scores[1]+'/8'],[t('新增答对','Gained'),up],[t('新增答错','Lost'),down]],t('准确率变化 '+fmt((up-down)*12.5)+' 个百分点。','Accuracy changed by '+fmt((up-down)*12.5)+' percentage points.')));
  intro(scores[0]===scores[1]?t('总分相同，哪些题变了？','Same score, different answers?'):t('总分变了，哪些题有变化？','Different scores. Which answers changed?'),t('点击 A、B 两行的任意格子，切换答对或答错。','Select any cell in A or B to toggle the verdict.'),
    t('本次有 '+flips+' 道题变了。翻转数是新增答对数与新增答错数之和，净增分则看两者之差。仅比较同一批题的二元得分。',flips+(flips===1?' verdict changed.':' verdicts changed.')+' Add gains and losses to count flips. Subtract losses from gains to find the net score change. This is a descriptive comparison on matched items.'),'paired-eval/paired.py --ids');
}
function topk(){
  const {k,scores}=models[1],values=[1,2,8,4];
  let h='<div class="row"><b>K</b>'+choose("k",[1,2,3,4],k)+'<span class="small">'+t('按分数选前 K 项','Select by score')+'</span></div>';
  h+='<div class="topgrid">'+scores.map((s,i)=>{
    const step=(dir,sign,bound)=>'<button data-key="score-'+i+'-'+dir+'" aria-label="ID '+i+' '+(dir?t('加分','increase'):t('减分','decrease'))+'" '+(s===bound?'disabled':'')+'>'+sign+'</button>';
    return '<div class="score '+(scores.filter(x=>x===s).length>1?'tied':'')+'"><span>ID '+i+'</span><div class="row">'+step(0,'−',0)+'<b class="num">'+s+'</b>'+step(1,'+',12)+'</div><span>'+t('关联值 ','Value ')+values[i]+'</span></div>';
  }).join('')+'</div>';
  const calculate=(reverse,fix)=>{
    const arr=reverse?[3,2,1,0]:[0,1,2,3];
    const ids=arr.sort((a,b)=>scores[b]-scores[a]||(fix?a-b:0)).slice(0,k);
    return {ids,total:ids.reduce((s,i)=>s+values[i],0)};
  };
  const [a,b,c]=[calculate(false,false),calculate(true,false),calculate(true,true)];
  const diff=a.ids.some((v,i)=>b.ids[i]!==v),members=a.ids.some(v=>!b.ids.includes(v));
  const row=(name,r)=>'<div class="scan"><span>'+name+'</span><span class="order">'+r.ids.join(' · ')+'</span><b>'+r.total+'</b></div>';
  h+='<div class="scan head"><span>'+t('并列时','Tie rule')+'</span><span>'+t('入选 ID','Selected IDs')+'</span><b>'+t('关联值之和','Value sum')+'</b></div>'+row(t('先到优先 · 正序','First · forward'),a)+row(t('先到优先 · 逆序','First · reverse'),b)+row(t('小 ID 优先 · 双向','Low ID · both'),c);
  board(h,stats(t('先到优先 · 关联值之和','First seen · value sums'),a.total+' / '+b.total,'<p>'+t('正序 / 逆序','Forward / reverse')+'</p>',[[t('固定小 ID · 正序','Low ID · forward'),c.total],[t('固定小 ID · 逆序','Low ID · reverse'),c.total]],members?t('入选成员发生变化。','Different items are selected.'):diff?t('成员相同，仅顺序改变。','Same items in a different order.'):t('两次入选的成员和顺序一致。','Same items in the same order.')));
  intro(t('遇到同分，Top-K 选中了谁？','Who wins a Top-K tie?'),t('调整 K 或分数。橙色表示同分，关联值保持不变。','Adjust K or a score. Orange marks tied scores. Values stay fixed.'),
    t('正序按 ID 从 0 到 3 遍历，逆序相反。先按分数降序，再按原始 ID 升序，就能让并列项的次序固定。关联值来自合成数据。','Forward scans IDs 0 through 3. Reverse scans the opposite way. Break equal scores by the lower original ID for consistent selection. The payload values are synthetic.'),'topk-ties/topk.py -k '+k+' --scores '+scores.join(' '));
}
function prefix(){
  const {pages,cap}=models[2],warm='ABCD';
  let hits=0;
  while(hits<cap&&pages[hits]===warm[hits])hits++;
  let h='<div class="row"><b>'+t('缓存容量','Capacity')+'</b>'+choose("cap",[0,1,2,3,4],cap)+'</div>';
  h+='<div class="pagerow"><div class="label">'+t('预热','Warm')+'</div>'+Array.from(warm,(p,i)=>'<div class="tile" style="opacity:'+(i<cap?1:0.44)+'">'+p+'</div>').join('')+'</div>';
  h+='<div class="pagerow"><div class="label">'+t('请求','Query')+'</div>'+Array.from(pages,(p,i)=>'<button class="tile '+(i<hits?'hit':'miss')+'" data-key="page-'+i+'">'+p+'<span>'+(i<hits?t('命中','Hit'):t('未命中','Miss'))+'</span></button>').join('')+'</div>';
  h+='<div class="rail"><b class="small">'+t('预热后保存的键','Resident keys')+'</b>'+(cap?Array.from({length:cap},(_,j)=>'<span>'+warm.slice(0,j+1)+'</span>').join(''):'∅')+'</div>';
  h+='<div class="legend">'+['ABCD','ABCX','XBCD'].map(p=>btn('warm-'+p,p,pages===p)).join('')+'</div>';
  board(h,stats(t('可复用的前缀页','Reusable prefix pages'),hits+' / 4','<div class="bar"><span class="wins" style="width:'+hits*25+'%"></span><span class="same" style="flex:1"></span></div>',[[t('命中率','Hit rate'),hits*25+'%'],[t('需计算','Misses'),4-hits]],cap===0?t('容量为零，不保存任何页。','Capacity is zero. No pages are stored.'):hits===4?t('四页全部复用。','All four pages match.'):hits===cap?t('当前已达到缓存容量。','All resident pages matched.'):t('第 '+(hits+1)+' 页前缀已改变，后续页也要重新计算。','Prefix mismatch at page '+(hits+1)+'. The suffix must also be recomputed.')));
  intro(t('只改一页，缓存还能复用多少？','Change one page. How much can be reused?'),t('点击请求中的页，在原字符和 X 之间切换。每次重新预热。','Toggle a query page between its original letter and X. Each trial starts fresh.'),
    t('每个字母代表一个完整的合成页，键包含从开头到当前页的全部内容。只统计连续前缀命中，无法用来推算真实延迟。','Each letter stands for one full synthetic page. Its key includes the entire prefix up to that page. These logical hits do not measure runtime latency.'),'prefix-cache/prefix_cache.py --capacity '+cap+' '+pages);
}
function replay(){
  const names=[t('传输重放','Redelivery'),t('解析重复','Double emission'),t('不同 ID','Distinct IDs'),t('参数截断','Truncated'),t('同号冲突','ID conflict')];
  const scenes=['transport','decoder','distinct','truncated','conflict'];
  const n=models[3];
  let h='<div class="choices">'+names.map((v,i)=>btn('case-'+i,v,n===i,'aria-pressed="'+(n===i)+'"')).join('')+'</div>';
  const sources=n===2?['A','B']:n===4?['A','A']:['A'];
  const deliveries=n===0?[0,0]:sources.map((_,i)=>i);
  const seen=new Map(), lines=[];
  let parsed=0,emitted=0,rejected=0,replays=0,conflicts=0;
  const add=(name,msg)=>lines.push('<div><span class="value">'+name+'</span><span>'+msg+'</span></div>');
  for(const i of deliveries){
    const id=sources[i],color=n===4&&i===1?'gold':'blue';
    if(n===3){rejected++;add('A / …',t('参数未闭合，拒绝解析','Incomplete arguments. Rejected.'));continue}
    parsed++;
    for(let j=0;j<(n===1?2:1);j++){
      emitted++;
      if(!seen.has(id)){seen.set(id,color);add(id+' / '+color,t('登记一次模拟动作','Count one simulated action'))}
      else if(seen.get(id)===color){replays++;add(id+' / '+color,t('已处理，跳过重放','Already counted. Skip replay.'))}
      else{conflicts++;add(id+' / '+color,t('参数冲突，拦截','Conflicting arguments. Blocked.'))}
    }
  }
  const values=[sources.length,deliveries.length,parsed,emitted,seen.size];
  const captions=t(['生成','送达','解析','发出','计数'],['Source','Deliver','Parse','Emit','Count']);
  h+='<div class="steps">'+values.map((v,i)=>'<div class="step '+(i&&values[i-1]!==v?'changed':'')+'"><strong>'+captions[i]+'</strong><b>'+v+'</b></div>').join('')+'</div><div class="events">'+lines.join('')+'</div>';
  const notes=[t('一个完整调用被送达两次。','One call is delivered twice.'),t('一次解析发出两份相同结果。','One parse emits two copies.'),t('两个 ID 相互独立，即使参数相同。','The same arguments belong to two distinct IDs.'),t('没有得到完整参数，计数保持为零。','No complete arguments reach the counter.'),t('保留同一 ID 首次通过的参数。','The first valid arguments for this ID are retained.')];
  board(h,stats(t('模拟动作数','Simulated actions'),String(seen.size),'<p>'+notes[n]+'</p>',[[t('跳过重放','Replays'),replays],[t('参数冲突','Conflicts'),conflicts],[t('解析拒绝','Rejected'),rejected],[t('发出结果','Emissions'),emitted]],''));
  intro(t('同一个调用，为什么出现两次？','Why did one call appear twice?'),t('切换事件场景。橙色标记计数发生变化的阶段。','Choose a scenario. Orange highlights a change in count.'),
    t('仅在一次串行重放中按调用 ID 去重。示例工具 paint_dot 只更新内存计数，不执行真实动作，也不保证跨进程或重启后的去重。','Calls are deduplicated by ID within one sequential stream. The fictional paint_dot tool only increments an in-memory counter. No action runs, and there is no cross-process or restart guarantee.'),'tool-replay/tool_replay.py --case '+scenes[n]+' --trace');
}
const modules=[null,null,null,null,RouteLab,SpecLab,BenchLab,QueueLab];
const order=[4,5,6,7,2,1,0,3];
const folders=['paired-eval','topk-ties','prefix-cache','tool-replay','cache-routing','speculative-decoding','benchmark-analyzer',null];
const rootURL='https://github.com/maxcat1208/InferenceLab/blob/showcase/inference-experiments/';
icons.push("M3 12h5l6-7h7m-3-3 3 3-3 3M8 12l6 7h7m-3-3 3 3-3 3",
  "M3 5l7 7-7 7m9-14 7 7-7 7M21 5v14",
  "M3 3v18h18M6 15l5-5 4 3 6-8m-5 0h5v5",
  "M2 4h8v6H2zM14 14h8v6h-8zM14 7h7m-3-3 3 3-3 3M10 17H3m3-3-3 3 3 3");
function readHash(){
  const [key,lang]=location.hash.slice(1).split('/');
  tab=routes.includes(key)?routes.indexOf(key):4;
  if(lang==='en'||lang==='zh')english=lang==='en';
}
function updateHash(){
  const hash='#'+routes[tab]+(english?'/en':'');
  try{history.replaceState(null,'',hash)}catch{location.hash=hash}
}
function render(){
  document.documentElement.lang=english?'en':'zh-CN';
  $('zh').setAttribute('aria-pressed',!english);$('en').setAttribute('aria-pressed',english);
  $('state').textContent=t('浏览器本地计算','Runs in your browser');
  $('headline').textContent=t('推理实验室','Inference experiments');
  $('lead').textContent=t('改一项参数，看请求如何排队、词元如何生成，或用两份压测结果做对照。','Change how requests queue and tokens are generated, or compare two benchmark runs.');
  $('scope').textContent=t('默认使用合成数据。模拟结果无法预测硬件性能。','Synthetic examples. Simulations do not predict hardware performance.');
  $('terms').textContent=t('非商业学习、研究与评估 · 商业使用须事先取得书面许可 ↗','Noncommercial study, research and evaluation · Commercial use requires prior written permission ↗');
  const labs=t(['配对评测','Top-K 同分','前缀缓存','工具调用','缓存路由','投机解码','压测分析','双草稿调度'],
               ['Paired scores','Top-K ties','Prefix cache','Tool replay','Cache routing','Speculative decoding','Benchmarks','Dual drafts']);
  document.title=labs[tab]+' · InferenceLab';
  const label=t('选择实验','Choose experiment');
  $('nav').setAttribute('aria-label',label);
  $('choose').setAttribute('aria-label',label);
  $('nav').innerHTML=order.map((i,pos)=>'<button data-tab="'+i+'" aria-pressed="'+(tab===i)+'">'+svg(icons[i])+labs[i]+'<span class="no" aria-hidden="true">0'+(pos+1)+'</span></button>').join('');
  $('choose').innerHTML=order.map((i,pos)=>'<option value="'+i+'" '+(i===tab?'selected':'')+'>0'+(pos+1)+'　'+labs[i]+'</option>').join('');
  $('reset').innerHTML=svg('M3 11a9 9 0 1 1 2 7M3 4v7h7',17)+'<span>'+t('恢复示例','Reset')+'</span>';
  $('reset').setAttribute('aria-label',t('恢复示例','Reset'));
  draw();
}
function draw(){
  const host=$('work');
  host.replaceChildren();
  host.classList.toggle('single',!!modules[tab]);
  if(tab<4) [paired,topk,prefix,replay][tab]();
  else{
    const [title,hint,details,command]=[
      [t('命中 90% 的节点，就该选它吗？','Should a 90% cache hit win?'),
       t('先看两个节点各要等多久。缩短 A 的队列，看看选择在哪一刻反转。','Compare the two wait times. Shorten the queue at A and find the switching point.'),
       t('预计耗时 = 排队时间 + 冷预填充时间 ×（1 − 可复用前缀比例）。这里只比较同一输入进入解码前的两项成本，假设处理时间随未命中部分线性变化。','Estimated cost = queue wait + cold prefill × (1 − reusable prefix share). This model assumes linear prefill cost for the same prompt and stops before decoding.'),
       'python -B experiments/cache-routing/routing.py'],
      [t('草稿接受率高，一定更快吗？','Does high acceptance guarantee a speedup?'),
       t('切换两个 90% 预设，观察批量变化怎样影响验证成本和最优草稿长度。','Compare the two 90% presets. Watch how batch size affects verification cost and the best draft length.'),
       t('每个位置的接受概率以前面的词元全部通过为条件。每轮提交接受的前缀和一个目标模型词元。倍率以相同批量的常规解码为基准，采用假设的验证成本。','Each acceptance is conditional on all earlier positions being accepted. A round commits the accepted prefix and one target token. Speedups use a synthetic cost model relative to ordinary decoding at the same batch size.'),
       'python -B experiments/speculative-decoding/speculative.py'],
      [t('吞吐提高了，首字也更快吗？','Does higher throughput mean a faster first token?'),
       t('先对照并发 4 的示例，再导入两份数值 CSV。文件只在本页读取，无需上传。','Start with the sample at concurrency 4, or import two numeric CSV files. Files stay in this tab.'),
       t('TTFT 是收到首个词元前的等待时间，TPOT 是后续每个输出词元的平均耗时。只比较成功请求。即使长度和数量一致，工作负载与环境差异仍可能影响结果。','TTFT measures the wait for the first token. TPOT measures the average time per subsequent output token. Only successful requests are included. Matching counts and lengths alone cannot control for workload or environment.'),
       'node --test experiments/benchmark-analyzer/test_analyzer.js'],
      [t('轮流调度，为什么还有请求一直等？','Why can round-robin scheduling leave requests waiting?'),
       t('每列是一次决策。拖动滑块，比较两个草稿器共用阶段偏好和各自切换阶段的结果。','Each column is one decision. Move the slider to compare shared and independent phase preferences.'),
       t('MTP 和 DFlash2 交替工作，分别负责文本和代码。共享偏好时，固定轮换会让同一个草稿器反复选中同一阶段。这段时间线只对应两个长输入和两个已就绪回答的前 2K 轮，K 为每条输入的块数。','MTP and DFlash2 alternate between text and code work. A shared phase can lock each drafter into the same phase every turn. The trace covers the first 2K decisions for two prompts of K chunks and two ready replies.'),
       'python -B compare.py']
    ][tab-4];
    $('title').textContent=title;$('hint').textContent=hint;
    $('note').innerHTML='<strong>'+t('如何解读','Interpretation')+'</strong>　'+details;
    $('cmd').innerHTML='<span>'+t(tab===6?'分析器自测':'仓库根目录 · 默认示例',tab===6?'Test the analyzer':'Default run from repository root')+'</span><code>'+command+'</code>';
    modules[tab].mount(host,english);
  }
  const guide=document.createElement('a');
  guide.href=rootURL+(folders[tab]?'experiments/'+folders[tab]+'/':'')+t('README.zh-CN.md','README.md');
  guide.className='guide';guide.target='_blank';guide.rel='noopener noreferrer';
  guide.textContent=t('实验说明与源码 ↗','Guide and source ↗');
  $('cmd').append(guide);
}
function switchTab(i){
  tab=i;updateHash();render();
}
$('zh').onclick=()=>{english=false;updateHash();render()};
$('en').onclick=()=>{english=true;updateHash();render()};
$('choose').onchange=e=>switchTab(Number(e.target.value));
$('nav').onclick=e=>{
  const b=e.target.closest('button');if(!b)return;
  switchTab(Number(b.dataset.tab));
  $('nav').children[order.indexOf(tab)].focus({preventScroll:true});
};
$('reset').onclick=()=>{
  if(modules[tab]) modules[tab].reset(); else models[tab]=initial()[tab];
  draw();
};
const setAt=(s,i,v)=>s.slice(0,i)+v+s.slice(i+1);
$('work').onclick=e=>{
  if(modules[tab])return;
  const b=e.target.closest('button');if(!b||b.disabled)return;
  const key=b.dataset.key,[action,n,j]=key.split('-'),i=Number(n);
  const m=models[tab];
  switch(action){
    case 'cell': m[i]=setAt(m[i],+j,m[i][+j]==='1'?'0':'1');break;
    case 'score': m.scores[i]+=j==='1'?1:-1;break;
    case 'k': m.k=i+1;break;
    case 'cap': m.cap=i;break;
    case 'warm': m.pages=n;break;
    case 'page': m.pages=setAt(m.pages,i,m.pages[i]==='X'?'ABCD'[i]:'X');break;
    case 'case': models[tab]=i;break;
  }
  draw();
  const next=Array.from($('work').querySelectorAll('button')).find(x=>x.dataset.key===key);
  if(next&&!next.disabled)next.focus({preventScroll:true});
};
window.addEventListener('hashchange',()=>{readHash();render()});
readHash();
render();
