/* Seva Setu India - citizen dashboard (Phase 3). Shares the session token (LS key "jt") with the complaint app. */
(function(){
"use strict";
const LS=(()=>{try{const s=window['local'+'Storage'];s.setItem('_t','1');s.removeItem('_t');return s}catch(e){const m={};return{getItem:k=>m[k]??null,setItem:(k,v)=>{m[k]=v},removeItem:k=>{delete m[k]}}}})();
const $=id=>document.getElementById(id);
let T=LS.getItem('jt')||'', LANG=LS.getItem('sdlang')||'hi', CATALOG=null, APPS=[], PROFILE={}, DOCS=[], DOCKINDS=[], NOTIFS=[], CONS=[];

const I18N={
hi:{"nav.home":"होम","nav.complaints":"शिकायतें","nav.help":"मदद","logout":"लॉग आउट",
"login.title":"लॉगिन / साइन अप","login.help":"मोबाइल नंबर या ईमेल डालें। हम एक बार का कोड (OTP) भेजते हैं।","login.id":"मोबाइल नंबर या ईमेल","login.code":"OTP कोड","login.name":"आपका नाम (पहली बार)","login.send":"OTP भेजें","login.verify":"OTP से लॉगिन",
"tab.over":"सारांश","tab.apps":"आवेदन","tab.docs":"दस्तावेज़","tab.schemes":"योजना खोजें","tab.prof":"प्रोफ़ाइल",
"over.next":"आप क्या करना चाहेंगे?","over.newApp":"नया आवेदन शुरू करें","over.findScheme":"मेरे लिए योजनाएं खोजें","over.complaint":"शिकायत दर्ज करें","over.recent":"हाल के आवेदन",
"apps.title":"आपके आवेदन","apps.new":"+ नया","sch.title":"योजना खोजें","sch.help":"3 सवालों के जवाब दें - हम verified list से केंद्रीय योजनाएं मिलाते हैं। आवेदन से पहले official portal पर जरूर confirm करें।","sch.age":"आपकी उम्र","sch.occ":"काम","sch.any":"कोई भी","sch.farmer":"किसान","sch.student":"छात्र/छात्रा","sch.selfemp":"स्वरोज़गार","sch.unemp":"काम की तलाश","sch.senior":"वरिष्ठ नागरिक","sch.state":"राज्य / केंद्र शासित प्रदेश","sch.find":"योजनाएं खोजें",
"prof.title":"आपकी प्रोफ़ाइल","prof.lang":"पसंदीदा भाषा","prof.state":"राज्य / केंद्र शासित प्रदेश","prof.district":"ज़िला","prof.block":"ब्लॉक / तहसील","prof.pin":"पिन कोड","prof.age":"उम्र समूह","prof.occ":"काम","prof.salaried":"नौकरीपेशा","prof.other":"अन्य","prof.save":"प्रोफ़ाइल सेव करें","prof.consents":"आपकी सहमतियां","prof.revoke":"वापस लें","over.notifs":"सूचनाएं","notif.allow":"अनुमति दें","notif.deny":"मना करें","notif.none":"कोई सूचना नहीं।","cons.none":"अभी कोई सहमति नहीं।",
"new.title":"नया आवेदन","new.help":"सेवा चुनें। आपका अनुरोध पहले Seva Setu में सेव होता है - आपकी मंज़ूरी के बिना कुछ भी किसी सरकारी portal पर नहीं जाता।","new.desc":"छोटा विवरण (optional)","new.create":"अनुरोध सेव करें",
"docs.title":"आपके दस्तावेज़","docs.help":"दस्तावेज़ आपके Seva Setu vault में private रहते हैं। केवल आप ही खोल सकते हैं - operator किसी application पर आपकी सहमति के बाद ही देख सकता है।","docs.kind":"दस्तावेज़ प्रकार","docs.pick":"फ़ाइल चुनें (JPG, PNG या PDF, अधिकतम 5 MB)","docs.upload":"दस्तावेज़ अपलोड करें","docs.open":"खोलें","docs.del":"हटाएं","docs.attach":"Application से जोड़ें","docs.none":"अभी कोई दस्तावेज़ नहीं।",
"foot.privacy":"Privacy","foot.contact":"Contact","foot.disclaimer":"Disclaimer"},
en:{"nav.home":"Home","nav.complaints":"Complaints","nav.help":"Help","logout":"Logout",
"login.title":"Login / Sign up","login.help":"Enter your mobile number or email. We send a one-time code (OTP) to verify it is you.","login.id":"Mobile number or email","login.code":"OTP code","login.name":"Your name (first time)","login.send":"Send OTP","login.verify":"Verify & login",
"tab.over":"Overview","tab.apps":"Applications","tab.docs":"Documents","tab.schemes":"Scheme finder","tab.prof":"Profile",
"over.next":"What would you like to do?","over.newApp":"Start a new application","over.findScheme":"Find schemes for me","over.complaint":"File a complaint","over.recent":"Recent applications",
"apps.title":"Your applications","apps.new":"+ New","sch.title":"Scheme finder","sch.help":"Answer 3 questions - we match you with central schemes from our verified list. Always confirm on the official portal before applying.","sch.age":"Your age","sch.occ":"Occupation","sch.any":"Any","sch.farmer":"Farmer","sch.student":"Student","sch.selfemp":"Self-employed","sch.unemp":"Looking for work","sch.senior":"Senior citizen","sch.state":"State / UT","sch.find":"Find schemes",
"prof.title":"Your profile","prof.lang":"Preferred language","prof.state":"State / UT","prof.district":"District","prof.block":"Block / Tehsil","prof.pin":"PIN code","prof.age":"Age group","prof.occ":"Occupation","prof.salaried":"Salaried","prof.other":"Other","prof.save":"Save profile","prof.consents":"Your consents","prof.revoke":"Revoke","over.notifs":"Notifications","notif.allow":"Allow","notif.deny":"Deny","notif.none":"No notifications.","cons.none":"No consents yet.",
"new.title":"New application","new.help":"Pick a service. We save your request in Seva Setu first - nothing goes to any government portal until you approve it.","new.desc":"Short description (optional)","new.create":"Save request",
"docs.title":"Your documents","docs.help":"Documents stay private in your Seva Setu vault. Only you can open them - operators see one only after you give consent for that application.","docs.kind":"Document type","docs.pick":"Pick a file (JPG, PNG or PDF, max 5 MB)","docs.upload":"Upload document","docs.open":"Open","docs.del":"Delete","docs.attach":"Attach to application","docs.none":"No documents yet.",
"foot.privacy":"Privacy","foot.contact":"Contact","foot.disclaimer":"Disclaimer"}};
const t=k=>(I18N[LANG]&&I18N[LANG][k])||I18N.en[k]||k;
function applyI18n(){document.querySelectorAll('[data-t]').forEach(e=>{e.textContent=t(e.getAttribute('data-t'))});document.documentElement.lang=LANG;$('langT').textContent=LANG=='hi'?'EN':'हिं';}

/* Status labels: honest vocabulary. Pre-official = Seva Setu record only. Official only with verified ack (server enforces). */
const STATUSES=["request_received","documents_pending","documents_received","under_verification","form_preparation","awaiting_citizen_approval","ready_for_submission","submitted_to_portal","government_processing","additional_info_required","approved","rejected","completed"];
const OFFICIAL=new Set(["submitted_to_portal","government_processing","approved","rejected","completed"]);
const SLBL={
request_received:{en:"Request received",hi:"अनुरोध मिल गया"},
documents_pending:{en:"Documents pending",hi:"दस्तावेज़ बाकी"},
documents_received:{en:"Documents received",hi:"दस्तावेज़ मिल गए"},
under_verification:{en:"Under verification",hi:"जांच जारी"},
form_preparation:{en:"Form being prepared",hi:"फ़ॉर्म तैयार हो रहा"},
awaiting_citizen_approval:{en:"Waiting for your approval",hi:"आपकी मंज़ूरी बाकी"},
ready_for_submission:{en:"Ready for submission",hi:"जमा करने के लिए तैयार"},
submitted_to_portal:{en:"Submitted to official portal",hi:"Official portal पर जमा"},
government_processing:{en:"Government processing",hi:"सरकारी प्रक्रिया जारी"},
additional_info_required:{en:"More info needed",hi:"और जानकारी चाहिए"},
approved:{en:"Approved",hi:"स्वीकृत"},
rejected:{en:"Rejected",hi:"अस्वीकृत"},
completed:{en:"Completed",hi:"पूर्ण"}};
function slbl(s){const l=SLBL[s];return l?(LANG=='hi'?l.hi:l.en):s;}
function sbadge(s){
 if(s=='approved'||s=='completed')return'<span class="badge b-ok">'+slbl(s)+'</span>';
 if(s=='rejected')return'<span class="badge b-rej">'+slbl(s)+'</span>';
 if(OFFICIAL.has(s))return'<span class="badge b-off">'+slbl(s)+'</span>';
 if(s=='awaiting_citizen_approval'||s=='documents_pending'||s=='additional_info_required')return'<span class="badge b-warn">'+slbl(s)+'</span>';
 return'<span class="badge b-ssi">'+slbl(s)+'</span>';}
function honestNote(a){
 if(OFFICIAL.has(a.status))return LANG=='hi'?'Official: portal "'+a.status.replace(/_/g,'')+'" verified acknowledgement के साथ दर्ज।':'Official status, backed by a verified acknowledgement record.';
 return LANG=='hi'?'Seva Setu रिकॉर्ड - अभी किसी सरकारी portal पर भेजा नहीं गया।':'Saved in Seva Setu - not yet sent to any government portal.';}

async function api(m,p,b){const h={'Content-Type':'application/json'};if(T)h.Authorization='Bearer '+T;
 const r=await fetch(p,{method:m,headers:h,body:b?JSON.stringify(b):undefined});
 let d=null;try{d=await r.json()}catch(e){}
 if(r.status==401){throw{auth:true}}
 if(!r.ok)throw Object.assign(new Error('api'),d||{});
 return d;}

/* ---------- login ---------- */
function showLogin(){if(typeof setLMode==='function')setLMode(typeof LMODE!=='undefined'?LMODE:'login');$('loginView').classList.remove('hide');$('dashView').classList.add('hide');$('logoutB').classList.add('hide');}
async function boot(){
 applyI18n();fillStates();
 if(!T){showLogin();return}
 try{
  PROFILE=await api('GET','/api/seva/profile');
  await loadCatalog();await loadApps();await loadDocs();await loadNotifs();await loadConsents();showDash();
 }catch(e){if(e&&e.auth){T='';LS.removeItem('jt');showLogin()}else{showLogin()}}
}
function showDash(){if(PROFILE&&PROFILE.basic_complete===false)setTimeout(openBasic,400);$('loginView').classList.add('hide');$('dashView').classList.remove('hide');$('logoutB').classList.remove('hide');renderAll();}

const HI=()=>LANG=='hi';
var LMODE='login';
function setLMode(m){LMODE=m;
 $('lmLogin').classList.toggle('on',m=='login');$('lmSignup').classList.toggle('on',m!='login');
 $('lmLogin').textContent=HI()?'लॉगिन':'Login';$('lmSignup').textContent=HI()?'नया खाता / पासवर्ड भूले':'New account / forgot password';
 $('lidL').textContent=m=='login'?(HI()?'ईमेल या मोबाइल नंबर':'Email or mobile number'):(HI()?'ईमेल (कोड ईमेल पर आएगा)':'Email (the code is sent to your email)');
 $('lpwL').textContent=m=='login'?(HI()?'पासवर्ड':'Password'):(HI()?'नया पासवर्ड (कम से कम 8 अक्षर)':'New password (at least 8 characters)');
 $('lpw').autocomplete=m=='login'?'current-password':'new-password';
 $('lhelp').textContent=m=='login'?(HI()?'अपने ईमेल/नंबर और पासवर्ड से लॉगिन करें।':'Login with your email or number and password.'):(HI()?'पहली बार या पासवर्ड भूलने पर: ईमेल पर कोड भेजें, फिर नया पासवर्ड रखें। SMS कोड अभी उपलब्ध नहीं है।':'First time or forgot password: get a code by email, then set a password. SMS codes are not available yet.');
 $('doLogin').classList.toggle('hide',m!='login');
 $('sendOtp').classList.toggle('hide',m=='login');
 $('verifyOtp').classList.add('hide');$('otpRow').classList.add('hide');$('nameRow').classList.add('hide');
 $('doLogin').textContent=HI()?'लॉगिन':'Login';$('sendOtp').textContent=HI()?'ईमेल पर कोड भेजें':'Send code to email';$('verifyOtp').textContent=HI()?'पासवर्ड सेव करें और लॉगिन':'Save password & login';
 $('lmsg').textContent='';$('lmsg').classList.remove('err');
}
$('lmLogin').onclick=()=>setLMode('login');$('lmSignup').onclick=()=>setLMode('signup');
const lerr=(m,e)=>{$('lmsg').textContent=m;$('lmsg').classList.toggle('err',!!e)};
$('doLogin').onclick=async()=>{
 const id=$('lid').value.trim(),pw=$('lpw').value;
 if(!id||!pw){lerr(HI()?'ईमेल/नंबर और पासवर्ड डालें':'Enter your email/number and password',1);return}
 lerr(HI()?'लॉगिन हो रहा है...':'Logging in...');
 try{const r=await api('POST','/api/auth/login',{email:id,password:pw});
  if(r&&r.token){T=r.token;LS.setItem('jt',T);boot()}else lerr(HI()?'लॉगिन नहीं हुआ':'Login failed',1)
 }catch(e){lerr((e&&e.error)||(e&&e.auth?(HI()?'ईमेल/नंबर या पासवर्ड गलत है':'Wrong email/number or password'):(HI()?'लॉगिन नहीं हुआ':'Login failed')),1)}};
$('sendOtp').onclick=async()=>{
 const id=$('lid').value.trim();
 if(!id){lerr(HI()?'ईमेल डालें':'Enter your email',1);return}
 if(id.indexOf('@')<0){lerr(HI()?'SMS कोड अभी उपलब्ध नहीं है। ईमेल से खाता बनाएं।':'SMS codes are not available yet. Create the account with your email.',1);return}
 lerr(HI()?'कोड भेजा जा रहा है...':'Sending code...');
 try{const r=await api('POST','/api/otp/request',{email:id});
  $('otpRow').classList.remove('hide');$('nameRow').classList.remove('hide');$('verifyOtp').classList.remove('hide');
  lerr(r.sent?(HI()?'कोड ईमेल पर भेज दिया गया (spam भी देखें)':'Code sent to your email (check spam too)'):(r.note||(HI()?'ईमेल भेजना अभी चालू नहीं है':'Email sending is not working right now')),!r.sent);
  if(r.dev_code)$('lmsg').textContent+=' [dev code: '+r.dev_code+']';
 }catch(e){lerr((e&&e.error)||'Failed',1)}};
$('verifyOtp').onclick=async()=>{
 try{const r=await api('POST','/api/auth/signup',{email:$('lid').value.trim(),code:$('lcode').value.trim(),password:$('lpw').value,name:$('lname').value.trim()});
  if(r&&r.token){T=r.token;LS.setItem('jt',T);boot()}
  else lerr(HI()?'गलत या expire हुआ कोड':'Wrong or expired code',1)
 }catch(e){lerr((e&&e.error)||'Failed',1)}};
$('logoutB').onclick=()=>{T='';LS.removeItem('jt');location.href='/'};
$('langT').onclick=()=>{LANG=LANG=='hi'?'en':'hi';LS.setItem('sdlang',LANG);applyI18n();setLMode(LMODE);renderAll()};

/* ---------- tabs ---------- */
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on',x==b));
 document.querySelectorAll('.tpane').forEach(p=>p.classList.add('hide'));
 $('tab-'+b.getAttribute('data-tab')).classList.remove('hide');
});

/* ---------- data ---------- */
async function loadCatalog(){if(!CATALOG)CATALOG=await api('GET','/api/seva/catalog');}
async function loadApps(){APPS=(await api('GET','/api/seva/applications')).items||[];}
async function loadDocs(){const r=await api('GET','/api/seva/documents');DOCS=r.items||[];DOCKINDS=r.kinds||[];
 const sel=$('docKind');sel.innerHTML=DOCKINDS.map(k=>'<option value="'+k+'">'+k.replace(/_/g,' ')+'</option>').join('');}
async function loadNotifs(){NOTIFS=(await api('GET','/api/seva/notifications')).items||[];}
async function loadConsents(){CONS=(await api('GET','/api/seva/consents')).items||[];}
function fillStates(){
 const states=["Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal","Andaman and Nicobar Islands","Chandigarh","Dadra and Nagar Haveli and Daman and Diu","Delhi","Jammu and Kashmir","Ladakh","Lakshadweep","Puducherry"];
 ['qState','pState','bState'].forEach(id=>{const s=$(id);if(!s.options.length||s.options.length<2)s.innerHTML='<option value="">--</option>'+states.map(x=>'<option>'+x+'</option>').join('')});
}

/* ---------- render ---------- */
function catName(id){const c=(CATALOG.categories||[]).find(c=>c.slug==id||c.id==id);if(!c)return id;const n=c.names||{};return n[LANG]||n.en||n.hi||id;}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function renderAll(){renderOver();renderApps();renderSchemes();renderProf();renderDocs();renderNotifs();renderConsents();}

function appRefById(id){const a=APPS.find(x=>x.id==id);return a?a.ref_no:null;}
function activeConsentFor(appId){return CONS.find(c=>c.application_id==appId&&c.scope=='operator_document_access'&&c.granted&&!c.revoked_at);}
function renderNotifs(){
 const el=$('notifList');
 if(!NOTIFS.length){el.innerHTML='<div class="empty">'+t('notif.none')+'</div>';return}
 el.innerHTML=NOTIFS.slice(0,10).map(n=>{
  let body=esc(n.body||''),btns='';
  if(n.kind=='consent_request'){
   const ref=appRefById(n.application_id);
   body=(LANG=='hi'?'Operator ने application <b>'+esc(ref||'')+'</b> के दस्तावेज़ देखने की अनुमति मांगी है। आपकी सहमति के बिना कोई document नहीं खुलेगा।':'The operator asks your consent to view documents on application <b>'+esc(ref||'')+'</b>. No document opens without your yes.');
   if(ref&&!activeConsentFor(n.application_id))
    btns='<div style="display:flex;gap:8px;margin-top:8px"><button class="btn btn-saffron" data-allow="'+esc(ref)+'">'+t('notif.allow')+'</button><button class="btn btn-ghost" data-deny="'+esc(ref)+'">'+t('notif.deny')+'</button></div>';
   else if(ref)btns='<div class="honest">'+(LANG=='hi'?'आपने अनुमति दे दी है।':'You have allowed this.')+'</div>';
  }
  return '<div class="appitem" style="cursor:default"><div class="dt">'+esc(n.ts||'')+'</div><div style="font-size:14px;margin-top:4px">'+body+'</div>'+btns+'</div>';
 }).join('');
 el.querySelectorAll('[data-allow]').forEach(b=>b.onclick=()=>answerConsent(b.getAttribute('data-allow'),true));
 el.querySelectorAll('[data-deny]').forEach(b=>b.onclick=()=>answerConsent(b.getAttribute('data-deny'),false));
}
async function answerConsent(ref,granted){
 try{await api('POST','/api/seva/consents',{scope:'operator_document_access',granted:granted,application_ref:ref});
  await loadConsents();renderNotifs();renderConsents()}catch(e){}
}
function renderConsents(){
 const el=$('consList');
 if(!CONS.length){el.innerHTML='<div class="empty">'+t('cons.none')+'</div>';return}
 el.innerHTML=CONS.slice(0,10).map(c=>{
  const st=c.revoked_at?'<span class="badge b-rej">'+(LANG=='hi'?'वापस':'revoked')+'</span>':c.granted?'<span class="badge b-ok">'+(LANG=='hi'?'दी गई':'granted')+'</span>':'<span class="badge b-warn">'+(LANG=='hi'?'मना':'denied')+'</span>';
  const rb=(c.granted&&!c.revoked_at)?' <button class="btn btn-ghost" data-rev="'+c.id+'">'+t('prof.revoke')+'</button>':'';
  return '<div class="appitem" style="cursor:default"><div class="top"><div><div class="ttl" style="font-size:14px">'+esc(c.scope.replace(/_/g,' '))+'</div><div class="dt">'+esc(c.ts||'')+'</div></div><div>'+st+rb+'</div></div></div>';
 }).join('');
 el.querySelectorAll('[data-rev]').forEach(b=>b.onclick=async()=>{try{await api('POST','/api/seva/consents/'+b.getAttribute('data-rev')+'/revoke',{});await loadConsents();renderNotifs();renderConsents()}catch(e){}});
}

function renderDocs(){
 $('docList').innerHTML=DOCS.length?DOCS.map(d=>
  '<div class="appitem"><div class="top"><div><div class="ttl">'+esc(d.filename)+'</div>'+
  '<div class="ref">'+esc(d.kind.replace(/_/g,' '))+' · '+(d.size>1048576?(d.size/1048576).toFixed(1)+' MB':d.size>1024?Math.round(d.size/1024)+' KB':d.size+' B')+'</div></div>'+
  '<span class="badge b-ssi">'+esc(d.mime=='application/pdf'?'PDF':'IMG')+'</span></div>'+
  '<div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap">'+
  '<button class="btn btn-navy" data-open="'+d.id+'">'+t('docs.open')+'</button>'+
  '<button class="btn btn-ghost" data-del="'+d.id+'">'+t('docs.del')+'</button></div></div>').join('')
  :'<div class="empty">'+t('docs.none')+'</div>';
 $('docList').querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>openDoc(b.getAttribute('data-open')));
 $('docList').querySelectorAll('[data-del]').forEach(b=>b.onclick=()=>delDoc(b.getAttribute('data-del')));
}
async function openDoc(id){
 try{const r=await fetch('/api/seva/documents/'+id+'/file',{headers:{Authorization:'Bearer '+T}});
  if(!r.ok)return;const b=await r.blob();window.open(URL.createObjectURL(b),'_blank')}catch(e){}
}
async function delDoc(id){
 try{await api('POST','/api/seva/documents/'+id+'/delete',{});await loadDocs();renderDocs()}catch(e){}
}
$('docUp').onclick=async()=>{
 const f=$('docFile').files[0],m=$('dmsg');m.classList.remove('err');
 if(!f){m.textContent=LANG=='hi'?'पहले फ़ाइल चुनें':'Pick a file first';m.classList.add('err');return}
 try{const r=await fetch('/api/seva/documents',{method:'POST',headers:{Authorization:'Bearer '+T,'X-Doc-Name':f.name,'X-Doc-Label':$('docKind').value},body:f});
  const d=await r.json();
  if(d.ok){m.textContent=d.note||'OK';$('docFile').value='';await loadDocs();renderDocs()}
  else{m.textContent=d.error||'Failed';m.classList.add('err')}
 }catch(e){m.textContent='Failed';m.classList.add('err')}};

function renderOver(){
 $('hello').textContent=(LANG=='hi'?'नमस्ते':'Namaste')+(PROFILE&&PROFILE.district?', '+PROFILE.district:'')+'!';
 const off=APPS.filter(a=>OFFICIAL.has(a.status)).length,prog=APPS.length-off;
 $('stats').innerHTML=
  '<div class="stat"><b>'+APPS.length+'</b><span>'+(LANG=='hi'?'कुल आवेदन':'Total applications')+'</span></div>'+
  '<div class="stat"><b>'+prog+'</b><span>'+(LANG=='hi'?'Seva Setu में':'In Seva Setu')+'</span></div>'+
  '<div class="stat"><b>'+off+'</b><span>'+(LANG=='hi'?'Official (verified)':'Official (verified)')+'</span></div>';
 $('recentList').innerHTML=APPS.length?APPS.slice(0,3).map(appRow).join(''):'<div class="empty">'+(LANG=='hi'?'अभी कोई आवेदन नहीं। "नया आवेदन" से शुरू करें।':'No applications yet. Start with "New application".')+'</div>';
 bindRows($('recentList'));
}
function appRow(a){
 return '<div class="appitem" data-ref="'+esc(a.ref_no)+'"><div class="top"><div><div class="ttl">'+esc(a.title||catName(a.category_id))+'</div>'+
 '<div class="ref">'+esc(a.ref_no)+' · '+esc(catName(a.category_id))+'</div></div>'+sbadge(a.status)+'</div>'+
 '<div class="honest">'+honestNote(a)+'</div></div>';
}
function renderApps(){
 $('appDetail').classList.add('hide');$('appList').classList.remove('hide');
 $('appList').innerHTML=APPS.length?APPS.map(appRow).join(''):'<div class="empty">'+(LANG=='hi'?'अभी कोई आवेदन नहीं।':'No applications yet.')+'</div>';
 bindRows($('appList'));
}
function bindRows(root){root.querySelectorAll('.appitem').forEach(el=>el.onclick=()=>openApp(el.getAttribute('data-ref')));}
async function openApp(ref){
 let a;try{a=await api('GET','/api/seva/applications/'+encodeURIComponent(ref))}catch(e){return}
 $('appList').classList.add('hide');const d=$('appDetail');d.classList.remove('hide');
 const evs=(a.history||[]).map(h=>({ts:h.ts||'',k:'s',h:h})).concat((a.messages||[]).map(m=>({ts:m.ts||'',k:'m',m:m}))).sort((x,y)=>x.ts<y.ts?-1:x.ts>y.ts?1:0);
 const hist=evs.map(e=>e.k=='m'?'<div class="ev msgev"><div class="st">&#9993; '+(LANG=='hi'?'सहायक का संदेश':'Message from your helper')+'</div><div class="msgb">'+esc(e.m.body)+'</div><div class="ts">'+esc(e.m.sender_name||'')+' · '+esc(e.ts)+'</div></div>':'<div class="ev"><div class="st">'+slbl(e.h.status)+'</div><div class="ts">'+esc(e.ts)+(e.h.note?' · '+esc(e.h.note):'')+'</div></div>').join('');
 const subs=(a.submissions||[]).map(s=>'<div class="subnote'+(s.verified?'':' unv')+'">'+
  (s.verified?(LANG=='hi'?'✓ Verified submission':'✓ Verified submission'):(LANG=='hi'?'Unverified (manual note)':'Unverified (manual note)'))+
  ' · '+esc(s.portal||'')+(s.ack_no?' · Ack: '+esc(s.ack_no):'')+(s.ts?' · '+esc(s.ts):'')+'</div>').join('');
 const adocs=(a.documents||[]).map(x=>'<div class="docchip">'+esc(x.label||'')+' <span class="mut">('+esc(x.status||'')+')</span></div>').join('');
 const vaultOpts=DOCS.map(x=>'<option value="'+x.id+'">'+esc(x.filename)+'</option>').join('');
 d.innerHTML='<button class="btn btn-ghost" id="backL">&larr; '+(LANG=='hi'?'सूची':'Back')+'</button>'+
  '<div class="card"><h3>'+esc(a.title||catName(a.category_id))+'</h3>'+
  '<div class="honest" style="margin:6px 0">'+(a.handled_by?(LANG=='hi'?'सहायक: ':'Being handled by: ')+'<b>'+esc(a.handled_by)+'</b>'+(a.handled_by_wa?' · <a href="https://wa.me/'+esc(a.handled_by_wa)+'?text='+encodeURIComponent((LANG=='hi'?'नमस्ते, आवेदन ':'Hello, about application ')+a.ref_no)+'" target="_blank" rel="noopener">WhatsApp +'+esc(a.handled_by_wa)+'</a>':''):(LANG=='hi'?'अभी कोई सहायक नहीं चुना गया':'Not picked up by a helper yet'))+'</div>'+
  '<div class="ref" style="font-family:ui-monospace,monospace;color:var(--mut);font-size:13px">'+esc(a.ref_no)+' · '+esc(catName(a.category_id))+'</div>'+
  '<div style="margin:10px 0">'+sbadge(a.status)+'</div><div class="honest">'+honestNote(a)+'</div>'+subs+
  '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0"><a class="btn btn-green" target="_blank" rel="noopener" href="https://wa.me/917033167496?text='+encodeURIComponent((LANG=='hi'?'नमस्ते, मेरे आवेदन ':'Hello, about my application ')+a.ref_no+' ('+slbl(a.status)+')')+'">'+(LANG=='hi'?'इस आवेदन पर WhatsApp से पूछें':'Ask about this on WhatsApp')+'</a>'+
  '<a class="btn btn-ghost" target="_blank" rel="noopener" href="https://wa.me/?text='+encodeURIComponent('Seva Setu: '+(a.title||catName(a.category_id))+' - '+a.ref_no+' - '+slbl(a.status))+'">'+(LANG=='hi'?'स्थिति शेयर करें':'Share status')+'</a></div>'+
  '<h3 style="margin-top:16px">'+t('docs.title')+'</h3>'+(adocs||'<div class="mut" style="font-size:13px">'+t('docs.none')+'</div>')+
  (DOCS.length?'<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><select id="attSel" class="fld" style="flex:1;min-width:160px;padding:9px;border:1.5px solid var(--line);border-radius:10px">'+vaultOpts+'</select>'+
  '<button class="btn btn-navy" id="attB">'+t('docs.attach')+'</button></div>':'')+
  '<p id="attMsg" class="lmsg" role="status"></p>'+
  '<h3 style="margin-top:16px">'+(LANG=='hi'?'इतिहास':'Timeline')+'</h3><div class="tl">'+hist+'</div></div>';
 $('backL').onclick=renderApps;
 if($('attB'))$('attB').onclick=async()=>{
  const mm=$('attMsg');mm.classList.remove('err');
  try{const rr=await api('POST','/api/seva/applications/'+encodeURIComponent(ref)+'/documents',{document_id:parseInt($('attSel').value)});
   if(rr.ok){await loadApps();openApp(ref)}else{mm.textContent=rr.error||'Failed';mm.classList.add('err')}
  }catch(e){mm.textContent=(e&&e.error)||'Failed';mm.classList.add('err')}};
}

/* ---------- new application ---------- */
let newCat='';
function basicTexts(){
 const hi=LANG=='hi';
 $('bTitle').textContent=hi?'अपना विवरण पूरा करें':'Complete your details';
 $('bHelp').textContent=hi?'ताकि सहायक आपकी पहचान कर सकें और आपका आवेदन सही जगह पहुंचे। आधार, PAN या कोई संवेदनशील ID यहां नहीं मांगी जाती।':'So our helpers can identify you and route your request correctly. We do not ask for Aadhaar, PAN or any sensitive ID here.';
 $('bNameL').textContent=hi?'पूरा नाम':'Full name';$('bStateL').textContent=hi?'राज्य / केंद्र शासित प्रदेश':'State / UT';$('bDistL').textContent=hi?'जिला':'District';
 $('bConsentL').textContent=hi?'मैं सहमत हूं कि Seva Setu मेरा नाम, राज्य और जिला केवल मेरी पहचान और आवेदन आगे बढ़ाने के लिए उपयोग करे। सहायक मेरा नाम, राज्य, जिला और छुपा हुआ संपर्क देखेंगे। मैं इसे प्रोफ़ाइल में बदल सकता/सकती हूं।':'I agree that Seva Setu uses my name, state and district only to identify me and process my requests. Helpers see my name, state, district and a masked contact. I can change this in my profile.';
 $('bSave').textContent=hi?'सेव करें':'Save';
}
function openBasic(){basicTexts();$('bName').value=(PROFILE&&PROFILE.name)||'';$('bState').value=(PROFILE&&PROFILE.state)||'';$('bDist').value=(PROFILE&&PROFILE.district)||'';$('bConsent').checked=false;$('bMsg').textContent='';$('basicSheet').hidden=false}
$('basicClose').onclick=()=>{$('basicSheet').hidden=true};
$('bSave').onclick=async()=>{
 const m=$('bMsg');m.classList.remove('err');
 try{
  await api('POST','/api/seva/basic',{name:$('bName').value,state:$('bState').value,district:$('bDist').value,consent:$('bConsent').checked});
  PROFILE=await api('GET','/api/seva/profile');$('basicSheet').hidden=true;renderAll();
  if(window.__afterBasic){const f=window.__afterBasic;window.__afterBasic=null;f()}
 }catch(e){m.textContent=(e&&e.error)||'Failed';m.classList.add('err')}};
function openNew(){
 if(PROFILE&&PROFILE.basic_complete===false){window.__afterBasic=openNew;openBasic();return}
 const g=$('catGrid');newCat='';
 g.innerHTML=(CATALOG.categories||[]).map(c=>'<button class="cat" data-c="'+esc(c.slug||c.id)+'">'+esc(catName(c.slug||c.id))+'</button>').join('');
 g.querySelectorAll('.cat').forEach(b=>b.onclick=()=>{g.querySelectorAll('.cat').forEach(x=>x.classList.toggle('on',x==b));newCat=b.getAttribute('data-c')});
 $('newTitle').value='';$('newMsg').textContent='';$('newSheet').hidden=false;
}
$('newAppB').onclick=openNew;$('qNewApp').onclick=()=>{document.querySelector('[data-tab="apps"]').click();openNew()};
$('newClose').onclick=()=>{$('newSheet').hidden=true};
$('newCreate').onclick=async()=>{
 const m=$('newMsg');m.classList.remove('err');
 if(!newCat){m.textContent=LANG=='hi'?'पहले सेवा चुनें':'Pick a service first';m.classList.add('err');return}
 try{
  const r=await api('POST','/api/seva/applications',{category_id:newCat,title:$('newTitle').value.trim()||catName(newCat)});
  if(r.ok){$('newSheet').hidden=true;await loadApps();renderOver();renderApps();
   document.querySelector('[data-tab="apps"]').click();openApp(r.ref_no)}
  else{m.textContent=r.error||'Failed';m.classList.add('err')}
 }catch(e){m.textContent=(e&&e.error)||'Failed';m.classList.add('err')}};

/* ---------- scheme finder ---------- */
function schemeMatch(s){
 const age=parseInt($('qAge').value)||0,occ=$('qOcc').value,st=$('qState').value;
 const el=s.eligibility||{};let score=0,ok=true;
 if(s.state&&s.state!='all'&&st&&s.state!=st)ok=false;
 if(el.age_min&&age&&age<el.age_min)ok=false;
 if(el.age_max&&age&&age>el.age_max)ok=false;
 if(el.occupation&&occ){ok=el.occupation.indexOf(occ)>=0;if(!ok)return{ok:false,score:0};score+=2}
 if(el.occupation&&!occ)score+=0;
 if(!el.occupation)score+=1;
 return{ok:ok,score:score};
}
function renderSchemes(list){
 const arr=list||((CATALOG&&CATALOG.schemes)||[]);
 $('schemeList').innerHTML=arr.length?arr.map(s=>{
  const n=(s.names||{});const docs=(s.docs||[]).map(esc).join(', ');
  const note=s.eligibility&&s.eligibility.note?'<div class="docs">'+esc(s.eligibility.note)+'</div>':'';
  return '<div class="schcard"><h4>'+esc(n[LANG]||n.en||s.name)+'</h4><div class="ben">'+esc(s.benefit||'')+'</div>'+note+
   (docs?'<div class="docs">'+(LANG=='hi'?'दस्तावेज़':'Documents')+': '+docs+'</div>':'')+
   '<a class="btn btn-navy" style="margin-top:10px" href="'+esc(s.link)+'" target="_blank" rel="noopener">'+(LANG=='hi'?'Official portal खोलें':'Open official portal')+'</a>'+
   '<a class="btn btn-green" style="margin-top:10px;margin-left:8px" href="https://wa.me/917033167496?text='+encodeURIComponent((LANG=='hi'?('नमस्ते! मुझे '+(n[LANG]||n.en||s.name)+' के आवेदन में मदद चाहिए।'):('Namaste! I want help applying for '+(n[LANG]||n.en||s.name)+'.')))+'" target="_blank" rel="noopener">'+(LANG=='hi'?'WhatsApp पर मुफ़्त मदद':'Free help on WhatsApp')+'</a>'+
   '<div class="src">'+(LANG=='hi'?'स्रोत':'Source')+': '+esc(s.source||s.link)+' · '+(LANG=='hi'?'जाँचा गया':'verified')+' '+esc(s.last_verified||'')+'</div></div>';
 }).join(''):'<div class="empty">'+(LANG=='hi'?'कोई योजना नहीं मिली - फ़िल्टर बदलकर देखें':'No schemes matched - try changing your answers')+'</div>';
}
$('findB').onclick=()=>{
 const ms=(CATALOG.schemes||[]).map(s=>({s:s,m:schemeMatch(s)})).filter(x=>x.m.ok);
 ms.sort((a,b)=>b.m.score-a.m.score);renderSchemes(ms.map(x=>x.s));
};
$('qScheme').onclick=()=>{document.querySelector('[data-tab="schemes"]').click()};

/* ---------- profile ---------- */
function renderProf(){
 $('pLang').value=PROFILE.preferred_lang||LANG;$('pState').value=PROFILE.state||'';
 $('pDist').value=PROFILE.district||'';$('pBlock').value=PROFILE.block||'';
 $('pPin').value=PROFILE.pincode||'';$('pAge').value=PROFILE.age_group||'';$('pOcc').value=PROFILE.occupation||'';
}
$('saveProf').onclick=async()=>{
 const m=$('pmsg');m.classList.remove('err');
 try{
  PROFILE=await api('POST','/api/seva/profile',{preferred_lang:$('pLang').value,state:$('pState').value,district:$('pDist').value.trim(),block:$('pBlock').value.trim(),pincode:$('pPin').value.trim(),age_group:$('pAge').value,occupation:$('pOcc').value});
  m.textContent=LANG=='hi'?'प्रोफ़ाइल सेव हो गई':'Profile saved';renderOver();
 }catch(e){m.textContent=(e&&e.error)||'Failed';m.classList.add('err')}};

boot();
})();
