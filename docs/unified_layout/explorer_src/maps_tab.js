// three mappings tab: data, compute and placement over one logical worker space (docs/unified_layout/three_maps.py, stencil.py)
(function(){
"use strict";
const SHAPE=[8,4],WG=[4,2];
// each option mirrors three_maps.py; test_explorer.py checks the numbers and runs the Python text below
const DATA={"blocks":(i,j)=>[i>>1,j>>1],"blocks, x flip":(i,j)=>[3-(i>>1),j>>1],"row strips":(i,j)=>[i>>1,i&1]};
const COMPUTE={"owner computes":null,"blocks":(i,j)=>[i>>1,j>>1],"shifted by one":(i,j)=>[((i>>1)+1)%4,j>>1],"row strips":(i,j)=>[i%4,i>>2]};
const PLACE={"identity":(x,y)=>[x,y],"reverse x":(x,y)=>[3-x,y],"interleave":(x,y)=>[(x%2)*2+(x>>1),y]};   // physical slot -> worker
const OFFSETS={elementwise:[[0,0]],stencil:[[0,0],[-1,0],[1,0],[0,-1],[0,1]]};
const BL='Decomposition(Block(0, 4), Block(1, 2))',ST='Decomposition(Block(0, 8), Block(1, 1))';
const PY_D={"blocks":`${BL}, Map(WORKERS, {0: 0, 1: 1})`,"blocks, x flip":`${BL}, OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"})`,
  "row strips":`${ST}, OwnerMap(WORKERS, {0: "t0 floordiv 2", 1: "t0 mod 2"})`};
const PY_C={"blocks":PY_D.blocks,"shifted by one":`${BL}, OwnerMap(WORKERS, {0: "(t0 + 1) mod 4", 1: "t1"})`,
  "row strips":`${ST}, OwnerMap(WORKERS, {0: "t0 mod 4", 1: "t0 floordiv 4"})`};
const PY_P={"identity":"Map(WORKERS, {0: 0, 1: 1})","reverse x":'OwnerMap(WORKERS, {0: "3 - t0", 1: "t1"})',
  "interleave":'OwnerMap(WORKERS, {0: "(t0 mod 2) * 2 + t0 floordiv 2", 1: "t1"})'};

function model(cfg){
  const own=DATA[cfg.data],run=COMPUTE[cfg.compute]||own,inv={};
  for(let x=0;x<WG[0];x++)for(let y=0;y<WG[1];y++)inv[PLACE[cfg.place](x,y)+""]=[x,y];
  const pe=w=>inv[w+""],dist=(a,b)=>Math.abs(pe(a)[0]-pe(b)[0])+Math.abs(pe(a)[1]-pe(b)[1]);
  const iters=[],halo={};let local=0,remote=0,hops=0,maxh=0;
  for(let i=0;i<SHAPE[0];i++)for(let j=0;j<SHAPE[1];j++){
    const w=run(i,j),reads=[];
    for(const [di,dj] of OFFSETS[cfg.prog]){const e=[i+di,j+dj];
      if(e[0]<0||e[1]<0||e[0]>=SHAPE[0]||e[1]>=SHAPE[1])continue;      // zero padding: no owner, not an access
      const o=own(e[0],e[1]),loc=o+""===w+"",h=loc?0:dist(w,o);
      reads.push({e,o,loc,h});
      if(loc)local++;else{remote++;hops+=h;maxh=Math.max(maxh,h);(halo[w]=halo[w]||{})[e]=o;}}
    iters.push({ij:[i,j],w,reads,remote:reads.some(r=>!r.loc)});
  }
  const pairs={};for(const w in halo)for(const e in halo[w]){const k=halo[w][e]+"|"+w;pairs[k]=(pairs[k]||0)+1;}
  let hh=0;for(const k in pairs){const [o,w]=k.split("|").map(s=>s.split(",").map(Number));hh+=pairs[k]*dist(w,o);}
  return {cfg,own,run,pe,dist,iters,halo,pairs,stats:{accesses:local+remote,local,remote,
    unique_remote:Object.values(halo).reduce((a,m)=>a+Object.keys(m).length,0),pairs:Object.keys(pairs).length,
    hops,max_hops:maxh,halo_hops:hh}};
}
function pyCode(cfg){
  const c=cfg.compute==="owner computes"?PY_D[cfg.data]:PY_C[cfg.compute];
  const remote=model(cfg).stats.remote;
  return `from distlayout import Block, Box, DataSource, Decomposition, Grid, Map, OwnerMap, bind

WORKERS = Grid((4, 2))     # the shared logical space: 8 workers, W0..W7 in row-major order

data    = bind(DataSource(None, (8, 4)), ${PY_D[cfg.data]})   # A[i, j]   -> owning worker
compute = bind(DataSource(None, (8, 4)), ${c})   # iteration -> executing worker${cfg.compute==="owner computes"?"  (same as data)":""}
place   = bind(DataSource(None, (4, 2)), Decomposition(Block(0, 4), Block(1, 2)), ${PY_P[cfg.place]})   # PE -> worker

OFFSETS = ${cfg.prog==="stencil"?"[(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]":"[(0, 0)]"}   # what iteration (i, j) reads: the only new information

# remote reads from the existing plan: each worker requests its compute boxes, shifted by every offset
remote = 0
for w in WORKERS.coords():
    for box in compute.held_regions(w):
        for off in OFFSETS:
            req = box.shift(off).intersect(Box.full((8, 4)))      # neighbours, clipped: zero padding
            if req is not None and not req.empty:
                remote += sum(t.region.volume for t in data.plan(w, req).transfers if not t.local)
remote   # -> ${remote}

# placement does not enter this count. PE distances: docs/unified_layout/stencil.py
# report("${cfg.prog}", "${cfg.data}", "${cfg.compute}", "${cfg.place}")`;
}

const STEPS=[
 {t:"1. Aligned",cfg:{prog:"elementwise",data:"blocks",compute:"owner computes",place:"identity"},
  note:"C = 2·A + 1. Data, compute and placement agree: each worker runs the iterations whose data it owns, so every read is local. Same colour = same logical worker in all three pictures."},
 {t:"2. Move compute",cfg:{prog:"elementwise",data:"blocks",compute:"shifted by one",place:"identity"},sel:{w:[1,0]},
  note:"Only the compute mapping changed. Each worker now runs its neighbour's block, so all 32 reads are remote. The data and placement pictures did not change."},
 {t:"3. Move placement",cfg:{prog:"elementwise",data:"blocks",compute:"shifted by one",place:"interleave"},sel:{w:[1,0]},
  note:"Only placement changed from example 2. Still 32 remote reads: that is a logical fact. But workers now sit further apart, so the modelled hops grow from 48 to 64. Compare the table columns."},
 {t:"4. Move data and compute",cfg:{prog:"elementwise",data:"blocks, x flip",compute:"owner computes",place:"identity"},
  note:"The data is flipped and the compute follows it (owner computes): every read is local again. Flipping the data alone (compute 'blocks') would make all 32 reads remote."},
 {t:"5. Stencil neighbours",cfg:{prog:"stencil",data:"blocks",compute:"owner computes",place:"identity"},sel:{it:[2,1]},
  note:"5-point stencil: iteration (i, j) reads itself and its 4 neighbours. Even with owner computes, a neighbour across a block edge is remote: 40 of 136 reads. Click any iteration to see its five reads."},
 {t:"6. Stencil, placement",cfg:{prog:"stencil",data:"blocks",compute:"owner computes",place:"interleave"},sel:{w:[1,0]},
  note:"Same stencil, interleaved placement. The halo is unchanged (40 remote reads, 20 worker pairs); only the distance between partners grows (40 → 56 hops)."},
 {t:"7. Stencil, row strips",cfg:{prog:"stencil",data:"row strips",compute:"owner computes",place:"identity"},sel:{w:[1,0]},
  note:"A different decomposition: one row per worker. Fewer partners (14 pairs instead of 20) but more remote reads (56 instead of 40). Partition boundaries decide the halo."},
];

const S={cfg:{...STEPS[0].cfg},sel:{},step:0};
const $=id=>document.getElementById("tm-"+id);
const rank=w=>w[0]*WG[1]+w[1],name=w=>"W"+rank(w);
const PAL=["#F08A75","#F5C451","#9CCB6B","#5CC2B5","#73A7E0","#A98BDB","#E58CC0","#B9A58A"];   // one colour per logical worker
const col=w=>PAL[rank(w)];
const same=(a,b)=>a&&b&&a+""===b+"";
const SC=40,M=4;

function cellGrid(W,H,draw,zoom=1){return `<svg viewBox="${-M} ${-M} ${W*SC+2*M} ${H*SC+2*M}" style="max-width:${(W*SC+2*M)*zoom}px">${draw()}</svg>`;}
function rect(x,y,fill,attrs,op){return `<rect ${attrs} x="${x*SC}" y="${y*SC}" width="${SC}" height="${SC}" fill="${fill}" stroke="rgba(0,0,0,.2)" opacity="${op}"/>`;}
function txt(x,y,s,size=11,fill="#17253C",w=600){return `<text x="${x}" y="${y}" font-size="${size}" font-weight="${w}" text-anchor="middle" fill="${fill}" pointer-events="none">${s}</text>`;}
function ring(x,y,c,dash){return `<rect x="${x*SC+2}" y="${y*SC+2}" width="${SC-4}" height="${SC-4}" fill="none" stroke="${c}" stroke-width="3"${dash?' stroke-dasharray="4 3"':""} pointer-events="none"/>`;}

function panels(R){
  const sw=S.sel.w,it=S.sel.it?R.iters.find(t=>same(t.ij,S.sel.it)):null;
  const readsOf=it?it.reads:[],halo=sw?(R.halo[sw]||{}):{};
  // ① data
  const data=cellGrid(8,4,()=>{let s="";
    for(let i=0;i<8;i++)for(let j=0;j<4;j++){const o=R.own(i,j);
      const op=(sw&&!same(o,sw)&&!halo[[i,j]])||(it&&!readsOf.some(r=>same(r.e,[i,j])))?0.25:1;
      s+=rect(i,j,col(o),`class="tm-cell" data-k="d" data-i="${i}" data-j="${j}"`,op)+txt(i*SC+SC/2,j*SC+SC/2+4,name(o),10,"#17253C",500);
      if(sw&&halo[[i,j]])s+=ring(i,j,"var(--comm)",true);}
    for(const r of readsOf)s+=ring(r.e[0],r.e[1],r.loc?"var(--ok)":"var(--comm)");
    return s;});
  // ② compute
  const comp=cellGrid(8,4,()=>{let s="";
    for(const t of R.iters){const [i,j]=t.ij,op=(sw&&!same(t.w,sw))||(it&&t!==it)?0.25:1;
      s+=rect(i,j,col(t.w),`class="tm-cell" data-k="c" data-i="${i}" data-j="${j}"`,op)+txt(i*SC+SC/2,j*SC+SC/2+4,name(t.w),10,"#17253C",500);
      if(t.remote)s+=`<circle cx="${(i+1)*SC-6}" cy="${j*SC+6}" r="3.5" fill="var(--comm)" opacity="${op}" pointer-events="none"/>`;}
    if(it)s+=ring(it.ij[0],it.ij[1],"var(--ink)");
    return s;});
  // ③ placement, with communication edges for the selection only
  const edges=[];
  if(sw)for(const k in R.pairs){const [o,w]=k.split("|").map(s=>s.split(",").map(Number));if(same(w,sw))edges.push({from:o,to:w,n:R.pairs[k]});}
  if(it){const seen={};for(const r of readsOf)if(!r.loc&&!seen[r.o]){seen[r.o]=1;edges.push({from:r.o,to:it.w,n:readsOf.filter(q=>same(q.o,r.o)).length});}}
  const place=cellGrid(4,2,()=>{let s=`<defs><marker id="tm-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="var(--comm)"/></marker></defs>`;
    for(let x=0;x<4;x++)for(let y=0;y<2;y++){const w=PLACE[R.cfg.place](x,y);
      const op=sw&&!same(w,sw)&&!edges.some(e=>same(e.from,w))?0.25:(it&&!same(w,it.w)&&!edges.some(e=>same(e.from,w))?0.25:1);
      s+=rect(x,y,col(w),`class="tm-cell" data-k="p" data-x="${x}" data-y="${y}"`,op)+txt(x*SC+SC/2,y*SC+SC/2+2,name(w),12)
        +txt(x*SC+SC/2,y*SC+SC-5,`${x},${y}`,8,"#52657B",400);
      if(same(w,sw)||(it&&same(w,it.w)))s+=ring(x,y,"var(--ink)");}
    for(const e of edges){const a=R.pe(e.from),b=R.pe(e.to),c=p=>[(p[0]+.5)*SC,(p[1]+.5)*SC],[x1,y1]=c(a),[x2,y2]=c(b);
      const dx=x2-x1,dy=y2-y1,L=Math.hypot(dx,dy)||1,bend=10,mx=(x1+x2)/2-dy/L*bend,my=(y1+y2)/2+dx/L*bend;
      s+=`<path d="M${x1+dx/L*10},${y1+dy/L*10} Q${mx},${my} ${x2-dx/L*12},${y2-dy/L*12}" fill="none" stroke="var(--comm)" stroke-width="2" marker-end="url(#tm-arr)" pointer-events="none"/>`;}
    return s;},1.7);
  return `<div><h3>① Data: who owns A[i, j]</h3>${data}</div><div class="arrow">·</div>`
   +`<div><h3>② Compute: who runs iteration (i, j)</h3>${comp}</div><div class="arrow">·</div>`
   +`<div style="max-width:290px"><h3>③ Placement: where workers sit (PE x, y)</h3>${place}${edges.length?`<div class="help" style="margin-top:6px">${edges.map(e=>`${name(e.from)} → ${name(e.to)}: ${e.n} element${e.n>1?"s":""}, ${R.dist(e.from,e.to)} hop${R.dist(e.from,e.to)===1?"":"s"}`).join("<br>")}</div>`:""}</div>`;
}
function info(R){
  if(S.sel.it){const t=R.iters.find(t=>same(t.ij,S.sel.it));
    return `iteration (${t.ij}) runs on ${name(t.w)} at PE (${R.pe(t.w)}) · reads `+t.reads.map(r=>`(${r.e}) ${r.loc?"local":`remote from ${name(r.o)}, ${r.h} hop${r.h===1?"":"s"}`}`).join(" · ");}
  if(S.sel.w){const w=S.sel.w,mine=R.iters.filter(t=>same(t.w,w)),rs=mine.flatMap(t=>t.reads),rem=rs.filter(r=>!r.loc);
    const from=[...new Set(rem.map(r=>name(r.o)))];
    return `${name(w)} at PE (${R.pe(w)}) · runs ${mine.length} iterations · ${rs.length-rem.length} local, ${rem.length} remote reads`
      +(rem.length?` · ${Object.keys(R.halo[w]||{}).length} unique remote elements from ${from.join(", ")}`:"");}
  return "click a data cell or a PE to select a worker, or a compute cell to select an iteration · red dot = iteration with a remote read";
}
function table(R){
  const cols=Object.keys(PLACE).map(p=>model({...R.cfg,place:p}));
  const rows=[["Reads of A (in domain)","accesses",1],["Local reads","local",1],["Remote reads","remote",1],["Unique remote elements","unique_remote",1],["Worker pairs exchanging data","pairs",1],
    ["Hops, summed over remote reads","hops",0],["Largest hop","max_hops",0],["Hops, per unique element","halo_hops",0]];
  let h=`<table class="tm-table"><tr><th></th>${cols.map(c=>`<th class="${c.cfg.place===R.cfg.place?"on":""}">${c.cfg.place}</th>`).join("")}</tr>`;
  let last=null;
  for(const [label,k,logical] of rows){
    if(logical!==last){h+=`<tr><td colspan="4" class="grp">${logical?"Logical: decided by data + compute + access pattern":"Physical: adds placement (Manhattan PE distance, a proxy, not latency)"}</td></tr>`;last=logical;}
    const vals=cols.map(c=>c.stats[k]),flat=vals.every(v=>v===vals[0]);
    h+=`<tr><td>${label}</td>${cols.map((c,n)=>`<td class="${c.cfg.place===R.cfg.place?"on":""} ${flat?"":"diff"}">${vals[n]}</td>`).join("")}</tr>`;}
  return h+`</table><p class="help">Columns: the same data and compute under each placement. Logical rows never change across columns; physical rows do.</p>`;
}
function render(){
  const R=model(S.cfg);
  $("note").textContent=S.step>=0?STEPS[S.step].note:"";
  $("panels").innerHTML=panels(R);$("info").textContent=info(R);$("table").innerHTML=table(R);$("code").textContent=pyCode(S.cfg);
  for(const k of ["prog","data","compute","place"])$(k).value=S.cfg[k];
  document.querySelectorAll("#tm-steps button").forEach(b=>b.classList.toggle("on",+b.dataset.s===S.step));
}
function init(){
  $("steps").innerHTML=`<div class="pgroup"><span class="lbl">Guided examples</span>${STEPS.map((s,i)=>`<button data-s="${i}">${s.t}</button>`).join("")}</div>`;
  for(const [k,o] of [["data",DATA],["compute",COMPUTE],["place",PLACE]])$(k).innerHTML=Object.keys(o).map(n=>`<option>${n}</option>`).join("");
  $("steps").onclick=e=>{const i=e.target.dataset.s;if(i===undefined)return;S.step=+i;S.cfg={...STEPS[i].cfg};S.sel={...(STEPS[i].sel||{})};render();};
  for(const k of ["prog","data","compute","place"])$(k).onchange=e=>{S.cfg[k]=e.target.value;S.step=-1;render();};
  $("panels").onclick=e=>{const t=e.target.closest(".tm-cell");if(!t)return;const d=t.dataset;let sel;
    if(d.k==="d")sel={w:DATA[S.cfg.data](+d.i,+d.j)};
    else if(d.k==="c")sel={it:[+d.i,+d.j]};
    else sel={w:PLACE[S.cfg.place](+d.x,+d.y)};
    S.sel=(same(sel.w,S.sel.w)||same(sel.it,S.sel.it))?{}:sel;render();};
  render();
}
window.TM={model,pyCode,STEPS,DATA,COMPUTE,PLACE};
init();
})();
