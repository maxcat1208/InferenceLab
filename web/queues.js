/* For the first 2 * chunks turns in compare.py both phases have work.
   Alternate drafter every turn, and flip just the selected phase bit. */
const QueueLab = (() => {
  let chunks = 8, steps = 16;
  function trace(n, perDraft) {
    if (!Number.isInteger(n) || n < 2 || n > 8) throw new RangeError("chunks");
    const next = [0, 0], turns = [];
    for (let tick = 0; tick < n * 2; ++tick) {
      const drafter = tick % 2, pointer = perDraft ? drafter : 0;
      turns.push(drafter + 2 * next[pointer]);
      next[pointer] ^= 1;
    }
    return turns;
  }
  function mount(el, en) {
    const t = (a,b) => en ? b : a;
    const names = t(["文本预填充","代码预填充","文本解码","代码解码"],
                    ["Text prefill","Code prefill","Text decode","Code decode"]);
    const view = shared => {
      const seq=trace(chunks,!shared);
      let rows=names.map((name,i)=>{
        const n=seq.slice(0,steps).filter(v=>v===i).length;
        const cells=seq.map((v,j)=>'<i class="'+(j>=steps?'future':v===i?'hit':'')+'"></i>').join('');
        return '<div class="ql-line"><span>'+name+'</span><div class="ql-track" aria-hidden="true">'+cells+'</div><b>'+n+'</b></div>';
      }).join('');
      const served=new Set(seq.slice(0,steps)).size;
      return '<section class="ql-set"><div class="ql-top"><h3>'+
        (shared?t('共享阶段','Shared phase'):t('各自记录阶段','Per-draft phase'))+
        '</h3><strong>'+t('已覆盖 ','Served ')+served+' / 4</strong></div>'+rows+
        '<p>'+t('本轮处理','Current turn')+' · '+names[seq[steps-1]]+'</p></section>';
    };
    el.innerHTML='<div class="ql"><div class="ql-ctrl"><label>'+
      t('每条长输入的块数','Chunks per prompt')+
      '<select>'+[2,3,4,5,6,7,8].map(i=>'<option '+(i===chunks?'selected':'')+'>'+i+'</option>').join('')+
      '</select></label><label>'+t('观察轮数','Turns shown')+
      '<input type="range" min="1" max="'+(2*chunks)+'" value="'+steps+'"><b></b></label>'+
      '<button type="button" class="btn">'+t('前四轮','First four')+'</button>'+
      '<button type="button" class="btn">'+t('全部轮次','All turns')+'</button></div>'+
      '<div class="ql-grid" aria-live="polite"></div></div>';
    const slider=el.querySelector('input');
    function show(n){
      steps=n;
      slider.max=chunks*2;
      slider.value=steps;
      el.querySelector('.ql-ctrl b').textContent=steps+' / '+chunks*2;
      el.querySelector('.ql-grid').innerHTML=view(true)+view(false);
    }
    el.querySelector('select').onchange=e=>{chunks=+e.target.value;show(2*chunks)};
    slider.oninput=()=>show(slider.valueAsNumber);
    const [first,all]=el.querySelectorAll('button');
    first.onclick=()=>show(4);
    all.onclick=()=>show(2*chunks);
    show(steps);
  }
  return {mount, trace, reset(){chunks=8;steps=16}};
})();
if(typeof module!=="undefined") module.exports=QueueLab;
