"use strict";
const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const names={baseline:"Original constraints",capacity:"Lower term capacity",pin:"Infeasible pin",relax:"Relax term capacity"};
let data,active,placements={};
function loadCase(key){
 active=data.cases.find(c=>c.key===key);placements={...active.assignment};
 for(const c of active.courses)if(!(c.code in placements))placements[c.code]=0;
 for(const b of $("cases").querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.key===key));
 $("rules").textContent="9 required credits · "+active.prerequisite+(Object.keys(active.pinned).length?" · Pinned "+Object.entries(active.pinned).map(([c,t])=>c+" → term "+t).join(", "):"");
 $("solver").textContent=active.status;
 $("oracle").textContent=active.oracle_checked+" enumerated";
 const controls=$("controls");controls.replaceChildren();
 for(const c of active.courses){const label=el("label",c.code,"control");const select=el("select");select.id="placement-"+c.code;select.setAttribute("aria-label",c.code+" placement");for(let i=0;i<=3;i++){const opt=el("option",i===0?"Unscheduled":"Term "+i);opt.value=String(i);select.append(opt);}select.value=String(placements[c.code]);select.onchange=()=>{placements[c.code]=Number(select.value);render()};label.append(select,el("small","Offered: "+c.available_terms.join(", ")+" · "+c.credits+" credits"));controls.append(label);}
 $("optimum").disabled=active.status!=="optimal";$("reset").disabled=false;
 render();
}
function render(){
 const row=active.validation[active.courses.map(c=>placements[c.code]).join(",")];if(!row)throw Error("Missing native receipt");
 $("timeline").replaceChildren();
 for(const t of active.terms){const selected=active.courses.filter(c=>placements[c.code]===t.index);const credits=selected.reduce((n,c)=>n+c.credits,0);const card=el("div",undefined,"term"+(credits>t.max_credits?" over":""));card.append(el("h3",t.name),el("p",credits+" / "+t.max_credits+" credits"));for(const c of selected)card.append(el("span",c.code,"course"));if(!selected.length)card.append(el("p","No courses"));$("timeline").append(card);}
 $("verdict").textContent=row.valid?"Native validator: valid":"Native validator: invalid";$("verdict").className=row.valid?"good":"bad";
 $("violations").replaceChildren(...row.violations.map(v=>el("li",v)));
 $("objective").textContent=row.valid?"Recorded objective "+row.objective+" · Native optimum "+active.objective:"No objective is reported for an invalid placement.";
}
async function start(){try{const response=await fetch("./capture.json");if(!response.ok)throw Error("Native capture missing");data=await response.json();$("source").textContent="Source "+data.source+" · "+data.engine;for(const row of data.cases){const b=el("button",names[row.key]);b.type="button";b.dataset.key=row.key;b.onclick=()=>loadCase(row.key);$("cases").append(b);}$("optimum").onclick=()=>loadCase(active.key);$("reset").onclick=()=>{for(const c of active.courses){placements[c.code]=0;$("placement-"+c.code).value="0";}render();};loadCase("baseline");}catch(e){$("error").hidden=false;$("error").textContent="Native evidence could not load. No substitute outputs are shown.";}}
start();