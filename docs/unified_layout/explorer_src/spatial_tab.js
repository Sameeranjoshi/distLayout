// spatial layout tab (docs/unified_layout); checked against bind_tree by test_explorer.py
(function(){
"use strict";
/*ARTIFACTS*/ const ARTIFACTS = {
 "id|id": "air.segment @seg_0_0  { ...\n  ...\n  air.herd @herd_s0_h0  tile (...) in (2, 2) ... attributes {x_loc = 0 : i64, y_loc = 0 : i64} {\n    %cst = arith.constant 1.000000e+00 : f32\n    %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %0 = affine.apply #map()[%arg10]\n    %1 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)\n    affine.for %arg16 = 0 to 1 {\n      affine.for %arg17 = 0 to 1 {\n        %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n        %5 = arith.addf %4, %4 : f32\n        %6 = arith.addf %5, %cst : f32\n        affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n      }\n    }\n    memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>\n    %2 = affine.apply #map()[%arg10]\n    %3 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)\n    memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>\n  }\n  ...  (5 more herds, then 3 more segments)",
 "revx|id": "air.segment @seg_0_0  { ...\n  ...\n  air.herd @herd_s0_h0  tile (...) in (2, 2) ... attributes {x_loc = 6 : i64, y_loc = 0 : i64} {\n    %cst = arith.constant 1.000000e+00 : f32\n    %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %0 = affine.apply #map()[%arg10]\n    %1 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)\n    affine.for %arg16 = 0 to 1 {\n      affine.for %arg17 = 0 to 1 {\n        %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n        %5 = arith.addf %4, %4 : f32\n        %6 = arith.addf %5, %cst : f32\n        affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n      }\n    }\n    memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>\n    %2 = affine.apply #map()[%arg10]\n    %3 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)\n    memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>\n  }\n  ...  (5 more herds, then 3 more segments)",
 "id|rotx": "air.segment @seg_0_0  { ...\n  ...\n  air.herd @herd_s0_h0  tile (...) in (2, 2) ... attributes {x_loc = 4 : i64, y_loc = 0 : i64} {\n    %cst = arith.constant 1.000000e+00 : f32\n    %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %0 = affine.apply #map()[%arg10]\n    %1 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)\n    affine.for %arg16 = 0 to 1 {\n      affine.for %arg17 = 0 to 1 {\n        %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n        %5 = arith.addf %4, %4 : f32\n        %6 = arith.addf %5, %cst : f32\n        affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n      }\n    }\n    memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>\n    %2 = affine.apply #map()[%arg10]\n    %3 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)\n    memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>\n  }\n  ...  (5 more herds, then 3 more segments)",
 "revx|rotx": "air.segment @seg_0_0  { ...\n  ...\n  air.herd @herd_s0_h0  tile (...) in (2, 2) ... attributes {x_loc = 10 : i64, y_loc = 0 : i64} {\n    %cst = arith.constant 1.000000e+00 : f32\n    %alloc_13 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %alloc_14 = memref.alloc() : memref<1x1xf32, 2 : i32>\n    %0 = affine.apply #map()[%arg10]\n    %1 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%alloc_13[] [] [], %arg14[%0, %1] [1, 1] [4, 1]) : (memref<1x1xf32, 2 : i32>, memref<6x4xf32, 1 : i32>)\n    affine.for %arg16 = 0 to 1 {\n      affine.for %arg17 = 0 to 1 {\n        %4 = affine.load %alloc_13[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n        %5 = arith.addf %4, %4 : f32\n        %6 = arith.addf %5, %cst : f32\n        affine.store %6, %alloc_14[%arg16, %arg17] : memref<1x1xf32, 2 : i32>\n      }\n    }\n    memref.dealloc %alloc_13 : memref<1x1xf32, 2 : i32>\n    %2 = affine.apply #map()[%arg10]\n    %3 = affine.apply #map()[%arg11]\n    air.dma_memcpy_nd (%arg15[%2, %3] [1, 1] [4, 1], %alloc_14[] [] []) : (memref<6x4xf32, 1 : i32>, memref<1x1xf32, 2 : i32>)\n    memref.dealloc %alloc_14 : memref<1x1xf32, 2 : i32>\n  }\n  ...  (5 more herds, then 3 more segments)"
}; /*END*/

const MAPS = {
  id:        {label:"identity",                 f:(x,y,n)=>[x,y],                       e:n=>["t0","t1"]},
  revx:      {label:"reverse x",                f:(x,y,n)=>[n[0]-1-x,y],                e:n=>[`${n[0]-1} - t0`,"t1"]},
  revy:      {label:"reverse y",                f:(x,y,n)=>[x,n[1]-1-y],                e:n=>["t0",`${n[1]-1} - t1`]},
  revxy:     {label:"reverse x and y",          f:(x,y,n)=>[n[0]-1-x,n[1]-1-y],         e:n=>[`${n[0]-1} - t0`,`${n[1]-1} - t1`]},
  transpose: {label:"transpose (square grids)", f:(x,y,n)=>[y,x],                       e:n=>["t1","t0"], need:n=>n[0]===n[1]},
  rotx:      {label:"rotate x by one",          f:(x,y,n)=>[(x+1)%n[0],y],              e:n=>[`(t0 + 1) mod ${n[0]}`,"t1"]},
};
function invert(kind,n){            // MAPS[kind].f is physical block -> logical id; placement is its inverse
  const inv={};
  for(let x=0;x<n[0];x++)for(let y=0;y<n[1];y++){const [a,b]=MAPS[kind].f(x,y,n);inv[a+","+b]=[x,y];}
  return inv;
}
function compute(cfg){
  const {phys:[PX,PY],data:[DX,DY],seg:[sw,sh],herd:[hw,hh]}=cfg;
  const bad=m=>({err:m});
  for(const v of [PX,PY,DX,DY,sw,sh,hw,hh]) if(!Number.isInteger(v)||v<1) return bad("all sizes must be positive integers");
  if(DX%PX||DY%PY) return bad(`data ${DX}×${DY} is not a multiple of the PE array ${PX}×${PY}`);
  if(PX%sw||PY%sh) return bad(`segment ${sw}×${sh} does not tile the PE array ${PX}×${PY}`);
  if(sw%hw||sh%hh) return bad(`herd ${hw}×${hh} does not tile the segment ${sw}×${sh}`);
  const SX=PX/sw,SY=PY/sh,HX=sw/hw,HY=sh/hh,kx=DX/PX,ky=DY/PY,sn=[SX,SY],hn=[HX,HY];
  for(const [k,n,w] of [[cfg.segMap,sn,"segment"],[cfg.herdMap,hn,"herd"]])
    if(MAPS[k].need&&!MAPS[k].need(n)) return bad(`${MAPS[k].label} needs a square ${w} grid, this one is ${n[0]}×${n[1]}`);
  if(SX*SY*HX*HY>200) return bad("too many herds for this prototype (limit 200)");
  const segInv=invert(cfg.segMap,sn), herdInv=invert(cfg.herdMap,hn);
  const herds=[];
  for(let a=0;a<SX;a++)for(let b=0;b<SY;b++){
    const [pa,pb]=segInv[a+","+b], so=[pa*sw,pb*sh];
    for(let c=0;c<HX;c++)for(let d=0;d<HY;d++){
      const [pc,pd]=herdInv[c+","+d], rel=[pc*hw,pd*hh];
      const segRank=a*SY+b, herdRank=c*HY+d;
      herds.push({seg:[a,b],herd:[c,d],segRank,herdRank,gRank:segRank*HX*HY+herdRank,
        segOrigin:so,segSize:[sw,sh],origin:[so[0]+rel[0],so[1]+rel[1]],rel,size:[hw,hh],
        segData:{o:[a*sw*kx,b*sh*ky],s:[sw*kx,sh*ky]},
        data:{o:[(a*sw+c*hw)*kx,(b*sh+d*hh)*ky],s:[hw*kx,hh*ky]},
        logical:[a*sw+c*hw,b*sh+d*hh]});
    }}
  return {cfg,PX,PY,DX,DY,SX,SY,HX,HY,sw,sh,hw,hh,kx,ky,herds,nSeg:SX*SY,nHerd:HX*HY,
    find:(a,b,c,d)=>herds[((a*SY+b)*HX*HY)+c*HY+d]};
}
function mapCode(kind,n,name){
  const g=`Grid((${n[0]}, ${n[1]}))`, e=MAPS[kind].e(n);
  return kind==="id"?`${name} = Map(${g}, {0: 0, 1: 1})`:`${name} = OwnerMap(${g}, {0: "${e[0]}", 1: "${e[1]}"})`;
}
// ---------- python shown for each step (test_explorer.py runs it and checks every "# ->" line) ----------
const tup=a=>`(${a.join(", ")})`;
function owner(R,x,y){                         // which (segment, herd) physically covers PE (x, y)
  return R.herds.find(h=>x>=h.origin[0]&&x<h.origin[0]+R.hw&&y>=h.origin[1]&&y<h.origin[1]+R.hh);
}
const ownerRepr=(R,h)=>R.nSeg>1?`(${tup(h.seg)}, ${tup(h.herd)})`:`(${tup(h.herd)},)`;
function layoutLines(R,prefix,segMap,herdMap,shape,comment){
  const L=[],sn=[R.SX,R.SY],hn=[R.HX,R.HY],two=R.nSeg>1;
  L.push(mapCode(herdMap,hn,`${prefix}herd_map`));
  if(two)L.push(mapCode(segMap,sn,`${prefix}seg_map`));
  L.push(`${prefix}herds = Layout(Decomposition(Block(0, ${R.HX}), Block(1, ${R.HY})), ${prefix}herd_map, level="herd")`);
  if(two)L.push(`${prefix}segments = Layout(Decomposition(Block(0, ${R.SX}), Block(1, ${R.SY})), ${prefix}seg_map, level="segment", inner=${prefix}herds)`);
  L.push(`${comment[0]} = bind_tree(DataSource(None, ${tup(shape)}), ${prefix}${two?"segments":"herds"})${comment[1]}`);
  return L;
}
function shortCode(R,withData){
  if(R.nSeg*R.nHerd===1) return `from distlayout import DataSource\n\npes = DataSource(None, ${tup([R.PX,R.PY])})   # ${R.PX*R.PY} PEs: PE (x, y) is element (x, y) of this "tensor"`;
  const c=R.cfg,o=owner(R,0,0);
  const L=["from distlayout import Block, DataSource, Decomposition, Grid, Layout, Map, OwnerMap, bind_tree","",
    "# hardware: cut the PE array like a tensor. A map says which logical piece sits in each physical slot."];
  L.push(...layoutLines(R,"",c.segMap,c.herdMap,[R.PX,R.PY],["pes",""]));
  L.push(`pes.primary_owner((0, 0))   # -> ${ownerRepr(R,o)}   (${R.nSeg>1?"segment, herd":"herd"} running on PE (0, 0))`);
  if(withData){
    const last=R.herds[R.herds.length-1];
    L.push("","# data: the same cuts with identity maps, so data follows the logical herd, never the PEs");
    L.push(...layoutLines(R,"d_","id","id",[R.DX,R.DY],["data",""]));
    L.push(`data.primary_owner(${tup([R.DX-1,R.DY-1])})   # -> ${ownerRepr(R,last)}   (owner of the last element)`);
  }
  return L.join("\n");
}
function artifactKey(R){
  const c=R.cfg;
  if(R.PX!==12||R.PY!==8||R.DX!==12||R.DY!==8||R.sw!==6||R.sh!==4||R.hw!==2||R.hh!==2) return null;
  const k=`${c.segMap}|${c.herdMap}`; return ARTIFACTS[k]?k:null;
}

// ---------- steps: one idea each, small to large ----------
const A4={phys:[4,4],data:[4,4],seg:[4,4],herd:[2,2]};
const STEPS=[
 {g:"1. Hardware",t:"PE array",show:["phys"],cfg:{phys:[4,4],data:[4,4],seg:[4,4],herd:[4,4]},
  note:"The starting point: 16 processing elements (PEs) in a 4×4 grid, each at a fixed (x, y). Nothing is grouped or placed yet."},
 {g:"2. Grouping PEs",t:"Herds",show:["phys"],cfg:A4,
  note:"Cut the PE array into 2×2 blocks, exactly as a tensor is cut with Block. Each block is a herd (H0–H3): a group of PEs that runs the same code."},
 {g:"2. Grouping PEs",t:"Segments",show:["phys"],cfg:{phys:[8,4],data:[8,4],seg:[4,4],herd:[2,2]},
  note:"One more level: cut the array into segments (thick lines, S0 and S1), then each segment into herds. Herd numbers count segment by segment."},
 {g:"3. Placement",t:"Logical = physical",show:["logical","phys"],cfg:A4,
  note:"Left: the program's herds in their logical order. Right: where they sit on the PEs. With the identity map the two pictures are the same."},
 {g:"3. Placement",t:"Swap herds",show:["logical","phys"],cfg:{...A4,herdMap:"revx"},
  note:"Reverse x: H0 and H2 trade places, and so do H1 and H3. The logical picture does not change; only the physical one does."},
 {g:"3. Placement",t:"Rotate herds",show:["logical","phys"],cfg:{phys:[6,2],data:[6,2],seg:[6,2],herd:[2,2],herdMap:"rotx"},
  note:"Rotate by one: each herd moves one slot, and the last one wraps around. Any one-to-one map works, as long as no two herds share a PE."},
 {g:"3. Placement",t:"Swap segments",show:["logical","phys"],cfg:{phys:[8,4],data:[8,4],seg:[4,4],herd:[2,2],segMap:"revx"},
  note:"Move whole segments: each segment takes its herds along, so the herds inside it keep their relative positions."},
 {g:"4. Adding data",t:"One element per PE",show:["data","logical","phys"],cfg:A4,
  note:"A 4×4 tensor is cut with the same Blocks as the logical herds: H0 owns the top-left 2×2 data, and so on. Data belongs to the logical herd."},
 {g:"4. Adding data",t:"Data stays, herds move",show:["data","logical","phys"],cfg:{...A4,herdMap:"revx"},
  note:"The same swap as before. The data and logical pictures are unchanged: H0 still owns the same data, it just runs on different PEs."},
 {g:"4. Adding data",t:"Bigger data",show:["data","logical","phys"],cfg:{...A4,data:[8,8]},
  note:"8×8 data on 4×4 PEs: the same cuts, so each PE now owns a 2×2 block instead of one element."},
 {g:"5. Full AIR example",t:"12×8 PEs",show:["data","logical","phys"],cfg:{phys:[12,8],data:[12,8],seg:[6,4],herd:[2,2]},
  note:"The Phase 1 kernel, C = 2·A + 1: 96 PEs, 4 segments of 6 herds of 2×2 PEs. The AIR tab shows the generated code for the first herd."},
 {g:"5. Full AIR example",t:"12×8, moved",show:["data","logical","phys"],cfg:{phys:[12,8],data:[12,8],seg:[6,4],herd:[2,2],segMap:"revx",herdMap:"rotx"},
  note:"Segments swapped and herds rotated. Same program and same data; in the AIR only the herd's x_loc / y_loc change."},
];

// ---------- drawing ----------
const colour=(R,h)=>{const n=R.nSeg*R.nHerd;if(n===1)return "#DCE6F2";
  return R.nSeg>1?`hsl(${Math.round(h.segRank*360/R.nSeg+12)%360},58%,${R.nHerd>1?78-30*h.herdRank/(R.nHerd-1):66}%)`
                 :`hsl(${Math.round(h.herdRank*360/R.nHerd+12)%360},60%,70%)`;};
const S={phys:[4,4],data:[4,4],seg:[4,4],herd:[4,4],segMap:"id",herdMap:"id",sel:null,tab:"spec",step:0,show:["phys"]};
const $=id=>document.getElementById("sp-"+id);
const cfgOf=(over={})=>Object.assign({},{phys:S.phys,data:S.data,seg:S.seg,herd:S.herd,segMap:S.segMap,herdMap:S.herdMap},over);
const pair=s=>s.split(/[x×, ]+/).filter(Boolean).map(Number);
const esc=t=>t.replace(/&/g,"&amp;").replace(/</g,"&lt;");

// one grid: cell(h,e,f) -> [x,y,w,h] in cell units; hbox/sbox: herd and segment outlines
function grid(R,W,H,cell,hbox,sbox,coords){
  const sc=Math.max(14,Math.min(64,Math.floor(340/Math.max(W,H)))),m=3,one=R.nSeg*R.nHerd===1;
  let s=`<svg viewBox="${-m} ${-m} ${W*sc+2*m} ${H*sc+2*m}" style="max-width:${W*sc+2*m}px">`;
  for(const h of R.herds){
    const dim=S.sel&&S.sel!==h.seg+"|"+h.herd;
    for(let e=0;e<R.hw;e++)for(let f=0;f<R.hh;f++){const [x,y,w,hh]=cell(h,e,f);
      s+=`<rect class="pe" data-k="${h.seg}|${h.herd}" x="${x*sc}" y="${y*sc}" width="${w*sc}" height="${hh*sc}" fill="${colour(R,h)}" stroke="rgba(0,0,0,.18)" stroke-width=".6" opacity="${dim?0.25:1}"/>`;
      if(coords&&sc>=36)s+=`<text x="${(x+w/2)*sc}" y="${(y+hh)*sc-5}" font-size="9" text-anchor="middle" fill="#52657B" pointer-events="none">${x},${y}</text>`;}
    const [x,y,w,hh]=hbox(h);
    if(!one){s+=`<rect x="${x*sc}" y="${y*sc}" width="${w*sc}" height="${hh*sc}" fill="none" stroke="rgba(0,0,0,.5)" stroke-width="1.2" pointer-events="none"/>`;
      s+=`<text x="${(x+w/2)*sc}" y="${(y+hh/2)*sc+4}" font-size="${sc>=36?13:9}" font-weight="700" text-anchor="middle" fill="#17253C" pointer-events="none">H${h.gRank}</text>`;}
    if(R.nSeg>1&&h.herdRank===0){const [a,b,c,d]=sbox(h);
      s+=`<rect x="${a*sc}" y="${b*sc}" width="${c*sc}" height="${d*sc}" fill="none" stroke="var(--ink)" stroke-width="2.5" pointer-events="none"/>`;
      s+=`<text x="${a*sc+4}" y="${b*sc+12}" font-size="10" font-weight="700" fill="var(--ink)" pointer-events="none">S${h.segRank}</text>`;}
  }
  return s+"</svg>";
}
function panels(R){
  const k=[R.kx,R.ky],P={
   data:[`Data: tensor ${R.DX}×${R.DY}`,grid(R,R.DX,R.DY,(h,e,f)=>[(h.logical[0]+e)*k[0],(h.logical[1]+f)*k[1],k[0],k[1]],
     h=>[h.data.o[0],h.data.o[1],h.data.s[0],h.data.s[1]],h=>[h.segData.o[0],h.segData.o[1],h.segData.s[0],h.segData.s[1]],false)],
   logical:["Logical: herds in program order",grid(R,R.PX,R.PY,(h,e,f)=>[h.logical[0]+e,h.logical[1]+f,1,1],
     h=>[h.logical[0],h.logical[1],R.hw,R.hh],h=>[h.seg[0]*R.sw,h.seg[1]*R.sh,R.sw,R.sh],false)],
   phys:[`Physical: ${R.PX}×${R.PY} PEs (x, y)`,grid(R,R.PX,R.PY,(h,e,f)=>[h.origin[0]+e,h.origin[1]+f,1,1],
     h=>[h.origin[0],h.origin[1],R.hw,R.hh],h=>[h.segOrigin[0],h.segOrigin[1],R.sw,R.sh],true)]};
  return S.show.map(p=>`<div><h3>${P[p][0]}</h3>${P[p][1]}</div>`).join(`<div class="arrow">→</div>`);
}
function formula(R){
  if(R.nSeg*R.nHerd===1) return "";
  if(!S.sel) return "click a herd to see where it runs"+(S.show.includes("data")?" and what data it owns":"");
  const [s,hd]=S.sel.split("|"),h=R.herds.find(x=>x.seg+""===s&&x.herd+""===hd);
  const rng=(o,z)=>`x ${o[0]}:${o[0]+z[0]}, y ${o[1]}:${o[1]+z[1]}`;
  return `H${h.gRank}${R.nSeg>1?` = segment (${h.seg}), herd (${h.herd})`:` = herd (${h.herd})`} · runs on PEs ${rng(h.origin,[R.hw,R.hh])}`
    +(S.show.includes("data")?` · owns data ${rng(h.data.o,h.data.s)}`:"");
}
function code(R){
  if(S.tab==="spec") return shortCode(R,S.show.includes("data"));
  const k=artifactKey(R);
  return k?ARTIFACTS[k]:"# AIR code is generated for the 12×8 examples in group 5 only (phase1_kernel.py).";
}
function render(){
  const R=compute(cfgOf());
  $("err").textContent=R.err||"";
  $("note").textContent=S.step>=0?STEPS[S.step].note:"";
  if(R.err){$("panels").innerHTML="";$("formula").textContent="";return;}
  $("panels").innerHTML=panels(R);
  $("formula").textContent=formula(R);
  $("code").innerHTML=esc(code(R));
  document.querySelectorAll("#sp-tabs button").forEach(b=>b.classList.toggle("on",b.dataset.t===S.tab));
  document.querySelectorAll("#sp-presets button").forEach(b=>b.classList.toggle("on",+b.dataset.p===S.step));
}
function sync(){
  $("data").value=S.data.join("×");$("phys").value=S.phys.join("×");$("seg").value=S.seg.join("×");$("herd").value=S.herd.join("×");
  $("segMap").value=S.segMap;$("herdMap").value=S.herdMap;
}
function load(i){const st=STEPS[i];Object.assign(S,{segMap:"id",herdMap:"id",sel:null,step:i,show:st.show},JSON.parse(JSON.stringify(st.cfg)));sync();render();}
function init(){
  const rows={};
  STEPS.forEach((st,i)=>{if(!rows[st.g]){rows[st.g]=document.createElement("div");rows[st.g].className="pgroup";
      rows[st.g].innerHTML=`<span class="lbl">${st.g}</span>`;$("presets").appendChild(rows[st.g]);}
    rows[st.g].insertAdjacentHTML("beforeend",`<button data-p="${i}">${st.t}</button>`);});
  for(const id of ["segMap","herdMap"])$(id).innerHTML=Object.entries(MAPS).map(([k,v])=>`<option value="${k}">${v.label}</option>`).join("");
  $("presets").onclick=e=>{const i=e.target.dataset.p;if(i!==undefined)load(+i);};
  for(const id of ["data","phys","seg","herd"])$(id).oninput=e=>{S[id]=pair(e.target.value);S.sel=null;S.step=-1;render();};
  for(const id of ["segMap","herdMap"])$(id).onchange=e=>{S[id]=e.target.value;S.step=-1;render();};
  $("tabs").onclick=e=>{if(e.target.dataset.t){S.tab=e.target.dataset.t;render();}};
  $("panels").onclick=e=>{const t=e.target.closest(".pe");if(!t)return;S.sel=S.sel===t.dataset.k?null:t.dataset.k;render();};
  load(0);
}
window.UL={compute,shortCode,cfgOf,S,STEPS,load,render};
init();
})();
