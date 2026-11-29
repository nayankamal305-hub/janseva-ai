/* Seva Setu India - homepage logic: i18n, config, search, voice, modal, a11y. */
(function(){
"use strict";
var $=function(s,r){return (r||document).querySelector(s)}, $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var store={get:function(k){try{return localStorage.getItem(k)}catch(e){return null}},set:function(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
var LANGS=window.SEVA_LANGS||[], I18N=window.SEVA_I18N||{}, CATS=window.SEVA_CATS||[], POP=window.SEVA_POPULAR||[];
var lang=store.get("seva-lang")||"hi"; if(!I18N[lang])lang="hi";
var CFG={name:"Seva Setu India",wa:"917033167496"};
function t(k){return (I18N[lang]&&I18N[lang][k])||(I18N.en&&I18N.en[k])||k}
function applyI18n(){
 document.documentElement.lang=lang;
 $$("[data-i18n]").forEach(function(el){var v=t(el.getAttribute("data-i18n")); if(v)el.textContent=v});
 $$("[data-i18n-ph]").forEach(function(el){el.setAttribute("placeholder",t(el.getAttribute("data-i18n-ph")))});
 var ln=$("#langNote"); if(ln){ln.hidden=(lang==="en"||lang==="hi"?false:false); ln.hidden=false;}
 document.title=CFG.name;
 buildCards(); closeSuggest();
 renderSchCats(); renderSchemes(); renderJobsNote(); renderJobs(); buildStatePicker();
}
function setLang(l){lang=l;store.set("seva-lang",l);var s=$("#langSel");if(s)s.value=l;applyI18n();if(typeof renderTop==="function"&&typeof TOPSEQ!=="undefined")renderTop()}
/* language selector */
(function(){var s=$("#langSel");if(!s)return;LANGS.forEach(function(L){var o=document.createElement("option");o.value=L.c;o.textContent=L.n;s.appendChild(o)});s.value=lang;s.addEventListener("change",function(){setLang(s.value)})})();
/* config */
fetch("/api/config").then(function(r){return r.json()}).then(function(c){
 if(c){if(c.brand_name)CFG.name=c.brand_name; if(c.wa_number)CFG.wa=(""+c.wa_number).replace(/\D/g,"");}
 var bn=$("#brandName"); if(bn)bn.textContent=CFG.name;
 document.title=CFG.name; wireWa();
}).catch(function(){wireWa()});
function waUrl(msg){return "https://wa.me/"+CFG.wa+"?text="+encodeURIComponent(msg||t("waPrefill"))}
function wireWa(){var a=$("#waHero"); if(a)a.href=waUrl();}
/* cards */
function catCard(c,cls){
 var b=document.createElement("button");b.className=cls;b.type="button";
 b.setAttribute("aria-label",c.n[lang]||c.n.en);
 b.innerHTML='<span class="'+(cls==="popc"?"pi":"ci")+'" aria-hidden="true">'+c.ic+'</span><div class="'+(cls==="popc"?"pn":"cn")+'"></div>'+(cls==="catc"?'<div class="cb"></div>':"");
 b.querySelector(".pn,.cn").textContent=c.n[lang]||c.n.en;
 var cb=b.querySelector(".cb"); if(cb)cb.textContent=c.b[lang]||c.b.en;
 b.addEventListener("click",function(){openModal(c)});
 return b;
}
function buildCards(){
 var p=$("#pop"); if(p){p.innerHTML="";POP.forEach(function(id){var c=CATS.filter(function(x){return x.id===id})[0];if(c)p.appendChild(catCard(c,"popc"))})}
 var g=$("#catGrid"); if(g){g.innerHTML="";CATS.forEach(function(c){g.appendChild(catCard(c,"catc"))})}
}
/* modal */
var modal=$("#modal"),lastFocus=null;
function openModal(c){
 lastFocus=document.activeElement;
 $("#mIc").textContent=c.ic; $("#mTitle").textContent=c.n[lang]||c.n.en;
 $("#mBlurb").textContent=c.b[lang]||c.b.en;
 var on=c.on==="yes"?t("online.yes"):c.on==="no"?t("online.no"):t("online.varies");
 $("#mOn").textContent="● "+on;
 $("#mDocsH").textContent=""+t("sec.docs");
 var ul=$("#mDocs");ul.innerHTML="";(c.docs[lang]||c.docs.en).forEach(function(d){var li=document.createElement("li");li.textContent=d;ul.appendChild(li)});
 var ml=$("#mLinks");ml.innerHTML="";
 c.links.forEach(function(L){var a=document.createElement("a");a.className="btn btn-navy";a.href=L.u;a.target="_blank";a.rel="noopener";a.textContent=(L.l[lang]||L.l.en);ml.appendChild(a)});
 var wa=document.createElement("a");wa.className="btn btn-green";wa.href=waUrl(t("waPrefill")+(c.n[lang]||c.n.en));wa.target="_blank";wa.rel="noopener";wa.textContent=t("cat.assist");ml.appendChild(wa);
 if(c.complaint){var cp=document.createElement("a");cp.className="btn btn-saffron";cp.href="/app";cp.textContent=t("complaintsCta");ml.appendChild(cp)}
 $("#mVer").textContent=t("verifiedOn")+": "+c.verified;
 modal.hidden=false; $(".mx",modal).focus();
 document.body.style.overflow="hidden";
}
function closeModal(){modal.hidden=true;document.body.style.overflow="";if(lastFocus)lastFocus.focus()}
$$("[data-close]",modal).forEach(function(el){el.addEventListener("click",closeModal)});
document.addEventListener("keydown",function(e){if(e.key==="Escape"){if(!modal.hidden)closeModal();closeSuggest()}});
/* search */
var q=$("#q"),sres=$("#sres"),sel=-1;
function findCats(s){
 s=s.trim().toLowerCase(); if(s.length<2)return [];
 return CATS.filter(function(c){
  var hay=[c.id]; for(var k in c.n)hay.push(c.n[k]); hay.push(c.b.en,c.b.hi);
  return hay.join(" ").toLowerCase().indexOf(s)>-1;
 }).slice(0,7);
}
function closeSuggest(){if(sres){sres.hidden=true;sres.innerHTML="";sel=-1}}
function showSuggest(list){
 sres.innerHTML="";
 if(!list.length){var d=document.createElement("div");d.className="none";d.textContent=t("search.noResults");sres.appendChild(d);sres.hidden=false;return}
 list.forEach(function(c,i){
  var b=document.createElement("button");b.type="button";b.setAttribute("role","option");
  b.innerHTML='<span class="sic2" aria-hidden="true">'+c.ic+'</span><span></span>';
  b.querySelector("span:last-child").textContent=c.n[lang]||c.n.en;
  b.addEventListener("click",function(){openModal(c);closeSuggest()});
  sres.appendChild(b);
 });
 sres.hidden=false;
}
if(q){
 q.addEventListener("input",function(){var l=findCats(q.value); if(q.value.trim().length<2){closeSuggest()}else showSuggest(l)});
 $("#searchForm").addEventListener("submit",function(e){
  e.preventDefault();var l=findCats(q.value);
  if(l.length){openModal(l[0])}else{showSuggest([])}
 });
 document.addEventListener("click",function(e){if(!$("#searchForm").contains(e.target)&&!sres.contains(e.target))closeSuggest()});
}
/* voice search */
var mic=$("#micBtn");
if(mic){
 var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SR){mic.style.display="none"}
 else{
  mic.addEventListener("click",function(){
   var code=(LANGS.filter(function(L){return L.c===lang})[0]||{}).s||"hi-IN";
   var r=new SR();r.lang=code;r.interimResults=false;r.maxAlternatives=1;
   mic.classList.add("listening");
   r.onresult=function(ev){var txt=ev.results[0][0].transcript;q.value=txt;var l=findCats(txt);showSuggest(l);if(l.length===1)openModal(l[0])};
   r.onend=function(){mic.classList.remove("listening")};
   r.onerror=function(){mic.classList.remove("listening")};
   try{r.start()}catch(e){mic.classList.remove("listening")}
  });
 }
}
/* ---- state picker + schemes + jobs (v4.8) ---- */
var STATES=["Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal","Andaman and Nicobar Islands","Chandigarh","Dadra and Nagar Haveli and Daman and Diu","Delhi","Jammu and Kashmir","Ladakh","Lakshadweep","Puducherry"];
var POP_STATES=["Maharashtra","Uttar Pradesh","Bihar","Delhi","Karnataka","Tamil Nadu","West Bengal","Gujarat","Rajasthan","Madhya Pradesh"];
var STATE=store.get("seva-state")||"";
var SCHEMES=[],SCHCAT="",JOBS=[],JMETA=null;
function escH(s){return (""+(s==null?"":s)).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function buildStatePicker(){
 var s=$("#stateSel");if(!s)return;
 if(!s.options.length){
  var o=document.createElement("option");o.value="";o.textContent=t("st.all");s.appendChild(o);
  STATES.forEach(function(x){var o2=document.createElement("option");o2.value=x;o2.textContent=x;s.appendChild(o2)});
  s.addEventListener("change",function(){setState(s.value)});
 }
 s.value=STATE;
 var c=$("#stateChips");
 if(c){c.innerHTML="";POP_STATES.forEach(function(x){var b=document.createElement("button");b.type="button";b.className="chip"+(STATE===x?" on":"");b.textContent=x;b.addEventListener("click",function(){setState(STATE===x?"":x)});c.appendChild(b)})}
}
function setState(x){SCHFULL=0;STATE=x;renderTop();store.set("seva-state",x);var s=$("#stateSel");if(s)s.value=x;buildStatePicker();renderSchemes();renderJobs()}
function schName(s){var n=s.names||{};return n[lang]||n.en||s.name}
function renderSchCats(){
 var c=$("#schCats");if(!c)return;c.innerHTML="";
 function chip(v,label){var b=document.createElement("button");b.type="button";b.className="chip"+(SCHCAT===v?" on":"");b.textContent=label;b.addEventListener("click",function(){SCHCAT=v;SCHFULL=0;renderSchCats();renderSchemes()});c.appendChild(b)}
 chip("",t("sch.catAll"));
 var seen={};
 SCHEMES.forEach(function(s){if(s.category&&!seen[s.category]){seen[s.category]=1}});
 Object.keys(seen).sort().forEach(function(k){chip(k,t("schcat."+k))});
}
function schMatchQ(s,q){var hay=[s.name,s.benefit,s.category,s.state];var n=s.names||{};for(var k in n)hay.push(n[k]);return hay.join(" ").toLowerCase().indexOf(q)>-1}
function renderSchemes(){
 var g=$("#schGrid");if(!g)return;
 var sf=$("#schFor");
 if(sf){sf.textContent=STATE?t("sch.showingFor").replace("{s}",STATE):t("sch.pickState")}
 var qEl=$("#schQ"),q=(qEl&&qEl.value||"").trim().toLowerCase();
 var list=SCHEMES.filter(function(s){
  if(STATE&&s.state&&s.state!=="all"&&s.state!==STATE)return false;
  if(SCHCAT&&s.category!==SCHCAT)return false;
  if(q&&!schMatchQ(s,q))return false;
  return true;
 }).sort(function(a,b){return ((b.priority||0)-(a.priority||0))||(""+a.name).localeCompare(""+b.name)});
 g.innerHTML="";
 if(!list.length){var d=document.createElement("div");d.className="sm mut";d.textContent=t("sch.none");g.appendChild(d);return}
 var SHOWN=q||SCHCAT||SCHFULL?list.length:12;
 list.slice(0,SHOWN).forEach(function(s){
  var card=document.createElement("div");card.className="schc";
  var tag=(s.state&&s.state!=="all")?escH(s.state):escH(t("sch.central"));
  card.innerHTML='<div class="schc-top"><span class="badge-ct">'+tag+'</span>'+(s.category?'<span class="badge-st">'+escH(t("schcat."+s.category))+'</span>':"")+'</div><h3></h3><p class="jmeta ben"></p>';
  card.querySelector("h3").textContent=schName(s);
  card.querySelector(".ben").textContent=s.benefit||"";
  var row=document.createElement("div");row.className="cta-row";
  if(s.apply_mode!=="offline"&&s.link){var a=document.createElement("a");a.className="btn btn-navy";a.href=s.link;a.target="_blank";a.rel="noopener";a.textContent=t("sch.apply");row.appendChild(a)}
  var w=document.createElement("a");w.className="btn btn-green";w.href=waUrl(t("apply.msg").replace("{x}",schName(s)));w.target="_blank";w.rel="noopener";w.textContent=t("apply.wa");row.appendChild(w);
  card.appendChild(row);
  if(s.apply_mode==="offline"&&s.apply_process){var op=document.createElement("div");op.className="srcline";op.textContent=t("sch.offlineApply")+" "+s.apply_process;card.appendChild(op);}
  var src=document.createElement("div");src.className="srcline";src.textContent=(s.source||"")+(s.last_verified?" · "+t("verifiedOn")+" "+s.last_verified:"");
  card.appendChild(src);
  g.appendChild(card);
 });
 if(list.length>SHOWN){
  var more=document.createElement("button");more.type="button";more.className="btn btn-ghost";
  more.textContent=t("jobs.more")+" ("+(list.length-SHOWN)+")";
  more.addEventListener("click",function(){SCHFULL=1;renderSchemes()});
  g.appendChild(more);
 }
}
function renderJobsNote(){
 var n=$("#jobsNote");if(!n)return;
 if(!JMETA){n.textContent="";return}
 var d=JMETA.fetched_at?(""+JMETA.fetched_at).slice(0,10):"-";
 n.textContent=t("jobs.note").replace("{src}",JMETA.source).replace("{h}",JMETA.checked_every_hours).replace("{d}",d)+(JMETA.stale?" "+t("jobs.stale"):"");
}
var SCHFULL=0;
var JOBTAB="job",JOBEDU="",JOBSHOWN=24;
var EDU_LEVELS=["10th","12th","ITI","Diploma","Graduate","Postgraduate"];
function renderJobTabs(){
 var c=$("#jobTabs");if(!c)return;c.innerHTML="";
 [["job","jobs.tabJobs"],["result","jobs.tabResults"],["admit","jobs.tabAdmit"]].forEach(function(p){
  var b=document.createElement("button");b.type="button";b.className="chip"+(JOBTAB===p[0]?" on":"");b.textContent=t(p[1]);
  b.addEventListener("click",function(){JOBTAB=p[0];JOBSHOWN=24;renderJobTabs();renderJobs()});c.appendChild(b);
 });
 var e=$("#jobEdu");if(!e)return;e.innerHTML="";
 var all=document.createElement("button");all.type="button";all.className="chip"+(JOBEDU===""?" on":"");all.textContent=t("jobs.eduAll");
 all.addEventListener("click",function(){JOBEDU="";JOBSHOWN=24;renderJobTabs();renderJobs()});e.appendChild(all);
 EDU_LEVELS.forEach(function(lv){
  var b=document.createElement("button");b.type="button";b.className="chip"+(JOBEDU===lv?" on":"");b.textContent=lv;
  b.addEventListener("click",function(){JOBEDU=(JOBEDU===lv?"":lv);JOBSHOWN=24;renderJobTabs();renderJobs()});e.appendChild(b);
 });
}
function jobMatchesTab(j){
 if(JOBTAB==="result")return j.kind==="Result";
 if(JOBTAB==="admit")return j.kind==="Admit Card";
 return j.kind!=="Result"&&j.kind!=="Admit Card";
}
function jLv(j){return (j.levels||"")||(j.lvl_hint||"")}
function jHinted(j){return !j.levels&&!!j.lvl_hint}
function applyWa(title){var a=document.createElement("a");a.className="btn btn-green";a.href=waUrl(t("apply.msg").replace("{x}",title));a.target="_blank";a.rel="noopener";a.textContent=t("apply.wa");return a}
function jobOpen(j){
 lastFocus=document.activeElement;
 (function(){var m=$("#mIc");m.textContent="";m.appendChild(svgIcon(CATIC["Banking,Financial Services and Insurance"]))})();
 $("#mTitle").textContent=j.title;
 $("#mBlurb").textContent="";
 $("#mOn").textContent=[j.org,j.state||t("jobs.allIndia"),j.kind,(j.last_date?t("jobs.last")+j.last_date:"")].filter(Boolean).join(" · ");
 $("#mDocsH").textContent=""+t("jobs.detail");
 var ul=$("#mDocs");ul.innerHTML="";
 function li(h,txt){var e=document.createElement("li");var b=document.createElement("b");b.textContent=h;e.appendChild(b);var p=document.createElement("p");p.className="sm";p.textContent=txt;e.appendChild(p);ul.appendChild(e)}
 var lv=jLv(j);
 li(t("jobs.lvl"),lv?(lv.split(",").join(", ")+(jHinted(j)?" ("+t("jobs.lvlHint")+")":"")):t("jobs.lvlNone"));
 li(t("jobs.docs").replace(/:\s*$/,""),j.docs||t("jobs.docsSee").replace(/^[^:]*:\s*/,""));
 li(lang==="hi"?"स्रोत":"Source",(j.source||"")+(j.issued?" · "+t("jobs.posted")+j.issued:""));
 var ml=$("#mLinks");ml.innerHTML="";
 var a=document.createElement("a");a.className="btn btn-navy";a.href=j.link||(JMETA&&JMETA.source_url)||"#";a.target="_blank";a.rel="noopener";a.textContent=t("jobs.notice");ml.appendChild(a);
 ml.appendChild(applyWa(j.title));
 var n=document.createElement("p");n.className="xs mut";n.textContent=t("apply.note");ml.appendChild(n);
 $("#mVer").textContent=j.source||"";
 modal.hidden=false;$(".mx",modal).focus();document.body.style.overflow="hidden";
}
function renderJobs(){
 var g=$("#jobGrid");if(!g)return;g.innerHTML="";
 var list=JOBS.filter(function(j){
  if(STATE&&j.state&&j.state!==STATE)return false;
  if(!jobMatchesTab(j))return false;
  return true;
 });
 var rest=[];
 if(JOBEDU){
  rest=list.filter(function(j){return !jLv(j)});
  list=list.filter(function(j){return (","+jLv(j)+",").indexOf(","+JOBEDU+",")>-1});
 }
 if(!list.length&&!rest.length){var d=document.createElement("div");d.className="sm mut";d.textContent=t("jobs.empty");g.appendChild(d);var m0=$("#jobMore");if(m0)m0.hidden=true;return}
 var ordered=list.slice(0,JOBSHOWN);
 if(rest.length&&ordered.length<JOBSHOWN)ordered=ordered.concat(rest.slice(0,JOBSHOWN-ordered.length));
 var grp=false;
 ordered.forEach(function(j){
  if(JOBEDU&&!grp&&rest.indexOf(j)>-1){grp=true;var gh=document.createElement("div");gh.className="sm mut grph";gh.textContent=t("jobs.noLvlGroup")+" ("+rest.length+")";g.appendChild(gh)}
  var card=document.createElement("div");card.className="jobc";
  var st=j.state?escH(j.state):escH(t("jobs.allIndia"));
  var lv=jLv(j).split(",").filter(Boolean).map(function(x){return '<span class="badge-lv">'+(jHinted(j)?"~":"")+escH(x)+'</span>'}).join("");
  card.innerHTML='<div class="schc-top"><span class="badge-ct">'+st+'</span>'+(j.kind?'<span class="badge-st">'+escH(j.kind)+'</span>':"")+lv+'</div><h3></h3><div class="jmeta org"></div><p class="jmeta jsum"></p><div class="jmeta"><span class="jlast"></span>'+(j.issued?' · <span class="jiss"></span>':"")+'</div><div class="jdocs sm"></div>';
  card.querySelector("h3").textContent=j.title;
  card.querySelector(".org").textContent=j.org;
  card.querySelector(".jsum").textContent=j.summary||"";
  var jl=card.querySelector(".jlast");if(j.last_date){jl.textContent=t("jobs.last")+j.last_date}else if(j.kind==="Result"||j.kind==="Admit Card"){jl.remove()}else{jl.textContent=t("jobs.last")+"-"}
  var iss=card.querySelector(".jiss");if(iss)iss.textContent=t("jobs.posted")+j.issued;
  card.querySelector(".jdocs").textContent=j.docs?(t("jobs.docs")+" "+j.docs):t("jobs.docsSee");
  var row=document.createElement("div");row.className="cta-row";
  var a=document.createElement("a");a.className="btn btn-navy";a.href=j.link||(JMETA&&JMETA.source_url)||"#";a.target="_blank";a.rel="noopener";a.textContent=t("jobs.notice");row.appendChild(a);
  var dt=document.createElement("button");dt.type="button";dt.className="btn btn-ghost jdet";dt.textContent=t("jobs.detail");dt.addEventListener("click",function(){jobOpen(j)});row.insertBefore(dt,row.firstChild);
  row.appendChild(applyWa(j.title));
  card.appendChild(row);
  card.querySelector("h3").style.cursor="pointer";card.querySelector("h3").addEventListener("click",function(){jobOpen(j)});
  var src=document.createElement("div");src.className="srcline";src.textContent=j.source||"";
  card.appendChild(src);
  g.appendChild(card);
 });
 var mb=$("#jobMore");
 if(mb){mb.hidden=(list.length+rest.length)<=JOBSHOWN;mb.onclick=function(){JOBSHOWN+=24;renderJobs()}}
}
/* ---- important schemes for the chosen state (v5.8) ---- */
var CATIC={"Agriculture,Rural & Environment": "M12 21v-8M12 13c0-4 3-6 7-6 0 4-3 6-7 6zM12 15c0-3-2-5-6-5 0 3 2 5 6 5z", "Education & Learning": "M2 9l10-5 10 5-10 5zM6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5", "Health & Wellness": "M12 21s-8-5-8-11a4.5 4.5 0 0 1 8-2.5A4.5 4.5 0 0 1 20 10c0 6-8 11-8 11z", "Women and Child": "M12 3a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM9 21l3-10 3 10M8 21h8", "Housing & Shelter": "M3 11l9-8 9 8M5 10v10h14V10M10 20v-6h4v6", "Business & Entrepreneurship": "M3 8h18v12H3zM9 8V5h6v3M3 13h18", "Skills & Employment": "M14.7 6.3a4 4 0 0 0-5 5L3 18l3 3 6.7-6.7a4 4 0 0 0 5-5l-2.5 2.5-2.5-.5-.5-2.5z", "Social welfare & Empowerment": "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 20c0-3 3-5 6-5s6 2 6 5M17 11a2.5 2.5 0 1 0 0-5M21 19c0-2-1.5-3.5-4-4", "Banking,Financial Services and Insurance": "M3 10l9-6 9 6M5 10v8M9 10v8M15 10v8M19 10v8M3 21h18", "Sports & Culture": "M8 4h8v5a4 4 0 0 1-8 0zM8 6H4v1a4 4 0 0 0 4 4M16 6h4v1a4 4 0 0 1-4 4M12 13v4M8 21h8M12 17v4", "Science, IT & Communications": "M3 5h18v11H3zM8 21h8M12 16v5", "Transport & Infrastructure": "M5 4h14v13H5zM5 11h14M8 20v-3M16 20v-3", "Travel & Tourism": "M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11zM12 12a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", "Utility & Sanitation": "M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z", "Public Safety,Law & Justice": "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"};
var ICDEF="M6 3h9l4 4v14H6zM14 3v5h5M9 13h6M9 17h6";
function svgIcon(d){var n="http://www.w3.org/2000/svg",sv=document.createElementNS(n,"svg");sv.setAttribute("viewBox","0 0 24 24");sv.setAttribute("class","cic");sv.setAttribute("aria-hidden","true");var p=document.createElementNS(n,"path");p.setAttribute("d",d);sv.appendChild(p);return sv}
function topCard(sc){
 var card=document.createElement("div");card.className="schc msc tsc";
 var ic=(sc.cats&&sc.cats.length&&CATIC[sc.cats[0]])||ICDEF;
 var nm=(lang==="hi"&&sc.name_hi)?sc.name_hi:sc.name;
 var br=(lang==="hi"&&sc.brief_hi)?sc.brief_hi:(sc.brief||"");
 card.innerHTML='<div class="tsc-h"><span class="tsc-ic" aria-hidden="true"></span><h3></h3></div><p class="jmeta ben"></p><div class="cta-row"></div>';
 card.querySelector(".tsc-ic").appendChild(svgIcon(ic));
 card.querySelector("h3").textContent=(nm||"").trim();
 card.querySelector(".ben").textContent=br.slice(0,120);
 var row=card.querySelector(".cta-row");
 var b=document.createElement("button");b.type="button";b.className="btn btn-navy";b.textContent=t("ms.details");b.addEventListener("click",function(){msOpen(sc.slug)});row.appendChild(b);
 row.appendChild(applyWa((nm||"").trim()));
 return card;
}
var TOPSEQ=0;
function renderTop(){
 var sec=$("#topSchemes");if(!sec)return;
 var seq=++TOPSEQ,st=STATE;
 $("#tsTitle").textContent=STATE?t("ts.title").replace("{s}",STATE):"";
 $("#tsSub").textContent=STATE?"":t("ts.pick");
 var gs=$("#tsState"),gc=$("#tsCentral"),al=$("#tsAll");
 gs.innerHTML="";gc.innerHTML="";$("#tsCH").textContent="";al.hidden=true;
 var note=$("#tsNote");note.textContent=t("ts.load");note.onclick=null;note.classList.remove("tsfail");
 function fail(){
  if(seq!==TOPSEQ)return;
  gs.innerHTML="";gc.innerHTML="";
  note.textContent=t("ts.fail");note.classList.add("tsfail");note.setAttribute("role","button");note.tabIndex=0;
  note.onclick=function(){renderTop()};
 }
 function go(n){
  fetch("/api/seva/myscheme-top?n=6&state="+encodeURIComponent(st)).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(c){
   if(seq!==TOPSEQ||st!==STATE)return;
   if(!c||!c.ok)throw 0;
   gs.innerHTML="";gc.innerHTML="";note.classList.remove("tsfail");note.onclick=null;
   (c.state_items||[]).forEach(function(x){gs.appendChild(topCard(x))});
   (c.central_items||[]).slice(0,6).forEach(function(x){gc.appendChild(topCard(x))});
   $("#tsCH").textContent=(c.central_items||[]).length?t("ts.central"):"";
   var nt=t("ts.note");
   if(STATE&&c.state_total<=8)nt=t("ts.few").replace("{n}",c.state_total)+" "+nt;
   note.textContent=nt;
   al.hidden=!STATE||!c.state_total;al.textContent=t("ts.all").replace("{s}",STATE);
   al.onclick=function(){var e=$("#msBrowse");if(e)e.scrollIntoView({behavior:"smooth"})};
  }).catch(function(){
   if(seq!==TOPSEQ)return;
   if(n<3)setTimeout(function(){if(seq===TOPSEQ)go(n+1)},1500*n);else fail();
  });
 }
 go(1);
}
/* voice for the myScheme search */
(function(){var b=$("#msMic"),SR2=window.SpeechRecognition||window.webkitSpeechRecognition;if(!b)return;if(!SR2){b.style.display="none";return}
 b.addEventListener("click",function(){var code=(LANGS.filter(function(L){return L.c===lang})[0]||{}).s||"hi-IN";var r=new SR2();r.lang=code;r.interimResults=false;r.maxAlternatives=1;b.classList.add("listening");
  r.onresult=function(ev){var q2=$("#msQ");q2.value=ev.results[0][0].transcript;q2.dispatchEvent(new Event("input",{bubbles:true}))};
  r.onend=function(){b.classList.remove("listening")};r.onerror=function(){b.classList.remove("listening")};
  try{r.start()}catch(e){b.classList.remove("listening")}})})();
/* ---- myScheme full-depth browser (v5.6) ---- */
var MSQ="",MSOFF=0,MSTOT=0,MSITEMS=[];
function msRenderMeta(){
 var c=$("#msCount");if(c&&MSMETA)c.textContent=t("ms.count").replace("{n}",MSTOT).replace("{all}",MSMETA.count);
 var s=$("#msSrc");if(s&&MSMETA)s.textContent=t("ms.src")+" "+(MSMETA.fetched_at||"").slice(0,10);
}
function msRender(reset){
 var g=$("#msGrid");if(!g)return;
 if(reset){g.innerHTML=""}
 MSITEMS.forEach(function(s){
  if(g.querySelector('[data-slug="'+s.slug+'"]'))return;
  var card=document.createElement("div");card.className="schc msc";
  card.setAttribute("data-slug",s.slug);
  var nm=(lang==="hi"&&s.name_hi)?s.name_hi:s.name;
  var br=(lang==="hi"&&s.brief_hi)?s.brief_hi:(s.brief||"");
  var st=(s.state&&s.state.length&&s.state[0]!=="All")?escH(s.state.join(", ")):escH(t("jobs.allIndia"));
  card.innerHTML='<div class="schc-top"><span class="badge-ct">'+st+'</span>'+(s.level?'<span class="badge-st">'+escH(s.level)+'</span>':"")+'</div><h3></h3><p class="jmeta ben"></p>'+(s.ministry?'<div class="jmeta mut"></div>':"")+'<div class="cta-row"><button type="button" class="btn btn-navy msd"></button></div>';
  card.querySelector("h3").textContent=nm;
  card.querySelector(".ben").textContent=br.slice(0,160);
  if(s.ministry)card.querySelector(".mut").textContent=s.ministry;
  var b=card.querySelector(".msd");b.textContent=t("ms.details");
  b.addEventListener("click",function(){msOpen(s.slug)});var rw=b.parentNode;if(rw)rw.appendChild(applyWa(nm));
  g.appendChild(card);
 });
 var mb=$("#msMore");if(mb){mb.hidden=MSITEMS.length>=MSTOT;mb.onclick=function(){msFetch(false)}}
}
function msFetch(reset){
 if(reset){MSOFF=0;MSITEMS=[];var g=$("#msGrid");if(g)g.innerHTML=""}
 var u="/api/seva/myscheme?limit=20&offset="+MSOFF+"&q="+encodeURIComponent(MSQ);
 if(STATE)u+="&state="+encodeURIComponent(STATE);
 fetch(u).then(function(r){return r.json()}).then(function(c){
  if(!c||!c.ok)return;
  MSTOT=c.total;MSMETA=c.meta;MSOFF+=c.items.length;
  MSITEMS=MSITEMS.concat(c.items);
  msRenderMeta();msRender(false);
 }).catch(function(){});
}
function msMd(md){
 var d=document.createElement("div");d.className="msmd sm";
 (md||"").split("\n").forEach(function(line){
  line=line.trim();if(!line)return;
  var p=document.createElement("p");
  p.textContent=line.replace(/<[^>]*>/g," ").replace(/&nbsp;/g," ").replace(/&amp;/g,"&").replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&quot;/g,"\"").replace(/&#0?39;/g,"'").replace(/\s+/g," ").trim().replace(/^[-*#\d.\)\s]+/,"").replace(/\[([^\]]*)\]\([^)]*\)/g,"$1");
  if(p.textContent)d.appendChild(p);
 });
 return d;
}
var MSMETA=null;
function msOpen(slug){
 fetch("/api/seva/myscheme/"+encodeURIComponent(slug)).then(function(r){return r.json()}).then(function(c){
  if(!c||!c.ok||!c.scheme)return;
  var s=c.scheme;
  lastFocus=document.activeElement;
  (function(){var m=$("#mIc");m.textContent="";m.appendChild(svgIcon(CATIC["Banking,Financial Services and Insurance"]))})();
  $("#mTitle").textContent=(lang==="hi"&&s.name_hi)?s.name_hi:s.name;
  $("#mBlurb").textContent=(lang==="hi"&&s.brief_hi)?s.brief_hi:(s.brief||"");
  $("#mOn").textContent=(s.ministry||"")+(s.level?" · "+s.level:"")+(s.close?" · "+t("jobs.last")+s.close:"");
  $("#mDocsH").textContent=""+t("ms.details");
  var ul=$("#mDocs");ul.innerHTML="";
  [["ms.benefits",s.benefits],["ms.elig",s.elig],["ms.docs",s.docs]].forEach(function(p){
   if(!p[1])return;
   var li=document.createElement("li");var h=document.createElement("b");h.textContent=t(p[0]);li.appendChild(h);
   li.appendChild(msMd(p[1]));ul.appendChild(li);
  });
  (s.apps||[]).forEach(function(a){
   if(!a.md)return;
   var li=document.createElement("li");var h=document.createElement("b");h.textContent=t("ms.apply")+(a.mode?" ("+a.mode+")":"");li.appendChild(h);
   li.appendChild(msMd(a.md));
   if(a.url){var al=document.createElement("a");al.href=a.url;al.target="_blank";al.rel="noopener";al.textContent=a.url;al.className="sm";li.appendChild(al)}
   ul.appendChild(li);
  });
  if(!ul.children.length){var li=document.createElement("li");li.textContent=t("ms.seeOfficial");ul.appendChild(li)}
  var ml=$("#mLinks");ml.innerHTML="";
  var a=document.createElement("a");a.className="btn btn-navy";a.href=s.url;a.target="_blank";a.rel="noopener";a.textContent=t("ms.official");ml.appendChild(a);
  ml.appendChild(applyWa(s.name));
  (s.refs||[]).slice(0,3).forEach(function(r2){if(!r2.u)return;var x=document.createElement("a");x.className="btn btn-ghost";x.href=r2.u;x.target="_blank";x.rel="noopener";x.textContent=(r2.t||r2.u).slice(0,40);ml.appendChild(x)});
  $("#mVer").textContent=t("ms.src");
  modal.hidden=false;$(".mx",modal).focus();document.body.style.overflow="hidden";
 }).catch(function(){});
}
var msQEl=$("#msQ"),msT=null;
if(msQEl){msQEl.addEventListener("input",function(){clearTimeout(msT);msT=setTimeout(function(){MSQ=msQEl.value.trim();msFetch(true)},350)})}
msFetch(true);
fetch("/api/seva/catalog").then(function(r){return r.json()}).then(function(c){SCHEMES=(c&&c.schemes)||[];renderSchCats();renderSchemes()}).catch(function(){});
fetch("/api/seva/jobs?limit=300").then(function(r){return r.json()}).then(function(c){JOBS=(c&&c.items)||[];JMETA=(c&&c.meta)||null;renderJobsNote();renderJobTabs();renderJobs()}).catch(function(){JOBS=[];JMETA=null;var n=$("#jobsNote");if(n)n.textContent=t("jobs.stale");renderJobTabs();renderJobs()});
var schQEl=$("#schQ");if(schQEl)schQEl.addEventListener("input",renderSchemes);
/* setState must also refresh the myScheme browser */
var _setState0=setState;
setState=function(x){_setState0(x);msFetch(true)};
buildStatePicker();renderTop();
/* a11y toggles */
function bindToggle(id,key,cls,def){
 var b=$(id);if(!b)return;
 var on=store.get(key); if(on===null)on=def?"1":"0";
 function ap(){document.documentElement.classList.toggle(cls,on==="1");b.setAttribute("aria-pressed",on==="1"?"true":"false")}
 b.addEventListener("click",function(){on=on==="1"?"0":"1";store.set(key,on);ap()});ap();
}
bindToggle("#tFont","seva-bigtext","bigtext",false);
bindToggle("#tContrast","seva-contrast","hc",false);
(function(){var def=window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;bindToggle("#tMotion","seva-motion","lomotion",def)})();
(function(){var def=window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches;var b=$("#tDark");bindToggle("#tDark","seva-dark","dark",def);if(b)b.textContent=document.documentElement.classList.contains("dark")?"☀":"☾";if(b)b.addEventListener("click",function(){b.textContent=document.documentElement.classList.contains("dark")?"☀":"☾"})})();
/* header shadow */
var sh=$("#sh");
window.addEventListener("scroll",function(){if(sh)sh.classList.toggle("scrolled",window.scrollY>8)},{passive:true});
/* reveal on scroll */
if("IntersectionObserver" in window && !document.documentElement.classList.contains("lomotion")){
 var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}})},{threshold:0,rootMargin:"0px 0px -40px 0px"});
 $$(".reveal").forEach(function(el){io.observe(el)});
}else{$$(".reveal").forEach(function(el){el.classList.add("in")})}
/* service worker: register, force an update check, and reload once when a new worker
   takes control so a returning user never runs mixed old/new assets. */
if("serviceWorker" in navigator){
 var _sw=navigator.serviceWorker, _reloaded=false;
 if(_sw.addEventListener)_sw.addEventListener("controllerchange",function(){if(_reloaded)return;_reloaded=true;location.reload()});
 _sw.register("/sw.js").then(function(reg){reg.update();setInterval(function(){reg.update()},30*60*1000)}).catch(function(){});
}
applyI18n();
})();
