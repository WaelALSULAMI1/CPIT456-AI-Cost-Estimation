const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const API_KEY = "estima-api-base";
const HISTORY_KEY = "estima-history";
let apiBase = localStorage.getItem(API_KEY) || "http://127.0.0.1:8000";
let historyItems = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
let currentResult = null;
let compareResults = [];
let language = "en";

const COCOMO1 = {
  rely:["vl","l","n","h","vh"], data:["l","n","h","vh"], cplx:["vl","l","n","h","vh","xh"],
  time:["n","h","vh","xh"], stor:["n","h","vh","xh"], virt:["l","n","h","vh"], turn:["l","n","h","vh"],
  acap:["vl","l","n","h","vh"], aexp:["vl","l","n","h","vh"], pcap:["vl","l","n","h","vh"],
  vexp:["vl","l","n","h"], lexp:["vl","l","n","h"], modp:["vl","l","n","h","vh"],
  tool:["vl","l","n","h","vh"], sced:["vl","l","n","h","vh"]
};
const SCALE = {
  prec:["vl","l","n","h","vh","xh"], flex:["vl","l","n","h","vh","xh"],
  resl:["vl","l","n","h","vh","xh"], team:["vl","l","n","h","vh","xh"],
  pmat:["vl","l","n","h","vh","xh"]
};
const EARLY = {
  pers:["xl","vl","l","n","h","vh","xh"], rcpx:["xl","vl","l","n","h","vh","xh"],
  pdif:["l","n","h","vh","xh"], prex:["xl","vl","l","n","h","vh","xh"],
  fcil:["xl","vl","l","n","h","vh","xh"], ruse:["l","n","h","vh","xh"],
  sced:["vl","l","n","h","vh"]
};
const POST = {
  rely:["vl","l","n","h","vh"], data:["l","n","h","vh"], cplx:["vl","l","n","h","vh","xh"],
  ruse:["l","n","h","vh","xh"], docu:["vl","l","n","h","vh"], time:["n","h","vh","xh"],
  stor:["n","h","vh","xh"], pvol:["l","n","h","vh"], acap:["vl","l","n","h","vh"],
  pcap:["vl","l","n","h","vh"], pcon:["vl","l","n","h","vh"], apex:["vl","l","n","h","vh"],
  plex:["vl","l","n","h","vh"], ltex:["vl","l","n","h","vh"], tool:["vl","l","n","h","vh"],
  site:["vl","l","n","h","vh","xh"], sced:["vl","l","n","h","vh"]
};
const METHOD_INFO = {
  sloc:{label:"SLOC Productivity",unit:"LOC",engines:["formula"],defaultSize:5722.2},
  fp:{label:"Function Points",unit:"Adjusted FP",engines:["formula","ai"],defaultSize:190.74},
  object:{label:"Object Points",unit:"Object points",engines:["formula","ai"],defaultSize:79},
  cocomo2_app:{label:"COCOMO II Application Composition",unit:"Object points",engines:["formula","ai"],defaultSize:79},
  basic:{label:"COCOMO I Basic",unit:"KLOC",engines:["formula","ai"],defaultSize:5.7222},
  intermediate:{label:"COCOMO I Intermediate",unit:"KLOC",engines:["formula","ai"],defaultSize:5.7222},
  detailed:{label:"COCOMO I Detailed",unit:"KLOC",engines:["formula"],defaultSize:5.7222},
  cocomo2_early:{label:"COCOMO II Early Design",unit:"New KLOC",engines:["formula","ai"],defaultSize:5.7222},
  cocomo2_post:{label:"COCOMO II Post-Architecture",unit:"New KLOC",engines:["formula","ai"],defaultSize:5.7222},
  ai_nasa:{label:"AI Historical — NASA93",unit:"KLOC",engines:["ai"],defaultSize:5.7222},
  ai_china:{label:"AI Historical — China",unit:"Adjusted FP",engines:["ai"],defaultSize:190.74}
};
const CASE_ROWS = [
  {label:"SLOC productivity",method:"sloc",engine:"formula",pm:9.23,hours:1402.86,months:1.54,team:6,cost:7383.48},
  {label:"FP productivity",method:"fp",engine:"formula",pm:29.34,hours:4460.38,months:null,team:null,cost:23475.69},
  {label:"FP hours per FP",method:"fp",engine:"formula",pm:11.92,hours:1907.4,months:5.96,team:2,cost:9537},
  {label:"COCOMO I Detailed",method:"detailed",engine:"formula",pm:19.98,hours:3036.93,months:7.80,team:2.56,cost:15983.84},
  {label:"COCOMO II Application Composition",method:"cocomo2_app",engine:"formula",pm:6.08,hours:923.69,months:null,team:null,cost:4861.54},
  {label:"COCOMO I Basic",method:"basic",engine:"formula",pm:14.98,hours:2277.70,months:6.99,team:2.14,cost:11987.88},
  {label:"COCOMO I Intermediate",method:"intermediate",engine:"formula",pm:19.98,hours:3036.93,months:7.80,team:2.56,cost:15983.84},
  {label:"COCOMO II Early Design",method:"cocomo2_early",engine:"formula",pm:20.02,hours:3042.87,months:9.52,team:2.10,cost:16015.09},
  {label:"COCOMO II Post-Architecture",method:"cocomo2_post",engine:"formula",pm:20.02,hours:3042.87,months:9.52,team:2.10,cost:16015.09},
  {label:"COCOMO II Application Composition",method:"cocomo2_app",engine:"ai",pm:6.08,hours:923.69,months:null,team:null,cost:4861.54},
  {label:"COCOMO I Basic",method:"basic",engine:"ai",pm:14.98,hours:2277.70,months:6.99,team:2.14,cost:11987.88},
  {label:"COCOMO I Intermediate",method:"intermediate",engine:"ai",pm:19.98,hours:3036.93,months:7.80,team:2.56,cost:15983.84},
  {label:"COCOMO II Early Design",method:"cocomo2_early",engine:"ai",pm:20.02,hours:3042.87,months:9.52,team:2.10,cost:16015.09},
  {label:"COCOMO II Post-Architecture",method:"cocomo2_post",engine:"ai",pm:20.02,hours:3042.87,months:9.52,team:2.10,cost:16015.09},
  {label:"AI China historical",method:"ai_china",engine:"ai",pm:9.57,hours:1455.36,months:null,team:null,cost:7659.80}
];
const labels = {
  en:{navOverview:"Overview",navEstimate:"New estimation",navCompare:"Compare models",navCase:"Library case study",navHistory:"Estimation history",navGuide:"Method guide",navSettings:"API settings"},
  ar:{navOverview:"نظرة عامة",navEstimate:"تقدير جديد",navCompare:"مقارنة النماذج",navCase:"دراسة حالة المكتبة",navHistory:"سجل التقديرات",navGuide:"دليل الطرق",navSettings:"إعدادات API"}
};
const pageNames = {
  overview:["OVERVIEW","Overview"],estimate:["CALCULATION WORKSPACE","New estimation"],compare:["MODEL BENCHMARKING","Compare models"],
  case:["DOCUMENTED REFERENCE","Library case study"],history:["LOCAL WORKSPACE","Estimation history"],guide:["REFERENCE LIBRARY","Method guide"],settings:["CONNECTION","API settings"]
};

function esc(value){return String(value ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function nval(id){const el=$("#"+id);if(!el)return undefined;const v=el.value.trim();return v===""?undefined:Number(v);}
function money(v){return v==null?"—":fmt(v);}
function usd(v){return v==null?"—":"$"+fmt(v);}
function fmt(v,d=2){return v==null?"—":Number(v).toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});}
function toast(message,type=""){const el=document.createElement("div");el.className="toast "+type;el.textContent=message;$("#toastRegion").appendChild(el);setTimeout(()=>el.remove(),3600);}
function saveHistory(item){historyItems.unshift(item);historyItems=historyItems.slice(0,30);localStorage.setItem(HISTORY_KEY,JSON.stringify(historyItems));renderHistory();}
function showPage(name){
  if(!$("#page-"+name))return;
  $$(".page").forEach(p=>p.classList.toggle("active",p.id==="page-"+name));
  $$(".nav-link").forEach(b=>b.classList.toggle("active",b.dataset.page===name));
  $("#pageEyebrow").textContent=pageNames[name][0];$("#pageTitle").textContent=pageNames[name][1];
  $("#sidebar").classList.remove("open");window.scrollTo({top:0,behavior:"smooth"});
  if(name==="case"){renderCaseTable();drawCaseChart();}
  if(name==="history")renderHistory();
}
document.addEventListener("click",e=>{const nav=e.target.closest("[data-page]");if(nav){e.preventDefault();showPage(nav.dataset.page);}});
$("#mobileMenu").addEventListener("click",()=>$("#sidebar").classList.toggle("open"));
$("#topSettings").addEventListener("click",()=>showPage("settings"));
$("#languageToggle").addEventListener("click",()=>{
  language=language==="en"?"ar":"en";
  const shell=$(".app-shell");shell.classList.toggle("rtl",language==="ar");
  document.documentElement.lang=language;document.documentElement.dir=language==="ar"?"rtl":"ltr";
  $$(".nav-link [data-i18n]").forEach(el=>el.textContent=labels[language][el.dataset.i18n]);
  $("#languageToggle").textContent=language==="ar"?"EN":"AR";
  toast(language==="ar"?"تم تغيير لغة عناصر التنقل.":"Navigation language changed.");
});

function numberField(id,label,value,help="",opts={}){
  const type=opts.type??"number";const min=opts.min??"0";const step=opts.step??"any";const max=opts.max!==undefined?`max="${opts.max}"`:"";const numericAttrs=type==="number"?`min="${min}" step="${step}" ${max}`:"";const required=opts.required?"required":"";
  return `<label class="field"><span>${label}${opts.required?" <b>*</b>":""}</span><input id="${id}" type="${type}" ${numericAttrs} value="${value??""}" ${required} placeholder="${opts.placeholder??""}">${help?`<small>${help}</small>`:""}</label>`;
}
function selectField(id,label,options,selected="n",help=""){
  return `<label class="field"><span>${label}</span><select id="${id}">${options.map(v=>`<option value="${v}" ${v===selected?"selected":""}>${v==="n"?"Nominal":v[0].toUpperCase()+v.slice(1)}</option>`).join("")}</select>${help?`<small>${help}</small>`:""}</label>`;
}
function ratingsBlock(title,defs,prefix){
  return `<div class="rating-block"><div class="rating-block-title">${title}</div><div class="rating-grid">${Object.entries(defs).map(([name,levels])=>selectField(`${prefix}_${name}`,name.toUpperCase(),levels,"n")).join("")}</div></div>`;
}
function ratingObject(defs,prefix){const out={};for(const name of Object.keys(defs))out[name]=$("#"+prefix+"_"+name)?.value||"n";return out;}
function staffingFields(){
  return `<div class="form-section"><div class="section-label"><span>+</span> OPTIONAL SCHEDULE INPUT</div>
  <div class="field-grid"><label class="field"><span>Schedule basis</span><select id="staffingMode"><option value="none">Let the method determine it</option><option value="developers">Number of developers</option><option value="schedule">Known schedule (months)</option></select></label>
  <div id="staffingValueWrap" class="hidden">${numberField("staffingValue","Value",6,"Provide a positive number.")}</div></div></div>`;
}
function bindStaffing(){const s=$("#staffingMode");if(!s)return;s.addEventListener("change",()=>{$("#staffingValueWrap").classList.toggle("hidden",s.value==="none");const label=$("#staffingValueWrap .field>span");if(label)label.textContent=s.value==="developers"?"Number of developers":"Schedule (months)";});}
function renderMethodFields(){
  const method=$("#methodSelect").value;const engine=$("#engineSelect").value;const info=METHOD_INFO[method];
  const size=(id="sizeInput",label=`Project size (${info.unit})`,value=info.defaultSize)=>numberField(id,label,value,"Use the unit shown. The API validates the value.",{required:true,min:"0.0000001"});
  let html=`<div class="form-section"><div class="section-label"><span>02</span> PROJECT INPUTS</div>`;
  if(method==="sloc"){
    html+=`<div class="field-grid">${size("sizeInput","Source lines of code (LOC)",5722.2)}${numberField("productivity","Productivity (LOC / person-month)",620,"Higher productivity reduces effort.",{required:true,min:"0.0000001"})}</div>${staffingFields()}`;
  }else if(method==="fp"){
    html+=`<div class="inline-radio"><label><input type="radio" name="fpMode" value="direct" checked> Enter adjusted FP</label><label><input type="radio" name="fpMode" value="counts"> Calculate from counts + GSC</label></div>
      <div id="fpDirectBox" class="field-grid">${size("sizeInput","Adjusted function points (FP)",190.74)}</div>
      <div id="fpCountsBox" class="subtle-box" hidden>
        <div class="rating-block-title">Function counts · simple / average / complex</div>
        <table class="count-table"><thead><tr><th>Category</th><th>Simple</th><th>Average</th><th>Complex</th></tr></thead><tbody>
        ${["EI — External inputs","EO — External outputs","EQ — Inquiries","ILF — Internal logical files","EIF — External interface files"].map((r,i)=>`<tr><td>${r}</td>${[0,1,2].map(j=>`<td><input type="number" min="0" step="1" value="0" data-fp-count="${i}-${j}"></td>`).join("")}</tr>`).join("")}
        </tbody></table>
        <div class="rating-block-title" style="margin-top:14px">14 General System Characteristics (0–5)</div>
        <div class="rating-grid">${Array.from({length:14},(_,i)=>numberField(`gsc_${i}`,`GSC ${i+1}`,3,"Rating from 0 to 5.",{min:0,max:5,step:1})).join("")}</div>
      </div>
      <div class="field-grid" style="margin-top:13px">
        <label class="field"><span>Effort basis</span><select id="fpEffortBasis"><option value="productivity">FP per person-month</option><option value="hours">Hours per FP</option></select></label>
        <div id="fpProductivityWrap">${numberField("fpProductivity","Productivity (FP / PM)",6.5)}</div>
        <div id="fpHoursWrap" class="hidden">${numberField("hoursPerFp","Hours per FP",10)}</div>
      </div>
      <label class="toggle-row"><input id="fpLocToggle" type="checkbox"> Convert function points to LOC for cost-per-LOC reporting</label>
      <div id="fpLocBox" class="field-grid subtle-box" hidden>
        <label class="field"><span>Language table</span><select id="languageTable"><option value="library_tool">Course estimation tool</option><option value="fp_sheet">Course FP sheet</option></select></label>
        <label class="field"><span>Language</span><select id="languageSelect"><option>Object-oriented languages</option><option>Java</option><option>C++</option><option>COBOL / Fortran</option><option>Visual Basic</option><option>SQL / Oracle</option></select></label>
      </div>${staffingFields()}`;
  }else if(method==="object"||method==="cocomo2_app"){
    html+=`<div class="inline-radio"><label><input type="radio" name="objectMode" value="direct" checked> Enter object points</label><label><input type="radio" name="objectMode" value="counts"> Calculate from counts</label></div>
      <div id="objectDirectBox" class="field-grid">${size("sizeInput","Gross object points",79)}</div>
      <div id="objectCountsBox" class="subtle-box" hidden><div class="rating-grid">${["Simple screens","Medium screens","Difficult screens","Simple reports","Medium reports","Difficult reports","3GL components"].map((x,i)=>numberField(`obj_${i}`,x,0,"Nonnegative whole number.",{min:0,step:1})).join("")}</div></div>
      <div class="field-grid" style="margin-top:13px">${numberField("reuse","Reuse (%)",0,"0–100 percent.",{min:0,max:100})}${selectField("objectProductivity","Developer productivity",["vl","l","n","h","vh"],"n","Maps to 4, 7, 13, 25 or 50 OP / PM.")}</div>${staffingFields()}`;
  }else if(method==="basic"){
    html+=`<div class="field-grid">${size("sizeInput","Project size (KLOC)",5.7222)}${selectField("mode","Development mode",["organic","semidetached","embedded"],"organic")}</div>`;
  }else if(method==="intermediate"){
    html+=`<div class="field-grid">${size("sizeInput","Project size (KLOC)",5.7222)}${selectField("mode","Development mode",["organic","semidetached","embedded"],"organic")}</div><details class="driver-details" open><summary>COCOMO I cost drivers · 15 ratings</summary>${ratingsBlock("Rate every cost driver",COCOMO1,"c1")}</details>`;
  }else if(method==="detailed"){
    html+=`<div class="field-grid">${size("sizeInput","Project size (KLOC)",5.7222)}${selectField("mode","Development mode",["organic","semidetached","embedded"],"organic")}</div>
      <div class="field-grid" style="margin-top:13px">${numberField("phaseShares","Phase shares (%)","15, 20, 40, 20, 5","Comma-separated; must total 100.",{required:true,type:"text"})}${numberField("phaseEafs","Phase EAFs","1, 1, 1, 1, 1","One positive EAF per phase.",{required:true,type:"text"})}</div>`;
  }else if(method==="cocomo2_early"||method==="cocomo2_post"){
    const defs=method==="cocomo2_early"?EARLY:POST;
    html+=`<div class="field-grid">${numberField("sizeInput","New code size (KLOC)",5.7222,"Enter 0 only when adapted code is supplied.",{required:true,min:0})}${numberField("revl","Requirements volatility (REVL %)",0,"0–100 percent.",{min:0,max:100})}</div>
      <details class="driver-details" open><summary>COCOMO II scale factors · 5 ratings</summary>${ratingsBlock("Scale factors",SCALE,"scale")}</details>
      <details class="driver-details" open><summary>Effort multipliers · ${Object.keys(defs).length} ratings</summary>${ratingsBlock("Effort multipliers",defs,"c2")}</details>
      <label class="toggle-row"><input id="adaptedToggle" type="checkbox"> Include adapted / reused code</label>
      <div id="adaptedBox" class="subtle-box" hidden><div class="field-grid">${numberField("adaptedKloc","Adapted code size (KLOC)",10,"Required when reuse is enabled.",{min:0,required:true})}${numberField("dm","Design modified (DM %)",10,"0–100 percent.",{min:0,max:100})}${numberField("cm","Code modified (CM %)",10,"0–100 percent.",{min:0,max:100})}${numberField("im","Integration modified (IM %)",10,"0–100 percent.",{min:0,max:100})}${numberField("aa","Assessment & assimilation (AA)",2,"0–8.",{min:0,max:8})}${numberField("su","Software understanding (SU)",20,"0–50.",{min:0,max:50})}${numberField("unfm","Unfamiliarity (UNFM)",0.5,"0–1.",{min:0,max:1})}${numberField("at","Automatic translation (AT %)",0,"0–100 percent.",{min:0,max:100})}</div></div>`;
  }else if(method==="ai_nasa"){
    html+=`<div class="field-grid">${size("sizeInput","Project size (KLOC)",25)}${selectField("mode","Development mode",["semidetached","embedded"],"semidetached","NASA93 training data has no organic projects.")}</div><details class="driver-details" open><summary>COCOMO I cost drivers · 15 ratings</summary>${ratingsBlock("Rate every cost driver",COCOMO1,"c1")}</details>`;
  }else if(method==="ai_china"){
    html+=`<div class="field-grid">${size("sizeInput","Adjusted function points (FP)",190.74)}</div>${staffingFields()}<div class="small-helper">The historical China model estimates effort hours from adjusted function points. Duration is available only when developers or a schedule is supplied.</div>`;
  }
  html+=`</div>`;
  $("#methodFields").innerHTML=html;
  bindStaffing();
  $$("#methodFields input[name='fpMode']").forEach(el=>el.addEventListener("change",()=>{const counts=$("input[name='fpMode']:checked").value==="counts";$("#fpDirectBox").hidden=counts;$("#fpCountsBox").hidden=!counts;$("#sizeInput").required=!counts;}));
  $$("#methodFields input[name='objectMode']").forEach(el=>el.addEventListener("change",()=>{const counts=$("input[name='objectMode']:checked").value==="counts";$("#objectDirectBox").hidden=counts;$("#objectCountsBox").hidden=!counts;$("#sizeInput").required=!counts;}));
  $("#fpEffortBasis")?.addEventListener("change",()=>{const hours=$("#fpEffortBasis").value==="hours";$("#fpProductivityWrap").classList.toggle("hidden",hours);$("#fpHoursWrap").classList.toggle("hidden",!hours);});
  $("#fpLocToggle")?.addEventListener("change",()=>$("#fpLocBox").hidden=!$("#fpLocToggle").checked);
  $("#languageTable")?.addEventListener("change",()=>{
    const options=$("#languageTable").value==="fp_sheet"?["Java","C++","COBOL","Delphi","HTML","VB 6.0","SQL"]:["Assembly","C","COBOL / Fortran","Pascal","Ada","C++","Visual Basic","Object-oriented languages","Smalltalk","Code generators (PowerBuilder)","SQL / Oracle","Spreadsheets","Graphical languages (icons)","Java"];
    $("#languageSelect").innerHTML=options.map(v=>`<option>${v}</option>`).join("");
  });
  if($("#adaptedKloc"))$("#adaptedKloc").required=false;
  $("#adaptedToggle")?.addEventListener("change",()=>{$("#adaptedBox").hidden=!$("#adaptedToggle").checked;$("#adaptedKloc").required=$("#adaptedToggle").checked;});
}
function updateEngines(){
  const method=$("#methodSelect").value;const engines=METHOD_INFO[method].engines;const current=$("#engineSelect").value;
  $("#engineSelect").innerHTML=engines.map(e=>`<option value="${e}">${e==="ai"?"Learned AI":"Formula"}</option>`).join("");
  $("#engineSelect").value=engines.includes(current)?current:engines[0];
  $("#engineHint").textContent=engines.length===1?(engines[0]==="ai"?"Historical model trained on real project data.":"This method is implemented using the formula engine only."):"AI uses learned parameters; formula evaluates the documented equations.";
}
$("#methodSelect").addEventListener("change",()=>{updateEngines();renderMethodFields();});
$("#engineSelect").addEventListener("change",()=>{
  const method=$("#methodSelect").value,engine=$("#engineSelect").value;
  $("#engineHint").textContent=engine==="ai"?"Uses the trained model parameters stored with the Python estimation engine.":"Uses the published equations and course coefficients.";
});
$("#resetEstimate").addEventListener("click",()=>setTimeout(()=>{updateEngines();renderMethodFields();$("#estimateOutput").innerHTML="";},0));

function parseList(id){return $("#"+id).value.split(",").map(v=>Number(v.trim())).filter(v=>Number.isFinite(v));}
function collectStaffing(inputs){
  const mode=$("#staffingMode")?.value||"none";const value=nval("staffingValue");
  if(mode==="developers"&&value!==undefined)inputs.developers=value;
  if(mode==="schedule"&&value!==undefined)inputs.schedule=value;
}
function collectCounts(){
  const counts=Array.from({length:5},(_,i)=>Array.from({length:3},(_,j)=>Number($(`[data-fp-count="${i}-${j}"]`).value||0)));
  const factors=Array.from({length:14},(_,i)=>Number($("#gsc_"+i).value||0));
  return {counts,factors};
}
function buildEstimatePayload(){
  const method=$("#methodSelect").value,engine=$("#engineSelect").value,inputs={};
  const add=(k,v)=>{if(v!==undefined&&v!==null&&v!=="")inputs[k]=v;};
  const rate=nval("rateInput"),hours=nval("hoursPerPm");add("rate",rate);add("hours_per_pm",hours);
  let size=nval("sizeInput");
  if(method==="sloc"){
    add("productivity",nval("productivity"));collectStaffing(inputs);
  }else if(method==="fp"){
    if($("input[name='fpMode']:checked").value==="counts"){const x=collectCounts();inputs.counts=x.counts;inputs.factors=x.factors;size=null;}
    const basis=$("#fpEffortBasis").value;
    if(basis==="hours")add("hours_per_fp",nval("hoursPerFp"));else add("productivity",nval("fpProductivity"));
    if($("#fpLocToggle").checked){add("language",$("#languageSelect").value);add("language_table",$("#languageTable").value);}
    collectStaffing(inputs);
  }else if(method==="object"||method==="cocomo2_app"){
    if($("input[name='objectMode']:checked").value==="counts"){inputs.object_counts=Array.from({length:7},(_,i)=>Number($("#obj_"+i).value||0));size=null;}
    add("reuse",nval("reuse"));add("productivity",$("#objectProductivity").value);collectStaffing(inputs);
  }else if(method==="basic"){
    add("mode",$("#mode").value);
  }else if(method==="intermediate"||method==="ai_nasa"){
    add("mode",$("#mode").value);inputs.drivers=ratingObject(COCOMO1,"c1");
  }else if(method==="detailed"){
    add("mode",$("#mode").value);inputs.phase_shares=parseList("phaseShares");inputs.phase_eafs=parseList("phaseEafs");
  }else if(method==="cocomo2_early"||method==="cocomo2_post"){
    const defs=method==="cocomo2_early"?EARLY:POST;
    inputs.scale_ratings=ratingObject(SCALE,"scale");inputs.drivers=ratingObject(defs,"c2");add("revl",nval("revl"));
    if($("#adaptedToggle").checked){
      inputs.adapted={adapted_kloc:nval("adaptedKloc"),dm:nval("dm")??0,cm:nval("cm")??0,im:nval("im")??0,aa:nval("aa")??0,su:nval("su")??0,unfm:nval("unfm")??0,at:nval("at")??0};
    }
  }else if(method==="ai_china"){collectStaffing(inputs);}
  return {method,size,engine,inputs};
}
function renderResult(result,methodLabel){
  const warnings=(result.warnings||[]);
  const metrics=[
    ["EFFORT",fmt(result.effort_pm),"person-months"],
    ["DURATION",fmt(result.duration_months),"months"],
    ["LABOR COST",money(result.labor_cost),"supplied currency"],
    ["AVERAGE TEAM",fmt(result.average_team),"people"]
  ];
  const details=[
    ["Method",result.method],["Engine",result.engine],["Provenance",result.provenance],
    ["Effort (hours)",fmt(result.effort_hours)],["Hours / PM",fmt(result.hours_per_pm)],
    ["Cost / LOC",money(result.cost_per_loc)],["Cost / FP",money(result.cost_per_fp)],
    ["Duration basis",result.duration_basis||"Not determined"],["Effort basis",result.basis||"—"]
  ];
  $("#estimateOutput").innerHTML=`<article class="panel result-card">
    <div class="result-header"><div><div class="eyebrow">ESTIMATION RESULT</div><h3>${esc(methodLabel||METHOD_INFO[result.method]?.label||result.method)}</h3><p>Returned by the connected estimation API.</p></div><span class="result-badge">${esc(result.provenance||result.engine||"RESULT")}</span></div>
    <div class="result-metrics">${metrics.map(([a,b,c])=>`<div class="result-metric"><small>${a}</small><b>${b}</b><span>${c}</span></div>`).join("")}</div>
    <div class="result-details">${details.map(([a,b])=>`<div class="detail-cell"><small>${a}</small><b>${esc(b??"—")}</b></div>`).join("")}</div>
    ${warnings.length?`<div class="warning-list"><b>Model warnings</b><ul>${warnings.map(w=>`<li>${esc(w)}</li>`).join("")}</ul></div>`:""}
  </article>`;
}
function apiErrorMessage(err){return err?.detail||err?.message||String(err);}
async function request(path,body){
  const response=await fetch(apiBase.replace(/\/+$/,"")+path,{
    method:body?"POST":"GET",headers:body?{"Content-Type":"application/json"}:{},
    body:body?JSON.stringify(body):undefined
  });
  const data=await response.json().catch(()=>({detail:`API returned HTTP ${response.status}`}));
  if(!response.ok)throw new Error(apiErrorMessage(data));
  return data;
}
$("#estimateForm").addEventListener("submit",async e=>{
  e.preventDefault();
  const btn=$("#estimateSubmit");btn.disabled=true;btn.innerHTML="Calculating…";
  try{
    const payload=buildEstimatePayload();
    const result=await request("/estimate",payload);
    currentResult=result;renderResult(result,METHOD_INFO[payload.method].label);
    saveHistory({date:new Date().toISOString(),method:payload.method,engine:payload.engine,effort_pm:result.effort_pm,duration_months:result.duration_months,labor_cost:result.labor_cost,provenance:result.provenance});
    toast("Estimate completed successfully.");
    $("#estimateOutput").scrollIntoView({behavior:"smooth",block:"start"});
  }catch(err){$("#estimateOutput").innerHTML=`<div class="error-card"><b>Estimation could not be completed.</b><br>${esc(err.message)}<br><small>Check the API connection and input requirements in the method guide.</small></div>`;toast("The API request failed.", "error");}
  finally{btn.disabled=false;btn.innerHTML='Calculate estimate <span>→</span>';}
});

function nominal(table){return Object.fromEntries(Object.keys(table).map(k=>[k,"n"]));}
function buildCompareRequests(){
  const kloc=nval("compareKloc"),fp=nval("compareFp"),mode=$("#compareMode").value,rate=nval("compareRate");
  const choices=$$(".compare-choice:checked").map(x=>x.value);
  const reqs=[];
  for(const choice of choices){
    const [method,engine]=choice.split(":");const inputs={rate,hours_per_pm:152,function_points:fp};
    let size=kloc;
    if(method==="basic")inputs.mode=mode;
    if(method==="intermediate"){inputs.mode=mode;inputs.drivers=nominal(COCOMO1);}
    if(method==="cocomo2_early"){inputs.scale_ratings=nominal(SCALE);inputs.drivers=nominal(EARLY);}
    if(method==="cocomo2_post"){inputs.scale_ratings=nominal(SCALE);inputs.drivers=nominal(POST);}
    if(method==="ai_china"){size=fp;delete inputs.function_points;}
    if(method==="ai_nasa"){inputs.mode=mode;inputs.drivers=nominal(COCOMO1);}
    reqs.push({method,size,engine,inputs});
  }
  return reqs;
}
function renderCompare(data){
  const rows=data.estimates||data.results||[];
  compareResults=rows;
  const normalized=rows.map((r,i)=>({label:r.detail?"Request "+(i+1):(METHOD_INFO[r.method]?.label||r.method),engine:r.engine||"—",effort_pm:r.effort_pm??null,duration_months:r.duration_months??null,average_team:r.average_team??null,labor_cost:r.labor_cost??null,warnings:r.warnings||[],error:r.detail||null}));
  const valid=normalized.filter(x=>x.effort_pm!==null);
  $("#compareOutput").innerHTML=`<article class="panel compare-results">
    <div class="panel-heading"><div><div class="eyebrow">COMPARISON OUTPUT</div><h3>${valid.length} successful · ${normalized.length-valid.length} unavailable</h3><p>All results came from the same comparison request.</p></div><button class="btn btn-soft" id="exportCompareCsv">↓ Export CSV</button></div>
    <div class="compare-results-grid"><div class="table-scroll"><table class="data-table"><thead><tr><th>METHOD</th><th>ENGINE</th><th>EFFORT (PM)</th><th>DURATION</th><th>TEAM</th><th>LABOR COST</th></tr></thead><tbody>${normalized.map(r=>`<tr><td>${esc(r.label)}</td><td><span class="engine-chip ${r.engine==="ai"?"ai":""}">${esc(r.engine)}</span></td><td>${r.error?"—":fmt(r.effort_pm)}</td><td>${r.error?"—":fmt(r.duration_months)}</td><td>${r.error?"—":fmt(r.average_team)}</td><td>${r.error?"—":money(r.labor_cost)}</td></tr>${r.error?`<tr><td colspan="6" style="color:#b35a67;white-space:normal">Unavailable: ${esc(r.error)}</td></tr>`:""}`).join("")}</tbody></table></div>
    <div class="chart-wrap" id="compareChart"></div></div>
    ${normalized.some(r=>r.warnings.length)?`<div class="warning-list"><b>Model warnings</b><ul>${normalized.flatMap(r=>r.warnings.map(w=>`<li>${esc(w)}</li>`)).join("")}</ul></div>`:""}
  </article>`;
  drawBarChart($("#compareChart"),valid.map(r=>({label:r.label.replace("COCOMO ","").replace(" — "," "),value:r.effort_pm,engine:r.engine})),{compact:true});
  $("#exportCompareCsv")?.addEventListener("click",()=>downloadCsv("model-comparison.csv",["Method","Engine","Effort PM","Duration months","Average team","Labor cost"],normalized.map(r=>[r.label,r.engine,r.effort_pm,r.duration_months,r.average_team,r.labor_cost])));
}
$("#compareForm").addEventListener("submit",async e=>{
  e.preventDefault();const reqs=buildCompareRequests();if(!reqs.length){toast("Select at least one method.","error");return;}
  const btn=$("#compareSubmit");btn.disabled=true;btn.textContent="Running comparison…";
  try{
    const result=await request("/estimate/compare",{estimates:reqs});renderCompare(result);
    toast("Comparison completed.");
    const good=(result.estimates||[]).filter(x=>x&&x.effort_pm!=null);
    if(good.length)saveHistory({date:new Date().toISOString(),method:"Model comparison ("+good.length+")",engine:"mixed",effort_pm:null,duration_months:null,labor_cost:null,provenance:"comparison"});
    $("#compareOutput").scrollIntoView({behavior:"smooth",block:"start"});
  }catch(err){$("#compareOutput").innerHTML=`<div class="error-card"><b>Comparison could not be completed.</b><br>${esc(err.message)}<br><small>Confirm that POST /estimate/compare is implemented by the FastAPI backend.</small></div>`;toast("Comparison request failed.","error");}
  finally{btn.disabled=false;btn.innerHTML='Run comparison <span>→</span>';}
});
$$(".compare-choice").forEach(x=>x.addEventListener("change",updateCompareCount));
$("#compareMode").addEventListener("change",updateNasaAvailability);
function updateCompareCount(){$("#compareSelectionCount").textContent=$$(".compare-choice:checked").length+" methods selected";}
function updateNasaAvailability(){const disabled=$("#compareMode").value==="organic";const option=$("#nasaCompareOption");option.style.opacity=disabled?".45":"1";const input=$("input",option);input.disabled=disabled;if(disabled)input.checked=false;updateCompareCount();}
function drawBarChart(target,items,opts={}){
  if(!target)return;if(!items.length){target.innerHTML="<div class='small-helper'>No comparable results are available.</div>";return;}
  const compact=opts.compact;const width=compact?520:760;const rowH=compact?34:29;const left=compact?155:195;const top=10;const height=top+items.length*rowH+15;const max=Math.max(...items.map(x=>x.value||0),1);
  const bars=items.map((x,i)=>{const y=top+i*rowH;const w=Math.max(2,(width-left-25)*(x.value/max));const color=x.engine==="ai"?"#35bda9":"#6e8ff0";return `<text x="${left-10}" y="${y+13}" text-anchor="end" fill="#8492a7" font-size="${compact?9:10}">${esc(x.label.length>23?x.label.slice(0,21)+"…":x.label)}</text><rect x="${left}" y="${y+3}" width="${width-left-25}" height="11" rx="5.5" fill="#f0f3f8"/><rect x="${left}" y="${y+3}" width="${w}" height="11" rx="5.5" fill="${color}"/><text x="${Math.min(left+w+7,width-28)}" y="${y+13}" fill="#53647e" font-size="9" font-weight="700">${fmt(x.value)}</text>`;}).join("");
  target.innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Effort comparison bar chart">${bars}</svg>`;
}
function drawOverviewChart(){drawBarChart($("#overviewChart"),[
  {label:"SLOC productivity",value:9.23,engine:"formula"},{label:"COCOMO I Basic",value:14.98,engine:"formula"},
  {label:"COCOMO I Intermediate",value:19.98,engine:"formula"},{label:"COCOMO II Post-Architecture",value:20.02,engine:"formula"},
  {label:"China historical AI",value:9.57,engine:"ai"}
]);}
function drawCaseChart(){drawBarChart($("#caseChart"),CASE_ROWS.map(r=>({label:r.label+" · "+r.engine,value:r.pm,engine:r.engine})),{compact:false});}
function renderCaseTable(){
  const filter=$("#caseEngineFilter").value;
  const rows=CASE_ROWS.filter(r=>filter==="all"||r.engine===filter);
  $("#caseTable tbody").innerHTML=rows.map(r=>`<tr><td>${esc(r.label)}</td><td><span class="engine-chip ${r.engine==="ai"?"ai":""}">${r.engine==="ai"?"LEARNED AI":"FORMULA"}</span></td><td>${fmt(r.pm)}</td><td>${fmt(r.hours)}</td><td>${fmt(r.months)}</td><td>${fmt(r.team)}</td><td>${usd(r.cost)}</td></tr>`).join("");
}
$("#caseEngineFilter").addEventListener("change",renderCaseTable);
function renderHistory(){
  $("#historyCount").textContent=historyItems.length+" records";
  $("#historyEmpty").classList.toggle("show",historyItems.length===0);
  $("#historyTableBody").innerHTML=historyItems.map(x=>`<tr><td>${new Date(x.date).toLocaleString()}</td><td>${esc(METHOD_INFO[x.method]?.label||x.method)}</td><td><span class="engine-chip ${x.engine==="ai"?"ai":""}">${esc(x.engine)}</span></td><td>${fmt(x.effort_pm)}</td><td>${fmt(x.duration_months)}</td><td>${money(x.labor_cost)}</td></tr>`).join("");
}
$("#clearHistory").addEventListener("click",()=>{if(!confirm("Clear the estimation history stored in this browser?"))return;historyItems=[];localStorage.removeItem(HISTORY_KEY);renderHistory();toast("Local history cleared.");});
function downloadCsv(filename,headers,rows){
  const quote=v=>`"${String(v??"").replace(/"/g,'""')}"`;
  const csv=[headers,...rows].map(row=>row.map(quote).join(",")).join("\r\n");
  const blob=new Blob(["\ufeff"+csv],{type:"text/csv;charset=utf-8"});const url=URL.createObjectURL(blob);
  const a=document.createElement("a");a.href=url;a.download=filename;a.click();URL.revokeObjectURL(url);
}
$("#exportCaseCsv").addEventListener("click",()=>downloadCsv("library-case-study.csv",["Method","Engine","Effort PM","Effort hours","Duration months","Average team","Labor cost USD"],CASE_ROWS.map(r=>[r.label,r.engine,r.pm,r.hours,r.months,r.team,r.cost])));
function setConnection(status,title,detail){
  const el=$("#connectionResult");el.className="connection-result "+status;el.querySelector("b").textContent=title;el.querySelector("small").textContent=detail;
  const badge=$("#apiStatus");badge.className="api-status "+(status==="success"?"connected":status==="error"?"disconnected":"checking");badge.querySelector("span").textContent=status==="success"?"API connected":status==="error"?"API unavailable":"Checking API…";
}
async function checkApi(){
  const badge=$("#apiStatus");badge.className="api-status checking";badge.querySelector("span").textContent="Checking API…";
  try{await request("/health");setConnection("success","API connection successful",apiBase);}
  catch(err){setConnection("error","API not reachable",err.message||"Start the FastAPI service and verify its URL.");}
}
$("#apiBaseInput").value=apiBase;
$("#saveApi").addEventListener("click",async()=>{const value=$("#apiBaseInput").value.trim().replace(/\/+$/,"");if(!/^https?:\/\//i.test(value)){toast("Enter a valid http:// or https:// URL.","error");return;}apiBase=value;localStorage.setItem(API_KEY,apiBase);await checkApi();});
$("#testApi").addEventListener("click",checkApi);
function init(){
  updateEngines();renderMethodFields();updateCompareCount();updateNasaAvailability();
  drawOverviewChart();renderCaseTable();drawCaseChart();renderHistory();checkApi();
}
init();
