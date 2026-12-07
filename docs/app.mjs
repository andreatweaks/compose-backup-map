import {map,sample} from "./map.mjs";
const $=s=>document.getElementById(s);
let run=0;
function el(tag,text,parent){
  const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;
}
function show(doc,demo=false){
  const data=map(doc), out=$("out");
  out.replaceChildren();
  el("h2",demo?"Example: a photo server":"Your backup checklist",out);
  const summary=el("p","",out);
  summary.setAttribute("aria-live","polite");
  const list=el("ul","",out), checks=[];
  function update(){
    const planned=checks.filter(c=>c.checked).length;
    summary.textContent=(checks.length-planned)+" of "+checks.length+" storage items not marked in your plan"+(demo?" · synthetic example":"");
  }
  for(const item of data.items){
    const li=el("li","",list), lab=el("label","",li);
    const check=el("input","",lab);check.type="checkbox";
    lab.append(document.createTextNode(" "+item.label+" is in the plan"));
    check.checked=demo&&item.label==="Host path 1";
    checks.push(check);check.addEventListener("change",update);
    el("p",item.note,li);
    el("small",item.mounts.map(m=>m.service+" → "+m.target+(m.readOnly?" (read-only)":"")).join(" · "),li);
  }
  update();
  if(demo)el("p","In this example, the photos folder is covered but the PostgreSQL volume is not. Neither item is a verified backup.",out);
  if(!data.items.length)el("p","No supported persistent mounts were found. That does not mean there is nothing to back up.",out);
  if(data.reminders.length){const list=el("ul","",out);for(const note of data.reminders)el("li",note,list);}
}
function error(message){const out=$("out");out.replaceChildren();el("h2","Couldn’t read this file",out);el("p",message,out);}
async function file(f){
  const id=++run;
  if(!f)return;
  if(f.size>8*1024*1024){error("The file is larger than 8 MiB.");return;}
  try{
    const raw=await f.text();
    if(id!==run)return;
    let model;
    try{model=JSON.parse(raw);}catch{throw Error("Choose JSON from docker compose config --format json, not the original YAML.");}
    show(model);
  }catch(e){if(id===run)error(e.message);}
}
$("pick").addEventListener("change",e=>{file(e.target.files[0]);e.target.value="";});
$("demo").addEventListener("click",()=>{run++;show(sample,true);});
$("drop").addEventListener("dragover",e=>e.preventDefault());
$("drop").addEventListener("drop",e=>{e.preventDefault();file(e.dataTransfer.files[0]);});
document.addEventListener("dragover",e=>{if(e.dataTransfer?.types.includes("Files"))e.preventDefault();});
document.addEventListener("drop",e=>{if(e.dataTransfer?.types.includes("Files"))e.preventDefault();});
