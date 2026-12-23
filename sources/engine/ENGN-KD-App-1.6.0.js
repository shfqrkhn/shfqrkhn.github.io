(function(){'use strict';
var APPV='1.6.0';
function $(s){return document.querySelector(s)}
function h(t,a,k){var e=document.createElement(t),x;if(a)for(x in a){if(x==='text')e.textContent=a[x];else e.setAttribute(x,a[x])}(k||[]).forEach(function(c){if(c!=null&&c!=='')e.append(c)});return e}
function arr(x){return Array.isArray(x)?x:[]}
function objs(x){return arr(x).filter(function(o){return o&&typeof o==='object'&&!Array.isArray(o)})}
function str(x){return typeof x==='string'?x:(typeof x==='number'||typeof x==='boolean'?String(x):'')}
function strs(x){return arr(x).map(str).filter(Boolean)}
function lst(x){return typeof x==='string'?[x]:x}
function ol(x){return objs(x&&typeof x==='object'&&!Array.isArray(x)?[x]:x)}
function dec(s){try{return decodeURIComponent(s)}catch(e){return s}}
var bad=0;
function readTpl(t){try{var o=JSON.parse(t.content.textContent);return o&&typeof o==='object'&&!Array.isArray(o)?o:null}catch(e){bad++;return null}}
function merge(d,m,n){n=n||0;if(n>12)return;Object.keys(m).forEach(function(k){if(k==='__proto__'||k==='constructor'||k==='prototype')return;var v=m[k];
var kd=function(x){return Array.isArray(x)?'a':(x==null?'u':(typeof x==='object'?'o':'p'))};if(kd(d[k])!=='u'&&kd(d[k])!==kd(v))return;
if(k==='levels'){if(!Array.isArray(v))return;objs(v).forEach(function(L){var t=objs(d.levels).filter(function(x){return String(x.id)===String(L.id)})[0];if(t)t.chapters=arr(t.chapters).concat(arr(L.chapters));else{d.levels=arr(d.levels);d.levels.push(L)}})}
else if(Array.isArray(v))d[k]=arr(d[k]).concat(v);
else if(v&&typeof v==='object'){if(!d[k]||typeof d[k]!=='object'||Array.isArray(d[k]))d[k]={};merge(d[k],v,n+1)}else if(v!=null&&typeof v!=='object'&&kd(d[k])==='u')d[k]=v})}
var D=readTpl($('template[data-kd=base]'))||{};
var EMB=[];document.querySelectorAll('template[data-kd=embed]').forEach(function(t){var id=t.getAttribute('data-id')||'',lab=(t.getAttribute('data-label')||'').trim(),href=(t.getAttribute('data-href')||'').trim();if(/^[\w-]{1,30}$/.test(id)&&lab&&lab.length<=80)EMB.push({id:id,label:lab,note:(t.getAttribute('data-note')||'').trim().slice(0,300),t:t,u:null,h:href&&/^[\w./-]+\.html$/.test(href)?href:''})});
function embOpen(e,from){var dg=h('dialog',{'aria-label':e.label,'data-embed':e.id}),cl=h('button',{type:'button','class':'btn',text:'Close'}),msg=h('p',{role:'status','class':'mu'}),fr=h('iframe',{title:e.label});
var S1=function(el,o){for(var k in o)el.style[k]=o[k]};S1(dg,{position:'fixed',top:'0',left:'0',width:'100%',height:'100%',maxWidth:'100%',maxHeight:'100%',margin:'0',padding:'0',border:'0',display:'flex',flexDirection:'column',background:'Canvas',color:'CanvasText'});
var hint=h('span',{'class':'mu',text:'Use Close to return.'}),bar=h('div',null,[h('strong',{text:e.label}),hint,cl]);S1(bar,{display:'flex',alignItems:'center',justifyContent:'space-between',gap:'.5rem',padding:'.4rem .75rem',flex:'0 0 auto'});S1(msg,{margin:'0',padding:'0 .75rem'});fr.className='emb-fr';fr.hidden=true;
dg.append(bar,msg,fr);document.body.append(dg);function say(x){msg.textContent=x;msg.hidden=!x;if(!x)msg.style.display=''}
var bye=false,WAIT='Close the dialog inside the app first, or use Close.';
cl.addEventListener('click',function(){bye=true;dg.close()});dg.addEventListener('close',function(){if(!bye&&inOpen()&&document.body.contains(dg)){try{if(dg.showModal)dg.showModal();else dg.setAttribute('open','')}catch(x){dg.setAttribute('open','')}say(WAIT);cl.focus();return}dg.remove();if(from&&document.body.contains(from))from.focus()});
if(dg.showModal)dg.showModal();else dg.setAttribute('open','');cl.focus();
function inOpen(){try{var d=fr.contentWindow&&fr.contentWindow.document;return !!(d&&d.querySelector('dialog[open]'))}catch(x){return false}}
dg.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&inOpen()){ev.preventDefault();say(WAIT)}});
dg.addEventListener('cancel',function(ev){if(inOpen()){ev.preventDefault();say(WAIT)}});
fr.addEventListener('load',function(){try{var w=fr.contentWindow;if(w&&w.document){var busy=false;w.addEventListener('keydown',function(ev){if(ev.key==='Escape')busy=inOpen()},true);w.addEventListener('keydown',function(ev){if(ev.key!=='Escape')return;var b=busy;busy=false;if(b||ev.defaultPrevented||inOpen())return;bye=true;dg.close()});hint.textContent='Press Escape or Close to return.'}}catch(x){hint.textContent='Use Close to return.'}});
function show(u){if(u)fr.src=u;fr.hidden=false;fr.style.display='';say('')}
if(e.h){show(e.h);return}
if(e.u){show(e.u);return}
if(!window.DecompressionStream||!window.Response||!window.Blob||!window.URL){say('This browser cannot open it. Update the browser and try again.');return}
say('Loading...');try{var b=atob(e.t.content.textContent.replace(/\s+/g,'')),a=new Uint8Array(b.length);for(var i=0;i<b.length;i++)a[i]=b.charCodeAt(i);
new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).text().then(function(x){e.u=URL.createObjectURL(new Blob([x],{type:'text/html'}));show(e.u)}).catch(function(){say('It could not be opened. Reload the page and try again.')})}catch(x){say('It could not be opened. Reload the page and try again.')}}

var mores=[];document.querySelectorAll('template[data-kd=more]').forEach(function(t){var m=readTpl(t);if(m)mores.push(m)});
var dupN=0,lastC=Object.create(null);mores.forEach(function(m){var n=Number(m.chunk)||0;if(n>0)lastC[n]=m});mores.sort(function(a,b){return(Number(a.chunk)||0)-(Number(b.chunk)||0)}).forEach(function(m){var n=Number(m.chunk)||0;if(n<1||lastC[n]!==m){dupN++;return}try{merge(D,m.more&&typeof m.more==='object'?m.more:m)}catch(e){dupN++}});
var M=D.meta&&typeof D.meta==='object'?D.meta:{};var LB=M.labels&&typeof M.labels==='object'?M.labels:{};function lb(k,d){if(/^(start|unsure|me|help|about)$/.test(k))return d;var v=Object.prototype.hasOwnProperty.call(LB,k)&&typeof LB[k]==='string'?LB[k].trim():'';return v&&v.length<=60?v:d}var missN=[],tot=Math.min((typeof M.chunks==='number'||typeof M.chunks==='string'?Number(M.chunks):0)||0,200);for(var q0=2;q0<=tot;q0++)if(!lastC[q0])missN.push(q0);
var ID=/^[\w-]{1,40}$/.test(str(M.id))?str(M.id):'g'+(function(t){var x=5381,i;for(i=0;i<t.length;i++)x=((x<<5)+x+t.charCodeAt(i))|0;return(x>>>0).toString(36)})(str(M.title));
var LIB=M.layout==='library'||ID==='gear-and-care-guides-9a25';
function lvLabel(lv){return LIB?(str(lv.name)||('Shelf '+str(lv.id))):('Level '+str(lv.id)+': '+str(lv.name))}
function libShelfBooks(m,lv){var cs=CH.filter(function(c){return c._lv===lv}),ul=h('ul',{'class':'lib-rows',role:'list'});cs.forEach(function(c){var dn=!!S.done[c._id],a=h('a',{'class':'lib-book'+(dn?' dn':''),href:'#r-'+c._id},[h('span',{'class':'lb-t',text:str(c.title)||c._id})]);ul.append(h('li',null,[a]))});m.append(ul)}
function libShelves(m,intro){if(intro)m.append(h('p',{'class':'lib-intro',text:intro}));objs(D.levels).forEach(function(lv){var cs=CH.filter(function(c){return c._lv===lv});if(!cs.length)return;var sec=h('section',{'class':'lib-shelf',id:'shelf-lv-'+str(lv.id)}),head=h('div',{'class':'lib-head'});head.append(h('h2',{text:lvLabel(lv)}),h('span',{'class':'n',text:String(cs.length)}));sec.append(head);libShelfBooks(sec,lv);m.append(sec)})}
var CH=[],QS=[],VALID=Object.create(null),used=Object.create(null);
objs(D.levels).forEach(function(lv){objs(lv.chapters).forEach(function(c){
var base=/^[\w-]{1,40}$/.test(str(c.id))&&str(c.id)!=='__proto__'?str(c.id):'x'+CH.length,id=base,n=2;while(used[id]){id=base.slice(0,40)+'-'+n;n++}used[id]=1;
c._id=id;c._lv=lv;VALID[id]=1;
c._q=objs(c.check).map(function(q,k){var o={id:id+':'+k,q:str(q.q),a:str(q.a),ref:str(q.ref)};VALID[o.id]=1;QS.push(o);return o});
CH.push(c)})});
var G=objs(D.glossary).filter(function(g){return str(g.term).trim()});
var PK=ID+'.progress',LK=ID+'.look';
function sget(k){try{return localStorage.getItem(k)}catch(e){return null}}
function sread(k){try{return localStorage.getItem(k)}catch(e){return undefined}}
function sset(k,v){try{localStorage.setItem(k,v);return true}catch(e){return false}}
function sdel(k){try{localStorage.removeItem(k)}catch(e){}}
function p2(n){return(n<10?'0':'')+n}
function fmt(d){return d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate())}
function today(){return fmt(new Date())}
function addDays(s,n){var a=s.split('-');return fmt(new Date(+a[0],+a[1]-1,+a[2]+n))}
function validDate(s){var m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(s);if(!m)return false;var y=+m[1],mo=+m[2],d=+m[3],t=new Date(y,mo-1,d);return y>=2000&&y<=2100&&t.getFullYear()===y&&t.getMonth()===mo-1&&t.getDate()===d}
var careTpl=$('template[data-kd=care]'),careData=careTpl&&readTpl(careTpl)||{};
var tasks=objs(careData.tasks).filter(function(t){return safeKey(str(t.id))&&str(t.title)&&used[t.chapter]});
var procedures=CH.filter(function(c){return strs(careData.procedures).includes(c._id)&&objs(c.steps).length});
var LOG_LIMIT=2000;
function validTime(t){return Number.isSafeInteger(t)&&t>=946684800000&&t<=Date.now()+60000}
function paragraphs(c){return str(c.explain).split(/\n{2,}/).map(function(p){return p.trim()}).filter(Boolean)}
function cleanExtras(n,o){
 if([80,85,90,95].includes(o.target))n.target=o.target;
 if([100,115,130].includes(o.size))n.size=o.size;
 if([0,1.6,2].includes(o.spacing))n.spacing=o.spacing;
 n.log=objs(arr(o.log).slice(-LOG_LIMIT)).filter(function(x){
  return typeof x.id==='string'&&safeKey(x.id)&&validTime(x.at)&&[1,2,3,4].includes(x.g)
 }).map(function(x){return{id:x.id,at:x.at,g:x.g}}).sort(function(a,b){return a.at-b.at});
 CH.forEach(function(c){
  var id=c._id,text=o.notes&&o.notes[id],marks=o.highlights&&o.highlights[id];
  if(typeof text==='string'&&text)n.notes[id]=text.slice(0,1000);
  if(Array.isArray(marks)){
   var length=paragraphs(c).length;
   n.highlights[id]=Array.from(new Set(marks.filter(function(i){return Number.isInteger(i)&&i>=0&&i<length})));
  }
 });
 tasks.forEach(function(t){
  var v=o.care&&o.care[t.id];
  if(v&&typeof v.last==='string'&&validDate(v.last)&&v.last<=today()&&Number.isInteger(v.days)&&v.days>=1&&v.days<=3650)n.care[t.id]={last:v.last,days:v.days}
 });
 procedures.forEach(function(c){
  var i=o.steps&&o.steps[c._id];
  if(Number.isInteger(i)&&i>=0&&i<=objs(c.steps).length)n.steps[c._id]=i
 });
 cleanPaths(n,o);cleanExam(n,o)
}
var NODEID=/^[\w-]{1,20}$/,EXM=[5,10,15,20,30,45,60,90];
function blank(){return{v:2,target:90,size:100,spacing:0,log:[],notes:Object.create(null),highlights:Object.create(null),care:Object.create(null),steps:Object.create(null),first:validDate(today())?today():'2000-01-01',done:Object.create(null),q:Object.create(null),qd:Object.create(null),rev:[],act:Object.create(null),xp:0,days:[],stars:Object.create(null),dx:{d:'',x:0},paths:Object.create(null),exam:null}}
function safeKey(i){return /^[\w-]{1,60}(:\d{1,6})?$/.test(i)&&i!=='__proto__'}
function pick(src,dst,f){if(src&&typeof src==='object'&&!Array.isArray(src))Object.keys(src).forEach(function(i){if(safeKey(i)){var v=f(src[i]);if(v!==undefined)dst[i]=v}})}
function clean(o){if(!o||typeof o!=='object'||(o.v!==1&&o.v!==2)||typeof o.first!=='string'||!validDate(o.first))return null;var n=blank();n.first=o.first;
pick(o.done,n.done,function(v){return v===true?true:undefined});pick(o.act,n.act,function(v){return v===true?true:undefined});
pick(o.q,n.q,function(v){return v==='got'||v==='review'?v:undefined});
pick(o.qd,n.qd,function(v){if(!v||typeof v!=='object'||!Number.isInteger(v.b)||v.b<1||v.b>5||typeof v.d!=='string'||!validDate(v.d))return undefined;var r={b:v.b,d:v.d};if(typeof v.s==='number'&&isFinite(v.s)&&v.s>0&&v.s<=36500)r.s=Math.round(v.s*100)/100;if(typeof v.diff==='number'&&isFinite(v.diff)&&v.diff>=1&&v.diff<=10)r.diff=Math.round(v.diff*100)/100;if(Number.isInteger(v.reps)&&v.reps>=0&&v.reps<=99999)r.reps=v.reps;if(Number.isInteger(v.lapses)&&v.lapses>=0&&v.lapses<=99999)r.lapses=v.lapses;if(typeof v.last==='string'&&validDate(v.last))r.last=v.last;if(validTime(v.at))r.at=v.at;return r});
Object.keys(n.q).forEach(function(k){if(n.q[k]==='got'&&!n.qd[k])n.qd[k]={b:2,d:addDays(n.first,3)}});
n.rev=arr(o.rev).filter(function(d,i,a){return(d===1||d===3||d===7||d===21)&&a.indexOf(d)===i});if(Number.isInteger(o.xp)&&o.xp>=0&&o.xp<=99999999)n.xp=o.xp;n.days=Array.from(new Set(arr(o.days).filter(function(d){return typeof d==='string'&&validDate(d)}))).sort().slice(-400);pick(o.stars,n.stars,function(v){return Number.isInteger(v)&&v>=1&&v<=3?v:undefined});if(o.dx&&typeof o.dx==='object'&&typeof o.dx.d==='string'&&validDate(o.dx.d)&&Number.isInteger(o.dx.x)&&o.dx.x>=0&&o.dx.x<=999999)n.dx={d:o.dx.d,x:o.dx.x};cleanExtras(n,o);return n}
var S=null,loadNote='',damaged=typeof sread(PK+'.damaged')==='string',holdW=false,TD=Object.create(null),holdRep=false,bkOK=null,PM=Object.create(null),volatile=false,noWrite=false,persist='not asked yet';

function loadRaw(raw){{var s=null;try{s=clean(JSON.parse(raw))}catch(e){}
if(s)S=s;else{var dk=sread(PK+'.damaged')===null?'.damaged':(sread(PK+'.damaged2')===null?'.damaged2':null),kept=dk?sset(PK+dk,raw):false;damaged=damaged||kept;var l=null;try{l=clean(JSON.parse(sget(PK+'.last')))}catch(e){}
if(l){S=l;loadNote='Your saved progress could not be read. A copy of it was kept. The last good copy was restored. It may be missing your most recent change.'}else{S=blank();loadNote='Your saved progress could not be read. A copy of it was kept, and you start with empty progress.'}if(kept)sset(PK,JSON.stringify(S));else{noWrite=true;loadNote=dk?'Your saved progress could not be read, and this browser could not keep a copy of it. Nothing was erased. New progress will not be saved in this browser. Use Save progress file to keep a copy.':'Your saved progress could not be read, and two older unreadable copies already fill the space kept for them. Nothing was erased. New progress will not be saved in this browser. Use Save progress file, or Reset all progress to clear the old copies.'}}}}
var HMSG='This browser would not let this guide read your saved progress. Nothing was changed or erased. New marks stay on this page until a later read works, then they are added to what is saved. Use Save progress file to keep a copy.';
function cc(a){return Array.isArray(a)&&a.length&&a.length<80&&a.every(function(n){return Number.isInteger(n)&&n>=32&&n<127})?String.fromCharCode.apply(null,a):''}var PVID=cc(M.prevId),PVCH=Array.isArray(M.prevCh)&&M.prevCh.length===2?[cc(M.prevCh[0]),str(M.prevCh[1])]:null;if(PVID===ID||!/^[\w-]{1,60}$/.test(PVID))PVID='';if(PVCH&&!(/^[\w-]{1,60}$/.test(PVCH[0])&&/^[\w-]{1,60}$/.test(PVCH[1])))PVCH=null;
function migP(o){if(!o||typeof o!=='object'||!PVCH)return o;var P=PVCH[0],C=PVCH[1];['done','q','qd','stars'].forEach(function(k){var part=o[k];if(!part||typeof part!=='object')return;Object.keys(part).forEach(function(old){var nk=old===P?C:(old.indexOf(P+':')===0?C+old.slice(P.length):null);if(nk&&!Object.prototype.hasOwnProperty.call(part,nk))part[nk]=part[old];if(nk)delete part[old]})});return o}
var oldFound=false,priorMem=null;if(PVID&&sread(PK)===null){var pd0=null;try{pd0=clean(migP(JSON.parse(sget(PVID+'.progress'))))}catch(e){}if(pd0){if(sset(PK,JSON.stringify(pd0)))oldFound=true;else priorMem=pd0}}
(function(){var raw=sread(PK);if(raw===undefined){S=blank();holdW=true;volatile=true;loadNote=HMSG}else if(raw!==null)loadRaw(raw);
if(!S){S=priorMem||blank();var psv=save(true);if(priorMem)loadNote=psv?'Your earlier progress was imported. The old saved copy remains untouched.':'Your earlier progress is shown on this page only. This browser would not save it. The old saved copy remains untouched. Use Save progress file.'}if(oldFound)loadNote='Your earlier progress was imported. The old saved copy remains untouched.'})();
var ELS=[];function poSet(el,ok){el._pb=el.textContent;el._ok=ok;ELS.push(el)}
function poClear(){ELS.forEach(function(el){try{if(el.isConnected&&el.textContent===el._pb)el.textContent=el._ok}catch(e){}});ELS=[]}
function union(a,b){return Array.from(new Set(a.concat(b)))}
function combineExtras(b,m,restore){
 var events=new Map();
 b.log.concat(m.log).forEach(function(x){events.set(x.id+'@'+x.at,x)});
 b.log=Array.from(events.values()).sort(function(a,b){return a.at-b.at}).slice(-LOG_LIMIT);
 Object.keys(m.notes).forEach(function(id){if(!restore||!b.notes[id])b.notes[id]=m.notes[id]});
 Object.keys(m.highlights).forEach(function(id){b.highlights[id]=restore?union(b.highlights[id]||[],m.highlights[id]):m.highlights[id]});
 Object.keys(m.steps).forEach(function(id){b.steps[id]=restore?Math.max(b.steps[id]||0,m.steps[id]):m.steps[id]});
 Object.keys(m.care).forEach(function(id){if(!restore||!b.care[id]||m.care[id].last>b.care[id].last)b.care[id]=m.care[id]});
 Object.keys(m.paths||{}).forEach(function(id){var k=Object.create(null);b.paths[id]=(b.paths[id]||[]).concat(m.paths[id]).filter(function(p){var q=p[0]+'>'+p[1];return k[q]?false:(k[q]=1)}).slice(0,80)});
 if(m.exam&&(!b.exam||m.exam.t0>b.exam.t0||(m.exam.t0===b.exam.t0&&(restore?(m.exam.done&&!b.exam.done):true))))b.exam=m.exam;
 if(!restore){var defaults=blank();['target','spacing','size'].forEach(function(k){if(m[k]!==defaults[k])b[k]=m[k]})}
}
function mergeRestore(base,file){
 function when(o){return o&&(o.at||Date.parse(o.last))||0}
 var b=clean(base);
 Object.keys(file.q).forEach(function(id){
  var a=b.qd[id],z=file.qd[id];
  if(!b.q[id]||when(z)>when(a)){
   b.q[id]=file.q[id];
   if(z)b.qd[id]=Object.assign({},z);else delete b.qd[id]
  }
  if(a&&z)['reps','lapses'].forEach(function(k){b.qd[id][k]=Math.max(a[k]||0,z[k]||0)})
 });
 b.first=b.first<file.first?b.first:file.first;
 combineExtras(b,file,true);
 return mergeMem(b,Object.assign({},file,{q:{},qd:{}}),true)
}
function mergeMem(b,m,restore){if(!restore)combineExtras(b,m,false);['done','act','q','qd'].forEach(function(f){if(m[f]&&b[f])Object.keys(m[f]).forEach(function(k){if(safeKey(k))b[f][k]=m[f][k]})});arr(m.rev).forEach(function(d){if(arr(b.rev).indexOf(d)<0)b.rev.push(d)});if(m.stars&&b.stars)Object.keys(m.stars).forEach(function(k){if(safeKey(k))b.stars[k]=Math.max(b.stars[k]||0,m.stars[k])});b.xp=Math.max(b.xp||0,m.xp||0);if(Array.isArray(b.days)){arr(m.days).forEach(function(d){if(b.days.indexOf(d)<0)b.days.push(d)});b.days.sort();if(b.days.length>400)b.days=b.days.slice(-400)}if(m.dx&&(!b.dx||m.dx.d>b.dx.d||(m.dx.d===b.dx.d&&m.dx.x>b.dx.x)))b.dx={d:m.dx.d,x:m.dx.x};return b}
function recoverR(){var raw=sread(PK);if(raw===undefined)return false;holdW=false;if(raw!==null){var m=S;loadRaw(raw);if(holdRep)S=m;else{S=mergeMem(S,m);Object.keys(TD).forEach(function(f){if(S[f])Object.keys(TD[f]).forEach(function(k){if(!(m[f]&&k in m[f]))delete S[f][k]})})}damaged=damaged||typeof sread(PK+'.damaged')==='string';try{var rh=rid();drawNav(navCur(rh))}catch(e){}}TD=Object.create(null);holdRep=false;return true}
function save0(init){if(holdW&&!recoverR()){volatile=true;return false}if(noWrite){volatile=true;return false}var prev=sread(PK),ok=sset(PK,JSON.stringify(S));volatile=!ok;
if(ok){bkOK=null;try{if(typeof prev==='string'&&clean(JSON.parse(prev)))bkOK=sset(PK+'.last',prev)}catch(e){}
if(!init&&persist==='not asked yet'){persist='asked';if(navigator.storage&&navigator.storage.persist){navigator.storage.persist().then(function(g){persist=g?'granted':'denied'},function(){persist='denied'})}else persist='unsupported'}}
return ok}
var VMSG='This browser would not save your progress. It is kept only until you close this page. Use Save progress file to keep a copy.';
function vpos(b){try{b=b||document.getElementById('vbn');var de=document.documentElement,sd=document.getElementById('side');if(!b){de.style.removeProperty('scroll-padding-top');if(sd){sd.style.removeProperty('top');sd.style.removeProperty('max-height')}return}var hd=document.querySelector('header'),t=0,hh=0;if(hd){hh=Math.round(hd.getBoundingClientRect().height);if(getComputedStyle(hd).position==='sticky'||getComputedStyle(hd).position==='fixed')t=hh}b.style.top=t+'px';var bh=Math.ceil(b.getBoundingClientRect().height);de.style.scrollPaddingTop=(t+bh+16)+'px';if(sd){if(getComputedStyle(sd).position==='sticky'){var st=t+bh;sd.style.top=st+'px';sd.style.maxHeight='calc(100vh - '+st+'px - 1rem)'}else{sd.style.removeProperty('top');sd.style.removeProperty('max-height')}}}catch(e){}}
var vposOn=false;
function vbar(){try{var m=document.getElementById('main'),b=document.getElementById('vbn');if(volatile){if(m&&!b){b=h('div',{'class':'note',role:'status',id:'vbn',text:VMSG});var bs=b.style;bs.position='sticky';bs.zIndex='4';bs.margin='0';bs.background='var(--bg)';bs.maxHeight='40vh';bs.overflow='auto';bs.boxSizing='border-box';var hd0=document.querySelector('header');if(hd0&&hd0.parentNode)hd0.parentNode.insertBefore(b,hd0.nextSibling);else document.body.insertBefore(b,document.body.firstChild);vpos(b);if(!vposOn){vposOn=true;window.addEventListener('resize',function(){vpos()});window.addEventListener('scroll',function(){vpos()},{passive:true})}}}else if(b){b.remove();vpos()}}catch(e){}}
function flushP(){Object.keys(PM).forEach(function(k){if(PM[k]===null){sdel(k);if(sread(k)===null)delete PM[k]}else if(pset(k,PM[k]))delete PM[k]})}
function save(init){var w=volatile,r=save0(init);if(r&&w)poClear();if(r)flushP();if(!init)vbar();return r}
var lookMem=null;
var HK='hub.prefs.v1';
function prefs(){try{var o=JSON.parse(sget(HK));return o&&typeof o==='object'&&!Array.isArray(o)&&Number.isInteger(o.schemaVersion)&&o.schemaVersion>=1?o:null}catch(e){return null}}
function sysLook(){return window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches?'charcoal':'paper'}
function normLook(v){return v==='light'?'paper':v==='dark'?'charcoal':v==='oled'?'black':v}
function look(){var p=prefs(),v=lookMem||normLook(p&&typeof p.look==='string'?p.look:sget(LK));return v==='paper'||v==='charcoal'||v==='black'?v:null}
function applyLook(){var r=look()||sysLook(),b=$('#look');document.documentElement.setAttribute('data-look',r);if(b){var d=r==='charcoal'||r==='black',nx=d?'Light':'Dark';b.setAttribute('aria-pressed',d?'true':'false');b.setAttribute('aria-label','Look: switch to '+nx);b.setAttribute('title','Look: '+(d?'Dark':'Light')+' (switch to '+nx+')')}}
var hue=(typeof M.hue==='number'||(typeof M.hue==='string'&&M.hue.trim()!==''))?Number(M.hue):NaN,R=document.documentElement;
if(isFinite(hue)&&hue>=0&&hue<360)R.style.setProperty('--h',String(Math.round(hue)));
if(M.type==='serif'||M.type==='humanist')R.setAttribute('data-type',M.type);if(M.radius==='sharp')R.setAttribute('data-radius','sharp');if(M.density==='compact')R.setAttribute('data-density','compact');
if(/^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$/.test(str(M.lang)))$('#main').lang=M.lang;
function T(par,t){str(t).split(/\n{2,}/).forEach(function(s){s=s.trim();if(s)par.append(h('p',{text:s}))})}
function lead(l,t,cls){var d=h('div',cls?{'class':cls}:null),f=true;str(t).split(/\n{2,}/).map(function(s){return s.trim()}).filter(Boolean).forEach(function(s){var p=h('p');if(f){p.append(h('strong',{text:l+': '}));f=false}p.append(s);d.append(p)});if(f)d.append(h('p',null,[h('strong',{text:l+': '})]));return d}
function facts(rows){var dl=h('dl',{'class':'facts'});rows.forEach(function(r){var dd=h('dd');T(dd,r[1]);dl.append(h('dt',{text:r[0]}),dd)});return dl}
function ul(list){return h('ul',null,strs(list).map(function(x){return h('li',{text:x})}))}
function tbl(head,rows){return h('div',{'class':'scroll',role:'region',tabindex:'0','aria-label':'Table, scrolls sideways when wide'},[h('table',null,[h('thead',null,[h('tr',null,head.map(function(x){return h('th',{scope:'col',text:x})}))]),h('tbody',null,rows.map(function(r){return h('tr',null,r.map(function(c,i){return h('td',{'data-l':head[i],text:str(c)})}))}))])])}
function quiz(q){var qk='qt-'+q.id.replace(/[^\w-]/g,'_'),box=h('div',{'class':'q',role:'group','aria-labelledby':qk}),ans=h('div',{id:'a-'+q.id.replace(/[^\w-]/g,'_'),'class':'ans'}),mk=h('div',{'class':'row mkrow'}),st=h('p',{'class':'mu',role:'status'});
var conf='',cf=h('div',{'class':'row',role:'group','aria-label':'How sure are you before you look?'}),cm=h('p',{'class':'mu'});
function say(){var v=S.q[q.id];st.textContent=(v==='got'?'Your mark: got it'+(QG[q.id]?' ('+GN[QG[q.id]].toLowerCase()+').':'.'):(v==='review'?'Your mark: review again.':''))+(v&&conf==='sure'&&v==='review'?' You felt sure but missed it, so look again.':'')+(v&&conf==='guess'&&v==='got'?' You were unsure and got it: good.':'')}box._say=say;
var show=h('button',{type:'button','aria-expanded':'false','aria-controls':ans.id,text:'Show answer'}),GB=[1,2,3,4].map(function(g){var pv=h('span',{'class':'gp'}),b=h('button',{type:'button','class':'gr','data-q':q.id,'data-v':g===1?'review':'got','data-g':String(g),title:'Key '+g},[GN[g],pv]);b._pv=pv;return b}),rv=GB[0];function gpress(){var v=S.q[q.id];GB.forEach(function(b,i){b.setAttribute('aria-pressed',String(i===0?v==='review':(v==='got'&&QG[q.id]===i+1)))})}function gprev(){var b0=box._b||{q:S.q[q.id],qd:S.qd[q.id]};GB.forEach(function(b,i){b._pv.textContent=kdPrev(b0,i+1)})}
box.append(h('p',{id:qk},[h('strong',{text:'Question: '}),q.q]));cm.textContent='Before you look: say your answer in your own words, then pick how sure you are (optional).';[['guess','Guessing'],['think','Think so'],['sure','Sure']].forEach(function(x){var b=h('button',{type:'button','aria-pressed':'false',text:x[1]});b.addEventListener('click',function(){conf=conf===x[0]?'':x[0];Array.prototype.forEach.call(cf.children,function(k){k.setAttribute('aria-pressed','false')});if(conf)b.setAttribute('aria-pressed','true')});cf.append(b)});var oq=OPT[q.id];if(oq){cm.textContent='Pick an answer. You can change your mark afterwards.';box.append(cm,optGrid(oq,function(right){mark(right?'got':'review');ans.hidden=false;show.setAttribute('aria-expanded','true');show.textContent='Hide answer'}))}else box.append(cm,cf);ans.hidden=true;
ans.append(h('p',null,[h('strong',{text:'Answer: '}),q.a]));
function mark(v,gr){if(!box._b)box._b={q:S.q[q.id],qd:S.qd[q.id]};else{if(box._b.q===undefined)delete S.q[q.id];else S.q[q.id]=box._b.q;if(box._b.qd===undefined)delete S.qd[q.id];else S.qd[q.id]=box._b.qd}if(v==='got')QG[q.id]=gr||3;else delete QG[q.id];var pr=qset(q.id,v,gr,box),hit=false;if(pr!==v&&!QAW[q.id]){QAW[q.id]=1;hit=award(v==='got'?5:1)}var sok=save();joyChip();if(hit)cheer('Daily goal reached!',true);gpress();gprev();say();document.querySelectorAll('.sofar').forEach(function(sf){sf.textContent=sofarT(counts(S))});document.querySelectorAll('.mast').forEach(function(e){if(e._f)e.textContent=e._f()});if(!sok){var b0=st.textContent;st.textContent+=' Marked on this page only. This browser would not save it. Use Save progress file.';poSet(st,b0+' Now saved in this browser.')}}
show.addEventListener('click',function(){ans.hidden=!ans.hidden;show.setAttribute('aria-expanded',String(!ans.hidden));show.textContent=ans.hidden?'Show answer':'Hide answer'});
GB.forEach(function(b,i){b.addEventListener('click',function(){if(i===0)mark('review');else mark('got',i+1)})});box.addEventListener('keydown',function(e){if(ans.hidden||e.altKey||e.ctrlKey||e.metaKey)return;var tg=e.target;if(tg&&(/^(INPUT|TEXTAREA|SELECT)$/.test(tg.tagName)||(tg.closest&&tg.closest('.opts,[data-kd-opts]'))))return;var n='1234'.indexOf(e.key);if(n<0||e.key.length!==1)return;e.preventDefault();GB[n].click();GB[n].focus()});
gpress();gprev();mk.append(h('p',{'class':'mu gk',text:'How well did you recall it? Keys 1 to 4 work here.'}),GB[0],GB[1],GB[2],GB[3]);ans.append(mk);if(q.ref){var rc=CH.filter(function(c){return str(c.title)===str(q.ref)})[0];ans.append(rc&&location.hash!=='#c-'+rc._id?h('p',{'class':'mu'},['To review, re-read: ',h('a',{href:'#c-'+rc._id,text:q.ref})]):h('p',{'class':'mu',text:'To review, re-read: '+q.ref}))}say();box.append(h('div',{'class':'row'},[show]),st,ans);return box}
function esc(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}
var NOSP=/[\u0E00-\u0FFF\u1000-\u109F\u1780-\u17FF\u3040-\u30FF\u3100-\u312F\u3400-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF\u{20000}-\u{2FA1F}]/u;
function termsFor(c){var t=flat(c).toLowerCase();return G.filter(function(g){var q=str(g.term).toLowerCase();if(NOSP.test(q))return t.indexOf(q)>-1;try{var L='[^\\p{L}\\p{N}]',B=NOSP.test(t)?'('+L+'|'+NOSP.source+')':L;return new RegExp('(^|'+B+')'+esc(q)+'($|'+B+')','u').test(t)}catch(e){return false}})}
function flat(o,d){d=d||0;if(d>6||o==null)return'';if(typeof o==='string')return o+' ';if(typeof o!=='object')return'';var s='';Object.keys(o).forEach(function(k){if(k.charAt(0)!=='_')s+=flat(o[k],d+1)});return s}
var NAV=[];
function build(){NAV=[['start',lb('start','Start Here'),null,'a']];
if(tasks.length)NAV.push(['care','Care schedule and setup',null,'a']);
if(D.big)NAV.push(['big',lb('big','Big Picture'),null,'a']);if(G.length)NAV.push(['glossary',lb('glossary','Glossary'),null,'l']);
CH.forEach(function(c){NAV.push(['c-'+c._id,str(c.title)||c._id,c,'c'])});
if(objs(D.rules).length)NAV.push(['rules',lb('rules','Rules of Thumb'),null,'l']);if(objs(D.decide).length)NAV.push(['decide',lb('decide','Which One Do I Pick?'),null,'l']);
if(objs(D.ref).length)NAV.push(['ref',lb('ref','Quick Reference'),null,'l']);if(QS.length)NAV.push(['test',lb('test','Self-Test'),null,'p']);if(QS.length)NAV.push(['drill','Practice What You Missed',null,'p']);if(ACT.length||actBad)NAV.push(['play',lb('play','Practice and Play'),null,'p']);
if(D.next)NAV.push(['next',lb('next','What To Do Next'),null,'p']);NAV.push(['unsure',lb('unsure','What We Are Not Sure About'),null,'m'],['about',lb('about','How This Guide Works'),null,'m']);
if(D.ai)NAV.push(['ai',lb('ai','For AI Tools'),null,'m']);NAV.push(['me',lb('me','My Progress'),null,'z'],['help',lb('help','Help'),null,'z'],['licences',lb('licences','Licence and reuse'),null,'m'])}
function drawNav(cur){var n=$('#nav'),od=n.querySelector('details'),wasOpen=!!(od&&od.open);n.replaceChildren();
function link(x){var a=h('a',{href:'#'+x[0],text:x[1]});if(x[0]===cur)a.setAttribute('aria-current','page');if(x[2]&&S.done[x[2]._id])a.className='done';return a}
function grp(g,title){var xs=NAV.filter(function(x){return x[3]===g});if(!xs.length)return;if(title)n.append(h('h2',{text:title}));xs.forEach(function(x){n.append(link(x))})}
n.append(h('h2',{text:LIB?'Guides':'Learn'}));grp('a','');var last=null;NAV.filter(function(x){return x[3]==='c'}).forEach(function(x){if(x[2]._lv!==last){last=x[2]._lv;n.append(h('h2',{text:lvLabel(last)}))}n.append(link(x))});
grp('p','Practice');grp('z','Your progress and help');grp('l','Look up');
var mo=NAV.filter(function(x){return x[3]==='m'});if(mo.length){var d=h('details',null,[h('summary',{text:'More'})]);mo.forEach(function(x){d.append(link(x))});if(wasOpen||mo.some(function(x){return x[0]===cur}))d.open=true;n.append(d)}
var dn=CH.filter(function(c){return S.done[c._id]}).length;$('#bar').max=Math.max(CH.length,1);$('#bar').value=dn}
var drillSkip=null,drillChapter="",drillSize=6;
var SVN='http://www.w3.org/2000/svg',vid=0;
function sv(t,a,k){var e=document.createElementNS(SVN,t),x;if(a)for(x in a)e.setAttribute(x,String(a[x]));(k||[]).forEach(function(c){if(c)e.append(c)});return e}
function svt(x,y,cl,s,an,mx){var e=sv('text',{x:x,y:y,'class':cl});if(an)e.setAttribute('text-anchor',an);if(mx)e.setAttribute('data-mx',String(mx));e.textContent=s;return e}
function rot(x,y,cl,s,an,mx){var e=svt(0,0,cl,s,an,mx);e.setAttribute('transform','translate('+x+','+y+') rotate(-90)');return e}
function num(v){return typeof v==='number'?v:(typeof v==='string'&&v.trim()!==''?Number(v):NaN)}
function c01(n){return Math.max(0,Math.min(100,n))}
function nice(n){var a=Math.abs(n);return a>=1e15?n.toPrecision(3):(a>0&&a<0.01?n.toPrecision(2):String(Math.round(n*100)/100))}
function ax(x,d){return str(x)||d}
function far(o,t){if(!o)return false;if(o.s&&o.last)return o.d>addDays(t,365);var mx=typeof o.s==='number'&&isFinite(o.s)&&o.s>0?Math.max(1,Math.min(365,Math.round(o.s))):([1,3,7,21,60][o.b-1]||60);return o.d>addDays(t,mx)}
function fitText(f){f.querySelectorAll('text[data-mx]').forEach(function(t){try{var w=t.getComputedTextLength(),mx=Number(t.getAttribute('data-mx'));if(w>mx){t.setAttribute('textLength',String(mx));t.setAttribute('lengthAdjust','spacingAndGlyphs')}}catch(e){}})}
function wrap(s,n,mx){var out=[],cur='',n2=NOSP.test(s)?Math.max(4,Math.floor(n/2)):n;str(s).trim().split(/\s+/).forEach(function(w){var cs=Array.from(w);while(cs.length>n2){if(cur){out.push(cur);cur=''}out.push(cs.slice(0,n2).join(''));cs=cs.slice(n2)}w=cs.join('');if(cur&&Array.from(cur+' '+w).length>n2){out.push(cur);cur=w}else cur=cur?cur+' '+w:w});if(cur)out.push(cur);if(out.length>mx){out=out.slice(0,mx);out[mx-1]=Array.from(out[mx-1]).slice(0,Math.max(0,n2-3)).join('')+'...'}return out.length?out:['']}
function arrowDown(g,x,y1,y2){g.append(sv('line',{x1:x,y1:y1,x2:x,y2:y2-6,'class':'va'}),sv('polygon',{points:x+','+y2+' '+(x-6)+','+(y2-9)+' '+(x+6)+','+(y2-9),'class':'vh'}))}
function drawFlow(it,loop){var g=sv('g'),y=14,tx=[],first=null,last=null,x0=loop?10:20,bw=loop?340:360,t0=x0+14,mw=bw-28;it.forEach(function(o,i){var ls=wrap((i+1)+'. '+o.label,27,3),nt=o.note?wrap(o.note,32,2):[],hh=20+ls.length*24+nt.length*21;if(i>0){arrowDown(g,x0+bw/2,y,y+26);y+=26}g.append(sv('rect',{x:x0,y:y,width:bw,height:hh,rx:8,'class':'vb'}));ls.forEach(function(l,k){g.append(svt(t0,y+26+24*k,'vt',l,null,mw))});nt.forEach(function(l,k){g.append(svt(t0,y+22+24*ls.length+21*k,'vm',l,null,mw))});if(i===0)first=y+hh/2;last=y+hh/2;y+=hh;tx.push((i+1)+'. '+str(o.label)+(o.note?' ('+str(o.note)+')':''))});
if(loop&&it.length>1){g.append(sv('polyline',{points:'350,'+last+' 384,'+last+' 384,'+first+' 358,'+first,'class':'va'}),sv('polygon',{points:'350,'+first+' 361,'+(first-6)+' 361,'+(first+6),'class':'vh'}));tx.push('Then it starts again at step 1.')}return{g:g,h:y+14,tx:tx}}
function drawTime(it){var g=sv('g'),y=14,tx=[];it.forEach(function(o){var a=wrap(o.when,10,3),b=wrap(o.label,22,4),n=Math.max(a.length,b.length),hh=n*24+14;g.append(sv('circle',{cx:112,cy:y+12,r:6,'class':'vp'}));a.forEach(function(l,k){g.append(svt(98,y+19+24*k,'vt',l,'end',92))});b.forEach(function(l,k){g.append(svt(128,y+19+24*k,'vt',l,null,268))});y+=hh;tx.push((o.when?str(o.when)+': ':'')+str(o.label))});g.prepend(sv('line',{x1:112,y1:20,x2:112,y2:Math.max(20,y-26),'class':'va'}));return{g:g,h:y+6,tx:tx}}
function drawBars(it,unit){var g=sv('g'),y=14,tx=[],mx=0;it.forEach(function(o){if(o.value>mx)mx=o.value});if(!(mx>0))mx=1;it.forEach(function(o){var w=Math.max(2,Math.round(o.value/mx*150)),v=nice(o.value)+(unit?' '+unit:'');g.append(svt(20,y+18,'vt',wrap(o.label,32,1)[0],null,360));g.append(sv('rect',{x:20,y:y+26,width:w,height:20,'class':'vd'}));g.append(svt(28+w,y+42,'vt',v,null,Math.max(60,372-w)));y+=60;tx.push(str(o.label)+': '+v)});return{g:g,h:y,tx:tx}}
function drawMap(it,v){var g=sv('g'),tx=[],L=46,T=16,PW=340,PH=300;g.append(sv('rect',{x:L,y:T,width:PW,height:PH,'class':'vb'}),sv('line',{x1:L+PW/2,y1:T,x2:L+PW/2,y2:T+PH,'class':'vg'}),sv('line',{x1:L,y1:T+PH/2,x2:L+PW,y2:T+PH/2,'class':'vg'}));
var xl=Array.from(ax(v.xlow,'low')).slice(0,14).join(''),xh=Array.from(ax(v.xhigh,'high')).slice(0,14).join(''),yl=Array.from(ax(v.ylow,'low')).slice(0,14).join(''),yh=Array.from(ax(v.yhigh,'high')).slice(0,14).join('');
g.append(svt(L,T+PH+22,'vm',xl,null,150),svt(L+PW,T+PH+22,'vm',xh,'end',150),svt(L+PW/2,T+PH+46,'vt',str(v.xlabel||'').slice(0,60),'middle',300),rot(20,T+PH/2,'vt',str(v.ylabel||'').slice(0,60),'middle',200),rot(38,T+PH,'vm',yl,null,120),rot(38,T,'vm',yh,'end',120));
var y=T+PH+74;it.forEach(function(o,i){var ox=c01(o.x),oy=c01(o.y),px=L+ox/100*PW,py=T+PH-oy/100*PH;g.append(sv('circle',{cx:px,cy:py,r:12,'class':'vp'}),svt(px,py+5,'vn',String(i+1),'middle'));var ls=wrap(o.label,31,2);ls.forEach(function(l,k){g.append(svt(20,y+24*k,'vt',(k?'':(i+1)+'. ')+l,null,360))});y+=24*ls.length+4;tx.push((i+1)+'. '+str(o.label)+' (across '+Math.round(ox)+' of 100, up '+Math.round(oy)+' of 100)')});
tx.unshift('Across: '+str(v.xlabel)+', from '+ax(v.xlow,'low')+' to '+ax(v.xhigh,'high')+'. Up: '+str(v.ylabel)+', from '+ax(v.ylow,'low')+' to '+ax(v.yhigh,'high')+'.');return{g:g,h:y,tx:tx}}
function visual(v){if(!v||typeof v!=='object'||Array.isArray(v))return null;var k=str(v.kind),it=objs(v.items).slice(0,12).map(function(o){return{label:str(o.label).slice(0,120),note:str(o.note).slice(0,120),when:str(o.when).slice(0,40),value:num(o.value),x:num(o.x),y:num(o.y)}}),r=null;
if(k==='bars')it=it.filter(function(o){return isFinite(o.value)&&o.value>=0});else if(k==='map')it=it.filter(function(o){return isFinite(o.x)&&isFinite(o.y)});else it=it.filter(function(o){return o.label});if(!it.length||!/^(flow|cycle|timeline|bars|map)$/.test(k))return null;
r=k==='flow'?drawFlow(it,false):k==='cycle'?drawFlow(it,true):k==='timeline'?drawTime(it):k==='bars'?drawBars(it,str(v.unit).slice(0,20)):drawMap(it,v);
var n=++vid,ti=str(v.title)||'Picture',al=(str(v.alt)||('A '+k+' picture: '+ti+'.'))+(k==='map'?' Positions show relative order only, not exact measurements.':''),s=sv('svg',{viewBox:'0 0 400 '+Math.round(r.h),role:'img','aria-labelledby':'vt'+n+' vd'+n,focusable:'false'},[sv('title',{id:'vt'+n}),sv('desc',{id:'vd'+n}),r.g]);s.firstChild.textContent=ti;s.childNodes[1].textContent=al;
var d=h('details',null,[h('summary',{text:'Read this picture as text'}),h('ul',null,r.tx.map(function(x){return h('li',{text:x})}))]);return h('figure',{'class':'fig'},[h('figcaption',{text:ti}),s,figTools(s,ti),h('p',{'class':'mu',text:al}),d])}
function chapter(c){var m=$('#main'),ci=CH.indexOf(c)+1,loc=LIB?[h('a',{href:'#lv-'+str(c._lv.id),text:lvLabel(c._lv)})]:[h('a',{href:'#level/'+str(c._lv.id),text:lvLabel(c._lv)}),'. Chapter '+ci+' of '+CH.length+'.'];m.append(h('h1',{text:str(c.title)}),h('p',{'class':'mu'},loc),h('p',null,[h('a',{'class':'btn primary',href:'#c-'+c._id,text:'Play as a lesson'})].concat(c._q.length?[' ',h('a',{'class':'btn',href:'#quiz/'+c._id,text:'Questions on their own'})]:[])));
notePanel(m,c);procedureLink(m,c);
if(c._q.length&&c._q.every(function(q){return !S.q[q.id]})){var pt=h('button',{type:'button',text:'Try the questions first'}),cyid='cy-'+c._id.replace(/[^\w-]/g,'_');pt.addEventListener('click',function(){var t=document.getElementById(cyid);if(t){t.setAttribute('tabindex','-1');t.scrollIntoView();t.focus()}});m.append(h('p',{'class':'mu',text:'Optional pre-test: trying the questions before you read helps you remember the answers later, even when you guess wrong.'}),h('div',{'class':'row'},[pt]))}
if(c.goal)m.append(lead('Goal',c.goal,'goal'));
if(c.explain){m.append(h('h2',{text:'Explanation'}));paragraphs(c).forEach(function(p,i){m.append(lessonText(c,p,i))})}
(Array.isArray(c.visual)?c.visual:(c.visual&&typeof c.visual==='object'?[c.visual]:[])).slice(0,3).forEach(function(v){var f=null;try{f=visual(v)}catch(x){}if(f){m.append(f);fitText(f)}});
var tm=termsFor(c);if(tm.length){m.append(h('h2',{text:'Terms used here'}));tm.forEach(function(g){var d=h('details',null,[h('summary',{text:str(g.term)})]);d.append(h('p',{text:str(g.def)}));if(slug(g.term))d.append(h('p',null,[h('a',{href:'#glossary/'+slug(g.term),text:'Open in the glossary'})]));if(g.example)d.append(h('p',{'class':'mu',text:'Example: '+str(g.example)}));m.append(d)})}
var st=objs(c.steps);if(st.length){m.append(h('h2',{text:'Steps'}));m.append(h('ol',null,st.map(function(s){var li=h('li');T(li,s.do);if(s.see)li.append(h('div',{'class':'mu'},[h('strong',{text:'You should see: '}),str(s.see)]));if(s.ifNot)li.append(h('div',{'class':'mu'},[h('strong',{text:'If not: '}),str(s.ifNot)]));return li})))}
strs(c.examples).forEach(function(x){m.append(lead('Worked example',x,'ex'))});
if(c.code){var pre=h('pre',{text:str(c.code)}),cb=h('button',{type:'button',text:'Copy code'});function pick(){try{var rg=document.createRange();rg.selectNodeContents(pre);var sl=getSelection();sl.removeAllRanges();sl.addRange(rg)}catch(e){}}cb.addEventListener('click',function(){var ok=function(){cb.textContent='Copied'},no=function(){pick();cb.textContent='Selected: press copy'};try{navigator.clipboard.writeText(str(c.code)).then(ok,no)}catch(e){no()}});m.append(pre,h('div',{'class':'row'},[cb]))}
if(c.rule&&c.rule.text){var r=lead('Rule of thumb',c.rule.text,'rule');if(c.rule.fails)r.append(h('p',{'class':'mu',text:'It fails when: '+str(c.rule.fails)}));m.append(r)}
var mk=objs(c.mistakes);if(mk.length)m.append(h('h2',{text:'Common mistakes'}),tbl(['Mistake','Why','Fix'],mk.map(function(x){return[x.m,x.why,x.fix]})));
var ac=ACT.filter(function(a){return a.claims.some(function(k){return k.split(':')[0]===c._id})});if(ac.length)m.append(h('h2',{text:'Try it'}),h('ul',null,ac.map(function(a){return h('li',null,[h('a',{href:'#a-'+a.id,text:a.title}),' ('+AT[a.type][0]+(S.act[a.id]?', done':'')+')'])})));
if(c._q.length){m.append(h('h2',{id:'cy-'+c._id.replace(/[^\w-]/g,'_'),text:'Check yourself'}));c._q.forEach(function(q){m.append(quiz(q))});var ms=h('p',{'class':'mu mast',role:'status'});ms._f=function(){var g=0,r=0,n=c._q.length;c._q.forEach(function(q){var v=S.q[q.id];if(v==='got')g++;else if(v==='review')r++});if(!g&&!r)return'';if(g+r<n)return g+' of '+n+' marked got it so far.';if(g===n)return'Mastered: all '+n+' marked got it. They come back on their review dates.';return g*5>=n*4?'Nearly there: '+g+' of '+n+' got it. Look again at the '+r+' you marked, then move on.':g+' of '+n+' got it. Reread the explanation and the common mistakes, then try the '+r+' again.'};ms.textContent=ms._f();m.append(ms)}
if(strs(c.src).length)m.append(h('p',{'class':'mu',text:'Sources: '+strs(c.src).map(function(id){var so=objs(D.sources).filter(function(x){return str(x.id)===id})[0];return so&&str(so.title)?id+' ('+str(so.title)+')':id}).join(', ')}));
var done=h('button',{type:'button','data-c':c._id,'aria-pressed':String(!!S.done[c._id]),text:S.done[c._id]?'Chapter done. Select to undo':'Mark done and stay here'}),dst=h('span',{'class':'mu',role:'status',text:S.done[c._id]?'Marked done.':''});
done.addEventListener('click',function(){if(done.getAttribute('aria-pressed')==='true'){delete S.done[c._id];if(holdW){TD.done=TD.done||Object.create(null);TD.done[c._id]=1}}else S.done[c._id]=true;var sok=save();done.setAttribute('aria-pressed',String(!!S.done[c._id]));done.textContent=S.done[c._id]?'Chapter done. Select to undo':'Mark done and stay here';dst.textContent=(S.done[c._id]?'Marked done':'Marked not done')+(sok?'.':' on this page only. This browser would not save it. Use Save progress file.');if(!sok)poSet(dst,(S.done[c._id]?'Marked done':'Marked not done')+'. Now saved in this browser.');drawNav('c-'+c._id)});
ACT.filter(function(a){return a.type==='plan'&&a.claims.some(function(z){return z.split(':')[0]===c._id})}).forEach(function(a){m.append(h('p',null,[h('a',{'class':'btn',href:'#a-'+a.id,text:'Use this in '+a.title.charAt(0).toLowerCase()+a.title.slice(1)})]))});
var i=CH.indexOf(c),row=h('div',{'class':'row navrow'},[done,dst]);
if(i>0)row.prepend(h('a',{'class':'btn',href:'#r-'+CH[i-1]._id,text:'Previous chapter'}));var nl=null;if(i<CH.length-1)nl=h('a',{'class':'btn primary',href:'#r-'+CH[i+1]._id,text:'Next chapter'});else if(QS.length)nl=h('a',{'class':'btn primary',href:'#test',text:'Take the Self-Test'});else if(D.next)nl=h('a',{'class':'btn primary',href:'#next',text:'What To Do Next'});
if(nl){nl.addEventListener('click',function(){if(!S.done[c._id]){S.done[c._id]=true;var sk=save();loadNote='Chapter marked done: '+str(c.title)+(sk?'.':'. Kept on this page only. This browser would not save it. Use Save progress file.')}});row.append(nl)}m.append(row);if(nl)m.append(h('p',{'class':'mu',text:'The next button also marks this chapter done.'}))}
function ib(n,t,a){a=a||{};a.type='button';return h('button',a,[t])}
var AT={grid:['Two-by-two grid','squares-four'],sim:['Simulation','sliders-horizontal'],match:['Matching','arrows-left-right'],sort:['Sorting','squares-four'],order:['Put in order','list-numbers'],scenario:['Choose a path','git-fork'],estimate:['Estimate','ruler'],plan:['Plan worksheet','note-pencil'],gantt:['Schedule','list-numbers'],sample:['Sample summary','chart-dots']};
var FN=Object.create(null);FN.min=[2,4,Math.min];FN.max=[2,4,Math.max];FN.abs=[1,1,Math.abs];FN.sqrt=[1,1,Math.sqrt];FN.ln=[1,1,Math.log];FN.exp=[1,1,Math.exp];FN.round=[1,2,function(x,d){var p=Math.pow(10,Math.max(0,Math.min(6,Math.floor(d||0))));return Math.round(x*p)/p}];
function ftok(s){var t=[],i=0,m,re=/\s*(?:(\d+(?:\.\d+)?)|([A-Za-z][A-Za-z0-9_]*)|(<=|>=|==|!=|[-+*\/^(),<>]))/y;s=s.replace(/\s+$/,'');
while(i<s.length){re.lastIndex=i;m=re.exec(s);if(!m)throw new Error('a character is not allowed');i=re.lastIndex;if(m[1]!==undefined)t.push(['n',Number(m[1])]);else if(m[2]!==undefined)t.push(['i',m[2]]);else t.push(['o',m[3]]);if(t.length>150)throw new Error('too long')}return t}
function fparse(src,names){src=str(src);if(!src||src.length>200)throw new Error('empty or too long');var t=ftok(src),p=0,dp=0;
function pk(){return t[p]}
function ok(v){var x=t[p];if(x&&x[0]==='o'&&x[1]===v){p++;return true}return false}
function need(v){if(!ok(v))throw new Error('expected '+v)}
function cmp(){var a=add(),x=pk();if(x&&x[0]==='o'&&/^(<=|>=|==|!=|<|>)$/.test(x[1])){p++;return['c',x[1],a,add()]}return a}
function add(){var a=mul(),x;while((x=pk())&&x[0]==='o'&&(x[1]==='+'||x[1]==='-')){p++;a=['b',x[1],a,mul()]}return a}
function mul(){var a=un(),x;while((x=pk())&&x[0]==='o'&&(x[1]==='*'||x[1]==='/')){p++;a=['b',x[1],a,un()]}return a}
function un(){if(++dp>30)throw new Error('too deeply nested');var r;if(ok('-'))r=['u',un()];else{var a=atom();r=ok('^')?['b','^',a,un()]:a}dp--;return r}
function atom(){var x=t[p++];if(!x)throw new Error('ends too soon');if(x[0]==='n')return['n',x[1]];if(x[0]==='o'&&x[1]==='('){var e=cmp();need(')');return e}
if(x[0]==='i'){if(ok('(')){var f=x[1],a=[],ar;if(f==='if')ar=[3,3];else if(f in FN)ar=FN[f];else throw new Error('function not allowed');if(!ok(')')){do a.push(cmp());while(ok(','));need(')')}if(a.length<ar[0]||a.length>ar[1])throw new Error('wrong argument count');return['f',f,a]}
if(!names[x[1]])throw new Error('unknown name');return['v',x[1]]}throw new Error('unexpected symbol')}
var r=cmp();if(p<t.length)throw new Error('unexpected symbol');return r}
function fev(n,E){var k=n[0],a,b,r;if(k==='n')return n[1];if(k==='v')return E[n[1]];if(k==='u')return-fev(n[1],E);
if(k==='b'){a=fev(n[2],E);b=fev(n[3],E);if(n[1]==='+')r=a+b;else if(n[1]==='-')r=a-b;else if(n[1]==='*')r=a*b;else if(n[1]==='/'){if(b===0)throw new Error('division by zero');r=a/b}else r=Math.pow(a,b);if(!isFinite(r))throw new Error('out of range');return r}
if(k==='c'){a=fev(n[2],E);b=fev(n[3],E);var o=n[1];return(o==='<'?a<b:o==='<='?a<=b:o==='>'?a>b:o==='>='?a>=b:o==='=='?a===b:a!==b)?1:0}
if(n[1]==='if')return fev(n[2][0],E)!==0?fev(n[2][1],E):fev(n[2][2],E);r=FN[n[1]][2].apply(null,n[2].map(function(x){return fev(x,E)}));if(!isFinite(r))throw new Error('out of range');return r}
function fcalc(ast,E){try{var v=fev(ast,E);return isFinite(v)?{ok:true,v:v}:{ok:false}}catch(e){return{ok:false}}}
function aS(x,n){x=str(x).trim();return x&&x.length<=n?x:''}
function aN(x){return typeof x==='number'&&isFinite(x)?x:NaN}
function ong(v,mn,sp){var q=(v-mn)/sp;return Math.abs(q-Math.round(q))<1e-6}
function fx(v,d){var s=v.toFixed(d);return/^-0(\.0+)?$/.test(s)?s.slice(1):s}
function dp2(s){var t=String(s),i=t.indexOf('.');return i<0?0:Math.min(4,t.length-i-1)}
function perm(n,sd){var a=[],i,x=0,j,t;for(i=0;i<sd.length;i++)x=(x*31+sd.charCodeAt(i))>>>0;for(i=0;i<n;i++)a.push(i);for(i=n-1;i>0;i--){x=(x*1664525+1013904223)>>>0;j=(x>>>8)%(i+1);t=a[i];a[i]=a[j];a[j]=t}if(n>1&&a.every(function(v,k){return v===k}))a.push(a.shift());return a}
function simRun(m,v){var E=Object.create(null),r=Object.create(null),i,c;E.pi=Math.PI;E.e=Math.E;m.ins.forEach(function(x){E[x.id]=v[x.id]});for(i=0;i<m.outs.length;i++){c=fcalc(m.outs[i].ast,E);if(!c.ok)return{ok:false};E[m.outs[i].id]=c.v;r[m.outs[i].id]=c.v}return{ok:true,out:r}}
function simNorm(o){var nm=Object.create(null),ins=[],outs=[],li=ol(o.inputs),lo=ol(o.outputs),ID2=/^[a-z][a-z0-9_]{0,19}$/,i,x,id;nm.pi=1;nm.e=1;if(li.length<1||li.length>4||lo.length<1||lo.length>4)return null;
for(i=0;i<li.length;i++){x=li[i];id=str(x.id);var mn=aN(x.min),mx=aN(x.max),sp=aN(x.step),df=aN(x.default),lab=aS(x.label,60);if(!ID2.test(id)||nm[id]||id==='if'||(id in FN)||!lab||!(mn<mx&&sp>0&&(mx-mn)/sp<=1000+1e-9&&df>=mn&&df<=mx&&ong(df,mn,sp)))return null;nm[id]=1;ins.push({id:id,label:lab,mn:mn,mx:mx,sp:sp,df:df,unit:aS(x.unit,20),ctl:x.control==='stepper'?'stepper':'slider'})}
for(i=0;i<lo.length;i++){x=lo[i];id=str(x.id);var ast=null,dg=x.digits===undefined?2:x.digits,lb2=aS(x.label,60);if(!ID2.test(id)||nm[id]||id==='if'||(id in FN)||!lb2||!Number.isInteger(dg)||dg<0||dg>4)return null;try{ast=fparse(x.formula,nm)}catch(e){return null}nm[id]=1;outs.push({id:id,label:lb2,unit:aS(x.unit,20),dg:dg,ast:ast})}
var ch=o.chart&&typeof o.chart==='object'&&!Array.isArray(o.chart)?o.chart:null,yy=ch?strs(lst(ch.y)):[];if(!ch||!/^(line|bar)$/.test(str(ch.kind))||!yy.length||yy.length>(ch.kind==='line'?3:4)||yy.some(function(y,k){return!outs.some(function(q){return q.id===y})||yy.indexOf(y)!==k}))return null;
var chart={kind:str(ch.kind),x:str(ch.x),y:yy,title:aS(ch.title,60)||'Chart'};if(chart.kind==='line'&&!ins.some(function(q){return q.id===chart.x}))return null;
var pd=null;if(o.predict!==undefined){var q=o.predict;if(!q||typeof q!=='object')return null;var pi=ins.filter(function(z){return z.id===str(q.input)})[0],to=aN(q.to);if(!pi||!aS(q.ask,300)||!(to>=pi.mn&&to<=pi.mx&&to!==pi.df&&ong(to,pi.mn,pi.sp))||!outs.some(function(z){return z.id===str(q.output)}))return null;pd={ask:aS(q.ask,300),input:pi.id,to:to,output:str(q.output)}}
var nt=strs(lst(o.notice));if(nt.length<1||nt.length>3||nt.some(function(s){return s.length>300}))return null;
var ck=ol(o.checks);if(ck.length<3||ck.length>12)return null;var m={ins:ins,outs:outs,chart:chart,predict:pd,notice:nt,ck:[],ckOK:true};
for(i=0;i<ck.length;i++){var ci=ck[i].in,co=ck[i].out,tl=ck[i].tol===undefined?0.01:aN(ck[i].tol),v={},ks;if(!ci||typeof ci!=='object'||!co||typeof co!=='object'||!(tl>=0))return null;ins.forEach(function(z){v[z.id]=z.df});ks=Object.keys(ci);if(ks.some(function(k){var z=ins.filter(function(w){return w.id===k})[0];return!z||!isFinite(aN(ci[k]))||ci[k]<z.mn||ci[k]>z.mx}))return null;ks.forEach(function(k){v[k]=ci[k]});
var ok2=Object.keys(co),r=simRun(m,v),good=r.ok&&ok2.length>0&&ok2.every(function(k){return outs.some(function(z){return z.id===k})&&isFinite(aN(co[k]))&&Math.abs(r.out[k]-co[k])<=tl});m.ck.push({v:ci,e:co,r:r.ok?r.out:null,ok:good});if(!good)m.ckOK=false}
return m}
function mkPlace(k,o){var it=[],tg=[],sol=[],i,x,L=Object.create(null),L2=Object.create(null);
if(k==='match'){var p=ol(o.pairs);if(p.length<3||p.length>6)return null;for(i=0;i<p.length;i++){x=p[i];var l=aS(x.left,120),r=aS(x.right,120),w=aS(x.why,300);if(!l||!r||!w||L[l]||L2[r])return null;L[l]=1;L2[r]=1;tg.push({t:l,cap:1});it.push({t:r,w:w});sol.push(i)}return{items:it,targets:tg,sol:sol,verb:'goes with',help:'Select an item. Then select Put here under the one it goes with.',ih:'Items to match',th:'Matches'}}
var b=ol(o.buckets),bi=Object.create(null),q=ol(o.items),cn=[];if(k==="grid"&&b.length!==4)return null;if(b.length<2||b.length>4||q.length<4||q.length>10)return null;
for(i=0;i<b.length;i++){var id=str(b[i].id),lb3=aS(b[i].label,80);if(!/^[\w-]{1,20}$/.test(id)||bi[id]!==undefined||!lb3)return null;bi[id]=i;cn.push(0);tg.push({t:lb3,cap:99})}
for(i=0;i<q.length;i++){var t=aS(q[i].label,120),w2=aS(q[i].why,300),bk=bi[str(q[i].bucket)];if(!t||!w2||bk===undefined||L[t])return null;L[t]=1;cn[bk]++;it.push({t:t,w:w2});sol.push(bk)}
if(cn.some(function(z){return z===0}))return null;
return{items:it,targets:tg,sol:sol,verb:'goes in',help:'Select an item. Then select Put here under the group it belongs in.',ih:'Items to sort',th:'Groups'}}
function mkOrder(o){var q=ol(o.items),it=[],i,L=Object.create(null);if(q.length<3||q.length>8)return null;for(i=0;i<q.length;i++){var t=aS(q[i].label,120),w=aS(q[i].why,300);if(!t||!w||L[t])return null;L[t]=1;it.push({t:t,w:w})}return{items:it}}
function mkScen(o){var nd=ol(o.nodes),M2=Object.create(null),i,j,ends=0;if(nd.length<3||nd.length>10)return null;
for(i=0;i<nd.length;i++){var id=str(nd[i].id),tx=aS(nd[i].text,500)||(ol(nd[i].choices).length===0&&aS(nd[i].lesson,300)?'This path ends here.':'');if(!/^[\w-]{1,20}$/.test(id)||M2[id]||!tx)return null;var cs=ol(nd[i].choices);M2[id]={id:id,t:tx,end:cs.length===0,les:aS(nd[i].lesson,300),ch:[],raw:cs}}
for(i=0;i<nd.length;i++){var n=M2[str(nd[i].id)];if(n.end){ends++;continue}if(n.raw.length<2||n.raw.length>4)return null;for(j=0;j<n.raw.length;j++){var c=n.raw[j],lb4=aS(c.label,200),sy=aS(c.say,400),nx=str(c.next);if(!lb4||!sy||!M2[nx])return null;n.ch.push({l:lb4,s:sy,n:nx})}}
var st=str(o.start);if(!M2[st]||!ends)return null;var seen=Object.create(null);function dfs(id,d){if(d>12||seen[id]===1)return false;if(seen[id]===2)return true;seen[id]=1;var ok=M2[id].ch.every(function(c){return dfs(c.n,d+1)});seen[id]=2;return ok}if(!dfs(st,0))return null;ends=Object.keys(seen).filter(function(k){return M2[k].end}).length;return{nodes:M2,start:st,ends:ends}}
function mkEst(o){var an=aN(o.answer),tl=aN(o.tol),m={ask:aS(o.ask,400),unit:aS(o.unit,30),ans:an,tol:tl,low:aS(o.low,400),high:aS(o.high,400),why:aS(o.reasoning,600)};return m.ask&&m.low&&m.high&&m.why&&isFinite(an)&&tl>=0?m:null}
function mkPlan(o){var f=objs(o.fields),u=Object.create(null),r=[];if(f.length<2||f.length>12)return null;for(var i=0;i<f.length;i++){var id=str(f[i].id),l=aS(f[i].label,80);if(!/^[\w-]{1,30}$/.test(id)||id==='__proto__'||u[id]||!l)return null;u[id]=1;r.push({id:id,l:l,hp:aS(f[i].help,300),need:f[i].required===true})}return r.some(function(x){return x.need})?{f:r}:null}
function vagueTerms(text){var s=String(text||''),re=/\b(fast|easy|robust)\b/gi,out=[],m;while((m=re.exec(s)))out.push({word:m[0],start:m.index,end:m.index+m[0].length});return out}
function mkGantt(o){var tasks=objs(o.tasks),seen=Object.create(null),out=[],i;if(tasks.length<2||tasks.length>8)return null;for(i=0;i<tasks.length;i++){var id=str(tasks[i].id),title=aS(tasks[i].title,80),days=aN(tasks[i].days);if(!/^[\w-]{1,20}$/.test(id)||id==='__proto__'||seen[id]||!title||!(days>=1&&days<=30&&Math.floor(days)===days))return null;seen[id]=1;out.push({id:id,title:title,days:days,after:strs(tasks[i].after)})}for(i=0;i<out.length;i++)if(out[i].after.some(function(p){return !seen[p]||p===out[i].id}))return null;return{tasks:out}}
function medianOf(vals){var n=vals.length;if(!n)return NaN;return n%2?vals[(n-1)/2]:(vals[n/2-1]+vals[n/2])/2}
function summarizeSample(text){var raw=String(text||''),parts=[],i=0,token='',start=0;function flush(){if(!token)return;var n=Number(token);if(!isFinite(n)||!/^[-+]?(?:\d+\.?\d*|\.\d+)$/.test(token))return{ok:false,error:'Token '+parts.length+' at character '+(start+1)+' is not a finite number: '+token,at:start};parts.push(n);token=''}for(i=0;i<raw.length;i++){var ch=raw[i];if(/[\s,;]/.test(ch)){var bad=flush();if(bad)return bad}else{if(!token)start=i;token+=ch}}var last=flush();if(last)return last;if(parts.length<4)return{ok:false,error:'Type at least four finite numbers.',at:0};var vals=parts.slice().sort(function(a,b){return a-b}),n=vals.length,half=Math.floor(n/2),low=vals.slice(0,half),high=vals.slice(n%2?half+1:half),q1=medianOf(low),q3=medianOf(high),iqr=q3-q1,lo=q1-1.5*iqr,hi=q3+1.5*iqr;return{ok:true,n:n,median:medianOf(vals),q1:q1,q3:q3,iqr:iqr,lowFence:lo,highFence:hi,outliers:vals.filter(function(v){return v<lo||v>hi}),values:vals}}
function mkSample(o){return o&&typeof o==='object'?{kind:'sample'}:null}
function schedule(tasks){var by=Object.create(null),order=[],visiting=Object.create(null),done=Object.create(null),ids=[],i;arr(tasks).forEach(function(t){if(t&&typeof t.id==='string'){by[t.id]={id:t.id,title:str(t.title)||t.id,days:Number(t.days),after:arr(t.after).map(str)};ids.push(t.id)}});function visit(id){if(done[id])return true;if(visiting[id]||!by[id])return false;visiting[id]=1;var t=by[id],start=0;for(var j=0;j<t.after.length;j++){if(!visit(t.after[j]))return false;if(by[t.after[j]].finish>start)start=by[t.after[j]].finish}if(!(t.days>0)||!isFinite(t.days))return false;t.start=start;t.finish=start+t.days;visiting[id]=0;done[id]=1;order.push(id);return true}for(i=0;i<ids.length;i++)if(!visit(ids[i]))return{ok:false};var finish=0;order.forEach(function(id){if(by[id].finish>finish)finish=by[id].finish});return{ok:true,order:order,tasks:order.map(function(id){return by[id]}),finish:finish}}
var ACT=[],actBad=0,usedA=Object.create(null);
objs(D.activities).forEach(function(o){var id=str(o.id),ty=str(o.type),cl=strs(o.claims),a=null,m=null;
if(/^[\w-]{1,40}$/.test(id)&&id!=='__proto__'&&!usedA[id]&&Object.prototype.hasOwnProperty.call(AT,ty)&&cl.length>=1&&cl.length<=4&&cl.every(function(c){return VALID[c]})){
try{m=ty==='sim'?simNorm(o):(ty==='grid'||ty==='match'||ty==='sort')?mkPlace(ty,o):ty==='order'?mkOrder(o):ty==='scenario'?mkScen(o):ty==='plan'?mkPlan(o):ty==='gantt'?mkGantt(o):ty==='sample'?mkSample(o):mkEst(o)}catch(e){m=null}
a={id:id,type:ty,title:aS(o.title,80),goal:aS(o.goal,300),hint:aS(o.hint,300),dn:aS(o.done,300),claims:cl,m:m,raw:o};if(!m||!a.title||!a.goal||!a.hint)a=null}
if(a){usedA[id]=1;ACT.push(a)}else actBad++});
// A map with examples in all four quadrants can also teach placement.
// Leave items on either midline out, since they have no unique quadrant.
CH.forEach(function(c){
 ol(c.visual).slice(0,3).forEach(function(v,index){
  if(v.kind!=='map'||!aS(v.xlabel,30)||!aS(v.ylabel,30))return;
  var labels=[v.xlow||'Low',v.xhigh||'High'],buckets=[],id='grid-'+c._id.slice(0,30)+'-'+index;
  [v.yhigh||'High',v.ylow||'Low'].forEach(function(y){
   labels.forEach(function(x){buckets.push({id:String(buckets.length),label:x+' '+v.xlabel+' / '+y+' '+v.ylabel})})
  });
  var items=objs(v.items).filter(function(o){return isFinite(aN(o.x))&&isFinite(aN(o.y))&&o.x!==50&&o.y!==50}).map(function(o){
   return{label:o.label,bucket:String((o.x>50?1:0)+(o.y<50?2:0)),why:o.note||'Across '+o.x+' of 100, up '+o.y+' of 100.'}
  });
  var raw={items:items,buckets:buckets},model=mkPlace('grid',raw);
  if(!model||usedA[id])return;
  usedA[id]=1;
  ACT.push({id:id,type:'grid',title:'Place the examples: '+v.title,goal:'Place each example by '+v.xlabel+' across and '+v.ylabel+' up.',hint:'Use the chapter map. Items in the middle are left out.',dn:'All four groups match the map.',claims:[c._id],m:model,raw:raw})
 })
});
function simChart(m,vals,r){var c=m.chart,n,g,ti=c.title,al,tx=[],head,rows,fig;
if(c.kind==='bar'){if(!r.ok)return h('p',{text:'No chart: these inputs cannot be worked out.'});var it=c.y.map(function(id){var o=m.outs.filter(function(z){return z.id===id})[0];return{label:o.label+(o.unit?' ('+o.unit+')':''),value:r.out[id]}});if(it.some(function(z){return z.value<0}))return h('figure',{'class':'fig'},[h('figcaption',{text:ti}),h('p',{'class':'mu',text:'A bar chart cannot show a negative result, so only the table is shown.'}),tbl(['Result','Value'],it.map(function(z){return[z.label,nice(z.value)]}))]);var d=drawBars(it,'');
al='Bar chart of '+it.map(function(z){return z.label+' '+nice(z.value)}).join(', ')+'.';return h('figure',{'class':'fig'},[h('figcaption',{text:ti}),mkFig(d,ti,al),h('details',null,[h('summary',{text:'Read this chart as a table'}),tbl(['Result','Value'],it.map(function(z){return[z.label,nice(z.value)]}))])])}
var xi=m.ins.filter(function(z){return z.id===c.x})[0],N=21,xs=[],k,ser=c.y.map(function(id){return{o:m.outs.filter(function(z){return z.id===id})[0],ys:[]}}),all=[];
for(k=0;k<N;k++){var x=xi.mn+(xi.mx-xi.mn)*k/(N-1),vv={},rr;Object.keys(vals).forEach(function(q){vv[q]=vals[q]});vv[xi.id]=x;xs.push(x);rr=simRun(m,vv);ser.forEach(function(s){var y=rr.ok?rr.out[s.o.id]:null;s.ys.push(y);if(y!==null)all.push(y)})}
if(!all.length)return h('p',{text:'No chart: the formula cannot be worked out for these inputs.'});
var lo=Math.min.apply(null,all),hi=Math.max.apply(null,all),L=58,T0=14,W=326,H=168;if(lo===hi){lo-=1;hi+=1}if(!(hi-lo>0)||!isFinite(hi-lo))return h('p',{text:'No chart: the results are too far apart to draw.'});
function px(v){return L+(v-xi.mn)/(xi.mx-xi.mn)*W}function py(v){return T0+H-(v-lo)/(hi-lo)*H}
g=sv('g');g.append(sv('line',{x1:L,y1:T0,x2:L,y2:T0+H,'class':'va'}),sv('line',{x1:L,y1:T0+H,x2:L+W,y2:T0+H,'class':'va'}));
var xu=xi.unit&&xi.label.toLowerCase().indexOf(xi.unit.toLowerCase())<0?' ('+xi.unit+')':'',yl=ser.length===1?ser[0].o.label+(ser[0].o.unit?' ('+ser[0].o.unit+')':''):'Results';
g.append(svt(L-6,T0+H+5,'vm',nice(lo),'end',52),svt(L-6,T0+12,'vm',nice(hi),'end',52),svt(L,T0+H+23,'vm',nice(xi.mn),null,70),svt(L+W,T0+H+23,'vm',nice(xi.mx),'end',70),svt(L+W/2,T0+H+46,'vt',xi.label+xu,'middle',320),rot(16,T0+H/2,'vt',yl,'middle',H));
var cx=px(vals[xi.id]);g.append(sv('line',{x1:cx,y1:T0,x2:cx,y2:T0+H,'class':'vg'}));
ser.forEach(function(s,si){var seg=[],segs=[];s.ys.forEach(function(y,i){if(y===null){if(seg.length)segs.push(seg);seg=[]}else seg.push(px(xs[i]).toFixed(1)+','+py(y).toFixed(1))});if(seg.length)segs.push(seg);segs.forEach(function(sg){if(sg.length>1)g.append(sv('polyline',{points:sg.join(' '),'class':'s'+si}));else{var pp=sg[0].split(',');g.append(sv('circle',{cx:pp[0],cy:pp[1],r:3,'class':'vd'}))}});if(r.ok)g.append(sv('circle',{cx:cx,cy:py(r.out[s.o.id]),r:6,'class':'vc'}))});
al='Line chart. Across: '+xi.label+' from '+nice(xi.mn)+' to '+nice(xi.mx)+(xi.unit?' '+xi.unit:'')+'. '+ser.map(function(s){var v=s.ys.filter(function(y){return y!==null});return s.o.label+' goes from '+nice(v[0])+' to '+nice(v[v.length-1])+', lowest '+nice(Math.min.apply(null,v))+', highest '+nice(Math.max.apply(null,v))+(s.o.unit?' '+s.o.unit:'')+'.'}).join(' ')+(r.ok?' The marked point is at the current input.':'');
var lg=h('ul',{'class':'lg'},ser.map(function(s,si){return h('li',null,[sv('svg',{viewBox:'0 0 40 10','class':'lgs','aria-hidden':'true',focusable:'false'},[sv('line',{x1:2,y1:5,x2:38,y2:5,'class':'s'+si})]),s.o.label+(s.o.unit?' ('+s.o.unit+')':'')])}));
head=[xi.label+xu].concat(ser.map(function(s){return s.o.label+(s.o.unit?' ('+s.o.unit+')':'')}));rows=xs.map(function(x,i){return[nice(x)].concat(ser.map(function(s){return s.ys[i]===null?'cannot be worked out':nice(s.ys[i])}))});
return h('figure',{'class':'fig'},[h('figcaption',{text:ti}),mkFig({g:g,h:250},ti,al),lg,h('details',null,[h('summary',{text:'Read this chart as a table'}),tbl(head,rows)])])}
function mkSvg(r,ti,al){var n=++vid,s=sv('svg',{viewBox:'0 0 400 '+Math.round(r.h),role:'img','aria-labelledby':'vt'+n+' vd'+n,focusable:'false'},[sv('title',{id:'vt'+n}),sv('desc',{id:'vd'+n}),r.g]);s.childNodes[0].textContent=ti;s.childNodes[1].textContent=al;return s}
var PT={up:'it rose',down:'it fell',same:'it stayed about the same'};
function bSim(box,a,X){var m=a.m,vals={},pre=!m.predict,mv=false,els={},tm=null;function ann(){clearTimeout(tm);tm=setTimeout(function(){X.say(sum())},400)}
function base(){var o={};m.ins.forEach(function(i){o[i.id]=i.df});return o}
vals=base();
var res=h('dl',{'class':'facts'}),fig=h('div');
function fo(o,r){return o.label+' '+fx(r.out[o.id],o.dg)+(o.unit?' '+o.unit:'')}
var pin=ib('','Pin this run'),clearPin=ib('','Remove pin'),comparison=h('div',{'class':'comparison'}),pinned=null;
pin.onclick=function(){pinned=Object.assign({},vals);upd();X.say('Pinned for this visit. Change an input to compare runs.')};
clearPin.onclick=function(){pinned=null;upd();pin.focus();X.say('Pin removed.')};
function compare(r){
 pin.disabled=!r.ok;clearPin.hidden=!pinned;comparison.replaceChildren();
 if(!pinned)return;
 var before=simRun(m,pinned),rows=m.ins.map(function(i){return [i.label+' '+i.unit,pinned[i.id],vals[i.id]]});
 m.outs.forEach(function(o){rows.push([o.label+' '+o.unit,fx(before.out[o.id],o.dg),r.ok?fx(r.out[o.id],o.dg):'Unavailable'])});
 comparison.append(tbl(['Measure','Pinned','Current'],rows))
}
function upd(){m.ins.forEach(function(i){var e=els[i.id];e.rd.textContent=fx(vals[i.id],dp2(i.sp))+(i.unit?' '+i.unit:'');if(e.el){e.el.value=String(vals[i.id]);e.el.setAttribute('aria-valuetext',e.rd.textContent)}});
var r=simRun(m,vals);res.replaceChildren();m.outs.forEach(function(o){res.append(h('dt',{text:o.label}),h('dd',{text:r.ok?fx(r.out[o.id],o.dg)+(o.unit?' '+o.unit:''):'Cannot be worked out for these inputs. Change an input.'}))});
compare(r);fig.replaceChildren(simChart(m,vals,r));fitText(fig);if(pre&&mv)X.fin()}
function sum(){var r=simRun(m,vals);return(r.ok?m.outs.map(function(o){return fo(o,r)}).join('. ')+'.':'These inputs cannot be worked out. Change an input.')+(S.act[a.id]?' This activity is marked done.':'')}
var pd=m.predict;
if(pd){var pi=m.ins.filter(function(z){return z.id===pd.input})[0],po=m.outs.filter(function(z){return z.id===pd.output})[0],pr=h('div',{'class':'row'}),sk=h('button',{type:'button',text:'Skip the guess'});
var pf=h('fieldset',null,[h('legend',{text:'Predict first'}),h('p',{text:pd.ask}),h('p',{'class':'mu',text:'The test: set '+pi.label+' to '+pd.to+(pi.unit?' '+pi.unit:'')+', then watch '+po.label+'. Choose your guess before you see the result.'})]);
[['up','It rises'],['down','It falls'],['same','It stays about the same']].forEach(function(g){var b=h('button',{type:'button','aria-pressed':'false',text:g[1]});b.addEventListener('click',function(){guess(g[0],g[1].toLowerCase(),b)});pr.append(b)});
sk.addEventListener('click',function(){pre=true;clearTimeout(tm);X.say('Guess skipped. Use the inputs to explore.')});pr.append(sk);pf.append(pr);box.append(pf);
function guess(k,txt,b){clearTimeout(tm);var r0=simRun(m,base()),v1=base();v1[pd.input]=pd.to;var r1=simRun(m,v1);pre=true;if(!r0.ok||!r1.ok){X.say('This test cannot be worked out. Use the inputs to explore.');return}
var a0=r0.out[pd.output],a1=r1.out[pd.output],d=a1-a0,ac=Math.abs(d)<=Math.max(1e-9,Math.abs(a0)*0.005)?'same':(d>0?'up':'down');vals=v1;mv=true;
pr.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});upd();
X.say('You guessed: '+txt+'. '+pi.label+' went to '+pd.to+(pi.unit?' '+pi.unit:'')+'. '+po.label+' went from '+fx(a0,po.dg)+' to '+fx(a1,po.dg)+(po.unit?' '+po.unit:'')+', so '+PT[ac]+'. '+(k===ac?'Your guess matched.':'This time it did not match. Read What to notice below.')+(S.act[a.id]?' This activity is marked done.':''))}}
var cf=h('fieldset',null,[h('legend',{text:'Change the inputs'})]);
m.ins.forEach(function(i){var id='ci-'+i.id,rd=h('span',{'class':'rd','aria-hidden':'true'}),w=h('div',{'class':'ctl'}),e={rd:rd,el:null};els[i.id]=e;
function set(v){v=Math.min(i.mx,Math.max(i.mn,Math.round((v-i.mn)/i.sp)*i.sp+i.mn));vals[i.id]=parseFloat(v.toFixed(6))}
if(i.ctl==='stepper'){w.setAttribute('role','group');w.setAttribute('aria-labelledby',id);var dn=ib('minus','Decrease',{'aria-label':'Decrease '+i.label}),up=ib('plus','Increase',{'aria-label':'Increase '+i.label});
dn.addEventListener('click',function(){set(vals[i.id]-i.sp);mv=true;upd();ann()});up.addEventListener('click',function(){set(vals[i.id]+i.sp);mv=true;upd();ann()});w.append(h('span',{'class':'lab',id:id,text:i.label}),rd,h('div',{'class':'row'},[dn,up]))}
else{var el=h('input',{type:'range',id:id,min:i.mn,max:i.mx,step:i.sp,value:vals[i.id]});e.el=el;el.addEventListener('input',function(){vals[i.id]=Number(el.value);mv=true;upd()});el.addEventListener('change',ann);w.append(h('label',{'for':id,text:i.label}),el,rd)}
cf.append(w)});
box.append(cf,h('h2',{text:'Results'}),res,h('div',{'class':'row'},[pin,clearPin]),h('p',{'class':'mu',text:'Keep one run until you leave this activity.'}),comparison,h('h2',{text:c0(m)}),fig,h('h2',{text:'What to notice'}),ul(m.notice));
var good=m.ck.filter(function(z){return z.ok}).length;
box.append(h('details',null,[h('summary',{text:'How this simulation was checked ('+good+' of '+m.ck.length+' match)'}),h('p',{'class':'mu',text:'Each row sets the inputs and compares the result with a value worked out separately.'}),tbl(['Inputs','Expected','Worked out','Result'],m.ck.map(function(z){var f=function(o){return Object.keys(o).map(function(k){return k+' = '+o[k]}).join(', ')};return[f(z.v)||'start values',f(z.e),z.r?f(Object.keys(z.e).reduce(function(q,k){q[k]=fx(z.r[k],4);return q},{})):'cannot be worked out',z.ok?'matches':'does not match']}))]));
if(!m.ckOK)box.prepend(h('div',{'class':'note'},[h('strong',{text:'Warning: '}),'A built-in check of this simulation did not match. Do not rely on its numbers.']));
upd()}
function c0(m){return m.chart.kind==='bar'?'Chart of results':'Chart'}
function bPlace(box,a,X){var m=a.m,n=m.items.length,pl=[],sel=-1,fb=null,fk='',ord=perm(n,a.id),i;for(i=0;i<n;i++)pl.push(-1);
box.onkeydown=function(e){if(e.key==='Escape'&&sel>=0){var j=sel;sel=-1;fb=null;fk='i'+j;X.say('Nothing selected.');draw()}};
function draw(){box.replaceChildren();var un=ord.filter(function(j){return pl[j]<0}),pool=h('div',{'class':'row'});
un.forEach(function(j){var b=h('button',{type:'button','data-k':'i'+j,'aria-pressed':String(sel===j),text:m.items[j].t});b.addEventListener('click',function(){sel=sel===j?-1:j;fb=null;fk='i'+j;X.say(sel<0?'Nothing selected.':'Selected: '+m.items[j].t+'. Now choose Put here under a place.');draw()});if(a.type==='grid'){
 b.draggable=true;
 b.ondragstart=function(e){e.dataTransfer.setData('text/plain',String(j));box._drag=j};
 b.ondragend=function(){box._drag=null}
}pool.append(b)});
if(!un.length)pool.append(h('p',{'class':'mu',text:'All items are placed.'}));
box.append(h('p',{'class':'mu',text:m.help}),h('h2',{text:m.ih}),pool,h('h2',{text:m.th}));
var targets=box;
if(a.type==='grid'){targets=h('div',{'class':'kd-grid'});box.append(targets)}
m.targets.forEach(function(t,ti){var inn=ord.filter(function(j){return pl[j]===ti}),cd=h('section',{'class':'card'},[h('h3',{text:t.t})]);
if(inn.length){var u=h('ul',{'class':'bl'});inn.forEach(function(j){var b=h('button',{type:'button','data-k':'i'+j,'aria-label':m.items[j].t+', placed here. Select to take it back.',text:m.items[j].t});b.addEventListener('click',function(){pl[j]=-1;sel=j;fb=null;fk='i'+j;X.say(m.items[j].t+' taken back and selected. Choose where it goes.');draw()});u.append(h('li',null,[b]))});cd.append(u)}
else cd.append(h('p',{'class':'mu',text:'Empty.'}));
var pb=ib('plus','Put here',{'data-k':'t'+ti,'aria-label':'Put here in '+t.t});if(sel<0||inn.length>=t.cap)pb.disabled=true;
if(a.type==='grid'){
 cd.ondragover=function(e){if(Number.isInteger(box._drag))e.preventDefault()};
 cd.ondrop=function(e){e.preventDefault();if(Number.isInteger(box._drag)){sel=box._drag;box._drag=null;place()}}
}
pb.addEventListener('click',place);
function place(){var j=sel;pl[j]=ti;sel=-1;fb=null;var rest=ord.filter(function(z){return pl[z]<0});fk=rest.length?'i'+rest[0]:'chk';X.say(m.items[j].t+' put in '+t.t+'.');draw()}cd.append(pb);targets.append(cd)});
var ck=ib('check-circle','Check',{'data-k':'chk'}),rs=ib('arrow-counter-clockwise','Clear all');ck.addEventListener('click',check);rs.addEventListener('click',function(){for(var z=0;z<n;z++)pl[z]=-1;sel=-1;fb=null;fk='i'+ord[0];X.say('All items cleared.');draw()});
box.append(h('div',{'class':'row'},[ck,rs]));
if(fb)box.append(h('h2',{text:'Feedback'}),h('ul',{'class':'fbl'},fb.map(function(f){return h('li',{text:f})})));
if(fk){var e=box.querySelector('[data-k="'+fk+'"]');if(e&&!e.disabled)e.focus();fk=''}}
function check(){var ok=0,L=[];ord.forEach(function(j){var it=m.items[j],t=m.targets[m.sol[j]];if(pl[j]<0)L.push('Not placed yet: '+it.t+'.');else if(pl[j]===m.sol[j]){ok++;L.push('Right: '+it.t+' '+m.verb+' '+t.t+'. '+it.w)}else L.push('Not yet: '+it.t+' does not go with '+m.targets[pl[j]].t+'. It '+m.verb+' '+t.t+'. '+it.w)});
fb=L;fk='chk';var nw=ok===n&&X.fin();X.say(ok+' of '+n+' are in the right place.'+(ok===n?' '+a.dn+(nw?' This activity is now marked done.':''):' Read the feedback, then move the ones that are not yet right.'));draw()}
draw()}
function bOrder(box,a,X){var m=a.m,n=m.items.length,cur=perm(n,a.id),fb=null,fk='';
function draw(){box.replaceChildren();box.append(h('p',{'class':'mu',text:'Use Move up and Move down to put the steps in order. Then select Check.'}));var ol=h('ol',{'class':'ord'});
cur.forEach(function(j,p){var up=ib('caret-up','Move up',{'data-k':'u'+j,'aria-label':'Move up: '+m.items[j].t}),dn=ib('caret-down','Move down',{'data-k':'d'+j,'aria-label':'Move down: '+m.items[j].t});if(p===0)up.disabled=true;if(p===n-1)dn.disabled=true;
function mvv(d){var t=cur[p];cur[p]=cur[p+d];cur[p+d]=t;fb=null;fk=(d<0?'u':'d')+j;X.say(m.items[j].t+' moved to place '+(p+d+1)+' of '+n+'.');draw()}
up.addEventListener('click',function(){mvv(-1)});dn.addEventListener('click',function(){mvv(1)});ol.append(h('li',null,[h('p',{text:m.items[j].t}),h('div',{'class':'row'},[up,dn])]))});
var ck=ib('check-circle','Check',{'data-k':'chk'});ck.addEventListener('click',check);box.append(ol,h('div',{'class':'row'},[ck]));
if(fb)box.append(h('h2',{text:'Feedback'}),h('ul',{'class':'fbl'},fb.map(function(f){return h('li',{text:f})})));
if(fk){var e=box.querySelector('[data-k="'+fk+'"]');if(!e||e.disabled)e=box.querySelector('[data-k="'+(fk.charAt(0)==='u'?'d':'u')+fk.slice(1)+'"]');if(e&&!e.disabled)e.focus();fk=''}}
function check(){var ok=0,L=[];cur.forEach(function(j,p){var it=m.items[j];if(j===p){ok++;L.push('Right: place '+(p+1)+' is '+it.t+'. '+it.w)}else L.push('Not yet: '+it.t+' is at place '+(p+1)+'. It comes at place '+(j+1)+'. '+it.w)});fb=L;fk='chk';var nw=ok===n&&X.fin();X.say(ok+' of '+n+' are in the right place.'+(ok===n?' '+a.dn+(nw?' This activity is now marked done.':''):' Read the feedback, then move the steps that are not yet right.'));draw()}
draw()}
function bScen(box,a,X){var m=a.m,cur=m.start,hist=[],seen=Object.create(null),fk='';
function draw(){box.replaceChildren();hist.forEach(function(s){box.append(h('div',{'class':'ex'},[h('p',{text:s.t}),h('p',null,[h('strong',{text:'You chose: '}),s.l]),h('p',{'class':'mu',text:s.s})]))});var nd=m.nodes[cur];
if(nd.end){seen[cur]=1;box.append(h('h2',{text:'Where this path ended'}),h('p',{text:nd.t}));if(nd.les)box.append(lead('Lesson',nd.les,'rule'));var nw=X.fin(),ag=ib('arrow-counter-clockwise','Try another path',{'data-k':'again'});ag.addEventListener('click',function(){cur=m.start;hist=[];fk='c0';X.say('Back at the start.');draw()});
box.append(h('p',{'class':'mu',text:'Endings seen in this visit: '+Object.keys(seen).length+' of '+m.ends+'.'}),h('div',{'class':'row'},[ag]));X.say('This path ended. '+a.dn+(nw?' This activity is now marked done.':''));fk='again'}
else{box.append(h('p',{text:nd.t}),h('h2',{text:'What do you do?'}));var rw=h('div',{'class':'row stack'});nd.ch.forEach(function(c,k){var b=h('button',{type:'button','data-k':'c'+k,text:c.l});b.addEventListener('click',function(){hist.push({t:nd.t,l:c.l,s:c.s});recPath(a.id,nd.id,c.n);cur=c.n;fk='c0';X.say(c.s);draw()});rw.append(b)});box.append(rw)}
var pm=pathMap(m,a);if(pm)box.append(pm);
if(fk){var e=box.querySelector('[data-k="'+fk+'"]');if(e)e.focus();fk=''}}
draw()}
function estNum(t){var s=String(t).replace(/\s/g,'');if(s==='')return NaN;if(/^[+-]?[1-9]\d{0,2}(,\d{3})+(\.\d+)?$/.test(s))s=s.replace(/,/g,'');else if(/^[+-]?\d*,\d+$/.test(s))s=s.replace(',','.');return /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(s)?Number(s):NaN}
function bEst(box,a,X){var m=a.m,inp=h('input',{type:'text',inputmode:'decimal',autocomplete:'off',id:'est-in','aria-describedby':'est-u'}),out=h('div'),ck=ib('check-circle','Check my estimate'),dn=false;
function go2(){var v=estNum(inp.value);if(!isFinite(v)){X.say('Type a number first, for example 12.5.');return}
var cl=Math.abs(v-m.ans)<=m.tol+1e-9,u=m.unit?' '+m.unit:'';out.replaceChildren(h('p',null,[h('strong',{text:'Your estimate: '}),v+u]),h('p',null,[h('strong',{text:'Answer: '}),m.ans+u]),h('p',{text:cl?'Close enough: within '+m.tol+u+' of the answer.':(v<m.ans?m.low:m.high)}),lead('How to get there',m.why,'rule'));
var nw=cl?X.fin():false;X.say((cl?'Close enough. ':(v<m.ans?'Lower than the answer. ':'Higher than the answer. '))+a.dn+(nw?' This activity is now marked done.':''))}
ck.addEventListener('click',go2);inp.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();go2()}});
box.append(h('p',{text:m.ask}),h('div',{'class':'row'},[h('label',{'for':'est-in',text:'Your estimate'}),inp,h('span',{id:'est-u',text:m.unit})]),h('div',{'class':'row'},[ck]),out)}
function planKey(a){return ID+'.plan.'+a.id}
var PRF=Object.create(null),PLR=Object.create(null),plCut=0;
window.addEventListener('storage',function(e){try{if(e.key===null){Object.keys(PLR).forEach(function(k){PLR[k]()});return}if(PLR[e.key])PLR[e.key]()}catch(x){}});
function pget(k){if(k in PM)return PM[k];var r=sread(k);if(r===undefined){PRF[k]=1;return null}delete PRF[k];return r}
function mergePlan(r,s){try{var a=JSON.parse(r),b=JSON.parse(s);if(a&&typeof a==='object'&&!Array.isArray(a)&&b&&typeof b==='object'&&!Array.isArray(b)){Object.keys(a).forEach(function(f){if(safeKey(f)&&typeof a[f]==='string'&&a[f]&&!(typeof b[f]==='string'&&b[f].trim()))b[f]=a[f]});return JSON.stringify(b)}}catch(e){}return s}
function pset(k,s){if(PRF[k]){var r=sread(k);if(r===undefined){PM[k]=s;return false}delete PRF[k];if(r!==null)s=mergePlan(r,s)}var ok=sset(k,s);if(ok)delete PM[k];else PM[k]=s;return ok}
function pdel(k){delete PRF[k];sdel(k);if(sread(k)===null){delete PM[k];return true}PM[k]=null;return false}
function planGet(a){var o=null;try{o=JSON.parse(pget(planKey(a)))}catch(e){}var r=Object.create(null);if(o&&typeof o==='object'&&!Array.isArray(o))a.m.f.forEach(function(x){if(typeof o[x.id]==='string')r[x.id]=o[x.id].slice(0,4000)});return r}
function planText(a,v){var t=[a.title,'Written: '+today(),''];a.m.f.forEach(function(x){t.push(x.l);t.push((v[x.id]||'').trim()||'(not filled in)');t.push('')});return t.join(String.fromCharCode(10))}
function bPlan(box,a,X){var v=planGet(a),tas=[],base=Object.create(null),sv=h('p',{'class':'mu',role:'status'});if(PRF[planKey(a)])sv.textContent='This browser would not let this guide read your saved plan, so it is not shown. Your saved plan was not erased. What you type is kept on this page until a read works. Use Download my plan to keep a copy.';
box.append(h('p',{text:'Type in each box. Your plan is kept in this browser as you type, and nothing is sent anywhere. Boxes marked needed are required for a complete plan.'}));
a.m.f.forEach(function(x,i){var tid='pl-'+x.id,hid=tid+'-h',ta=h('textarea',{id:tid,name:x.id,rows:'3',maxlength:'4000'});if(x.hp)ta.setAttribute('aria-describedby',hid);ta.value=v[x.id]||'';ta.style.width='100%';ta.style.boxSizing='border-box';ta.style.font='inherit';ta.style.fontSize='1rem';ta.style.padding='.5rem';ta.style.minHeight='5.5rem';ta.style.color='inherit';ta.style.background='transparent';ta.style.border='1px solid currentColor';ta.style.borderRadius='6px';tas.push([x,ta]);
box.append(h('div',{'class':'q'},[h('label',{'for':tid},[h('strong',{text:(i+1)+'. '+x.l+(x.need?' (needed)':'')})]),x.hp?h('p',{'class':'mu',id:hid,text:x.hp}):null,ta]))});
function cur(){var o={};tas.forEach(function(p){o[p[0].id]=p[1].value});return o}
a.m.f.forEach(function(x){base[x.id]=v[x.id]||''});
function stored(){var raw=pget(planKey(a)),s=null,bad=false;if(raw!==null&&raw!==undefined){try{s=JSON.parse(raw)}catch(e){}if(!s||typeof s!=='object'||Array.isArray(s)){s=null;bad=true}}return{s:s,bad:bad,raw:raw}}
function adopt(m,o,ok){tas.forEach(function(p){var f=p[0].id,t=p[1],nv=typeof m[f]==='string'?m[f].slice(0,4000):'';if(o[f]!==base[f]){if(ok)base[f]=o[f];return}if(t.value!==nv){var s0=t.selectionStart,e0=t.selectionEnd;t.value=nv;if(document.activeElement===t){try{t.setSelectionRange(Math.min(s0,nv.length),Math.min(e0,nv.length))}catch(x){}}}base[f]=nv})}
function refresh(){if(!tas.length||!tas[0][1].isConnected){delete PLR[planKey(a)];return}var st=stored(),o=cur(),was=JSON.stringify(o);adopt(st.s||{},o,false);if(JSON.stringify(cur())!==was)sv.textContent='Your plan was changed in another tab. Boxes you are not typing in now show the newest text.'}
PLR[planKey(a)]=refresh;
var pbad=false;function keep(say){var o=cur(),st=stored(),m=o,ok,kept='';if(PRF[planKey(a)]){ok=pset(planKey(a),JSON.stringify(o))}else{m={};if(st.s)Object.keys(st.s).forEach(function(k){if(safeKey(k)&&typeof st.s[k]==='string')m[k]=st.s[k]});if(st.bad&&sset(planKey(a)+'_backup_'+Date.now(),String(st.raw)))kept=' A copy of the unreadable saved plan was kept.';a.m.f.forEach(function(x){if(o[x.id]!==base[x.id])m[x.id]=o[x.id]});ok=pset(planKey(a),JSON.stringify(m));adopt(m,o,ok)}var miss=a.m.f.filter(function(x){return x.need&&!(m[x.id]||'').trim()});sv.textContent=ok?(miss.length?'Saved in this browser. Still needed: '+miss.map(function(x){return x.l}).join(', ')+'.':'Saved in this browser. Your plan has every needed part.'):'This browser would not save your plan. Use Download my plan to keep a copy.';if(kept)sv.textContent+=kept;
if(ok&&pbad&&!say)X.say(sv.textContent);pbad=!ok;if(say){var nw=(ok&&!miss.length)?X.fin():false;X.say(sv.textContent+(nw?' '+a.dn+' This activity is now marked done.':''))}return ok}
tas.forEach(function(p){p[1].addEventListener('input',function(){keep(false)});p[1].addEventListener('blur',function(){refresh()})});
var b1=ib('floppy-disk','Save my plan'),b2=ib('download-simple','Download my plan'),b3=ib('printer','Print my plan'),b4=ib('trash','Clear my plan');
b1.addEventListener('click',function(){keep(true)});
b2.addEventListener('click',function(){keep(false);var b=new Blob([planText(a,cur())],{type:'text/plain'}),u=URL.createObjectURL(b),l=h('a',{href:u,download:'plan-'+ID+'.txt'});document.body.append(l);l.click();l.remove();setTimeout(function(){URL.revokeObjectURL(u)},1000);X.say('Downloaded. Look for plan-'+ID+'.txt in your Downloads folder.')});
b3.addEventListener('click',function(){keep(false);window.print()});
b4.addEventListener('click',function(){if(!window.confirm('Clear every box of your plan? This cannot be undone.'))return;var gone=pdel(planKey(a));tas.forEach(function(p){p[1].value='';base[p[0].id]=''});var cm=gone?'Your plan was cleared.':'The boxes are empty here, but this browser would not remove the saved copy, so your plan may return when you reload.';sv.textContent=cm;X.say(cm)});
box.append(h('div',{'class':'row'},[b1,b2,b3,b4]),sv);
if(a.raw&&a.raw.lint){var lintBtn=ib('','Check wording'),lintOut=h('div',{'class':'kd-lint',role:'status'});function showLint(){var text=tas[0][1].value,hits=vagueTerms(text),preview=h('p',{'class':'kd-lint-text'});var at=0;hits.forEach(function(hit){if(hit.start>at)preview.append(document.createTextNode(text.slice(at,hit.start)));var mark=h('mark',{text:text.slice(hit.start,hit.end)});preview.append(mark);at=hit.end});if(at<text.length)preview.append(document.createTextNode(text.slice(at)));lintOut.replaceChildren(h('p',{text:hits.length?('Flagged '+hits.map(function(z){return z.word}).join(', ')+'. Give a number or a testable result. The draft is unchanged.'):'No flagged words. The draft is unchanged.'}),preview)}lintBtn.addEventListener('click',showLint);box.append(h('div',{'class':'row'},[lintBtn]),lintOut)}
if(Object.keys(v).length)keep(false)}
function bGantt(box,a,X){var tasks=a.m.tasks.map(function(t){return{id:t.id,title:t.title,days:t.days,after:t.after.slice()}}),last=null,status=h('p',{role:'status','class':'mu'}),out=h('div');function draw(){out.replaceChildren();if(!last||!last.ok){status.textContent=last&&!last.ok?'This order has a cycle, so the last valid schedule stays.':'Enter whole days for each task.';return}status.textContent='Project finish: '+last.finish+' day'+(last.finish===1?'':'s')+'.';var table=tbl(['Task','Start day','Finish day','After'],last.tasks.map(function(t){return[t.title,t.start,t.finish,t.after.join(', ')||'none']}));var bars=h('div',{'class':'kd-gantt'});last.tasks.forEach(function(t){var row=h('div',{'class':'kd-gantt-row'}),bar=h('span',{'class':'kd-bar'});bar.style.marginLeft=(last.finish?t.start/last.finish*70:0)+'%';bar.style.width=(last.finish?Math.max(8,t.days/last.finish*70):8)+'%';row.append(h('span',{text:t.title}),bar);bars.append(row)});out.append(h('h2',{text:'Schedule'}),table,h('h2',{text:'Bars'}),bars)}
function run(){var next=schedule(tasks);if(next.ok)last=next;else if(!last||!last.ok)last=next;draw();if(!next.ok)X.say('That dependency order has a cycle. The last valid schedule is still shown.');else{X.fin();X.say(status.textContent)}}
box.append(h('p',{text:'Set the days for each task. A task starts when every predecessor has finished. Parallel tasks with no predecessors share the same start.'}));
tasks.forEach(function(t){var id='gd-'+t.id,inp=h('input',{type:'number',id:id,min:'1',max:'30',step:'1',value:String(t.days)});inp.addEventListener('change',function(){var v=inp.valueAsNumber;if(!(v>=1&&v<=30&&Math.floor(v)===v)){inp.value=String(t.days);X.say('Days must be a whole number from 1 to 30.');return}t.days=v;run()});box.append(h('label',{'class':'kd-choice','for':id},[t.title,inp]))});
var follow=h('input',{type:'checkbox',id:'gd-follow'});follow.checked=tasks.some(function(t){return t.after.length});follow.addEventListener('change',function(){var b=tasks.filter(function(t){return t.id==='b'})[0];if(b)b.after=follow.checked?['a']:[];run()});
var cycle=ib('','Try a cycle');cycle.addEventListener('click',function(){var snap=tasks.map(function(t){return{id:t.id,title:t.title,days:t.days,after:t.after.slice()}}),aTask=tasks.filter(function(t){return t.id==='a'})[0],bTask=tasks.filter(function(t){return t.id==='b'})[0];if(!aTask||!bTask){X.say('This schedule has no pair of tasks to cycle.');return}aTask.after=['b'];bTask.after=['a'];var bad=schedule(tasks);tasks.splice(0,tasks.length);snap.forEach(function(t){tasks.push(t)});last=schedule(tasks);draw();X.say(bad.ok?'Unexpected cycle result.':'That dependency order has a cycle. The last valid schedule is still shown.')});
box.append(h('label',{'class':'kd-choice'},['B starts after A',follow]),h('div',{'class':'row'},[cycle]),status,out);run()}
function bSample(box,a,X){var ta=h('textarea',{id:'sample-text',rows:'3','aria-label':'Numbers to summarize'}),st=h('p',{role:'status','class':'mu'}),out=h('div'),go=ib('','Summarize sample');
function fmt(n){return isFinite(n)?(Math.round(n*10)/10).toString():'unavailable'}
function drawBox(sum){var svg=sv('svg',{viewBox:'0 0 320 90',role:'img','aria-label':'Box plot of the pasted sample'}),min=sum.values[0],max=sum.values[sum.values.length-1],span=max-min||1;function x(v){return 20+(v-min)/span*280}svg.append(sv('line',{x1:x(min),y1:45,x2:x(max),y2:45,stroke:'currentColor'}),sv('rect',{x:x(sum.q1),y:25,width:Math.max(2,x(sum.q3)-x(sum.q1)),height:40,fill:'none',stroke:'currentColor'}),sv('line',{x1:x(sum.median),y1:25,x2:x(sum.median),y2:65,stroke:'currentColor'}));sum.outliers.forEach(function(v){svg.append(sv('circle',{cx:x(v),cy:45,r:4,fill:'currentColor'}))});return svg}
function run(){var sum=summarizeSample(ta.value);out.replaceChildren();if(!sum.ok){st.textContent=sum.error;return}st.textContent='Median '+fmt(sum.median)+'. Q1 '+fmt(sum.q1)+'. Q3 '+fmt(sum.q3)+'. Lower fence '+fmt(sum.lowFence)+'. Upper fence '+fmt(sum.highFence)+'. Outliers: '+(sum.outliers.length?sum.outliers.map(fmt).join(', '):'none')+'.';out.append(h('dl',null,[h('dt',{text:'Median'}),h('dd',{text:fmt(sum.median)}),h('dt',{text:'Q1'}),h('dd',{text:fmt(sum.q1)}),h('dt',{text:'Q3'}),h('dd',{text:fmt(sum.q3)}),h('dt',{text:'Upper fence'}),h('dd',{text:fmt(sum.highFence)}),h('dt',{text:'Flagged values'}),h('dd',{text:sum.outliers.length?sum.outliers.map(fmt).join(', '):'none'})]),drawBox(sum),h('p',{text:'Box from Q1 to Q3, line at the median, points outside the fences.'}));X.fin()}
go.addEventListener('click',run);box.append(h('p',{text:'Paste numbers separated by spaces or commas. Quartiles use the median of each half. An odd sample leaves the overall median out of both halves.'}),ta,h('div',{'class':'row'},[go]),st,out)}
var BUILD={grid:bPlace,sim:bSim,match:bPlace,sort:bPlace,order:bOrder,scenario:bScen,estimate:bEst,plan:bPlan,gantt:bGantt,sample:bSample};
function playPage(m){m.append(h('h1',{text:lb('play','Practice and Play')}),h('p',{text:'Try the ideas in small activities. Nothing is timed and nothing counts against you. Each activity links to the chapter that teaches it.'}));
if(ACT.length)m.append(h('p',{'class':'mu',text:'Activities done: '+counts(S).ad+' of '+ACT.length+'.'}));
if(actBad)m.append(h('div',{'class':'note',text:actBad+(actBad>1?' activities could not be shown. Ask the AI that made this file to fix them.':' activity could not be shown. Ask the AI that made this file to fix it.')}));
ACT.forEach(function(a){m.append(h('section',{'class':'card'},[h('h2',null,[h('a',{href:'#a-'+a.id,text:a.title})]),h('p',{'class':'mu',text:AT[a.type][0]+'. '+(S.act[a.id]?'Done.':'Not done yet.')}),h('p',{text:a.goal})]))})}
function actView(m,id){var a=ACT.filter(function(x){return'a-'+x.id===id})[0];if(!a){nfCh(m);return}
var ds=h('p',{'class':'mu'}),k=ACT.indexOf(a),st=h('p',{role:'status','class':'mu sr2'});function dtx(){ds.textContent=AT[a.type][0]+'. '+(S.act[a.id]?'Done.':'Not done yet.')}dtx();
var X={bad:false,ok:false,rec:function(){if(!X.bad&&!volatile)return;if(save()){if(X.bad){X.bad=false;X.ok=true;dtx();st.textContent='Your done mark is now saved in this browser.'}}else if(S.act[a.id])X.bad=true},say:function(t){X.rec();var pre=X.ok?'Your done mark is now saved in this browser. ':'';X.ok=false;st.textContent=pre+(X.bad?t.replace('This activity is now marked done.','Marked done on this page only.')+' This browser would not save it. Use Save progress file.':t)},fin:function(){if(S.act[a.id]){X.rec();return false}S.act[a.id]=true;var hit=award(25),ok=save();joyChip();cheer(hit?'Daily goal reached!':'Activity done. +25 points.',true);dtx();X.bad=!ok;if(!ok){ds.textContent+=' This browser would not save it. Use Save progress file.';st.textContent='Marked done on this page only. This browser would not save it. Use Save progress file.'}return true}};
m.append(h('h1',{text:a.title}),ds,lead('Goal',a.goal,'goal'));
var tl=[];a.claims.forEach(function(c){var cid=c.split(':')[0],ch=CH.filter(function(z){return z._id===cid})[0];if(ch&&!tl.some(function(z){return z.id===cid}))tl.push({id:cid,t:str(ch.title)||cid})});
var tp=h('p',null,['Taught in: ']);tl.forEach(function(z,i){if(i)tp.append(', ');tp.append(h('a',{href:'#c-'+z.id,text:z.t}))});m.append(tp);
var box=h('div',{'class':'act'});m.append(st,box);BUILD[a.type](box,a,X);
var hn=h('details',null,[h('summary',{text:'Hint'}),h('p',{text:a.hint})]);m.append(hn);
var rs=ib('arrow-counter-clockwise','Start over'),row=h('div',{'class':'row navrow'},[rs,h('a',{'class':'btn',href:'#play',text:'All activities'})]);
rs.addEventListener('click',function(){box.replaceChildren();BUILD[a.type](box,a,X);X.say('Started over. Your done mark stays.');var f=box.querySelector('button,input');if(f)f.focus()});
if(k<ACT.length-1)row.append(h('a',{'class':'btn primary',href:'#a-'+ACT[k+1].id,text:'Next activity'}));m.append(row)}
function dl(name,text,type){var b=text instanceof Blob?text:new Blob([text],{type:type||'application/json'}),u=URL.createObjectURL(b),a=h('a',{href:u,download:name});document.body.append(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(u)},1000)}
var SVP=['fill','stroke','stroke-width','stroke-dasharray','opacity'],SVF=['font-family','font-size','font-weight','text-anchor'];
function svgText(svg){
 var vb=(svg.getAttribute('viewBox')||'').trim().split(/\s+/).map(Number);
 if(vb.length!==4||vb.some(function(n){return!isFinite(n)})||vb[2]<=0||vb[3]<=0)return null;
 var c=svg.cloneNode(true),src=[svg].concat([].slice.call(svg.querySelectorAll('*'))),dst=[c].concat([].slice.call(c.querySelectorAll('*'))),drop=[];
 src.forEach(function(e,i){
  var d=dst[i],t=e.tagName.toLowerCase();
  if(!/^(svg|g|rect|line|polyline|polygon|circle|path|text|title|desc)$/.test(t)||e.hasAttribute('hidden')||e.getAttribute('aria-hidden')==='true'){if(i)drop.push(d);return}
  Array.from(d.attributes).forEach(function(a){if(/^(on|class$|style$|focusable$|xlink:|href)/i.test(a.name))d.removeAttribute(a.name)});
  if(i&&t!=='title'&&t!=='desc'){var cs=getComputedStyle(e);SVP.forEach(function(p){d.setAttribute(p,cs.getPropertyValue(p))});if(t==='text')SVF.forEach(function(p){d.setAttribute(p,cs.getPropertyValue(p))})}
 });
 drop.forEach(function(d){d.remove()});
 c.setAttribute('width',String(vb[2]));c.setAttribute('height',String(vb[3]));
 var bg=sv('rect',{x:vb[0],y:vb[1],width:vb[2],height:vb[3],fill:getComputedStyle(document.body).backgroundColor,stroke:'none'}),g0=c.querySelector('g');
 if(g0)c.insertBefore(bg,g0);else c.append(bg);
 return '<?xml version="1.0" encoding="UTF-8"?>\n'+new XMLSerializer().serializeToString(c).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g,'')+'\n'
}
function exportFigure(svg){var t=svgText(svg);return t?new Blob([t],{type:'image/svg+xml'}):null}
function figPng(svg,done){
 var t=svgText(svg);if(!t){done(null);return}
 var vb=svg.getAttribute('viewBox').trim().split(/\s+/).map(Number),im=new Image();
 im.onload=function(){try{var cv=document.createElement('canvas');cv.width=Math.round(vb[2]*2);cv.height=Math.round(vb[3]*2);var cx=cv.getContext('2d');if(!cx){done(null);return}cx.drawImage(im,0,0,cv.width,cv.height);cv.toBlob(function(b){done(b)},'image/png')}catch(e){done(null)}};
 im.onerror=function(){done(null)};
 im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(t)
}
function figTools(svg,ti){
 var nm=(ID+'-'+(slug(ti)||'picture')).slice(0,80),st=h('p',{role:'status','class':'mu'}),a=ib('','Download SVG',{'aria-label':'Download SVG, '+ti}),b=ib('','Download PNG',{'aria-label':'Download PNG, '+ti});
 a.addEventListener('click',function(){var bl=exportFigure(svg);if(!bl){st.textContent='This picture could not be saved.';return}dl(nm+'.svg',bl);st.textContent='Download started: '+nm+'.svg'});
 b.addEventListener('click',function(){st.textContent='Making the picture.';figPng(svg,function(bl){if(!bl){st.textContent='This picture could not be saved as PNG. Try SVG.';return}dl(nm+'.png',bl);st.textContent='Download started: '+nm+'.png'})});
 return h('div',{'class':'row'},[a,b,st])
}
function mkFig(r,ti,al){var s=mkSvg(r,ti,al);return h('div',null,[s,figTools(s,ti)])}
function reviewCalendar(days){
 var C=globalThis.OmnCalendar;if(!C||!days.length)return null;
 try{return C.calendarText(days.map(function(d){return{uid:'kd-'+ID+'-review-day-'+d.n+'@omnevum.local',date:d.date,title:'Review the Self-Test: '+(str(M.title)||ID)+' (day '+d.n+')',description:'Open the guide and use the Self-Test or Practice What You Missed.'}}))}catch(e){return null}
}
function careCalendar(items){
 var C=globalThis.OmnCalendar;if(!C||!items.length)return null;
 try{return C.calendarText(items.map(function(t){return{uid:'kd-'+ID+'-care-'+t.id+'@omnevum.local',date:addDays(t.last,t.days),title:'Care: '+t.title,description:'Last done '+t.last+'. Repeat after '+t.days+' days. This entry is the next due day only.'}}))}catch(e){return null}
}
function reviewTools(m){
 var days=[1,3,7,21].filter(function(n){return S.rev.indexOf(n)<0}).map(function(n){return{n:n,date:addDays(S.first,n)}}),st=h('p',{role:'status','class':'mu'}),b=ib('','Download review days (.ics)');
 if(!globalThis.OmnCalendar)return;
 b.disabled=!days.length;
 b.addEventListener('click',function(){var t=reviewCalendar(days);if(!t){st.textContent='The calendar file could not be made.';return}dl('review-plan-'+ID+'.ics',t,'text/calendar');st.textContent='Download started: review-plan-'+ID+'.ics. Open it in your calendar app.'});
 m.append(h('div',{'class':'row'},[b]),days.length?st:h('p',{role:'status','class':'mu',text:'Every review day is marked reviewed, so there is nothing to add to a calendar.'}),st.parentNode?null:null)
}
function deckRows(items){
 function cell(t){var x=String(t==null?'':t).replace(/\r\n?/g,'\n');if(/^[=+\-@\t#]/.test(x))x=' '+x;return /[\t\n"]/.test(x)?'"'+x.replace(/"/g,'""')+'"':x}
 return '#separator:tab\n#html:false\n#tags column:3\n#guid column:4\n'+items.map(function(o){return[cell(o.front),cell(o.back),String(o.tags||'').replace(/[^\w -]+/g,'_'),String(o.guid||'').replace(/[^\w-]+/g,'_')].join('\t')+'\n'}).join('')
}
function deckTools(m){
 if(!QS.length&&!G.length)return;
 var st=h('p',{role:'status','class':'mu'}),row=h('div',{'class':'row'});
 m.append(h('h2',{text:'Flashcards for Anki'}),h('p',{'class':'mu',text:'Save questions or glossary terms as a tab-separated text file. In Anki, choose File, Import. The file is plain text.'}));
 function add(label,name,rows){var b=ib('',label);b.addEventListener('click',function(){dl(name,deckRows(rows()),'text/tab-separated-values');st.textContent='Download started: '+name});row.append(b)}
 if(QS.length)add('Download questions (TSV)','questions-'+ID+'.tsv',function(){return QS.map(function(q){var c=q.id.split(':')[0];return{front:q.q,back:q.a+(q.ref?'\n\nTo review: '+q.ref:''),tags:ID+' '+c,guid:ID+'-'+q.id.replace(':','-')}})});
 if(G.length)add('Download glossary (TSV)','glossary-'+ID+'.tsv',function(){return glQs().map(function(q){return{front:q.q,back:q.a,tags:ID+' glossary',guid:ID+'-'+q.id}})});
 m.append(row,st)
}
function cleanPaths(n,o){
 pick(o.paths,n.paths,function(v){
  var seen=Object.create(null),out=[];
  arr(v).forEach(function(p){if(out.length<80&&Array.isArray(p)&&p.length===2&&typeof p[0]==='string'&&typeof p[1]==='string'&&NODEID.test(p[0])&&NODEID.test(p[1])&&!seen[p[0]+'>'+p[1]]){seen[p[0]+'>'+p[1]]=1;out.push([p[0],p[1]])}});
  return out.length?out:undefined
 })
}
function cleanExam(n,o){
 var x=o.exam;if(!x||typeof x!=='object'||!validTime(x.t0)||EXM.indexOf(x.min)<0)return;
 var ids=Array.from(new Set(arr(x.ids).filter(function(i){return typeof i==='string'&&VALID[i]&&i.indexOf(':')>0}))).slice(0,100);
 if(!ids.length)return;
 var e={t0:x.t0,min:x.min,ids:ids,ans:Object.create(null),fl:[],mk:Object.create(null),done:0},an=x.ans&&typeof x.ans==='object'?x.ans:{},mk=x.mk&&typeof x.mk==='object'?x.mk:{};
 ids.forEach(function(i){var a=an[i];if(typeof a==='string'&&a)e.ans[i]=a.slice(0,1000);if(mk[i]===0||mk[i]===1)e.mk[i]=mk[i]});
 e.fl=Array.from(new Set(arr(x.fl).filter(function(i){return ids.indexOf(i)>=0})));
 if(Number.isSafeInteger(x.done)&&x.done>=x.t0&&x.done<=Date.now()+60000)e.done=x.done;
 n.exam=e
}
function recPath(aid,f,t){var l=S.paths[aid]||(S.paths[aid]=[]);if(l.length<80&&!l.some(function(p){return p[0]===f&&p[1]===t})){l.push([f,t]);save()}}
function visitedPaths(hist,m){
 var seen=Object.create(null),es=[],depth=Object.create(null),order=[m.start],q=[m.start];
 arr(hist).forEach(function(p){var f=Array.isArray(p)&&m.nodes[p[0]],t=Array.isArray(p)&&m.nodes[p[1]];if(f&&t&&f.ch.some(function(c){return c.n===p[1]})&&!seen[p[0]+'>'+p[1]]){seen[p[0]+'>'+p[1]]=1;es.push([p[0],p[1]])}});
 if(!es.length)return null;
 depth[m.start]=0;
 while(q.length){var u=q.shift();es.forEach(function(e){if(e[0]===u&&!(e[1] in depth)){depth[e[1]]=depth[u]+1;order.push(e[1]);q.push(e[1])}})}
 es=es.filter(function(e){return e[0] in depth});
 if(!es.length)return null;
 return{edges:es,nodes:order.map(function(id){var n=m.nodes[id],tried=es.filter(function(e){return e[0]===id}).length;return{id:id,depth:depth[id],end:n.end,open:n.end?0:n.ch.length-tried}})}
}
function pathMap(m,a){
 var v=visitedPaths(S.paths[a.id],m);if(!v)return null;
 var lv=[],pos=Object.create(null),no=Object.create(null),g=sv('g'),W=400,RH=84,tx=[];
 v.nodes.forEach(function(n,i){no[n.id]=i+1;(lv[n.depth]=lv[n.depth]||[]).push(n)});
 lv.forEach(function(row,d){row.forEach(function(n,i){pos[n.id]=[W*(i+1)/(row.length+1),28+d*RH]})});
 v.edges.forEach(function(e){var p=pos[e[0]],q=pos[e[1]];g.append(sv('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],'class':'va'}))});
 v.nodes.forEach(function(n){var p=pos[n.id],t=m.nodes[n.id].t;
  if(n.open>0)g.append(sv('line',{x1:p[0],y1:p[1],x2:p[0],y2:p[1]+40,'class':'vg'}),sv('circle',{cx:p[0],cy:p[1]+40,r:10,'class':'vb'}),svt(p[0],p[1]+46,'vm','?','middle'));
  g.append(sv('circle',{cx:p[0],cy:p[1],r:n.end?17:14,'class':n.end?'vc':'vp'}),svt(p[0],p[1]+6,n.end?'vt':'vn',String(no[n.id]),'middle'));
  tx.push(no[n.id]+'. '+Array.from(t).slice(0,90).join('')+(n.end?' (an ending)':'')+(n.open?' ('+n.open+(n.open===1?' other choice':' other choices')+' not tried)':''))
 });
 v.edges.forEach(function(e){tx.push('You went from '+no[e[0]]+' to '+no[e[1]]+'.')});
 var ti='Paths you have tried',al='A map of paths you have tried: '+v.nodes.length+' steps. Filled circles are steps, rings are endings, dashed circles with a question mark are choices not tried yet.';
 return h('figure',{'class':'fig'},[h('figcaption',{text:ti}),mkFig({g:g,h:28+(lv.length-1)*RH+(v.nodes.some(function(n){return n.open>0})?60:34)},ti,al),h('p',{'class':'mu',text:al}),h('details',null,[h('summary',{text:'Read this map as text'}),ul(tx)])])
}
function examState(deadline,now,flags){var r=Math.max(0,Math.floor(deadline-now));return{remaining:r,expired:r<=0,flags:Array.from(new Set(arr(flags))).sort()}}
function examEnd(x){return x.t0+x.min*60000}
function mmss(ms){var t=Math.ceil(ms/1000),hr=Math.floor(t/3600),mi=Math.floor(t%3600/60);return(hr?hr+':'+p2(mi):mi)+':'+p2(t%60)}
function examPanel(m){
 var box=h('section',{'class':'card exam','aria-labelledby':'exh'}),tick=null,QM=Object.create(null),tas=Object.create(null);
 QS.forEach(function(q){QM[q.id]=q});
 function stop(){if(tick){clearInterval(tick);tick=null}}
 function flush(){var x=S.exam;if(!x||x.done)return;x.ids.forEach(function(i){var t=tas[i];if(t&&t.isConnected){var v=t.value.slice(0,1000);if(v)x.ans[i]=v;else delete x.ans[i]}})}
 function submit(){var x=S.exam;if(!x||x.done)return false;flush();x.done=Math.max(x.t0,Math.min(Date.now(),examEnd(x)));save();return true}
 function draw(focus){
  stop();box.replaceChildren();tas=Object.create(null);
  var x=S.exam;if(x&&!x.done&&Date.now()>=examEnd(x))submit();
  x=S.exam;
  if(!x)setup();else if(!x.done)live(x);else result(x);
  if(focus){var hd=box.querySelector('h2');if(hd)hd.focus()}
 }
 function head(t){return h('h2',{id:'exh',tabindex:'-1',text:t})}
 function setup(){
  var sel=[10,20,40].filter(function(n){return n<QS.length}).concat(QS.length).map(function(n){return[n,n===QS.length?'All '+n+' questions':n+' questions']}),go=ib('','Start timed exam'),st=h('p',{role:'status','class':'mu'});
  box.append(head('Timed exam'),h('p',{'class':'mu',text:'Practise under a time limit. Write your answers, flag the ones to check, then submit. The model answers show after you submit. The questions below stay open any time, with no timer.'}));
  var mins=choice(box,'Time allowed (minutes)',EXM.map(function(n){return[n,String(n)]}),30),cnt=choice(box,'Number of questions',sel,sel.some(function(z){return z[0]===20})?20:QS.length);
  go.addEventListener('click',function(){var n=Number(cnt.value),ids=perm(QS.length,String(Date.now())).slice(0,n).map(function(i){return QS[i].id}),ok;
   S.exam={t0:Date.now(),min:Number(mins.value),ids:ids,ans:Object.create(null),fl:[],mk:Object.create(null),done:0};ok=save();draw(true);
   if(!ok){var w=box.querySelector('[role=status]');if(w)w.textContent='This browser would not save the exam. It stays on this page only.'}});
  box.append(h('div',{'class':'row'},[go]),st)
 }
 function live(x){
  var end=examEnd(x),tm=h('p',{'class':'exam-timer',role:'timer'}),say=h('p',{role:'status','class':'mu'}),sum=h('p',{'class':'mu'}),sheet=h('ul',{'class':'exam-sheet','aria-label':'Answer sheet'}),told={};
  box.append(head('Timed exam'),tm,say,sum,h('h3',{text:'Answer sheet'}),sheet);
  function stat(){var a=x.ids.filter(function(i){return x.ans[i]}).length;sum.textContent='Answered '+a+' of '+x.ids.length+'. Flagged '+x.fl.length+'.';x.ids.forEach(function(i,k){var e=sheet.children[k].lastChild;e.textContent=(x.ans[i]?'answered':'not answered')+(x.fl.indexOf(i)>=0?', flagged':'')})}
  function tk(){var r=examState(end,Date.now(),x.fl);tm.textContent='Time left: '+mmss(r.remaining);
   if(r.expired){draw(true);var rs=box.querySelector('[role=status]');if(rs)rs.textContent='Time is up. Your answers were submitted.';return}
   if(r.remaining<=60000&&!told.one){told.one=1;say.textContent='One minute left.'}else if(r.remaining<=300000&&x.min>5&&!told.five){told.five=1;say.textContent='Five minutes left.'}}
  x.ids.forEach(function(id,k){
   var q=QM[id],n=k+1,qk='exq-'+k,ta=h('textarea',{id:'exa-'+k,rows:'4',maxlength:'1000'}),fl=h('button',{type:'button','aria-pressed':String(x.fl.indexOf(id)>=0),text:'Flag for review'}),jump=ib('','Question '+n),tmo=null;
   tas[id]=ta;ta.value=x.ans[id]||'';
   function keep(){var v=ta.value.slice(0,1000);if(v)x.ans[id]=v;else delete x.ans[id];save();stat()}
   ta.addEventListener('input',function(){clearTimeout(tmo);tmo=setTimeout(keep,400)});ta.addEventListener('change',function(){clearTimeout(tmo);keep()});
   fl.addEventListener('click',function(){var i=x.fl.indexOf(id);if(i>=0)x.fl.splice(i,1);else x.fl.push(id);fl.setAttribute('aria-pressed',String(i<0));save();stat();say.textContent=(i<0?'Flagged question ':'Unflagged question ')+n+'.'});
   jump.addEventListener('click',function(){var e=document.getElementById('exa-'+k);if(e){e.scrollIntoView({block:'center'});e.focus()}});
   sheet.append(h('li',null,[jump,h('span',{'class':'mu'})]));
   box.append(h('div',{'class':'q exam-q',role:'group','aria-labelledby':qk},[h('p',{id:qk},[h('strong',{text:'Question '+n+' of '+x.ids.length+': '}),q.q]),h('label',{'for':'exa-'+k,text:'Your answer'}),ta,h('div',{'class':'row'},[fl])]))
  });
  var sb=ib('','Submit exam'),cf=h('div',{role:'group','aria-label':'Confirm submit'});
  sb.addEventListener('click',function(){var un=x.ids.filter(function(i){var t=tas[i];return!(t&&t.value)}).length,yes=ib('','Yes, submit now'),no=ib('','Keep working');
   cf.replaceChildren(h('p',{text:un?un+' of '+x.ids.length+' questions have no answer. Submit anyway?':'Submit your answers now? You cannot change them after.'}),h('div',{'class':'row'},[yes,no]));yes.focus();
   yes.addEventListener('click',function(){submit();draw(true)});no.addEventListener('click',function(){cf.replaceChildren();sb.focus()})});
  box.append(h('div',{'class':'row'},[sb]),cf);stat();tk();
  tick=setInterval(function(){if(!box.isConnected){stop();return}tk()},1000)
 }
 function result(x){
  var tot=h('p',{role:'status'}),ng=ib('','Start a new exam');
  function sc(){var r=0,d=0;x.ids.forEach(function(i){if(x.mk[i]===1)r++;if(x.mk[i]===0||x.mk[i]===1)d++});tot.textContent='Marked right: '+r+' of '+x.ids.length+'. Not marked yet: '+(x.ids.length-d)+'. Flagged: '+x.fl.length+'.'}
  box.append(head('Exam result'),h('p',{'class':'mu',text:'Submitted'+(x.done<examEnd(x)?'':' when time ran out')+'. Read each model answer, then mark yourself.'}),tot);
  x.ids.forEach(function(id,k){
   var q=QM[id],r=ib('','I was right'),w=ib('','I was wrong');
   function pr(){r.setAttribute('aria-pressed',String(x.mk[id]===1));w.setAttribute('aria-pressed',String(x.mk[id]===0))}
   r.addEventListener('click',function(){x.mk[id]=1;save();pr();sc()});w.addEventListener('click',function(){x.mk[id]=0;save();pr();sc()});pr();
   box.append(h('div',{'class':'q exam-q',role:'group','aria-label':'Question '+(k+1)},[h('p',null,[h('strong',{text:'Question '+(k+1)+': '}),q.q]),h('p',null,[h('strong',{text:'Your answer: '}),x.ans[id]||'No answer']),h('p',null,[h('strong',{text:'Model answer: '}),q.a]),x.fl.indexOf(id)>=0?h('p',{'class':'mu',text:'You flagged this question.'}):null,h('div',{'class':'row'},[r,w])]))
  });
  ng.addEventListener('click',function(){S.exam=null;save();draw(true)});box.append(h('div',{'class':'row'},[ng]));sc()
 }
 draw(false);m.append(box)
}
function sofarT(c){return(c.g+c.r===QS.length?'Test finished. ':'So far: ')+c.g+' of '+QS.length+' marked got it.'+(c.g+c.r<QS.length?' '+(QS.length-c.g-c.r)+' not marked yet.':'')}
function counts(s){var dn=0,g=0,r=0,ad=0;ACT.forEach(function(a){if(s.act&&s.act[a.id]===true)ad++});Object.keys(s.done).forEach(function(k){if(VALID[k]&&k.indexOf(':')<0)dn++});Object.keys(s.q).forEach(function(k){if(VALID[k]&&k.indexOf(':')>0){if(s.q[k]==='got')g++;else r++}});return{dn:dn,g:g,r:r,ad:ad}}
function choice(m,label,items,value){
 var select=h('select',{'aria-label':label},items.map(function(x){return h('option',{value:x[0],text:x[1]})}));
 select.value=String(value);m.append(h('label',{'class':'kd-choice'},[label,select]));return select
}
function applyReading(){
 R.setAttribute('data-reader-size',String(S.size));
 R.style.setProperty('--lh',S.spacing?String(S.spacing):'')
}
function settings(m){
 var box=h('section',{'class':'card'},[h('h2',{text:'Reading and review'})]),status=h('p',{role:'status'});
 function setting(label,key,items){
  var input=choice(box,label,items,S[key]);
  input.onchange=function(){S[key]=Number(input.value);applyReading();status.textContent=save()?'Saved.':'Changed for this visit only.'}
 }
 function percents(a){return a.map(function(n){return[n,n+'%']})}
 setting('Text size','size',percents([100,115,130]));
 setting('Line spacing','spacing',[[0,'Default'],[1.6,'Regular'],[2,'Double']]);
 setting('Target recall','target',percents([80,85,90,95]));
 box.append(h('p',{'class':'mu',text:'A higher target shortens the next intervals you earn. Dates already set stay the same. Intervals are at most 365 days.'}),status);
 m.append(box)
}
function reviewStats(m){
 var now=today(),daily=Object.create(null),forecast=Object.create(null),names=Object.create(null);
 S.log.forEach(function(x){var d=fmt(new Date(x.at));daily[d]=(daily[d]||0)+1});
 QS.concat(glQs()).forEach(function(q){
  names[q.id]=q.q;
  if(!S.q[q.id])return;
  var o=S.qd[q.id],due=S.q[q.id]==='review'||!o||o.d<now||far(o,now)?now:o.d;
  forecast[due]=(forecast[due]||0)+1
 });
 var box=h('details',{id:'review-stats'},[h('summary',{text:'Review history and forecast'}),h('p',{text:'Last '+LOG_LIMIT+' answers, including glossary cards. The forecast counts current due dates only. Today includes overdue cards.'})]);
 function calendar(title,counts,start,n){
  var grid=h('div',{'class':'kd-calendar'}),total=0;
  ['Su','Mo','Tu','We','Th','Fr','Sa'].forEach(function(day){grid.append(h('strong',{'aria-hidden':'true',text:day}))});
  var date=addDays(now,start),offset=new Date(date+'T12:00:00').getDay();
  for(var i=0;i<n;i++){
   var d=addDays(date,i),count=counts[d]||0;
   var cell=h('div',{'class':'kd-day heat'+(count>=6?3:count>=3?2:count?1:0),role:'img','aria-label':d+', '+count,title:d+', '+count},[h('small',{text:d.slice(8)}),h('strong',{text:String(count)})]);
   if(!i)cell.style.gridColumnStart=String(offset+1);
   grid.append(cell);total+=count
  }
  box.append(h('h3',{text:title}),h('p',{text:date+' to '+addDays(date,n-1)+'. '+(total?'Total: '+total+'. Count below each date.':'No entries in this period.')}),grid)
 }
 calendar('Answers per day',daily,-27,28);
 calendar('Due in the next 30 days',forecast,0,30);
 var list=h('ol'),more=ib('','Show more answers'),index=S.log.length;
 function batch(){
  var stop=Math.max(0,index-25);
  while(index>stop){
   var x=S.log[--index];
   list.append(h('li',{text:fmt(new Date(x.at))+' / '+GN[x.g]+' / '+(names[x.id]||x.id)}))
  }
  more.hidden=!index
 }
 more.onclick=batch;batch();
 box.append(h('h3',{text:'Latest answers'}),S.log.length?list:h('p',{text:'No answers yet.'}),more);
 m.append(box)
}
function notePanel(m,c){
 var id=c._id,input=h('textarea',{maxlength:1000,rows:4,'aria-label':'Lesson notes'}),status=h('p',{role:'status'});
 input.value=S.notes[id]||'';
 var panel=h('details',null,[h('summary',{text:'Notes and highlights'}),h('label',null,['Lesson notes (up to 1,000 characters)',input]),status]);
 input.oninput=function(){S.notes[id]=input.value;status.textContent=save()?'Notes saved.':'Notes kept for this visit only.'};
 var list=paragraphs(c);
 if(list.length)panel.append(h('p',{text:'Choose paragraphs to highlight in this lesson.'}));
 list.forEach(function(p,i){
  var button=h('button',{type:'button','class':'kd-mark','aria-pressed':String((S.highlights[id]||[]).includes(i)),text:p});
  button.onclick=function(){
   var marks=S.highlights[id]||[],on=!marks.includes(i);
   S.highlights[id]=on?marks.concat(i):marks.filter(function(j){return j!==i});
   button.setAttribute('aria-pressed',String(on));
   m.querySelectorAll('[data-para="'+i+'"]').forEach(function(el){el.classList.toggle('highlighted',on)});
   status.textContent=save()?(on?'Highlighted.':'Highlight removed.'):'Changed for this visit only.'
  };
  panel.append(button)
 });
 m.append(panel)
}
function lessonText(c,p,i){
 return h('p',{'data-para':i,'class':(S.highlights[c._id]||[]).includes(i)?'highlighted':'',text:p})
}
function me(m){m.append(h('h1',{text:'My Progress'}));var c=counts(S);
m.append(h('p',{text:'Chapters done: '+c.dn+' of '+CH.length+'. Questions: '+c.g+' got it, '+c.r+' to review, '+(QS.length-c.g-c.r)+' not tried.'+(ACT.length?' Activities done: '+c.ad+' of '+ACT.length+'.':'')}));
settings(m);reviewStats(m);
m.append(h('p',{text:'Points: '+(S.xp||0)+'. Day streak: '+streak()+'. Stars: '+starsTotal()+' of '+CH.length*3+'.'}));m.append(h('h2',{text:'Review plan'}),h('p',{'class':'mu',text:'Review the Self-Test on these days after you first opened this guide ('+S.first+').'}));
var t=today(),nx=null;[1,3,7,21].forEach(function(n){var d=addDays(S.first,n),dn=S.rev.indexOf(n)>-1;if(!dn&&d<=t&&nx===null)nx=n;m.append(h('p',{'class':'plan',text:'Day '+n+', '+d+': '+(dn?'reviewed':(d<=t?'due now':'upcoming'))}))});
if(nx!==null){var rb=h('button',{type:'button',text:'Mark day '+nx+' reviewed'});rb.addEventListener('click',function(){S.rev.push(nx);var sk=save();loadNote='Day '+nx+' marked reviewed'+(sk?'.':' on this page only. This browser would not save it. Use Save progress file.');render(true)});m.append(h('div',{'class':'row'},[rb]))}
reviewTools(m);deckTools(m);m.append(h('h2',{text:'Save or restore your progress'}),h('p',{text:'Progress stays in this browser only. A saved file is not encrypted and includes your answers, notes, settings, saved plans, care records, timed exam answers and paths you have tried. Restore files up to 1 MB.'}),h('p',{'class':'mu',text:(persist==='granted'?'Your browser has promised to keep this progress.':'Your browser may delete this progress.')+' Use Save progress file now and then to keep a copy.'}));
var msg=h('div',{role:'status'}),sv=h('button',{type:'button',text:'Save progress file'}),fi=h('input',{type:'file',id:'rf','class':'sr',accept:'.json,application/json'}),fl=h('label',{'class':'btn',for:'rf',text:'Restore progress file'}),rs=h('button',{type:'button',text:'Reset all progress'}),box=h('div',{role:'status'});
function plansOut(){var o={};ACT.forEach(function(a){if(a.type!=='plan')return;var v=null;try{v=JSON.parse(pget(planKey(a))||'null')}catch(x){}if(v&&typeof v==='object')o[a.id]=v});return o}
function plansIn(p,merging){var n=0;plCut=0;if(!p||typeof p!=='object')return 0;ACT.forEach(function(a){if(a.type!=='plan')return;var v=p[a.id],o={};if(!v||typeof v!=='object')return;var fs=a.m&&Array.isArray(a.m.f)?a.m.f:[];Object.keys(v).slice(0,50).forEach(function(k){if(/^[\w-]{1,40}$/.test(k)&&typeof v[k]==='string'&&fs.some(function(x){return x.id===k})){if(v[k].length>4000)plCut++;o[k]=v[k].slice(0,4000)}});if(Object.keys(o).length){if(merging)Object.assign(o,planGet(a));if(!pset(planKey(a),JSON.stringify(o)))n++}});return n}
sv.addEventListener('click',function(){dl('progress-'+ID+'.json',JSON.stringify({app:ID,appVersion:APPV,schemaVersion:2,exportedAt:new Date().toISOString(),data:S,plans:plansOut()}));msg.textContent='Download started. Look for progress-'+ID+'.json in your Downloads folder.'});
fi.addEventListener('change',function(){var f=fi.files[0];msg.replaceChildren();document.querySelectorAll('#main > .note[role=status]:not(#vbn)').forEach(function(n){n.remove()});if(!f)return;if(f.size>1000000){fi.value='';msg.textContent='That file is too big to be a progress file. Nothing was changed. Choose a file made by Save progress file.';return}
var rd=new FileReader();rd.onerror=function(){fi.value='';msg.textContent='That file could not be read. Nothing was changed.'};rd.onload=function(){fi.value='';var e=null,s=null;try{e=JSON.parse(rd.result)}catch(x){}
if(!e||typeof e!=='object'||typeof e.app!=='string'){msg.textContent='That file is not a progress file. Nothing was changed. Choose a file made by Save progress file.';return}
if(e.app!==ID&&!(PVID&&e.app===PVID)){msg.textContent='This progress file was created by another guide. No data has been changed.';return}
if(e.schemaVersion!==1&&e.schemaVersion!==2){msg.textContent='That file is from a different version of this app. Nothing was changed. Choose a file made by Save progress file in this guide.';return}
s=clean(e.app===ID?e.data:migP(e.data));var yMax=new Date().getFullYear()+1;if(s&&+s.first.slice(0,4)>yMax)s=null;if(s)Object.keys(s.qd).forEach(function(q){if(+s.qd[q].d.slice(0,4)>yMax)delete s.qd[q]});if(!s){msg.textContent='That progress file is damaged. Nothing was changed. Choose another file made by Save progress file.';return}
var k=counts(s),mg=ib('','Merge progress'),ap=h('button',{type:'button',text:'Replace my progress'}),ca=h('button',{type:'button',text:'Keep my progress'});
msg.replaceChildren(h('p',{text:'This file first opened the guide on '+s.first+'. Chapters done: '+k.dn+'. Marked questions: '+(k.g+k.r)+'.'+(ACT.length?' Activities done: '+k.ad+'.':'')+(e.plans&&typeof e.plans==='object'&&Object.keys(e.plans).length?' Saved plans: '+Object.keys(e.plans).length+'.':'')+' File settings (recall, size, spacing): '+s.target+'%, '+s.size+'%, '+(s.spacing||'default')+'. This browser: '+S.target+'%, '+S.size+'%, '+(S.spacing||'default')+'. Merge keeps newer ratings, larger counts, completed steps and later care dates. Ties, settings, notes and plan fields favour this browser. Replacing swaps the chapter and question progress here for those in the file. Saved plans in the file replace plans of the same name; other plans stay. The old progress is kept as one backup copy (a backup copy in this browser). The page brings that copy back by itself only if the saved progress cannot be read, and your next change overwrites it. To keep what you have now for sure, select Keep my progress, then Save progress file first.'}),h('div',{'class':'row'},[ap,mg,ca]));
function restore(merging){var hw=holdW,bk=false;if(hw)holdRep=true;else bk=sset(PK+'.last',JSON.stringify(S));bkOK=null;S=merging?mergeRestore(S,s):s;QG=Object.create(null);var sk=save(),lost=sk&&!(bkOK===true||bk||(hw&&bkOK===null))?' The backup copy of your old progress could not be kept in this browser.':'',pf=plansIn(e.plans,merging),cut=plCut?' Some plan text was longer than 4000 characters, so the extra text was cut off.':'';loadNote=(sk&&!pf)?'Your progress was replaced by the saved file.'+lost+cut:(sk?'Your progress was replaced by the saved file.'+lost+' '+pf+(pf===1?' saved plan':' saved plans')+' from the file could not be saved in this browser, so '+(pf===1?'it shows':'they show')+' on this page only. Use Download my plan to keep a copy.'+cut:'Your progress was replaced by the saved file on this page only. This browser would not save it'+(pf?', and '+pf+(pf===1?' saved plan was':' saved plans were')+' not saved either':'')+'. Use Save progress file.'+cut);if(merging)loadNote=loadNote.replace('was replaced by','was merged with');render(true)}
ap.onclick=function(){restore(false)};mg.onclick=function(){restore(true)};ca.addEventListener('click',function(){msg.replaceChildren();fi.focus()})};rd.readAsText(f)});
rs.addEventListener('click',function(){var er=h('button',{type:'button',text:'Erase progress'}),ke=h('button',{type:'button',text:'Keep progress'});
box.replaceChildren(h('p',{text:'Erase all progress for this guide in this browser, including saved plans? Your Look choice and any saved files stay.'}),h('div',{'class':'row'},[er,ke]));er.focus();
er.addEventListener('click',function(){var ks=[PK+'.last',PK+'.damaged',PK+'.damaged2'];if(PVID){var OP=PVID+'.progress';ks.push(OP,OP+'.last',OP+'.damaged',OP+'.damaged2')}sdel(PK);ks.forEach(function(k){sdel(k)});ACT.forEach(function(a){if(a.type==='plan'){pdel(planKey(a));var pb=planKey(a)+'_backup_';try{Object.keys(localStorage).forEach(function(k){if(k.indexOf(pb)===0)sdel(k)})}catch(e){}}});damaged=false;noWrite=false;holdW=false;holdRep=false;TD=Object.create(null);var pl=ACT.some(function(a){return a.type==='plan'&&sread(planKey(a))!==null});var cp=ks.some(function(k){return sread(k)!==null}),pk=sread(PK)!==null;S=blank();QG=Object.create(null);var sk=save(),ps=[];if(pk&&!sk)ps.push('Your old progress could not be removed or replaced, so it may return when you reload.');if(cp)ps.push('Some kept copies of old progress could not be removed. They stay in this browser.');if(pl)ps.push('Some saved plans could not be removed and may return when you reload.');loadNote=ps.length?'Progress was cleared on this page. '+ps.join(' '):(sk?'All progress for this guide was erased in this browser.':'Progress was cleared in this browser, but it would not save new progress. It is kept only until you close this page. Use Save progress file to keep a copy.');render(true)});ke.addEventListener('click',function(){box.replaceChildren();rs.focus()})});
m.append(h('div',{'class':'row stack'},[sv,fi,fl]),msg,h('div',{'class':'row sep'},[rs]),box);
if(damaged||noWrite){m.append(h('h2',{text:'Unreadable saved progress'}),h('p',{'class':'mu',text:'A copy of unreadable saved progress was kept. Reset all progress erases these copies too, so download them first.'}));
var ks=[PK+'.damaged',PK+'.damaged2'];if(noWrite)ks.push(PK);var nn=0;ks.forEach(function(k){var v=sget(k);if(v===null)return;nn++;var my=nn,b=h('button',{type:'button',text:'Download unreadable data '+my});b.addEventListener('click',function(){dl('unreadable-'+ID+'-'+my+'.json',v)});m.append(h('div',{'class':'row'},[b]))})}}
function fold(x){x=String(x).toLowerCase();try{return x.normalize('NFD').replace(/\p{M}/gu,'')}catch(e){return x}}
function search(m,id){var q=fold(dec(id.slice(2))).trim(),qt=q.split(/\s+/),hits=[];m.append(h('h1',{text:'Search results'}));
if(q){var add=function(href,label,o){var t=fold(flat(o));if(qt.every(function(w){return t.indexOf(w)>-1}))hits.push([href,label])};
add('#start','Start Here',D.start);add('#big','Big Picture',D.big);CH.forEach(function(c){add('#c-'+c._id,str(c.title),c)});
G.forEach(function(g){add('#glossary','Glossary: '+str(g.term),g)});objs(D.rules).forEach(function(r){add('#rules','Rule: '+str(r.rule),r)});objs(D.decide).forEach(function(r){add('#decide','Decision: '+str(r.if),r)});
objs(D.ref).forEach(function(r){add('#ref','Quick Reference: '+str(r.name),r)});add('#next','What To Do Next',D.next);add('#unsure',lb('unsure','What We Are Not Sure About'),D.uncertain);objs(D.sources).forEach(function(s){add('#licences','Source: '+str(s.id),s)});ACT.forEach(function(a){add('#a-'+a.id,'Activity: '+a.title,[a.raw,AT[a.type][0],a.type,'activity practice'])});if(ACT.length)add('#play',lb('play','Practice and Play'),'activity activities simulation practice play '+ACT.map(function(a){return AT[a.type][0]+' '+a.type}).join(' '));if(QS.length)add('#drill','Practice What You Missed','practice what you missed review questions')}
if(!hits.length){m.append(h('p',{text:'Nothing found. Try a shorter word.'}));return}
m.append(h('p',{'class':'mu',text:hits.length+' found'+(hits.length>40?'. Showing the first 40.':'.')}),h('ul',null,hits.slice(0,40).map(function(x){return h('li',null,[h('a',{href:x[0],text:x[1]})])})))}
var QAW=Object.create(null),QG=Object.create(null),GN=['','Again','Hard','Good','Easy'];
var OPT=Object.create(null);(function(){var t=$('template[data-kd=opts]');if(!t)return;var o=readTpl(t);if(!o)return;Object.keys(o).forEach(function(k){if(!VALID[k]||k.indexOf(':')<0)return;var v=o[k];if(!v||typeof v!=='object'||Array.isArray(v))return;var ok=str(v.ok).trim(),no=strs(v.no).map(function(s){return s.trim()}).filter(function(s,i,a){return s&&s!==ok&&a.indexOf(s)===i}).slice(0,3);if(ok&&no.length)OPT[k]={ok:ok,no:no}})})();
var GOAL=50,KEYS=null,cheerT=0,GOODW=['Correct!','Nice work!','Spot on!','Yes, exactly!','Great thinking!'];
function RM(){try{return matchMedia('(prefers-reduced-motion: reduce)').matches}catch(e){return false}}
// Same FSRS-5 forgetting curve as ENGN-FSRS-5, with the reader's 365-day limit.
function kdInterval(s){return Math.min(365,Math.max(1,Math.round(s*(Math.pow(S.target/100,-2)-1)*81/19)))}
function kdRecall(elapsed,s){return Math.pow(1+(19/81)*elapsed/s,-0.5)}
function predicted(c){
 var sum=0,n=0,now=Date.parse(today());
 c._q.forEach(function(q){
  var o=S.qd[q.id];
  if(o&&o.s&&o.last){sum+=kdRecall(Math.max(0,(now-Date.parse(o.last))/864e5),o.s);n++}
 });
 return n?'Predicted recall: '+Math.round(100*sum/n)+'% ('+n+' of '+c._q.length+' rated)':'No recall estimate yet'
}
function kdFsrsStep(o,v,tdy,gr){gr=gr===2||gr===4?gr:3;var W=[0.40255,1.18385,3.173,15.69105,7.1949,0.5345,1.4604,0.0046,1.54575,0.1192,1.01925,1.9395,0.11,0.29605,2.2698,0.2315,2.9898,0.51655,0.6621],lad=[1,3,7,21,60];var s=o&&o.s?o.s:(o&&o.b?lad[Math.min(5,Math.max(1,o.b))-1]:0),df=o&&o.diff?o.diff:5,reps=o&&Number.isInteger(o.reps)?o.reps:(o&&o.b?o.b:0),lap=o&&Number.isInteger(o.lapses)?o.lapses:0;if(v==='review'){var ns=s>0?Math.max(0.4,Math.min(s,W[11]*Math.pow(df,-W[12])*(Math.pow(s+1,W[13])-1)*Math.exp(W[14]*0.1))):W[0];var nd=Math.max(1,Math.min(10,df+W[6]*2));return{b:1,d:tdy,s:Math.round(ns*100)/100,diff:Math.round(nd*100)/100,reps:reps,lapses:lap+1,last:tdy}}if(!s){var s0=W[gr-1],d0=Math.max(1,Math.min(10,W[4]-Math.exp(W[5]*(gr-1))+1)),iv0=kdInterval(s0);return{b:1,d:addDays(tdy,iv0),s:Math.round(s0*100)/100,diff:Math.round(d0*100)/100,reps:1,lapses:lap,last:tdy}}var elapsed=o&&o.last?Math.max(1,Math.round((new Date(tdy+'T00:00:00Z')-new Date(o.last+'T00:00:00Z'))/86400000)):Math.max(1,Math.round(s));var R=kdRecall(elapsed,s);var s1=s*(Math.exp(W[8])*(11-df)*Math.pow(s,-W[9])*(Math.exp(W[10]*(1-R))-1)*(gr===2?W[15]:1)*(gr===4?W[16]:1)+1);if(gr!==3)df=Math.max(1,Math.min(10,W[7]*(W[4]-Math.exp(W[5]*3)+1)+(1-W[7])*(df-W[6]*(gr-3)*(10-df)/9)));var iv=kdInterval(s1);var nr=reps+1,nb=Math.min(5,Math.max(1,nr));return{b:nb,d:addDays(tdy,iv),s:Math.round(s1*100)/100,diff:Math.round(df*100)/100,reps:nr,lapses:lap,last:tdy}}
function qset(id,v,gr,box){var pr=S.q[id];S.q[id]=v;var o=S.qd[id],tdy=today();if(v==='got'){if(pr==='review'){S.qd[id]=kdFsrsStep(null,'got',tdy,gr)}else if(!o||o.d<=tdy||far(o,tdy)){S.qd[id]=kdFsrsStep(o,'got',tdy,gr)}}else S.qd[id]=kdFsrsStep(o,'review',tdy);var at=Date.now(),event={id:id,at:at,g:v==='review'?1:gr||3};
 if(box&&box._event){var i=S.log.findIndex(function(x){return x.id===id&&x.at===box._event});if(i>=0)S.log.splice(i,1)}
 if(box)box._event=at;
 S.log.push(event);if(S.log.length>LOG_LIMIT)S.log.shift();
 S.qd[id]=Object.assign({},S.qd[id],{at:at});
 return pr}
function kdPrev(b,gr){var tdy=today(),o=b.qd,r;if(gr===1)return 'today';if(b.q==='review')r=kdFsrsStep(null,'got',tdy,gr);else if(!o||o.d<=tdy||far(o,tdy))r=kdFsrsStep(o,'got',tdy,gr);else return 'stays '+o.d;var n=Math.round((new Date(r.d+'T00:00:00Z')-new Date(tdy+'T00:00:00Z'))/864e5);return 'in '+n+(n===1?' day':' days')}
var GQ=null;function glQs(){if(GQ)return GQ;GQ=[];var seen=Object.create(null);G.forEach(function(g){var s=slug(g.term).slice(0,56),df=str(g.def).trim();if(!s||!df||seen[s]||!safeKey('gl-'+s))return;seen[s]=1;GQ.push({id:'gl-'+s,q:'What does "'+str(g.term)+'" mean?',a:df+(g.example?' Example: '+str(g.example):''),ref:'',gl:1},{id:'glr-'+s,q:'Which term means: '+df,a:str(g.term),ref:'',gl:1})});return GQ}
function todayX(){return S.dx&&S.dx.d===today()?S.dx.x:0}
function award(n){if(!(n>0))return false;var t=today(),was=todayX();S.xp=Math.min(99999999,(S.xp||0)+n);if(S.days.indexOf(t)<0){S.days.push(t);S.days.sort();if(S.days.length>400)S.days=S.days.slice(-400)}if(!S.dx||S.dx.d!==t)S.dx={d:t,x:0};S.dx.x=Math.min(999999,S.dx.x+n);return was<GOAL&&S.dx.x>=GOAL}
function streak(){var t=today(),d=S.days.indexOf(t)>-1?t:addDays(t,-1),n=0;while(S.days.indexOf(d)>-1&&n<400){n++;d=addDays(d,-1)}return n}
function starsTotal(){var n=0;CH.forEach(function(c){n+=S.stars[c._id]||0});return n}
function ico(k,cls){var P={star:'M12 2.8l2.8 5.8 6.4.9-4.6 4.5 1.1 6.3L12 17.3l-5.7 3 1.1-6.3-4.6-4.5 6.4-.9z',flame:'M12 2.5c.8 3.6 5.5 5.6 5.5 10.6a5.5 5.5 0 0 1-11 0c0-2.3 1.1-3.9 2.3-5 .1 1.6.9 2.7 2 2.7.4-3-.8-5.5 1.2-8.3z',bolt:'M13.5 2L4.5 14h6.2l-1.2 8L19.5 10h-6.3z',check:'M4.5 12.5l4.8 4.8L19.5 7',x:'M6.5 6.5l11 11M17.5 6.5l-11 11'};return sv('svg',{viewBox:'0 0 24 24','aria-hidden':'true',focusable:'false','class':'ji'+(cls?' '+cls:'')},[sv('path',{d:P[k]})])}
function shuf(a){a=a.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function cheer(t,party){var b=$('#joyt');if(b){b.textContent=t;b.classList.add('on');clearTimeout(cheerT);cheerT=setTimeout(function(){b.classList.remove('on')},2600)}if(party&&!RM())confetti()}
function confetti(){var w=h('div',{'class':'cf','aria-hidden':'true'});for(var i=0;i<40;i++){var p=h('i',{'class':'c'+(i%4)});p.style.left=(Math.random()*100).toFixed(1)+'%';p.style.animationDelay=(Math.random()*0.5).toFixed(2)+'s';p.style.animationDuration=(1.6+Math.random()*1.3).toFixed(2)+'s';p.style.setProperty('--rot',Math.round(Math.random()*360)+'deg');w.append(p)}document.body.append(w);setTimeout(function(){w.remove()},3600)}
function joyChip(){var a=$('#joy');if(!a)return;var s=streak(),x=S.xp||0;a.replaceChildren(ico('flame','fl'),h('span',{text:String(s)}),ico('bolt','bo'),h('span',{text:String(x)}));a.setAttribute('aria-label','Day streak '+s+', points '+x+'. Open My Progress');a.title='Day streak and points'}
var JCSS='[hidden]{display:none!important}'+
'.joy{display:inline-flex;align-items:center;gap:.2rem;min-height:44px;min-width:44px;padding:0 .45rem;border-radius:999px;color:var(--fg);text-decoration:none;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap;margin-left:auto}.joy:hover{background:var(--card)}.joy span{margin-right:.25rem}nav a.done::after{white-space:nowrap}@media(max-width:49.99em){.strip strong{flex:1 0 100%}}'+
'.ji{width:1.2em;height:1.2em;flex:none;vertical-align:-.22em}.ji path{fill:currentColor}.ji.st path,.ji.off path{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.ji.fl,.ji.on,.ji.bo{color:var(--wn)}'+
'.lp-top{display:flex;align-items:center;gap:.75rem;margin:.5rem 0 1rem}.lp-top progress{flex:1;height:.8rem;min-width:4rem}'+
'.lp-card{border:1px solid var(--line);border-radius:var(--r);background:var(--card);padding:1rem 1.1rem;min-height:11rem;animation:lpin .3s ease-out}.lp-card>h2{margin-top:0}.lp-card .kick{font-size:.85rem;font-weight:600;color:var(--mu);margin:0 0 .25rem}'+
'@keyframes lpin{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}'+
'.lp-nav{justify-content:space-between;margin-top:1rem}.lp-nav .primary{margin-left:auto}'+
'.opts{display:grid;gap:.6rem;margin:.75rem 0}.opt{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;width:100%;min-height:44px;text-align:left;padding:.65rem .8rem;border:2px solid var(--line);border-radius:var(--r);background:var(--bg);color:var(--fg);font:inherit;cursor:pointer;transition:border-color .12s}@media(hover:hover){.opt:hover:not([aria-disabled]){border-color:var(--acc)}}'+
'.opt .on-n{display:inline-grid;place-items:center;flex:none;min-width:1.8rem;height:1.8rem;border-radius:50%;border:1px solid var(--line);font-weight:700;font-size:.85em}.opt .ot{flex:1;min-width:0}.opt .tag{flex-basis:100%;font-weight:700;font-size:.9em;display:flex;align-items:center;gap:.3rem}'+
'.opt.good{border-color:var(--ok);border-width:3px}.opt.good .on-n{background:var(--ok);border-color:var(--ok);color:var(--bg)}.opt.good .tag{color:var(--ok)}.opt.bad{border-style:dashed;border-color:var(--fg)}.opt[aria-disabled]{cursor:default}'+
'.ofb{font-weight:700;min-height:1.4em;margin:.25rem 0}.ofb.good{color:var(--ok)}'+
'@keyframes pop{0%{transform:scale(1)}40%{transform:scale(1.035)}100%{transform:scale(1)}}'+
'.emb-fr:not([hidden]){display:block;width:100%;border:0;flex:1 1 auto;min-height:0}'+
'.flip{display:block;width:100%;text-align:left;min-height:44px;padding:.75rem .9rem;border:2px solid var(--line);border-radius:var(--r);background:var(--bg);color:var(--fg);font:inherit;margin:.5rem 0;cursor:pointer}.flip[aria-expanded=true]{border-color:var(--acc)}.flip .fd:not([hidden]){display:block;margin-top:.4rem;font-weight:400}.flip .fh{display:block;font-size:.85em;color:var(--mu)}'+
'.misc{border-left:4px solid var(--line);padding:.25rem .8rem;margin:.75rem 0}.rv{margin-top:.5rem}'+
'.bigstars{display:flex;justify-content:center;gap:.6rem;margin:1rem 0}.bigstars .ji{width:3.4rem;height:3.4rem}.bigstars .ji.off{color:var(--line)}.bigstars .ji.on{animation:starin .5s ease-out both}.bigstars .ji:nth-child(2){animation-delay:.18s}.bigstars .ji:nth-child(3){animation-delay:.36s}'+
'@keyframes starin{from{transform:scale(0) rotate(-45deg);opacity:0}to{transform:none;opacity:1}}'+
'.hero .hrow{display:flex;flex-wrap:wrap;gap:.75rem 1rem;align-items:center;justify-content:space-around}.hs{display:flex;flex-direction:column;align-items:center;gap:.1rem;min-width:4.5rem;text-align:center}.hs strong{font-size:1.5rem;font-variant-numeric:tabular-nums;line-height:1.2}.hs .ji{width:1.7rem;height:1.7rem}'+
'.ring{width:3.4rem;height:3.4rem}.ring .rb{fill:none;stroke:var(--line);stroke-width:7}.ring .rf{fill:none;stroke:var(--acc);stroke-width:7;stroke-linecap:round;transition:stroke-dashoffset .8s}'+
'.path{list-style:none;padding:0;margin:0 0 1rem}.path li{position:relative}.path li+li::before{content:"";position:absolute;left:1.85rem;top:-.55rem;height:.7rem;border-left:3px dotted var(--line)}'+
'.node{display:flex;align-items:center;gap:.75rem;min-height:44px;padding:.35rem .5rem;margin:.55rem 0 0;border-radius:var(--r);text-decoration:none;color:var(--fg)}.node:hover{background:var(--card)}'+
'.nb{display:inline-grid;place-items:center;flex:none;width:2.8rem;height:2.8rem;border-radius:50%;border:3px solid var(--line);background:var(--bg);font-weight:700}.node.dn .nb{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}.node.cur .nb{border-color:var(--acc);border-width:4px}'+
'.nt{display:flex;flex-direction:column;min-width:0}.nst{display:inline-flex;gap:.1rem;font-size:.9em}.nst .ji.off{color:var(--mu)}'+
'.joyt{position:fixed;left:50%;bottom:1rem;transform:translate(-50%,200%);background:var(--fg);color:var(--bg);padding:.6rem 1.1rem;border-radius:999px;font-weight:700;z-index:50;transition:transform .3s;max-width:calc(100% - 2rem);pointer-events:none;text-align:center}.joyt.on{transform:translate(-50%,0)}'+
'.cf{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:49}.cf i{position:absolute;top:-3vh;width:.55rem;height:.9rem;border-radius:2px;animation:cfall 2s ease-in forwards}.cf .c0{background:var(--acc)}.cf .c1{background:var(--ok)}.cf .c2{background:var(--wn)}.cf .c3{background:var(--fg)}'+
'@keyframes cfall{from{transform:translateY(0) rotate(var(--rot,0deg))}to{transform:translateY(106vh) rotate(calc(var(--rot,0deg) + 540deg))}}'+
'@media (prefers-reduced-motion:reduce){.lp-card,.bigstars .ji.on{animation:none}.joyt,.ring .rf,.opt{transition:none}}'+
'@media (forced-colors:active){.opt.good{border-color:Highlight}.node.dn .nb{border-color:Highlight}}'+
'.lib-intro{margin:0 0 .75rem;color:var(--mu);font-size:.95rem;line-height:1.45}.lib-shelf{margin:0 0 1rem}.lib-head{display:flex;align-items:baseline;justify-content:space-between;gap:.5rem;margin:0 0 .5rem;border-bottom:1px solid var(--bd);padding-bottom:.25rem}.lib-head h2{margin:0;font-size:1rem;font-weight:600}.lib-head .n{color:var(--mu);font-size:.875rem;font-variant-numeric:tabular-nums}.lib-rows{list-style:none;margin:0;padding:0;display:grid;gap:.35rem .5rem}@media(min-width:36em){.lib-rows{grid-template-columns:repeat(auto-fill,minmax(min(100%,14rem),1fr))}}.lib-book{display:flex;align-items:center;min-height:44px;padding:.4rem .65rem;border:1px solid var(--bd);border-radius:var(--r);background:var(--sf);color:var(--fg);text-decoration:none;font-weight:500}.lib-book:hover{border-color:var(--acc)}.lib-book.dn{border-color:color-mix(in srgb,var(--acc) 50%,var(--bd))}.lib-book .lb-t{min-width:0}'+
'@media print{.lp-nav,.lp-top,.joy,.joyt,.cf{display:none}}';
function joyInit(){try{var sh=new CSSStyleSheet();sh.replaceSync(JCSS);document.adoptedStyleSheets=document.adoptedStyleSheets.concat([sh])}catch(e){}
var mn=$('#menu');if(mn&&!$('#joy'))mn.parentNode.insertBefore(h('a',{id:'joy',href:'#me','class':'joy'}),mn);
document.body.append(h('div',{id:'joyt','class':'joyt',role:'status','aria-live':'polite'}));joyChip();
document.addEventListener('keydown',function(e){if(KEYS&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&!(e.target&&/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)))KEYS(e)})}
function optGrid(oq,cb){var g=h('div',{'class':'opts',role:'group','aria-label':'Choose an answer'}),fb=h('p',{'class':'ofb',role:'status',tabindex:'-1'}),bs=[],done=false;
shuf([oq.ok].concat(oq.no)).forEach(function(t,i){var b=h('button',{type:'button','class':'opt'},[h('span',{'class':'on-n','aria-hidden':'true',text:String(i+1)}),h('span',{'class':'ot',text:t})]);b._t=t;
b.addEventListener('click',function(){if(done)return;done=true;var right=t===oq.ok;bs.forEach(function(x){x.setAttribute('aria-disabled','true');if(x._t===oq.ok){x.classList.add('good');x.append(h('span',{'class':'tag'},[ico('check','st'),'Correct answer']))}});if(!right){b.classList.add('bad');b.append(h('span',{'class':'tag'},[ico('x','st'),'Your pick']))}fb.textContent=right?GOODW[Math.floor(Math.random()*GOODW.length)]:'Not quite. The correct answer is marked.';fb.className='ofb'+(right?' good':'');cb(right,fb)});bs.push(b);g.append(b)});
var w=h('div',null,[g,fb]);w._keys=function(e){var n=Number(e.key);if(!done&&n>=1&&n<=bs.length){e.preventDefault();bs[n-1].click()}};w._first=bs[0];return w}
function visList(c){return(Array.isArray(c.visual)?c.visual:(c.visual&&typeof c.visual==='object'?[c.visual]:[])).slice(0,3).filter(function(v){try{return !!visual(v)}catch(e){return false}})}
function cardsFor(c){var C=[{k:'goal'}],cur=[],len=0,offset=0;str(c.explain).split(/\n{2,}/).map(function(s){return s.trim()}).filter(Boolean).forEach(function(p){if(cur.length&&(cur.length>=2||len+p.length>650)){C.push({k:'ex',p:cur,offset:offset});offset+=cur.length;cur=[];len=0}cur.push(p);len+=p.length});if(cur.length)C.push({k:'ex',p:cur,offset:offset});
visList(c).forEach(function(v){C.push({k:'vis',v:v})});var tm=termsFor(c).slice(0,6);if(tm.length)C.push({k:'terms',t:tm});if(objs(c.steps).length)C.push({k:'steps'});strs(c.examples).forEach(function(x){C.push({k:'wex',x:x})});if(c.code)C.push({k:'code'});if(c.rule&&c.rule.text)C.push({k:'rule'});if(objs(c.mistakes).length)C.push({k:'mis'});
var Q=c._q,n=C.length,mq=Q.length;if(!mq)return C;var lo=Math.min(Math.max(1,Math.ceil(n/3)),n-1),slot=Q.map(function(q,j){return lo+Math.round((j+1)*(n-1-lo)/mq)}),out=[];C.forEach(function(cd,i){out.push(cd);Q.forEach(function(q,j){if(slot[j]===i)out.push({k:'q',q:q})})});return out}
function revealBtn(label,target,after){var b=h('button',{type:'button','class':'btn','aria-expanded':'false',text:label});target.hidden=true;target.style.display='';b.addEventListener('click',function(){target.hidden=false;target.style.display='';b.remove();if(after)after();var f=target.querySelector('[tabindex]')||target;if(!f.hasAttribute('tabindex'))f.setAttribute('tabindex','-1');f.focus()});return b}
function lesson(c){var m=$('#main'),ci=CH.indexOf(c),cards=cardsFor(c),pos=0,first=Object.create(null),tried=Object.create(null),again=Object.create(null),gain=0,qn=c._q.length;
var top=h('div',{'class':'lp-top'}),pg=h('progress',{max:String(cards.length),value:'0','aria-label':'Lesson progress'}),cnt=h('span',{'class':'mu'}),stage=h('section',{'class':'lp-card','aria-labelledby':'lph'}),nav=h('div',{'class':'row lp-nav'}),back=h('button',{type:'button','class':'btn',text:'Back'}),next=h('button',{type:'button','class':'btn primary',text:'Continue'});
top.append(pg,cnt);nav.append(back,next);
m.append(h('h1',{text:str(c.title)}),h('p',{'class':'mu'},LIB?[lvLabel(c._lv)+'. ',h('a',{href:'#r-'+c._id,text:'Read as one page'})]:['Level '+str(c._lv.id)+': '+str(c._lv.name)+'. Lesson '+(ci+1)+' of '+CH.length+'. ',h('a',{href:'#r-'+c._id,text:'Read as one page'})]),top,stage,nav);
notePanel(m,c);procedureLink(m,c);
function ans(cd,right,fb,pts){var id=cd.q.id,ft=!tried[id];tried[id]=1;if(ft)first[id]=right;qset(id,right?'got':'review');if(!right&&!again[id]){again[id]=1;cards.push({k:'q',q:cd.q,again:true})}var hit=award(pts);gain+=pts;cd.res=right;var sok=save();joyChip();fb.textContent+=' +'+pts+(pts===1?' point.':' points.')+(right?'':' It comes back at the end of this lesson.')+(sok?'':' Kept on this page only. This browser would not save it. Use Save progress file.');if(hit)cheer('Daily goal reached!',true);else if(right&&ft)cheer('+'+pts+' points');pg.max=cards.length;cnt.textContent='Card '+(pos+1)+' of '+cards.length;next.disabled=false;next.focus()}
function draw(focus){var cd=cards[pos],hd=h('h2',{id:'lph',tabindex:'-1'}),kick=h('p',{'class':'kick'});KEYS=null;stage.replaceChildren(kick,hd);next.disabled=false;next.textContent=pos===cards.length-1?'Complete lesson':'Continue';back.hidden=pos===0;pg.max=cards.length;pg.value=pos;cnt.textContent='Card '+(pos+1)+' of '+cards.length;
if(cd.k==='goal'){kick.textContent='Lesson '+(ci+1);hd.textContent=c.goal?'Your goal':'Ready?';if(c.goal)T(stage,c.goal);stage.append(h('p',{'class':'mu',text:(cards.length-1)+' short cards'+(qn?' with '+qn+(qn===1?' quick question':' quick questions'):'')+'. About '+Math.max(2,Math.round(cards.length*0.7))+' minutes. Answer well first time to earn 3 stars.'}));if(S.stars[c._id])stage.append(h('p',{'class':'nst',role:'img','aria-label':'Best so far: '+S.stars[c._id]+' of 3 stars'},[1,2,3].map(function(k){return ico('star',k<=S.stars[c._id]?'on':'off')})))}
else if(cd.k==='ex'){kick.textContent='Learn';hd.textContent=cards.filter(function(x){return x.k==='ex'}).length>1?'Key idea '+(cards.filter(function(x){return x.k==='ex'}).indexOf(cd)+1):'Key idea';cd.p.forEach(function(p,i){stage.append(lessonText(c,p,cd.offset+i))})}
else if(cd.k==='vis'){kick.textContent='Picture it';hd.textContent=str(cd.v.title)||'See it';var f=null;try{f=visual(cd.v)}catch(e){}if(f){stage.append(f);fitText(f)}}
else if(cd.k==='terms'){kick.textContent='Words to know';hd.textContent='Key terms';stage.append(h('p',{'class':'mu',text:'Say what each term means, then tap to check.'}));cd.t.forEach(function(g){var d=h('span',{'class':'fd',text:str(g.def)+(g.example?' Example: '+str(g.example):'')}),b=h('button',{type:'button','class':'flip','aria-expanded':'false'},[h('strong',{text:str(g.term)}),h('span',{'class':'fh',text:'Tap to check'}),d]);d.hidden=true;d.style.display='';b.addEventListener('click',function(){var o=d.hidden;d.hidden=!o;if(d.hidden)d.style.display='';b.setAttribute('aria-expanded',String(!d.hidden));b.children[1].textContent=d.hidden?'Tap to check':'Tap to hide'});stage.append(b)})}
else if(cd.k==='steps'){kick.textContent='Do it';hd.textContent='Step by step';var st=objs(c.steps),ol=h('ol'),k=0,more=h('button',{type:'button','class':'btn',text:'Show next step'});stage.append(ol);function add(){var s=st[k++],li=h('li',{tabindex:'-1'});T(li,s.do);if(s.see)li.append(h('div',{'class':'mu'},[h('strong',{text:'You should see: '}),str(s.see)]));if(s.ifNot)li.append(h('div',{'class':'mu'},[h('strong',{text:'If not: '}),str(s.ifNot)]));ol.append(li);if(k>=st.length)more.remove();return li}add();if(st.length>1){stage.append(h('div',{'class':'row'},[more]));more.addEventListener('click',function(){var li=add();li.focus()})}}
else if(cd.k==='wex'){kick.textContent='Worked example';hd.textContent='Watch it work';var ps=str(cd.x).split(/\n{2,}/).map(function(s){return s.trim()}).filter(Boolean);if(ps.length<2){var ss=str(cd.x).match(/[^.!?]+[.!?]+(\s|$)|[^.!?]+$/g)||[str(cd.x)];if(ss.length>2)ps=[ss.slice(0,Math.ceil(ss.length/2)).join('').trim(),ss.slice(Math.ceil(ss.length/2)).join('').trim()]}stage.append(h('p',{text:ps[0]||''}));if(ps.length>1){var rest=h('div',{'class':'rv'});ps.slice(1).forEach(function(p){rest.append(h('p',{text:p}))});stage.append(h('p',{'class':'mu',text:'What happens next? Think, then reveal.'}),revealBtn('Show the rest',rest),rest)}}
else if(cd.k==='code'){kick.textContent='Try this';hd.textContent='Try it yourself';stage.append(h('pre',{text:str(c.code)}))}
else if(cd.k==='rule'){kick.textContent='Remember';hd.textContent='Rule of thumb';stage.append(h('p',null,[h('strong',{text:str(c.rule.text)})]));if(c.rule.fails){var fl=h('p',{text:'It fails when: '+str(c.rule.fails)});stage.append(h('p',{'class':'mu',text:'Can you think of a case where this rule breaks?'}),revealBtn('When does it fail?',fl),fl)}}
else if(cd.k==='mis'){kick.textContent='Spot the trap';hd.textContent='Common mistakes';stage.append(h('p',{'class':'mu',text:'Why is each one wrong? Think first, then check.'}));objs(c.mistakes).slice(0,4).forEach(function(x){var why=h('div',null,[x.why?h('p',null,[h('strong',{text:'Why it goes wrong: '}),str(x.why)]):null,x.fix?h('p',null,[h('strong',{text:'Fix: '}),str(x.fix)]):null]);stage.append(h('div',{'class':'misc'},[h('p',null,[h('strong',{text:'Mistake: '}),str(x.m)]),revealBtn('Why is it wrong?',why),why]))})}
else if(cd.k==='q'){var q=cd.q,oq=OPT[q.id];kick.textContent=cd.again?'One more try':'Quick check';hd.textContent=q.q;var expl=h('p',null,[h('strong',{text:'Answer: '}),q.a]);
if(cd.res!==undefined){stage.append(h('p',{'class':'mu',text:'You answered this one '+(cd.res?'correctly.':'and it comes back later.')}),expl)}
else{next.disabled=true;if(oq){stage.append(h('p',{'class':'mu',text:'Pick one. Keys 1 to '+(oq.no.length+1)+' work too.'}));var w=optGrid(oq,function(right,fb){expl.hidden=false;ans(cd,right,fb,right?(tried[q.id]?3:10):1)});stage.append(w);expl.hidden=true;stage.append(expl);KEYS=w._keys}
else{var fb=h('p',{'class':'ofb',role:'status'}),fr=h('div',{'class':'rv'}),kn=h('button',{type:'button','class':'btn primary',text:'I knew it'}),nt=h('button',{type:'button','class':'btn',text:'Not yet'});fr.append(expl,h('p',{'class':'mu',text:'Be honest: did your answer match?'}),h('div',{'class':'row'},[kn,nt]),fb);stage.append(h('p',{'class':'mu',text:'Say your answer out loud or in your head, then flip the card.'}),revealBtn('Flip the card',fr,function(){kn.focus()}),fr);
function self(r){kn.remove();nt.remove();fb.textContent=r?'Great recall!':'No problem. Seeing it again helps it stick.';fb.className='ofb'+(r?' good':'');ans(cd,r,fb,r?(tried[q.id]?3:5):1)}kn.addEventListener('click',function(){self(true)});nt.addEventListener('click',function(){self(false)})}}}
if(focus){window.scrollTo(0,0);try{hd.focus({preventScroll:true})}catch(e){hd.focus()}}}
function finish(){KEYS=null;var nf=0;c._q.forEach(function(q){if(first[q.id])nf++});var st=qn?(nf===qn?3:(nf*3>=qn*2?2:1)):3;S.done[c._id]=true;S.stars[c._id]=Math.max(S.stars[c._id]||0,st);var bonus=20+(st===3?10:0),hit=award(bonus);gain+=bonus;var sok=save();joyChip();try{drawNav('c-'+c._id)}catch(e){}
top.remove();nav.remove();stage.replaceChildren();var hd=h('h2',{id:'lph',tabindex:'-1',text:st===3?'Perfect lesson!':(st===2?'Lesson complete!':'Lesson complete. Practice will make it stick.')});
stage.append(h('p',{'class':'kick',text:'Lesson '+(ci+1)+' done'}),hd,h('div',{'class':'bigstars',role:'img','aria-label':st+' of 3 stars'},[1,2,3].map(function(k){return ico('star',k<=st?'on':'off')})),facts([['Right first time',qn?nf+' of '+qn:'No questions in this lesson'],['Points earned',String(gain)],['Day streak',String(streak())+(streak()===1?' day':' days')],['Today',Math.min(todayX(),GOAL)+' of '+GOAL+' points for your daily goal']]));
if(st<3&&qn)stage.append(h('p',{'class':'mu',text:'Missed questions come back in Practice What You Missed. Play the lesson again any time to earn more stars.'}));
var dst=h('p',{'class':'mu',role:'status',text:sok?'Chapter marked done.':'Chapter marked done on this page only. This browser would not save it. Use Save progress file.'});if(!sok)poSet(dst,'Chapter marked done. Now saved in this browser.');stage.append(dst);
var row=h('div',{'class':'row'}),nx=ci<CH.length-1?h('a',{'class':'btn primary',href:'#c-'+CH[ci+1]._id,text:'Next lesson'}):(QS.length?h('a',{'class':'btn primary',href:'#test',text:'Take the Self-Test'}):h('a',{'class':'btn primary',href:'#start',text:'Back to the map'}));row.append(nx);
ACT.filter(function(a){return a.claims.some(function(k){return k.split(':')[0]===c._id})}).slice(0,2).forEach(function(a){row.append(h('a',{'class':'btn',href:'#a-'+a.id,text:'Play: '+a.title}))});
var ag=h('button',{type:'button','class':'btn',text:'Play again'});ag.addEventListener('click',function(){render(true)});row.append(ag,h('a',{'class':'btn',href:'#start',text:'Lesson map'}));stage.append(row);
cheer(hit?'Daily goal reached!':(st===3?'Perfect! +':'+')+gain+' points',true);window.scrollTo(0,0);try{hd.focus({preventScroll:true})}catch(e){hd.focus()}}
back.addEventListener('click',function(){if(pos>0){pos--;draw(true)}});next.addEventListener('click',function(){if(next.disabled)return;if(pos<cards.length-1){pos++;draw(true)}else finish()});draw(false)}
function hero(m){if(!CH.length||LIB)return;var s=streak(),tx=todayX(),f=Math.min(1,tx/GOAL),R0=26,C0=2*Math.PI*R0;
var ring=sv('svg',{viewBox:'0 0 64 64','class':'ring','aria-hidden':'true',focusable:'false'},[sv('circle',{cx:32,cy:32,r:R0,'class':'rb'}),sv('circle',{cx:32,cy:32,r:R0,'class':'rf','stroke-dasharray':C0.toFixed(1),'stroke-dashoffset':(C0*(1-f)).toFixed(1),transform:'rotate(-90 32 32)'})]);
function stat(ic,n,l){return h('div',{'class':'hs'},[ic,h('strong',{text:String(n)}),h('span',{'class':'mu',text:l})])}
m.append(h('section',{'class':'hero card','aria-label':'Your progress'},[h('div',{'class':'hrow'},[stat(ico('flame','fl'),s,s===1?'day streak':'days streak'),stat(ico('bolt','bo'),S.xp||0,'points'),stat(ico('star','on'),starsTotal(),'of '+CH.length*3+' stars'),h('div',{'class':'hs'},[ring,h('span',{'class':'mu',text:'Today: '+Math.min(tx,GOAL)+' of '+GOAL})])]),h('p',{'class':'mu',text:tx>=GOAL?'Daily goal reached. Great work.':(s?'Keep your streak going: finish one lesson today.':'Finish one lesson a day to build a streak.')})]));
var mp=h('div',{'class':'map'}),tg=CH.filter(function(c){return!S.done[c._id]})[0],last=null,ol0=null;
CH.forEach(function(c,i){if(c._lv!==last){last=c._lv;mp.append(h('h3',{text:lvLabel(c._lv)}));ol0=h('ol',{'class':'path'});mp.append(ol0)}var st=S.stars[c._id]||0,dn=!!S.done[c._id],cur=!LIB&&c===tg,a=h('a',{href:'#c-'+c._id,'class':'node'+(dn?' dn':'')+(cur?' cur':'')},[h('span',{'class':'nb','aria-hidden':'true',text:String(i+1)}),h('span',{'class':'nt'},[h('span',{text:str(c.title)||c._id}),dn?h('span',{'class':'nst',role:'img','aria-label':st?st+' of 3 stars':'Done'},st?[1,2,3].map(function(k){return ico('star',k<=st?'on':'off')}):[h('span',{'class':'mu',text:'Done'})]):h('span',{'class':'mu',text:cur?'Up next':(LIB?'':'Not started')})])]);if(!LIB)a.querySelector('.nt').append(h('span',{'class':'mu recall',text:predicted(c)}));if(cur)a.setAttribute('aria-current','step');ol0.append(h('li',null,[a]))});
m.append(h('h2',{text:'Your lesson path'}),mp)}
function levelPage(m,lv){var cs=CH.filter(function(c){return c._lv===lv}),dn=cs.filter(function(c){return S.done[c._id]}).length;m.append(h('h1',{text:lvLabel(lv)}));if(!LIB)m.append(h('p',{'class':'mu',text:dn+' of '+cs.length+' chapters done.'}));if(LIB){m.append(h('p',{'class':'mu',text:cs.length+' guides in this shelf. Open any guide.'}));libShelfBooks(m,lv);return}m.append(h('ul',null,cs.map(function(c){return h('li',null,[h('a',{href:'#c-'+c._id,text:str(c.title)||c._id}),' ',h('a',{href:'#r-'+c._id,'class':'mu',text:'(read as a page)'})])})))}function chQuiz(m,c){m.append(h('h1',{text:'Questions: '+(str(c.title)||c._id)}),h('p',{'class':'mu',text:'Try to answer first. Then show the answer.'}),h('p',{'class':'mu sofar',text:sofarT(counts(S))}));c._q.forEach(function(q){m.append(quiz(q))});m.append(h('p',null,[h('a',{'class':'btn',href:'#r-'+c._id,text:'Back to the chapter'})]))}
function procedureLink(m,c){
 if(!procedures.includes(c))return;
 var i=S.steps[c._id]||0,n=objs(c.steps).length;
 m.append(h('p',null,[h('a',{'class':'btn',href:'#steps-'+c._id,text:(i===n?'Completed':i?'Resume step '+(i+1):'Step mode')+' / '+c.title})]))
}
function stepPage(m,c){
 var steps=objs(c.steps),id=c._id,box=h('section',{'class':'card'}),status=h('p',{role:'status'});
 m.append(h('h1',{text:c.title}),h('p',null,[h('a',{href:'#r-'+id,text:'Read the full guide first'})]),box,status,h('p',null,[h('a',{href:'#care',text:'Care schedule and setup'})]));
 function draw(){
  var i=S.steps[id]||0,s=steps[i],heading=h('h2',{tabindex:'-1',text:s?'Step '+(i+1)+' of '+steps.length:'Procedure complete'});
  box.replaceChildren(heading);
  if(s){T(box,s.do);if(s.see)box.append(lead('You should see',s.see));if(s.ifNot)box.append(lead('If not',s.ifNot))}
  var row=h('div',{'class':'row'});
  function move(label,j){
   var b=ib('',label);b.onclick=function(){S.steps[id]=j;status.textContent=save()?'Place saved.':'Place kept for this visit only.';draw().focus()};row.append(b)
  }
  if(i)move('Previous step',i-1);
  if(s)move(i===steps.length-1?'Finish procedure':'Show next step',i+1);
  if(i)move('Start over',0);
  box.append(row);return heading
 }
 draw()
}
function carePage(m){
 m.append(h('h1',{text:'Care schedule and setup'}),h('p',{text:'Set reminders using your manual and device prompts. Choose 1 to 3,650 days between checks. Dates stay here, with no alerts.'}));
 tasks.forEach(function(t){
  var last=h('input',{type:'date',min:'2000-01-01',max:today(),required:''}),days=h('input',{type:'number',min:1,max:3650,step:1,required:''});
  var keep=ib('','Save reminder'),clear=ib('','Clear reminder'),status=h('p',{role:'status'});
  function show(){
   var v=S.care[t.id],next=v&&addDays(v.last,v.days);
   last.value=v?v.last:'';days.value=v?v.days:'';clear.disabled=!v;
   status.textContent=v?'Next due '+next+(next<today()?' (overdue)':next===today()?' (today)':''):'No reminder set.'
  }
  function update(){var ok=save();show();if(!ok)status.textContent+=' For this visit only.'}
  keep.onclick=function(){if(!last.reportValidity()||!days.reportValidity())return;S.care[t.id]={last:last.value,days:days.valueAsNumber};update()};
  clear.onclick=function(){delete S.care[t.id];update();last.focus()};
  m.append(h('section',{'class':'card care-task'},[h('h2',null,[h('a',{href:'#r-'+t.chapter,text:t.title})]),h('label',{'class':'kd-choice'},['Last done',last]),h('label',{'class':'kd-choice'},['Repeat after (days)',days]),h('div',{'class':'row'},[keep,clear]),status]));show()
 });
 (function(){if(!globalThis.OmnCalendar)return;var b=ib('','Download care calendar (.ics)'),st=h('p',{role:'status','class':'mu'});b.addEventListener('click',function(){var items=tasks.filter(function(t){return S.care[t.id]}).map(function(t){return{id:t.id,title:t.title,last:S.care[t.id].last,days:S.care[t.id].days}}),ics=careCalendar(items);if(!ics){st.textContent='Save a reminder first. Then there is a date to add.';return}dl('care-'+ID+'.ics',ics,'text/calendar');st.textContent='Download started: care-'+ID+'.ics. It holds the next due day of each saved reminder.'});m.append(h('h2',{text:'Calendar file'}),h('div',{'class':'row'},[b]),st)})();
 m.append(h('h2',{text:'Step-by-step setup'}));
 procedures.forEach(function(c){procedureLink(m,c)})
}
function view(id){var m=$('#main'),st=D.start&&typeof D.start==='object'?D.start:{};
if(id==='start'){m.append(h('h1',{text:lb('start','Start Here')}));
if(st.what)m.append(h('p',{text:str(st.what)}));
var dn0=CH.filter(function(c){return S.done[c._id]}).length,tg=CH.filter(function(c){return!S.done[c._id]})[0];
if(CH[0]){if(LIB){libShelves(m,'Assorted care and setup guides on '+CH.length+' topics. Pick any shelf or guide; nothing is locked in order.');m.append(h('p',{'class':'mu'},[h('a',{href:'#me',text:lb('me','My Progress')}),' · ',h('a',{href:'#glossary',text:lb('glossary','Glossary')})]))}else m.append(h('p',null,[h('a',{'class':'btn primary',href:tg?'#c-'+tg._id:(QS.length?'#test':'#start'),text:dn0===0?'Start Level 1':(tg?'Continue: '+str(tg.title):(QS.length?'All chapters done. Take the Self-Test':'All chapters done'))})]),h('p',{'class':'mu'},['Your progress: '+dn0+' of '+CH.length+' chapters done. ',h('a',{href:'#me',text:lb('me','My Progress')})]))}else m.append(h('p',{text:'This guide has no chapters yet. Ask the AI that made this file to rebuild it.'}));
hero(m);ACT.filter(function(a){return a.type==='plan'}).forEach(function(a){m.append(h('p',null,[h('a',{'class':'btn',href:'#a-'+a.id,text:'Write '+a.title.charAt(0).toLowerCase()+a.title.slice(1)})]))});
EMB.forEach(function(e){var b=h('button',{type:'button','class':'btn',text:e.label});b.addEventListener('click',function(){embOpen(e,b)});m.append(h('p',null,[b]));if(e.note)m.append(h('p',{'class':'mu',text:e.note}))});
if(st.one)m.append(lead('If you only read one thing',st.one,'rule'));
if(M.notVerifiedFor)m.append(h('div',{'class':'note'},[h('strong',{text:'Not verified for: '}),str(M.notVerifiedFor)]));
var fx=[['Who it is for',st.who],['What you need first',st.need],['What you will be able to do',st.gain],['How long it takes',st.time],['How to use it',st.use]].filter(function(x){return x[1]});if(fx.length)m.append(facts(fx));
if(strs(st.rules).length)m.append(h('h2',{text:'The most important rules of thumb'}),ul(st.rules));
var meta=[['Topic',M.topic],['Reader',M.reader],['Facts checked as of',M.asOf],['Assumptions',strs(M.assumptions).join('\n\n')]].filter(function(x){return x[1]});if(meta.length)m.append(h('h2',{text:'About this guide'}),facts(meta))}
else if(id==='big'){var B=D.big&&typeof D.big==='object'?D.big:{};m.append(h('h1',{text:'Big Picture'}));T(m,B.text);if(strs(B.map).length)m.append(h('h2',{text:'Map of this guide'}),ul(B.map))}
else if(id==='glossary'||id.indexOf('gl-')===0){var gwant=id.indexOf('gl-')===0?id.slice(3):'';if(gwant&&!G.some(function(g){return slug(g.term)===gwant||str(g.term)===gwant})){nfCh(m);return}m.append(h('h1',{text:'Glossary'}));var f=h('input',{type:'search','aria-label':'Filter terms',placeholder:'Filter terms'}),box=h('div');
function draw(){var q=f.value.toLowerCase();box.replaceChildren();var rows=G.slice().sort(function(a,b){return str(a.term).localeCompare(str(b.term))}).filter(function(g){return(str(g.term)+' '+str(g.def)).toLowerCase().indexOf(q)>-1}).map(function(g){return[str(g.term),str(g.def)+(g.example?'\n\nExample: '+str(g.example):'')]});if(rows.length)box.append(facts(rows));if(!rows.length)box.append(h('p',{text:'No term matches. Clear the filter.'}))}
f.addEventListener('input',draw);m.append(f,box);draw();if(gwant)[].slice.call(box.querySelectorAll('dt')).some(function(dt){if(slug(dt.textContent)===gwant||dt.textContent===gwant){dt.id='gt-'+gwant;dt.setAttribute('tabindex','-1');dt.style.outline='2px solid currentColor';dt.style.outlineOffset='3px';setTimeout(function(){dt.scrollIntoView({block:'center'});dt.focus({preventScroll:true})},0);return true}})}
else if(id==='rules'){m.append(h('h1',{text:'Rules of Thumb'}),tbl(['Rule','Works when','Fails when'],objs(D.rules).map(function(r){return[r.rule,r.works,r.fails]})))}
else if(id==='decide'){m.append(h('h1',{text:'Which One Do I Pick?'}),tbl(['If','Then'],objs(D.decide).map(function(r){return[r.if,r.then]})));if(D.decideDefault)m.append(lead('If unsure',D.decideDefault,'rule'))}
else if(id==='ref'){m.append(h('h1',{text:'Quick Reference'}));objs(D.ref).forEach(function(s){m.append(h('h2',{text:str(s.name)}),ul(s.items))})}
else if(id==='drill'&&QS.length){var tdy=today(),sk=drillSkip||{},g=[[],[],[],[]],nxd=null;drillSkip=null;CH.concat([{_q:glQs(),_id:'__glossary__'}]).forEach(function(c,ci){if(drillChapter&&drillChapter!==c._id)return;var k=[0,0,0,0];c._q.forEach(function(q){var v=S.q[q.id],o=S.qd[q.id],gi=-1,dd='';if(v==='review'){gi=0;dd=o?o.d:''}else if(v==='got'){var od=o?(far(o,tdy)?tdy:o.d):'';if(!o||od<=tdy){gi=1;dd=od}else if(nxd===null||od<nxd)nxd=od}else gi=q.gl?3:2;if(gi>-1)g[gi].push({q:q,d:dd,k:k[gi]++,ci:ci})})});var pk=[];g.forEach(function(a){a.sort(function(x,y){return x.d<y.d?-1:(x.d>y.d?1:(x.k-y.k||x.ci-y.ci))});a.forEach(function(x){if(pk.length<drillSize&&!sk[x.q.id])pk.push(x.q)})});if(pk.length<drillSize)g.forEach(function(a){a.forEach(function(x){if(pk.length<drillSize&&pk.indexOf(x.q)<0)pk.push(x.q)})});var cnt=g[0].length+g[1].length+g[2].length+g[3].length;m.append(h('h1',{text:'Practice What You Missed'}),h('p',{'class':'mu',text:'Questions you marked review again come first, then ones due again on an FSRS-5 adaptive spaced-repetition schedule (intervals grow as you remember them and shorten when you miss), then ones you have not tried, then glossary terms (asked both ways round: term to meaning and meaning to term). Choose all chapters to mix questions. Try to answer first, then mark each question so the list moves on.'}),h('p',{'class':'mu sofar',text:sofarT(counts(S))}));var scope=choice(m,'Chapter',[['','All chapters']].concat(CH.map(function(c){return[c._id,c.title]}),G.length?[['__glossary__','Glossary']]:[]),drillChapter);
var size=choice(m,'Session size',[6,12,20].map(function(n){return[n,n+' questions']}),drillSize);
var start=ib('','Apply and start practice');
start.onclick=function(){drillChapter=scope.value;drillSize=Number(size.value);render(true);var first=$('.q button');if(first)first.focus()};
m.append(h('div',{'class':'row'},[start]),h('p',{role:'status',text:pk.length+' questions ready.'}));
if(!pk.length){m.append(h('p',{text:'Nothing is due. '+(nxd?'The next question is due on '+nxd+'.':'Every question is marked got it.')+' Come back then.'}))}else{pk.forEach(function(q){
 var box=quiz(q),c=CH.find(function(c){return c._q.includes(q)});
 box.prepend(h('p',{'class':'mu context'},[c?h('a',{href:'#r-'+c._id,text:'Level '+c._lv.id+' / Chapter '+(CH.indexOf(c)+1)+' / '+c.title}):h('a',{href:'#glossary',text:'Glossary'})]));
 m.append(box)
});if(cnt>pk.length){var nb=h('button',{type:'button',text:'Show different questions'});nb.addEventListener('click',function(){drillSkip={};pk.forEach(function(q){drillSkip[q.id]=1});render(true)});m.append(h('div',{'class':'row'},[nb]))}else m.append(h('p',{'class':'mu',text:'These are all the questions to practise now.'}))}}
else if(id==='test'&&QS.length){m.append(h('h1',{text:'Self-Test'}),h('p',{'class':'mu',text:'Try to answer first. Then show the answer.'}),h('p',{'class':'mu sofar',text:sofarT(counts(S))}));examPanel(m);CH.forEach(function(c){if(c._q.length){m.append(h('h2',{text:str(c.title)}));c._q.forEach(function(q){m.append(quiz(q))})}});m.append(h('p',{'class':'mu sofar',text:sofarT(counts(S))}),h('p',null,[h('a',{'class':'btn primary',href:D.next?'#next':'#start',text:D.next?lb('next','What To Do Next'):lb('start','Start Here')})]))}
else if(id==='next'){var nx=D.next&&typeof D.next==='object'?D.next:{};m.append(h('h1',{text:'What To Do Next'}));if(strs(nx.actions).length)m.append(h('h2',{text:'First actions'}),h('ol',null,strs(nx.actions).map(function(x){return h('li',{text:x})})));if(strs(nx.practice).length)m.append(h('h2',{text:'Practice'}),ul(nx.practice));if(strs(nx.deeper).length)m.append(h('h2',{text:'Go deeper'}),ul(nx.deeper))}
else if(id==='unsure'){var U=D.uncertain&&typeof D.uncertain==='object'?D.uncertain:{},any=false;m.append(h('h1',{text:'What We Are Not Sure About'}));
[['Gaps',U.gaps],['Added context',U.added],['Not verified',U.unverified],['Recheck later',U.recheck]].forEach(function(x){if(strs(x[1]).length){any=true;m.append(h('h2',{text:x[0]}),ul(x[1]))}});
if(objs(U.conflicts).length){any=true;m.append(h('h2',{text:'Contrary evidence'}),tbl(['Claim','Sides','Better supported','Why'],objs(U.conflicts).map(function(c){return[c.claim,Array.isArray(c.sides)?strs(c.sides).join('; '):c.sides,c.better,c.why]})))}
if(!any)m.append(h('p',{text:'Nothing is listed here.'}))}

else if(id==='ai'){m.append(h('h1',{text:'For AI Tools'}));T(m,D.ai);m.append(h('p',{text:'All knowledge in this guide is in the data blocks (template elements marked data-kd) inside this file.'}))}
else if(id==='care'&&tasks.length)carePage(m);
else if(id.indexOf('steps-')===0){
 var procedure=procedures.find(function(c){return c._id===id.slice(6)});
 if(procedure)stepPage(m,procedure);else nfCh(m)
}
else if(id==='me')me(m);
else if(id==='help'){m.append(h('h1',{text:'Help'}),h('ul',null,['Press the big button to start a lesson: short cards, quick questions, points and stars. Every lesson can also be read as one page.','Answer a question well the first time for up to 10 points. Finish one lesson a day to keep your streak.','Use Menu (or the list at the side) to jump anywhere.','Your progress may be saved in this browser. For a reliable backup, open My Progress and select Save progress file.'].concat(ACT.length?['Practice and Play has small simulations and activities. Nothing is timed. Use the keyboard or a tap: you never have to drag.']:[]).map(function(x){return h('li',{text:x})})),h('h2',{text:'Your data and settings'}));
m.append(facts([['Where your data lives','This guide sends no progress to a server. If your browser permits storage, it retains your progress locally, one earlier copy and up to two unreadable copies. For a file opened directly from a device, storage behaviour can vary between browsers or file locations. Storage may be blocked or cleared. Export a progress file regularly; it is your portable backup.'],['How to save a copy','Open My Progress and select Save progress file. The file is not encrypted. It includes notes, settings, review history, care records and plans.'],['How to restore','Open My Progress and choose a progress file. You see what it holds first. Nothing changes until you select Merge progress or Replace my progress.'],['How to delete','Open My Progress and select Reset all progress. It erases the progress, saved plans and every kept copy stored in this browser for this guide.'],['Reading and review','Set text size, line spacing and target recall in My Progress.'],['Changing the look','Use the Look menu at the top. Paper is light, Charcoal is dark, Black is darkest, and Auto follows your device. Other pages on the same site that use these looks follow your choice.'],['What survives Reset','Your Look choice and any progress files you saved. Clearing the browser site data for this file erases everything stored here.']]),h('p',null,[h('a',{href:'#about',text:'Changing or updating this guide'})]))}
else if(id==='about'){var dz=M.design&&typeof M.design==='object'?M.design:{};m.append(h('h1',{text:'How This Guide Works'}));
m.append(facts([['Versions','Content updated '+(str(M.updated)||str(M.asOf)||'date unknown')+'. App '+(((document.querySelector('meta[name="kd-app"]')||{}).content||'').replace('kd-app/','')||APPV)+', engine kd-app '+APPV+'.']]));
var lg=objs(D.log);if(lg.length)m.append(h('h2',{text:'What changed'}),tbl(['Date','Change'],lg.map(function(x){return[x.date,x.what]})));
var fr=objs(D.fresh);m.append(h('h2',{text:'Check before relying'}));if(fr.length)m.append(tbl(['What','As of','Check again when'],fr.map(function(x){return[x.what,x.asOf||'not checked',x.recheck||'none']})));else m.append(h('p',{text:'No fact in this guide is marked as likely to change.'}));
var ds=[['Concept',dz.concept],['Voice',dz.voice],['Colour',dz.hue],['Type',dz.type],['Corners',dz.radius],['Spacing',dz.density]].filter(function(x){return x[1]});if(ds.length)m.append(h('h2',{text:'How it looks and why'}),facts(ds));
var pr=objs(D.practice);if(pr.length)m.append(h('h2',{text:'How it was checked'}),tbl(['Area','Adopted','Rejected','Source','As of','Check again when'],pr.map(function(x){return[x.area,x.adopted,x.rejected||'none',x.source||'none',x.asOf,x.recheck]})));
m.append(h('h2',{text:'How to update this guide'}),h('h3',{text:'With an AI'}),h('ol',null,['Save your progress first: open My Progress, then select Save progress file.','Give an AI this file and the companion study-builder instructions, and type UPDATE. Say what changed: new notes, a date check, or a new look.','Open the new file and restore your progress: My Progress, then Restore progress file.','The AI reads the manifest inside this file (the template element marked data-kd=manifest) to know how.'].map(function(x){return h('li',{text:x})})),h('h3',{text:'By hand'}),h('ol',null,['To change a fact yourself: keep a copy of this file, open it in a plain-text editor, find the block that starts with <template data-kd="base"> (the first match is the right one), change the value you want (text sits inside quotes; hue is a number without quotes; never type a double quote, a backslash, a line break, a < or an & inside the text; use an apostrophe), also set asOf and updated in meta to today (written like 2026-10-31), save, and reload the page.','To change the look yourself: in that same block, find "meta" and change hue (a number from 0 to 359), type (sans, serif or humanist), radius (soft or sharp) or density (airy or compact), save, and reload. A wrong value is ignored and the default is used. Do not change anything outside that block: the app checks its own code and stops if it is altered.','To find a fact, search the file for a word from it. A fact can appear in more than one place, so search for the old value, the bare number too, and the Conflicts and Quick Reference entries, and change every place, then add a line to the log list in the same block, copying an existing one and putting a comma after the previous entry, for example {"date":"2026-10-31","what":"Changed a fact."}.'].map(function(x){return h('li',{text:x})})))}
else if(id==='licences'){
m.append(h('h1',{text:'Licence and reuse'}),h('h2',{text:'MIT License'}),h('p',{text:'Copyright (c) 2026 Contributors to this study app'}),h('p',{text:'Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:'}),h('p',{text:'The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.'}),h('p',{text:'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.'}),h('h2',{text:'Scope and limits'}),h('p',{text:EMB.length?'The study page uses text controls and generated graphics, with no third-party icon set, external fonts or remote scripts. The embedded game carries its own images, 3D models and the three.js library; see its Third-party notices.':'This file uses text controls and generated graphics. It does not embed a third-party icon set, external fonts, images or remote scripts.'}),h('p',{text:'Only the rights held or validly licensed by a distributor can be granted under MIT. The notice does not establish rights to any inherited source expression or code. Confirm the rights chain before public release.'}));var so=objs(D.sources);if(so.length)m.append(h('h2',{text:'Sources'}),tbl(['Source','Title','Date','Rights','Used for'],so.map(function(x){return[x.id,x.title,x.date,x.rights,x.use]})));}

else if(id==='play'&&(ACT.length||actBad))playPage(m);
else if(id.indexOf('a-')===0)actView(m,id);
else if(id.indexOf('s:')===0)search(m,id);
else if(id.indexOf('r-')===0){var c=CH.filter(function(x){return'r-'+x._id===id})[0];if(c)chapter(c);else nfCh(m)}
else if(id.indexOf('lv-')===0){var lvs=[];CH.forEach(function(c){if(lvs.indexOf(c._lv)<0)lvs.push(c._lv)});var lv=lvs.filter(function(x){return'lv-'+str(x.id)===id})[0];if(lv)levelPage(m,lv);else nfCh(m)}
else if(id.indexOf('qz-')===0){var c=CH.filter(function(x){return'qz-'+x._id===id})[0];if(c&&c._q.length)chQuiz(m,c);else nfCh(m)}
else if(id.indexOf('c-')===0){var c=CH.filter(function(x){return'c-'+x._id===id})[0];if(c)lesson(c);else nfCh(m)}
else nfCh(m)}
var NFL=false;function slug(t){return str(t).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'')}function rid(){var raw=location.hash.slice(1),id=dec(raw)||'start',m;if(raw.indexOf('s:')===0)return 's:'+raw.slice(2);if(/^search\//.test(id))return 's:'+raw.slice(raw.indexOf('/')+1).replace(/^%2[fF]/,'');m=/^(chapter|read|lesson|level|quiz|glossary|activity)\/(.+)$/.exec(id);if(m)return({chapter:'r-',read:'r-',lesson:'c-',level:'lv-',quiz:'qz-',glossary:'gl-',activity:'a-'})[m[1]]+m[2];var aliases={quiz:'test',review:'drill',flashcards:'drill',practice:'play',progress:'me',licence:'licences',glossary:'glossary'};return Object.prototype.hasOwnProperty.call(aliases,id)?aliases[id]:id}function navCur(id){return id.indexOf('a-')===0?'play':(id.indexOf('r-')===0||id.indexOf('qz-')===0?'c-'+id.slice(id.indexOf('-')+1):(id.indexOf('gl-')===0?'glossary':id))}function nfCh(m){NFL=true;m.append(h('h1',{text:'Not found'}),h('p',null,[h('a',{href:'#start',text:'Go to Start Here'})]))}function render(route){var id=rid();
applyReading();KEYS=null;var m=$('#main');m.replaceChildren();
if(bad)m.append(h('div',{'class':'note',text:'Part of this guide data could not be read ('+bad+' block'+(bad>1?'s':'')+'). Your saved progress is safe. Some content may be missing. If you just edited this file by hand, undo your last edit. Otherwise ask the AI that made this file to resend the missing chunk.'}));
if(missN.length)m.append(h('div',{'class':'note',text:(missN.length>1?'Chunks '+missN.slice(0,10).join(', ')+(missN.length>10?' and '+(missN.length-10)+' more':'')+' are missing':'Chunk '+missN[0]+' is missing')+', so some content is not here yet. Ask the AI that made this file to resend '+(missN.length>1?'them':'it')+'.'}));if(dupN)m.append(h('div',{'class':'note',text:'A chunk was pasted more than once, or had no number. Only the last copy of a repeated chunk was used.'}));
if(loadNote){m.append(h('div',{'class':'note',role:'status',text:loadNote}));loadNote=''}
vbar();
try{view(id)}catch(e){m.append(h('div',{'class':'note',text:'This part of the guide could not be shown. Your progress is safe. Open another section, or ask the AI that made this file to rebuild it.'}))}
if(NFL){NFL=false;loadNote='That page was not found, so you are at Start Here instead.';try{history.replaceState(null,'','#start')}catch(e){location.hash='#start'}return render(route)}
try{drawNav(navCur(id))}catch(e){}
if(route){$('#side').classList.remove('open');$('#menu').setAttribute('aria-expanded','false');$('#mt').textContent='Menu'}var nv=NAV.filter(function(x){return x[0]===id&&!x[2]})[0],h1=$('#main h1'),gt=str(M.title)||'Guide';if(nv&&h1)h1.textContent=nv[1];document.title=h1&&h1.textContent!==gt?h1.textContent+' - '+gt:gt;
if(route){m.focus();window.scrollTo(0,0)}}
build();joyInit();var fu=$('#ftU'),fL=$('#ftL');if(fu)fu.textContent=lb('unsure','What We Are Not Sure About');if(fL)fL.textContent=lb('licences','Licence and reuse');document.querySelectorAll('a[href="#help"]').forEach(function(a){a.textContent=lb('help','Help')});$('#ttl').textContent=str(M.title)||'Guide';applyLook();
function setHH(){R.style.setProperty('--hh',$('header').offsetHeight+'px')}
setHH();window.addEventListener('resize',setHH);try{new ResizeObserver(setHH).observe($('header'))}catch(e){}
$('#look').addEventListener('click',function(){var c=document.documentElement.getAttribute('data-look')||look()||sysLook(),nx=(c==='charcoal'||c==='black')?'paper':'charcoal';lookMem=nx;sset(LK,nx);var raw=sread(HK),p=null,okp=true;if(raw!==null){try{p=JSON.parse(raw)}catch(e){okp=false}if(okp&&!(p&&typeof p==='object'&&!Array.isArray(p)))okp=false}else p={schemaVersion:1};if(okp){p.look=nx;sset(HK,JSON.stringify(p))}applyLook()});window.addEventListener('storage',function(e){if(e.key===HK||e.key===LK||e.key===null){lookMem=null;applyLook()}});
try{matchMedia('(prefers-color-scheme: dark)').addEventListener('change',function(){if(!look())applyLook()})}catch(e){}
$('#nav').addEventListener('click',function(e){var la=e.target.closest&&e.target.closest('a');if(la){if(la.getAttribute('href')==='#'+(dec(location.hash.slice(1))||'start'))$('#main').focus();$('#side').classList.remove('open');$('#menu').setAttribute('aria-expanded','false');$('#mt').textContent='Menu'}});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&$('#side').classList.contains('open')){$('#side').classList.remove('open');$('#menu').setAttribute('aria-expanded','false');$('#mt').textContent='Menu';$('#menu').focus()}});
$('#menu').addEventListener('click',function(){var o=$('#side').classList.toggle('open');$('#menu').setAttribute('aria-expanded',String(o));$('#mt').textContent=o?'Close menu':'Menu'});
$('.skip').addEventListener('click',function(e){e.preventDefault();$('#main').focus()});
function go(){var q=$('#q').value.trim();if(q){var nh='s:'+encodeURIComponent(q);if(location.hash.slice(1)===nh)render(true);else location.hash=nh}}
$('#go').addEventListener('click',go);$('#q').addEventListener('keydown',function(e){if(e.key==='Enter'&&!e.isComposing&&e.keyCode!==229)go()});
window.addEventListener('hashchange',function(){render(true)});
window.addEventListener('storage',function(e){if(e.key!==PK||e.newValue===null)return;var s=null;try{s=clean(JSON.parse(e.newValue))}catch(x){}if(!s)return;S=s;applyReading();var ae=document.activeElement,has=!!(ae&&ae!==document.body&&ae.closest&&ae.closest('main,#side,header'));
if(!has&&rid()==='me'&&document.querySelector('main [role=status] button')){try{drawNav('me')}catch(x){}return}
if(!has){loadNote='Your progress changed in another tab. This page now shows the newest progress.';render(false);return}
var rt=rid(),d={tag:ae.tagName.toLowerCase(),id:ae.id,href:ae.getAttribute&&ae.getAttribute('href'),text:(ae.textContent||'').trim(),main:!!ae.closest('main'),side:!!ae.closest('#side'),sum:ae.tagName==='SUMMARY'};
if(rt==='me'&&document.querySelector('main [role=status] button')){try{drawNav(rt)}catch(x){}}else if(/^(start|me)$/.test(rt)){render(false)}else{try{var db=document.querySelector('main [data-c]');if(db){var on=!!S.done[db.getAttribute('data-c')];db.setAttribute('aria-pressed',String(on));db.textContent=on?'Chapter done. Select to undo':'Mark done and stay here';if(db.nextElementSibling)db.nextElementSibling.textContent=on?'Marked done.':''}document.querySelectorAll('main [data-q]').forEach(function(b){var qv=S.q[b.getAttribute('data-q')];b.setAttribute('aria-pressed',String(qv===b.getAttribute('data-v')));var bx=b.closest('.q');if(bx&&bx._say)bx._say()});document.querySelectorAll('.sofar').forEach(function(sf){sf.textContent=sofarT(counts(S))})}catch(x){}try{drawNav(rt)}catch(x){}}
var cur=document.activeElement;if(cur&&cur!==document.body&&document.body.contains(cur))return;var nf=null;
if(d.id)nf=document.getElementById(d.id);else if(d.side)nf=d.href?document.querySelector('#nav a[href="'+d.href.replace(/["\\]/g,'')+'"]'):(d.sum?document.querySelector('#nav summary'):null);else if(d.main)nf=[].slice.call(document.querySelectorAll('main '+d.tag)).filter(function(x){return x.textContent.trim()===d.text})[0]||document.querySelector('main .btn.primary')||$('#main');
if(nf&&nf.focus)nf.focus()});
window.addEventListener('beforeprint',function(){document.querySelectorAll('textarea').forEach(function(t){if(t.nextSibling&&t.nextSibling.className==='ppx')return;var d=document.createElement('div');d.className='ppx';d.textContent=t.value;d.style.whiteSpace='pre-wrap';d.style.overflowWrap='anywhere';d.style.font='inherit';d.style.padding='.5rem';d.style.border='1px solid currentColor';d.style.borderRadius='6px';t.parentNode.insertBefore(d,t.nextSibling);t.style.display='none'});document.querySelectorAll('details,.ans').forEach(function(x){if(x.tagName==='DETAILS'){x.dataset.was=String(x.open);x.open=true}else{x.dataset.was=String(x.hidden);x.hidden=false}})});
window.addEventListener('afterprint',function(){document.querySelectorAll('.ppx').forEach(function(x){x.remove()});document.querySelectorAll('textarea').forEach(function(t){t.style.display=''});document.querySelectorAll('details,.ans').forEach(function(x){if(x.dataset.was===undefined)return;if(x.tagName==='DETAILS')x.open=x.dataset.was==='true';else x.hidden=x.dataset.was==='true';delete x.dataset.was})});
render(false);
})();
(function () {
  var PREFIX = "OMN-SDP1:";
  var MAX_LEN = 32768;
  var $ = function (id) { return document.getElementById(id); };
  var statusEl = $("aa-status"), outEl = $("aa-out"), inEl = $("aa-in"), logEl = $("aa-log");
  if (!statusEl || !outEl || !inEl || !logEl) return;
  var pc = null, dc = null;
  var bc = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("omn-auction-lobby") : null;
  function toB64u(s) {
    var b = new TextEncoder().encode(s), bin = "";
    for (var i = 0; i < b.length; i++) bin += String.fromCharCode(b[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function fromB64u(u) {
    if (!/^[A-Za-z0-9_-]+$/.test(u)) throw new Error("Invalid code");
    var b = u.replace(/-/g, "+").replace(/_/g, "/");
    while (b.length % 4) b += "=";
    var bin = atob(b), arr = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(arr);
  }
  function encSdp(d) {
    var lines = d.sdp.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n").filter(Boolean);
    return PREFIX + toB64u(JSON.stringify({ t: d.type === "offer" ? "o" : "a", s: lines.join("\n") }));
  }
  function decSdp(tok) {
    var c = (tok || "").trim();
    if (c.length > MAX_LEN || c.indexOf(PREFIX) !== 0) throw new Error("Expected OMN-SDP1: code");
    var o = JSON.parse(fromB64u(c.slice(PREFIX.length)));
    if (!o || (o.t !== "o" && o.t !== "a") || typeof o.s !== "string" || o.s.indexOf("v=0") !== 0) throw new Error("Invalid SDP");
    return { type: o.t === "o" ? "offer" : "answer", sdp: o.s.replace(/\r\n/g, "\n").split("\n").join("\r\n") + "\r\n" };
  }
  function addLog(who, text) {
    var li = document.createElement("li");
    li.textContent = who + ": " + text;
    logEl.prepend(li);
  }
  function setStatus(s) { statusEl.textContent = s; }
  function wireDc(ch) {
    dc = ch;
    dc.onopen = function () { setStatus("Connected (LAN WebRTC)"); };
    dc.onclose = function () { setStatus("Peer closed"); };
    dc.onmessage = function (ev) {
      try {
        var m = JSON.parse(ev.data);
        if (m && m.v === 1 && typeof m.sender === "string") addLog(m.sender, String(m.payload || ""));
      } catch (e) {}
    };
  }
  function waitIce(conn) {
    return new Promise(function (res) {
      if (conn.iceGatheringState === "complete") return res();
      var done = function () { if (conn.iceGatheringState === "complete") { conn.removeEventListener("icegatheringstatechange", done); res(); } };
      conn.addEventListener("icegatheringstatechange", done);
      setTimeout(res, 2500);
    });
  }
  if (bc) {
    bc.onmessage = function (ev) {
      var m = ev.data;
      if (m && m.v === 1 && typeof m.sender === "string") addLog(m.sender + " (tab)", String(m.payload || ""));
    };
  }
  $("aa-host").addEventListener("click", function () {
    if (typeof RTCPeerConnection === "undefined") { setStatus("WebRTC unavailable in this browser"); return; }
    if (pc) pc.close();
    pc = new RTCPeerConnection({ iceServers: [] });
    wireDc(pc.createDataChannel("auction-lobby"));
    setStatus("Gathering LAN candidates...");
    pc.createOffer().then(function (o) { return pc.setLocalDescription(o); }).then(function () { return waitIce(pc); }).then(function () {
      outEl.value = encSdp(pc.localDescription);
      setStatus("Offer ready — share code, then paste guest answer");
    }).catch(function (e) { setStatus("Offer failed: " + e.message); });
  });
  $("aa-join").addEventListener("click", function () {
    if (typeof RTCPeerConnection === "undefined") { setStatus("WebRTC unavailable in this browser"); return; }
    try {
      var offer = decSdp(inEl.value);
      if (offer.type !== "offer") throw new Error("Code is not an offer");
      if (pc) pc.close();
      pc = new RTCPeerConnection({ iceServers: [] });
      pc.ondatachannel = function (ev) { wireDc(ev.channel); };
      setStatus("Gathering LAN candidates...");
      pc.setRemoteDescription(offer).then(function () { return pc.createAnswer(); }).then(function (a) { return pc.setLocalDescription(a); }).then(function () { return waitIce(pc); }).then(function () {
        outEl.value = encSdp(pc.localDescription);
        setStatus("Answer ready — share code back to host");
      }).catch(function (e) { setStatus("Answer failed: " + e.message); });
    } catch (e) { setStatus(e.message); }
  });
  $("aa-accept").addEventListener("click", function () {
    if (!pc) { setStatus("Create a LAN offer first"); return; }
    try {
      var ans = decSdp(inEl.value);
      if (ans.type !== "answer") throw new Error("Code is not an answer");
      pc.setRemoteDescription(ans).then(function () { setStatus("Connecting on LAN..."); }).catch(function (e) { setStatus("Connect failed: " + e.message); });
    } catch (e) { setStatus(e.message); }
  });
  $("aa-send").addEventListener("click", function () {
    var msgEl = $("aa-msg");
    var txt = (msgEl.value || "").trim();
    if (!txt) return;
    var team = (($("aa-team").value || "Team").trim()).slice(0, 40) || "Team";
    var pkt = { v: 1, kind: "note", sender: team, payload: txt };
    if (dc && dc.readyState === "open") dc.send(JSON.stringify(pkt));
    if (bc) bc.postMessage(pkt);
    addLog(team, txt);
    msgEl.value = "";
  });
})();
