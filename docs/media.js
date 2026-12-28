"use strict";
const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const fmt = t => [Math.floor(t/3600),Math.floor(t/60)%60,Math.floor(t%60)]
  .map(n=>String(n).padStart(2,"0")).join(":");
const tokens = s => [...new Set(s.toLowerCase().match(/[a-z0-9]+/g)||[])];
const node = (type,text,cls) => {
  const n=document.createElement(type);
  n.textContent=text;
  if(cls)n.className=cls;
  return n;
};
function marked(el,text){
  const words=tokens($("q").value);
  let cursor=0;
  for(const m of text.matchAll(/[a-zA-Z0-9]+/g)){
    if(!words.includes(m[0].toLowerCase()))continue;
    el.append(text.slice(cursor,m.index),node("mark",m[0]));
    cursor=m.index+m[0].length;
  }
  el.append(text.slice(cursor));
}
async function read(name){
  const res=await fetch(name);
  if(!res.ok) throw Error(name);
  return res.json();
}
let media=[],index,pending,selected=params.get("id"),timer;
function pdfResults(words){
  const lists=words.map(w=>Object.hasOwn(index.words,w)?index.words[w]:[]).sort((a,b)=>a.length-b.length);
  const rest=lists.slice(1).map(l=>new Set(l));
  const pages=new Set((lists[0]||[]).filter(p=>rest.every(l=>l.has(p))));
  return index.docs.flatMap(d=>{
    const matches=[];
    for(let i=0;i<d.pages;i++)if(pages.has(d.start+i))matches.push(i+1);
    const title=tokens([d.title,d.canonical,d.agency].join(" "));
    return matches.length||words.every(w=>title.includes(w))?
      [{...d,kind:"PDF",id:d.canonical,matches}]:[];
  });
}
function show(d,btn){
  $("list").querySelector(".chosen")?.classList.remove("chosen");
  btn.classList.add("chosen");
  selected=d.id;
  const url=new URL(location.href);
  for(const name of ["q","kind","source","id"]){
    const value=name==="id"?selected:$(name).value;
    if(value)url.searchParams.set(name,value);else url.searchParams.delete(name);
  }
  history.replaceState(null,"",url);
  const panel=$("detail");
  panel.dataset.id=d.id; panel.dataset.query=$("q").value;
  panel.querySelector("audio,video")?.pause();
  panel.replaceChildren(node("small",[d.source,d.agency,d.id].join(" · ")));
  const title=node("h2","");
  marked(title,d.title);
  const link=node("a","Open original record ↗");
  link.href=d.url; link.target="_blank"; link.rel="noopener";
  panel.append(title,link);
  if(d.kind==="PDF"){
    panel.append(node("p",d.matches.length?"Matching pages · "+d.matches.join(", "):d.pages+(d.pages===1?" page":" pages"),"summary"));
    panel.append(node("small","Use the page numbers in the original document. Scanned text may contain errors."));
    return;
  }
  if(d.kind==="Image"){
    const photo=node("img","","photo");
    photo.src=d.preview; photo.alt=d.title;
    const zoom=node("a","");zoom.href=photo.src;zoom.target="_blank";zoom.append(photo);
    panel.append(zoom,node("small","Select the image to enlarge."));
    return;
  }
  const player=node(d.kind.toLowerCase(),"");
  player.src=d.preview;player.controls=true;player.preload="metadata";player.playsInline=true;
  player.onerror=()=>panel.append(node("p","Preview unavailable. Try the original record."));
  panel.append(player,node("p",fmt(d.duration)+" · "+d.status));
  if(d.review?.length)panel.append(node("p","Uncertain text omitted · "+d.review.map(([start,end])=>fmt(start)+"–"+fmt(end)).join(", ")));
  if(!d.segments.length)return;
  panel.append(node("small","Automatic English transcript · Select a timestamp to play. Verify wording against the recording."));
  const cues=node("div","");cues.id="cues";
  const hits=node("div","");hits.id="hits";
  panel.append(hits,cues);
  function render(only){
    hits.replaceChildren(); cues.replaceChildren();
    if(d.matches.length){
      const toggle=node("button",only?"Show full transcript":"Show matches only");
      toggle.onclick=()=>render(!only);
      hits.append(toggle,"  "+d.matches.length+" matching segments");
    }
    const rows=only?d.matches:d.segments;
    const buttons=rows.map(([start,end,text])=>{
      const cue=node("button","","cue");
      const line=node("span","");marked(line,text);
      cue.append(node("time",fmt(start)),line);
      cue.onclick=()=>{
        player.currentTime=start;
        player.play().catch(()=>{hits.textContent="Press play to continue."});
      };
      cues.append(cue);
      return cue;
    });
    player.ontimeupdate=()=>{
      const t=player.currentTime;
      const i=rows.findIndex(([a,b])=>a<=t&&t<b);
      cues.querySelector(".playing")?.classList.remove("playing");
      buttons[i]?.classList.add("playing");
    };
  }
  render(d.matches.length>0);
}
function refresh(){
  const words=tokens($("q").value);
  const type=$("kind").value,source=$("source").value;
  const pdf=type==="PDF"||(!type&&words.length);
  const results=media.flatMap(d=>{
    if(type==="Transcribed"? !d.segments.length : type&&type!==d.kind)return [];
    const metadata=tokens([d.title,d.id,d.agency,d.source].join(" "));
    const matches=words.length?d.segments.filter(s=>{
      const line=tokens(s[2]);
      return words.every(w=>line.includes(w));
    }):[];
    return matches.length||words.every(w=>metadata.includes(w))?[{...d,matches}]:[];
  });
  if(pdf&&!pending){
    pending=read("pages.json").then(data=>{index=data;refresh()}).catch(()=>{index=false;refresh()});
  }
  if(pdf&&index)results.push(...pdfResults(words));
  const rows=results.filter(d=>!source||source===d.source);
  $("count").textContent=rows.length+" results"+(pdf?(index===false?" · PDF index unavailable. Reload to retry.":!index?" · Loading PDF index…":""):" · Media");
  const list=$("list");
  list.replaceChildren();
  if(pdf&&index===undefined&&selected&&!rows.some(d=>d.id===selected))return;
  const active=rows.find(d=>d.id===selected)||rows[0];
  if(!active){
    $("detail").querySelector("audio,video")?.pause();
    $("detail").replaceChildren();
    history.replaceState(null,"","?"+new URLSearchParams({q:$("q").value,kind:type,source}));
    delete $("detail").dataset.id;
    list.append(node("p",pdf&&index===undefined?"Searching PDFs…":"No matches. Try fewer words or reset filters."));
    return;
  }
  for(const d of rows){
    const button=node("button","");
    const label=d.kind==="PDF"?d.pages+(d.pages===1?" page":" pages"):d.duration?fmt(d.duration):d.agency;
    button.append(node("small",[d.kind,d.source,label].join("  ·  ")));
    marked(button,d.title);
    if(d.matches.length)button.append(node("small",d.matches.length+(d.kind==="PDF"?(d.matches.length===1?" matching page":" matching pages"):(d.matches.length===1?" matching segment":" matching segments"))));
    list.append(button);
    button.onclick=()=>show(d,button);
    if(d===active){
      if($("detail").dataset.id===d.id&&$("detail").dataset.query===$("q").value)
        button.classList.add("chosen");
      else show(d,button);
      list.scrollTop=button.offsetTop-list.firstElementChild.offsetTop;
    }
  }
}
for(const name of ["q","source","kind"]){
  $(name).value=params.get(name)||"";
  $(name).oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>{selected=null;refresh()},160)};
}
$("reset").onclick=()=>{for(const id of ["q","source","kind"])$(id).value="";selected=null;refresh()};
read("media.json").then(data=>{media=data;refresh()}).catch(err=>{
  $("count").textContent="Cannot load the archive. Reload to try again.";console.error(err);
});
