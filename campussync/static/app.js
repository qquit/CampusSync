"use strict";
const $ = id => document.getElementById(id);
let events = [], view = "all", course = null, selectedDate = null, mode = "demo";
let month = new Date(); month.setDate(1);
let completed = new Set();
try { completed = new Set(JSON.parse(localStorage.getItem("campussync-completed") || "[]")); } catch {}
const dateKey = date => [date.getFullYear(), String(date.getMonth()+1).padStart(2,"0"), String(date.getDate()).padStart(2,"0")].join("-");
const eventDate = e => e.allDay ? new Date(e.start + "T00:00:00") : new Date(e.start);
const eventKey = e => e.allDay ? e.start : dateKey(eventDate(e));
const isLate = e => e.allDay ? e.start < dateKey(new Date()) : eventDate(e) < new Date();
const isDone = e => completed.has(e.id);
const isOpen = e => !isDone(e) && !isLate(e);
const text = (tag, value, cls) => { const el = document.createElement(tag); el.textContent = value; if(cls) el.className=cls; return el; };
const courseClass = c => "c" + ([...c].reduce((n,ch)=>n+ch.charCodeAt(0),0)%5);
function dot(c){ return text("span","","course-dot "+courseClass(c)); }
function setNotice(message){ $("notice").hidden=!message; $("notice").textContent=message || ""; }
function selectView(v, c=null){view=v; course=c; selectedDate=null; render();}
function render(){
  const now=new Date(), end=new Date(now); end.setDate(end.getDate()+7);
  $("today").textContent=now.toLocaleDateString(undefined,{weekday:"long",month:"long",day:"numeric",year:"numeric"});
  const done=events.filter(isDone).length;
  $("upcoming-count").textContent=events.filter(isOpen).length;
  $("week-count").textContent=events.filter(e=>isOpen(e)&&eventKey(e)<dateKey(end)).length;
  $("overdue-count").textContent=events.filter(e=>!isDone(e)&&isLate(e)).length;
  $("done-count").textContent=done;
  $("progress-percent").textContent=(events.length?Math.round(done/events.length*100):0)+"%";
  $("progress-detail").textContent=done+" / "+events.length;
  $("progress-bar").max=events.length||1; $("progress-bar").value=done;
  $("mode").textContent={demo:"Demo calendar",canvas:"Canvas calendar",import:"Imported calendar"}[mode];
  for(const b of document.querySelectorAll(".nav")){b.classList.toggle("active",b.dataset.view===view&&!course);b.setAttribute("aria-pressed",String(b.dataset.view===view&&!course));}
  $("courses").replaceChildren();
  for(const c of [...new Set(events.map(e=>e.course))].sort()){
    const b=text("button","","course"+(course===c?" active":"")); b.append(dot(c),text("span",c)); b.onclick=()=>selectView("all",c); $("courses").append(b);
  }
  let filtered=events.filter(e=>(!course||e.course===course)&&(!selectedDate||eventKey(e)===selectedDate)&&
    (view==="all"||(view==="done"&&isDone(e))||(view==="upcoming"&&isOpen(e))||(view==="overdue"&&!isDone(e)&&isLate(e))));
  const q=$("search").value.trim().toLowerCase();
  filtered=filtered.filter(e=>(e.title+" "+e.course).toLowerCase().includes(q)).sort((a,b)=>eventDate(a)-eventDate(b));
  $("view-title").textContent=course||({all:"All events",upcoming:"Upcoming",overdue:"Overdue",done:"Completed"}[view]);
  $("event-count").textContent=filtered.length+" event"+(filtered.length===1?"":"s")+(selectedDate?" · "+selectedDate:"");
  $("events").replaceChildren();
  if(!filtered.length) $("events").append(text("div","No events match this view.","empty"));
  for(const e of filtered){
    const row=text("article","","event"+(isDone(e)?" completed":""));
    const check=document.createElement("input"); check.type="checkbox";check.checked=isDone(e);check.setAttribute("aria-label","Mark "+e.title+" completed");
    check.onchange=()=>{if(check.checked)completed.add(e.id);else completed.delete(e.id);try{localStorage.setItem("campussync-completed",JSON.stringify([...completed]));}catch{}render();};
    const info=text("div",""); const title=text("div","","event-title");
    if(e.url){const link=text("a",e.title);link.href=e.url;link.target="_blank";link.rel="noopener noreferrer";title.append(link);}else title.textContent=e.title;
    const meta=text("div","","event-meta");meta.append(dot(e.course),text("span",e.course));info.append(title,meta);
    const format={month:"short",day:"numeric"};if(!e.allDay){format.hour="numeric";format.minute="2-digit";}
    const due=text("span",eventDate(e).toLocaleString(undefined,format),"due"+(!isDone(e)&&isLate(e)?" late":""));
    row.append(check,info,due);$("events").append(row);
  }
  renderCalendar();
}
function renderCalendar(){
  $("month-label").textContent=month.toLocaleDateString(undefined,{month:"long",year:"numeric"});
  const grid=$("calendar");grid.replaceChildren();
  for(const day of ["S","M","T","W","T","F","S"])grid.append(text("span",day,"weekday"));
  for(let i=0;i<month.getDay();i++)grid.append(text("span",""));
  const keys=new Set(events.map(eventKey)), last=new Date(month.getFullYear(),month.getMonth()+1,0).getDate();
  for(let i=1;i<=last;i++){const key=dateKey(new Date(month.getFullYear(),month.getMonth(),i));const b=text("button",String(i),"day"+(keys.has(key)?" has-event":"")+(key===dateKey(new Date())?" today":"")+(key===selectedDate?" selected":""));b.setAttribute("aria-label",key+(keys.has(key)?", events scheduled":""));b.setAttribute("aria-pressed",String(key===selectedDate));b.onclick=()=>{selectedDate=selectedDate===key?null:key;render();};grid.append(b);}
  $("clear-date").hidden=!selectedDate;
}
function accept(data){events=data.events;mode=data.mode;view="all";course=null;selectedDate=null;setNotice((mode==="demo"?"Sample data — configure your private Canvas feed or import an ICS file. ":"")+(data.warnings||[]).join(" "));render();}
async function request(url,options){const response=await fetch(url,options);const data=await response.json();if(!response.ok)throw new Error(data.error||"Request failed.");return data;}
async function sync(){
  $("sync").disabled=true;
  try{accept(await request("/api/events"));}catch(e){setNotice(e.message);}finally{$("sync").disabled=false;}
}
for(const b of document.querySelectorAll(".nav"))b.onclick=()=>selectView(b.dataset.view);
$("search").oninput=render;
$("prev").onclick=()=>{month.setMonth(month.getMonth()-1);renderCalendar();};
$("next").onclick=()=>{month.setMonth(month.getMonth()+1);renderCalendar();};
$("clear-date").onclick=()=>{selectedDate=null;render();};
$("sync").onclick=()=>{if(mode!=="import"||window.confirm("Replace the imported calendar with the configured feed or demo?"))sync();};
$("import-button").onclick=()=>$("import").click();
$("import").onchange=async()=>{const file=$("import").files[0];if(!file)return;try{accept(await request("/api/import",{method:"POST",headers:{"Content-Type":"application/octet-stream"},body:file}));}catch(e){setNotice(e.message);}finally{$("import").value="";}};
sync();
