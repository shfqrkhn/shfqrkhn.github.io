// ==UserScript==
// @name YouTube Playlist Sorter
// @namespace https://example.local/youtube-playlist-sorter
// @version 2.1.1
// @description Sort a YouTube playlist by duration, shortest first by default, with search-result filter and watch-page focus tools
// @match https://www.youtube.com/*
// @match https://youtube.com/*
// @match https://m.youtube.com/*
// @grant GM_registerMenuCommand
// @grant GM_unregisterMenuCommand
// @grant unsafeWindow
// @run-at document-idle
// @noframes
// ==/UserScript==
(()=>{'use strict';
// Only an integer millisecond instant or a valid, explicitly zoned ISO timestamp
// can establish exact publication time. Date.parse alone permits rollover and local dates.
function parsePublicationTimestamp(value){
 if(typeof value==='number')return Number.isSafeInteger(value)&&Math.abs(value)<=8640000000000000?value:null;
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,3})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$/.test(value))return null;
 const day=value.slice(0,10),midnight=Date.parse(day),t=Date.parse(value);
 return Number.isFinite(midnight)&&new Date(midnight).toISOString().slice(0,10)===day&&Number.isSafeInteger(t)?t:null;
}
// Evidence describes the value in the same observation, not an independent field.
// Discard orphan proof before merging so two incomplete records cannot manufacture certainty.
function stripOrphanEvidence(raw){const out={...raw};if(typeof out.spokenLanguage!=='string'||!out.spokenLanguage.trim())out.languageEvidence=null;out.publishedAt=parsePublicationTimestamp(out.publishedAt);if(out.publishedAt===null)out.publicationPrecision=null;return out;}
// Preserve known disagreement across normalization and later enrichment. Never clear it
// merely because another observation supplies a missing value.
function mergeVideoObservations(records,fields){const seen=new Map();for(const raw of records){if(!raw||typeof raw.videoId!=='string'||!raw.videoId)continue;const v=stripOrphanEvidence(raw),old=seen.get(v.videoId);if(!old){seen.set(v.videoId,v);continue;}if(v.metadataConflict===true)old.metadataConflict=true;for(const k of fields){if(old[k]!=null&&v[k]!=null&&JSON.stringify(old[k])!==JSON.stringify(v[k]))old.metadataConflict=true;else if(old[k]==null&&v[k]!=null)old[k]=v[k];}}return [...seen.values()];}

const fields=new Set(['title','channel','description','transcript','chapter','playlist','tag','notes','is','has']);
const facets=new Set(['lang','type','min','max','age','after','before','views','scope','sort','date']);
const scopes=['public','library','subscriptions','new','watch-later','playlists','collections','transcripts','notes','chapters','channels'];
const types=['video','short','live','premiere','playlist','post','any'];
const sorts=['relevance','views-desc','newest','oldest','duration-asc','duration-desc','title'];
function duration(s,age=false){const m=/^(\d+)([smhd])$/.exec(s);if(!m||!(age?'hd':'smh').includes(m[2]))throw Error('Invalid duration: '+s);const n=Number(m[1])*({s:1,m:60,h:3600,d:86400}[m[2]]);if(!Number.isSafeInteger(n)||age&&n===0)throw Error('Invalid duration: '+s);return n;}
function date(s){if(!/^\d{4}-\d{2}-\d{2}$/.test(s)||!Number.isFinite(Date.parse(s))||new Date(s).toISOString().slice(0,10)!==s)throw Error('Invalid UTC date: '+s);return s;}
function lex(s){const a=[];let i=0;while(i<s.length){if(/\s/.test(s[i])){i++;continue;}if('()-'.includes(s[i])){a.push({kind:s[i++]});continue;}let field=null;const fm=/^[a-z]+:/i.exec(s.slice(i));if(fm){field=fm[0].slice(0,-1).toLowerCase();i+=fm[0].length;if(!fields.has(field)&&!facets.has(field))throw Error('Unknown operator: '+field);}let value='',quoted=false;if(s[i]==='"'){quoted=true;i++;let closed=false;while(i<s.length){let c=s[i++];if(c==='"'){closed=true;break;}if(c==='\\'){if(i===s.length)throw Error('Incomplete escape');c=s[i++];}value+=c;}if(!closed)throw Error('Unclosed quote');if(i<s.length&&!/[\s()]/.test(s[i]))throw Error('Expected space after quote');}else{while(i<s.length&&!/[\s()]/.test(s[i]))value+=s[i++];}if(!value)throw Error('Missing search term');if(!field&&!quoted&&['AND','OR','NOT'].includes(value))a.push({kind:value});else a.push({kind:'term',field,value,quoted});}return a;}
// Check full token syntax before removing top-level facets. Otherwise a facet can
// consume a dangling AND and silently change malformed input into a valid query.
function validateTokenSyntax(tokens){let depth=0,needOperand=true;for(const t of tokens){if(t.kind==='('){depth++;needOperand=true;}else if(t.kind===')'){if(needOperand||depth===0)throw Error('Unexpected closing parenthesis');depth--;needOperand=false;}else if(t.kind==='AND'||t.kind==='OR'){if(needOperand)throw Error('Missing operand before '+t.kind);needOperand=true;}else if(t.kind==='NOT'||t.kind==='-'){needOperand=true;}else if(t.kind==='term'){needOperand=false;}else throw Error('Unexpected token');}if(depth!==0||tokens.length&&needOperand)throw Error('Incomplete query');}
function parseQuery(text){if(typeof text!=='string'||text.length>4096)throw Error('Query must be text up to 4096 characters');const toks=lex(text);validateTokenSyntax(toks);let i=0;const f={},seen=new Set();let scope='public',sort='relevance';const set=(k,v)=>{if(seen.has(k))throw Error('Repeated filter: '+k);seen.add(k);if(k==='scope')scope=v;else if(k==='sort')sort=v;else f[k]=v;};
// Typed global facets must be top-level conjuncts. Reject OR/NOT combinations that could change their meaning.
const terms=[];let depth=0;for(let j=0;j<toks.length;j++){const t=toks[j];if(t.kind==='(')depth++;if(t.kind===')')depth--;if(t.kind==='term'&&facets.has(t.field)){if(depth!==0||['OR','NOT','-'].includes(toks[j-1]?.kind)||toks[j+1]?.kind==='OR')throw Error('Global filters must be top-level AND conditions');let v=t.value;switch(t.field){case 'scope':if(!scopes.includes(v))throw Error('Unknown scope');set('scope',v);break;case 'type':if(!types.includes(v))throw Error('Unknown type');set('type',v);break;case 'lang':if(!/^[a-z]{2,3}(-[A-Z]{2})?$/.test(v))throw Error('Invalid language code');set('lang',v);break;case 'min':case 'max':set(t.field+'Seconds',duration(v));break;case 'age':set('maxAgeSeconds',duration(v,true));break;case 'after':case 'before':set(t.field,date(v));break;case 'views':if(!/^\d+$/.test(v)||!Number.isSafeInteger(+v))throw Error('Invalid views');set('minViews',+v);break;case 'date':if(!['newest','oldest'].includes(v))throw Error('Invalid date sort');set('sort',v);break;case 'sort':v=v==='views'?'views-desc':v;if(!sorts.includes(v))throw Error('Unknown sort');set('sort',v);break;}if(terms.at(-1)?.kind==='AND')terms.pop();else if(toks[j+1]?.kind==='AND')j++;}else terms.push(t);}
if(f.minSeconds!=null&&f.maxSeconds!=null&&f.minSeconds>f.maxSeconds)throw Error('Minimum duration exceeds maximum');if(f.after&&f.before&&f.after>=f.before)throw Error('Invalid date range');if(!f.type&&scope==='public')f.type='video';
const peek=()=>terms[i]?.kind;function atom(){const t=terms[i++];if(!t)throw Error('Missing operand');if(t.kind==='('){const e=or();if(terms[i++]?.kind!==')')throw Error('Missing closing parenthesis');return e;}if(t.kind==='NOT'||t.kind==='-')return {op:'not',arg:atom()};if(t.kind!=='term')throw Error('Unexpected '+t.kind);if(t.field==='is'&&!['new','saved','subscribed','unavailable'].includes(t.value)||t.field==='has'&&!['captions','notes','chapters'].includes(t.value))throw Error('Unknown predicate '+t.value);return {op:'term',field:t.field,value:t.value,quoted:t.quoted};}function and(){let e=atom();while(i<terms.length&&!['OR',')'].includes(peek())){if(peek()==='AND')i++;e={op:'and',left:e,right:atom()};}return e;}function or(){let e=and();while(peek()==='OR'){i++;e={op:'or',left:e,right:and()};}return e;}const expr=terms.length?or():null;if(i!==terms.length)throw Error('Unexpected query token');return {scope,filters:f,sort,expr};}

const norm=s=>String(s).normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase();
const and=(a,b)=>a===false||b===false?false:a===null||b===null?null:true;
const or=(a,b)=>a===true||b===true?true:a===null||b===null?null:false;
const searchFields={title:'title',channel:'channelTitle',description:'description',transcript:'transcript',chapter:'chapters',playlist:'playlists',tag:'tags',notes:'notes'};
function match(v,e){if(!e)return true;if(e.op==='not'){const r=match(v,e.arg);return r===null?null:!r;}if(e.op==='and'||e.op==='or')return (e.op==='and'?and:or)(match(v,e.left),match(v,e.right));if(e.field==='is'||e.field==='has'){const k=e.field==='is'?e.value:'has'+e.value[0].toUpperCase()+e.value.slice(1);return typeof v[k]==='boolean'?v[k]:null;}const values=e.field?[v[searchFields[e.field]]]:[v.title,v.description];const needle=norm(e.value);if(values.some(x=>x!=null&&norm(Array.isArray(x)?x.join(' '):x).includes(needle)))return true;return values.every(x=>x==null)?null:e.field?false:values.some(x=>x==null)?null:false;}
function explainQualification(v,q,now){if(v.metadataConflict===true)return {status:'uncertain',reasons:['conflicting-metadata']};const f=q.filters;let r=match(v,q.expr);const reasons=[];if(r===null)reasons.push('topic-evidence');const check=(value,p,reason)=>{if(value==null){r=and(r,null);reasons.push(reason);}else r=and(r,p(value));};if(f.type&&f.type!=='any')check(v.type,x=>x===f.type,'content-type');if(f.lang)check(v.languageEvidence==='verified'&&typeof v.spokenLanguage==='string'&&v.spokenLanguage?v.spokenLanguage:null,x=>x.toLowerCase().split('-')[0]===f.lang.toLowerCase().split('-')[0],'spoken-language');if(f.minSeconds!=null||f.maxSeconds!=null)check(Number.isFinite(v.durationSeconds)&&v.durationSeconds>=0?v.durationSeconds:null,x=>x>=(f.minSeconds??0)&&x<=(f.maxSeconds??Infinity),'duration');if(f.maxAgeSeconds!=null||f.after||f.before){const t=parsePublicationTimestamp(v.publishedAt);const rel=!(t!==null&&v.publicationPrecision==='exact')&&f.maxAgeSeconds!=null&&!f.after&&!f.before&&Number.isFinite(v.ageMinSeconds)&&Number.isFinite(v.ageMaxSeconds)&&v.ageMinSeconds>=0&&v.ageMaxSeconds>=v.ageMinSeconds;if(rel){r=and(r,v.ageMaxSeconds<=f.maxAgeSeconds?true:v.ageMinSeconds>f.maxAgeSeconds?false:null);if(!(v.ageMaxSeconds<=f.maxAgeSeconds||v.ageMinSeconds>f.maxAgeSeconds))reasons.push('publication-time');}else check(t!==null&&v.publicationPrecision==='exact'?t:null,x=>x<=now&&x>=Math.max(f.maxAgeSeconds!=null?now-f.maxAgeSeconds*1000:-Infinity,f.after?Date.parse(f.after):-Infinity)&&x<(f.before?Date.parse(f.before):Infinity),'publication-time');}if(f.minViews!=null||q.sort==='views-desc')check(Number.isSafeInteger(v.viewCount)&&v.viewCount>=0?v.viewCount:null,x=>{const min=f.minViews??0;if(v.viewCountRounded!==true)return x>=min;return x*0.94>=min?true:x*1.06<min?false:null;},'view-count');return {status:r===true?'accepted':r===false?'excluded':'uncertain',reasons};}
function qualify(v,q,now){return explainQualification(v,q,now).status;}
function rankDate(a,b,dir){const date=v=>v.publicationPrecision==='exact'?parsePublicationTimestamp(v.publishedAt):null;const x=date(a),y=date(b);return !Number.isFinite(x)?(Number.isFinite(y)?1:0):!Number.isFinite(y)?-1:dir*(x-y);}
function score(v,e){if(!e)return 0;if(e.op==='term')return norm(v.title??'').includes(norm(e.value))?2:norm(v.description??'').includes(norm(e.value))?1:0;if(e.op==='not')return 0;return score(v,e.left)+score(v,e.right);}
function rankResults(items,q){const cmp=(a,b)=>{let d=0;switch(q.sort){case 'views-desc':d=b.viewCount-a.viewCount;break;case 'newest':d=rankDate(a,b,-1);break;case 'oldest':d=rankDate(a,b,1);break;case 'duration-asc':d=(a.durationSeconds??Infinity)-(b.durationSeconds??Infinity);break;case 'duration-desc':d=(b.durationSeconds??-Infinity)-(a.durationSeconds??-Infinity);break;case 'title':d=String(a.title??'').localeCompare(String(b.title??''));break;}return d||score(b,q.expr)-score(a,q.expr);};return [...items].sort(cmp);}
function searchIndex(index,q,now=Date.now()){const records=mergeVideoObservations(index,['title','description','channelId','channelTitle','type','durationSeconds','publishedAt','publicationPrecision','spokenLanguage','languageEvidence','viewCount','viewCountRounded','ageMinSeconds','ageMaxSeconds','transcript','chapters','playlists','tags','notes','new','saved','subscribed','unavailable','hasCaptions','hasNotes','hasChapters']);const r={accepted:[],uncertain:[],excluded:[],coverage:'partial',retrievalTime:now};for(const v of records){const verdict=explainQualification(v,q,now);r[verdict.status].push({...v,...verdict});}r.accepted=rankResults(r.accepted,q);return r;}

function createSearchSession(query,now=Date.now()){const ast=parseQuery(query);return {update(records){return searchIndex(records,ast,now);}};}
const AGE_UNITS={s:[1,1],sec:[1,1],second:[1,1],m:[60,60],min:[60,60],minute:[60,60],h:[3600,3600],hr:[3600,3600],hour:[3600,3600],d:[86400,86400],day:[86400,86400],w:[604800,604800],wk:[604800,604800],week:[604800,604800],mo:[2419200,2678400],month:[2419200,2678400],y:[31536000,31622400],yr:[31536000,31622400],year:[31536000,31622400]};
const VIEW_SCALE={K:1e3,M:1e6,B:1e9};
function parseRelativeAge(text){const m=/^(?:(?:streamed|premiered)\s+)?(\d{1,3})\s*([a-z]+?)s?\s+ago$/i.exec(typeof text==='string'?text.trim():'');const u=m&&AGE_UNITS[m[2].toLowerCase()];if(!u)return null;const n=Number(m[1]);return {ageMinSeconds:n*u[0],ageMaxSeconds:(n+1)*u[1]};}
// Chooses the views and age texts from a card's metadata spans. Real YouTube cards show views as a bare number
// ("999k", "12,345") directly before the age; that position is the only place a bare number is trusted.
function pickViewsAndAge(texts){
  const t=texts.map(x=>String(x).trim()),ages=t.filter(x=>/\bago$/i.test(x)),worded=t.filter(x=>/ views?$/i.test(x));
  const age=ages.length===1?ages[0]:'';let views=worded.length===1?worded[0]:'';
  if(!views&&!worded.length&&age){const p=t[t.indexOf(age)-1],m=p&&/^(\d{1,3}(?:\.\d{1,2})?[KMBkmb]|\d{1,3}(?:,\d{3})+|\d+)$/.exec(p);if(m)views=p.replace(/[kmb]$/,c=>c.toUpperCase())+' views';}
  return {views,age};
}
function parseVisibleMetadata({duration='',views='',datetime='',age=''}={}){let durationSeconds=null,viewCount=null,publishedAt=null,viewCountRounded;if(/^\d+(?::\d{2}){1,2}$/.test(duration)){const a=duration.split(':').map(Number),n=a.reduce((s,x)=>s*60+x,0);if(a.slice(1).every(x=>x<60)&&Number.isSafeInteger(n))durationSeconds=n;}if(/^(?:\d+|\d{1,3}(?:,\d{3})+) views?$/.test(views)){const n=Number(views.split(' ')[0].replaceAll(',',''));if(Number.isSafeInteger(n))viewCount=n;}else{const r=/^(\d{1,3}(?:\.\d{1,2})?)([KMB]) views?$/.exec(views);if(r){const n=Math.round(Number(r[1])*VIEW_SCALE[r[2]]);if(Number.isSafeInteger(n)){viewCount=n;viewCountRounded=true;}}}publishedAt=typeof datetime==='string'?parsePublicationTimestamp(datetime):null;const rel=publishedAt===null?parseRelativeAge(age):null;return {durationSeconds,viewCount,...(viewCountRounded?{viewCountRounded:true}:{}),publishedAt,publicationPrecision:publishedAt===null?null:'exact',...(rel||{}),spokenLanguage:null,languageEvidence:null};}

function scanPage(doc){const records=[];for(const el of doc.querySelectorAll('ytd-video-renderer,ytd-grid-video-renderer,ytd-rich-item-renderer,ytm-video-with-context-renderer,ytm-compact-video-renderer')){if(!el.getClientRects().length||records.length>=10000)continue;const a=el.querySelector('a[href*="/watch?v="]');if(!a)continue;let id;try{const url=new URL(a.href,location.href);if(url.protocol!=='https:'||url.port||url.username||url.password||!['www.youtube.com','youtube.com','m.youtube.com'].includes(url.hostname)||url.pathname!=='/watch'||url.searchParams.getAll('v').length!==1)continue;id=url.searchParams.get('v')}catch{continue}if(!/^[\w-]{11}$/.test(id||''))continue;const title=(el.querySelector('#video-title,#video-title-link,.media-item-headline')?.textContent||a.getAttribute('title')||'').trim();if(!title)continue;const badge=el.querySelector('ytd-thumbnail-overlay-time-status-renderer #text,ytd-thumbnail-overlay-time-status-renderer .ytBadgeShapeText,ytd-thumbnail-overlay-time-status-renderer .ytdThumbnailOverlayTimeStatusRendererText,yt-thumbnail-overlay-badge-view-model .yt-badge-shape__text,.thumbnail-overlay-time-status-renderer,ytm-thumbnail-overlay-time-status-renderer');const picked=pickViewsAndAge([...el.querySelectorAll('#metadata-line span,.media-item-metadata span')].map(e=>e.textContent));const publication=el.querySelector('time[itemprop="uploadDate"][datetime],time[itemprop="datePublished"][datetime]');const meta=parseVisibleMetadata({duration:badge?.textContent?.trim()||'',views:picked.views,datetime:publication?.getAttribute('datetime')||'',age:picked.age});const channel=el.querySelector('a[href*="/channel/UC"]');let channelId=null;try{const u=new URL(channel?.href,location.href);if(u.protocol==='https:'&&!u.port&&!u.username&&!u.password&&['www.youtube.com','youtube.com','m.youtube.com'].includes(u.hostname))channelId=/^\/channel\/(UC[\w-]{22})(?:\/|$)/.exec(u.pathname)?.[1]||null;}catch{}records.push({videoId:id,title,channelId,type:meta.durationSeconds!==null?'video':null,description:null,...meta,source:'visible page',observedAt:Date.now()});}return records;}

function migrateSettings(old){if(!old||typeof old!=='object'||Array.isArray(old))throw Error('Invalid settings');const a=structuredClone(old);if(a.sortMaxItems===200)a.sortMaxItems=0;if(a.subsMaxItems===50)a.subsMaxItems=0;delete a.dryRun;return a;}
const legacySortMap={
  'duration-asc':'duration:asc','duration-desc':'duration:desc','title-asc':'title:asc','channel-asc':'channel:asc',
  'date-desc':'date:desc','date-asc':'date:asc','views-desc':'views:desc','added-desc':'added:desc','added-asc':'added:asc',
  reverse:'reverse:asc',shuffle:'shuffle:asc',rhythm:'rhythm:asc','rating-desc':'rating:desc','progress-desc':'progress:desc'
};
const allowedSortModes=new Set(Object.values(legacySortMap));
const allowedProfiles=new Set(['native','study','focus']);
const allowedSpeeds=new Set([0.75,1,1.25,1.5,1.75,2]);
function normalizePreviewSettings(raw){
  const m=migrateSettings(raw);
  const sortCandidate=legacySortMap[m.sortMode]??m.sortMode;
  const profile=allowedProfiles.has(m.profile)?m.profile:m.viewHideComments===true?'focus':(m.viewCleanRecs===true||m.viewHideSidebar===true)?'study':'native';
  const bool=(a,b)=>typeof a==='boolean'?a:typeof b==='boolean'?b:false;
  const intRange=(v,min,max,def)=>Number.isSafeInteger(v)&&v>=min&&v<=max?v:def;
  const speed=m.playbackSpeed===null||m.playbackSpeed===''?null:allowedSpeeds.has(Number(m.playbackSpeed))?Number(m.playbackSpeed):null;
  const cols=intRange(m.videosPerRow??m.viewVideosPerRow,1,12,null);
  const settings={
    sortMode:allowedSortModes.has(sortCandidate)?sortCandidate:'duration:asc',
    sortWatchedLast:typeof m.sortWatchedLast==='boolean'?m.sortWatchedLast:false,
    removeLastN:intRange(m.removeLastN,1,1000,10),
    archiveAgeDays:intRange(m.archiveAgeDays,1,36500,90),
    budgetMinutes:intRange(m.budgetMinutes,1,1440,45),
    wlPauseAtEnd:typeof m.wlPauseAtEnd==='boolean'?m.wlPauseAtEnd:false,
    playbackSpeed:speed,
    profile,
    slimHeader:bool(m.slimHeader,m.viewSlimHeader),
    hideRatingBar:bool(m.hideRatingBar,m.viewHideRatingBar),
    squareThumbs:bool(m.squareThumbs,m.tweakSquareThumbs),
    compactLayout:bool(m.compactLayout,m.viewCompact),
    hideWlBanner:bool(m.hideWlBanner,m.tweakHideWlBanner),
    hideNewDots:bool(m.hideNewDots,m.viewHideNewDots),
    videosPerRow:cols
  };
  const handled=new Set(['sortMode','sortWatchedLast','removeLastN','archiveAgeDays','budgetMinutes','wlPauseAtEnd','playbackSpeed','profile','slimHeader','hideRatingBar','squareThumbs','compactLayout','hideWlBanner','hideNewDots','viewHideNewDots','videosPerRow','viewSlimHeader','viewHideRatingBar','tweakSquareThumbs','viewCompact','tweakHideWlBanner','viewVideosPerRow','viewHideComments','viewCleanRecs','viewHideSidebar','sortMaxItems','subsMaxItems']);
  const skippedLegacyKeys=Object.keys(m).filter(k=>!handled.has(k));
  return {settings,skippedLegacyKeys};
}
function createStore(backend,accountKey){if(typeof accountKey!=='string'||!accountKey.trim())throw Error('Account identity required');const key=k=>{if(typeof k!=='string'||!k)throw Error('Invalid key');return 'mega-youtube:v1:'+encodeURIComponent(accountKey)+':'+encodeURIComponent(k);};async function read(k){const x=await backend.get(key(k));if(x===null)return null;const r=JSON.parse(x);if(r?.version!==1||!Object.hasOwn(r,'value'))throw Error('Invalid storage schema');return r.value;}return {accountKey,read,async writeVerified(k,v){const data=JSON.stringify({version:1,value:v});if(!Object.hasOwn(JSON.parse(data),'value'))throw Error('Unsupported value');await backend.set(key(k),data);if(await backend.get(key(k))!==data)throw Error('Storage readback mismatch');},async remove(k){await backend.remove(key(k));if(await backend.get(key(k))!==null)throw Error('Storage removal unverified');}};}

// One picture per kind of action, chosen by the button's words. Drawn by CSS ::before with an empty alt,
// so the button's accessible name stays exactly its words.
const BUTTON_ICONS=[[/^home/i,'🏠'],[/^close/i,'✖️'],[/^run|^build|^start|^play/i,'▶️'],[/^select/i,'☑️'],[/diagnos/i,'🩺'],[/^list/i,'📋'],[/^capture|note/i,'📝'],[/^(not now|stay here|cancel|restore)/i,'↩️'],[/undo/i,'↩️'],[/stop/i,'⏹️'],[/refresh|again|retry/i,'🔄'],[/download|backup|export|save/i,'💾'],[/remove|delete|empty/i,'🗑️'],[/clear/i,'🧹'],[/yes|sort|order/i,'✨'],[/search|change|filter|find/i,'🔎'],[/check|read|review|inspect|open|show|view/i,'👀'],[/apply|done|ok$/i,'✅'],[/import|load/i,'📥'],[/prepare|plan|collect/i,'🗂️'],[/more|all tools/i,'🧰']];
function buttonIcon(text){const t=typeof text==='string'?text.trim():'';return (BUTTON_ICONS.find(([re])=>re.test(t))||[])[1]||'';}

const unique=a=>Array.isArray(a)&&a.every(x=>typeof x==='string'&&x.length)&&new Set(a).size===a.length;
// Stable local ordering; duration, title and channel never rank unknown or conflicting facts (they go last).
function planOrder(entries,{by,dir='asc',random=Math.random}){
 if(!unique(entries.map(e=>e.entryId))||new Set(entries.map(e=>e.playlistId)).size>1)throw Error('Invalid entry identities');
 if(!['duration','title','channel','reverse','shuffle'].includes(by)||!['asc','desc'].includes(dir))throw Error('Unsupported sort mode');
 const rows=entries.map((e,i)=>({e,i}));
 if(by==='reverse')return rows.reverse().map(x=>x.e.entryId);
 if(by==='shuffle'){for(let i=rows.length-1;i>0;i--){const n=random();if(!Number.isFinite(n)||n<0||n>=1)throw Error('Invalid random draw');const j=Math.floor(n*(i+1));[rows[i],rows[j]]=[rows[j],rows[i]];}return rows.map(x=>x.e.entryId);}
 const integer=v=>Number.isSafeInteger(v)&&v>=0?v:null;
 const text=v=>typeof v==='string'&&v.trim()?v:null;
 const value=e=>{if(e.metadataConflict===true)return null;switch(by){
  case 'duration':return integer(e.durationSeconds);
  case 'title':return text(e.title);
  case 'channel':return text(e.channelTitle);
 }};
 const descending=dir==='desc';
 const orderBucket=bucket=>{
  const known=[],unknown=[];for(const row of bucket){row.value=value(row.e);(row.value===null?unknown:known).push(row);}
  known.sort((a,b)=>{const d=typeof a.value==='number'?a.value-b.value:a.value.localeCompare(b.value);return (descending?-d:d)||a.i-b.i;});
  return [...known,...unknown];
 };
 return orderBucket(rows).map(x=>x.e.entryId);
}
function planDelta(current,desired){if(!unique(current)||!unique(desired)||current.length!==desired.length||desired.some(x=>!current.includes(x)))throw Error('Order must be an exact permutation of unique entry IDs');const a=current.slice(),out=[];for(let i=0;i<desired.length;i++){if(a[i]===desired[i])continue;const before=a.slice(),j=a.indexOf(desired[i]);a.splice(i,0,a.splice(j,1)[0]);out.push({before,after:a.slice(),entryId:desired[i],index:i});}return out;}

// Explicit session-local presentation controls. Never start playback or perform account mutations.
const viewingSessions=new WeakMap();
const focusProfiles={native:'',focus:'ytd-watch-flexy #related,ytd-watch-flexy ytd-comments,ytm-watch #related,ytm-watch ytm-comments-entry-point-header-renderer{display:none!important}',study:'ytd-watch-flexy #related,ytm-watch #related{display:none!important}'};
function currentViewingPlayer(doc){const candidates=[...doc.querySelectorAll('#movie_player video.html5-main-video')].filter(v=>v.isConnected&&v.getClientRects().length>0);return candidates.length===1&&!candidates[0].closest('.ad-showing,.ad-interrupting')?candidates[0]:null;}
function viewingSession(doc){if(viewingSessions.has(doc))return viewingSessions.get(doc);let style=null,media=null,active=false,hiding='native';
 const detach=()=>{if(!active)return;active=false;doc.removeEventListener('yt-navigate-start',restore);doc.defaultView?.removeEventListener('pagehide',restore);};
 const sameSource=r=>r.video.isConnected&&r.video.currentSrc===r.src&&r.video.src===r.attrSrc;
 function restore(){style?.remove();style=null;hiding='native';const r=media;media=null;if(r&&sameSource(r)&&!r.video.closest('.ad-showing,.ad-interrupting')){try{if(r.video.playbackRate===r.applied)r.video.playbackRate=r.original;}catch{/* native property no longer supported */}}detach();}
 function apply({profile='native',speed=null}={}){
  if(!Object.hasOwn(focusProfiles,profile)||speed!==null&&(!Number.isFinite(speed)||speed<0.25||speed>2))throw Error('Invalid viewing preferences');
  let video=null;if(speed!==null){video=currentViewingPlayer(doc);if(!video)throw Error('No unambiguous native player available');}
  restore();
  try{
   if(video){media={video,src:video.currentSrc,attrSrc:video.src,original:video.playbackRate,applied:speed};video.playbackRate=speed;if(Math.abs(video.playbackRate-speed)>1e-9)throw Error('Player did not accept playbackRate');}
   if(focusProfiles[profile]){style=doc.createElement('style');style.textContent=focusProfiles[profile];style.setAttribute('data-mega-viewing','');(doc.head||doc.documentElement).append(style);if(!style.sheet)throw Error('Focus stylesheet blocked by browser');hiding=profile;}
   if(style||media){active=true;doc.addEventListener('yt-navigate-start',restore);doc.defaultView?.addEventListener('pagehide',restore);}
  }catch(e){restore();throw e;}
  return {profile,speed};
 }
 const current=()=>({profile:hiding,speed:media&&sameSource(media)&&media.video.playbackRate===media.applied?media.applied:null});
 const session={apply,restore,current};viewingSessions.set(doc,session);return session;
}

// Verified playlist-job orchestration. The runner checks account identity, confirmation and exact readback. YouTube decides whether edits are permitted.
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const jobOrigins=new Set(['https://www.youtube.com','https://youtube.com','https://m.youtube.com']);
const readBackoff=[250,500,1000];
const exactIds=a=>Array.isArray(a)&&a.length<=1000&&a.every(id=>typeof id==='string'&&id.length>0&&!id.startsWith('local-occurrence:'))&&new Set(a).size===a.length;
const validSession=p=>typeof p?.sessionIndex==='string'&&/^\d+$/.test(p.sessionIndex)&&(p.pageId===null||typeof p.pageId==='string')&&(p.delegatedSessionId===null||typeof p.delegatedSessionId==='string')&&typeof p.sapisidFingerprint==='string'&&/^[0-9a-f]{64}$/.test(p.sapisidFingerprint);
const deepFreeze=o=>{if(o&&typeof o==='object'&&!Object.isFrozen(o)){for(const x of Object.values(o))deepFreeze(x);Object.freeze(o);}return o;};
const defaultSleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const abortJobError=()=>Error('Aborted');
const abortableJobSleep=(ms,signal,sleep)=>{
 if(signal?.aborted)return Promise.reject(abortJobError());
 return new Promise((resolve,reject)=>{
  let settled=false;
  const finish=(fn,value)=>{if(settled)return;settled=true;signal?.removeEventListener('abort',onAbort);fn(value);};
  const onAbort=()=>finish(reject,abortJobError());
  signal?.addEventListener('abort',onAbort,{once:true});
  Promise.resolve().then(()=>sleep(ms)).then(value=>finish(resolve,value),error=>finish(reject,error));
 });
};
const playlistJobLockKey=plan=>'mega-youtube-playlist-order:'+JSON.stringify([plan.origin,plan.accountKey]);
function isValidJobPlan(plan){
 if(typeof plan?.jobId!=='string'||!plan.jobId||typeof plan.accountKey!=='string'||!plan.accountKey||!jobOrigins.has(plan.origin)||!validSession(plan)||!['sort','restore'].includes(plan.action)||typeof plan.target!=='string'||!(/^(WL|PL[\w-]+)$/.test(plan.target))||!exactIds(plan.expected)||!exactIds(plan.desired)||!Array.isArray(plan.effects)||plan.effects.length>1000)return false;
 if(plan.desired.length!==plan.expected.length)return false;
 let state=plan.expected.slice();
 for(const effect of plan.effects){
  if(!exactIds(effect?.before)||!exactIds(effect.after)||!eq(state,effect.before)||!Number.isSafeInteger(effect.index)||effect.index<0||effect.index>=state.length||!state.includes(effect.entryId))return false;
  const moved=state.slice(),from=moved.indexOf(effect.entryId);if(from<0)return false;
  moved.splice(effect.index,0,moved.splice(from,1)[0]);if(!eq(moved,effect.after))return false;state=effect.after;
 }
 return eq(state,plan.desired);
}
function createExclusiveLock(locks=globalThis.navigator?.locks){
 if(locks&&typeof locks.request==='function'){
  return (key,fn)=>locks.request(key,{ifAvailable:true},lock=>{
   if(!lock)throw Error('Another playlist job is active for this account');
   return fn();
  });
 }
 return async()=>{throw Error('Cross-tab lock unavailable');};
}
function isScopedObservation(s,p,notBefore,strict=false){return s?.complete===true&&s.target===p.target&&s.accountKey===p.accountKey&&s.origin===p.origin&&s.sessionIndex===p.sessionIndex&&s.pageId===p.pageId&&s.delegatedSessionId===p.delegatedSessionId&&s.sapisidFingerprint===p.sapisidFingerprint&&exactIds(s.entries)&&Number.isSafeInteger(s.observedAt)&&(strict?s.observedAt>notBefore:s.observedAt>=notBefore);}
async function authorizeOrder(plan,ctx){if(ctx.signal?.aborted||await ctx.permit(plan)!==true)return false;const i=await ctx.adapter.readIdentity(ctx.signal);return i?.accountKey===plan.accountKey&&i?.origin===plan.origin&&i?.sessionIndex===plan.sessionIndex&&i?.pageId===plan.pageId&&i?.delegatedSessionId===plan.delegatedSessionId&&i?.sapisidFingerprint===plan.sapisidFingerprint&&!ctx.signal?.aborted&&await ctx.permit(plan)===true&&!ctx.signal?.aborted;}
async function runJob(raw,ctx){let plan;try{plan=deepFreeze(structuredClone(raw));}catch{return {status:'BLOCKED'};}
 if(!isValidJobPlan(plan)||typeof ctx?.withLock!=='function'||typeof ctx.permit!=='function'||ctx.journal?.accountKey!==plan.accountKey||ctx.store?.accountKey!==plan.accountKey)return {status:'BLOCKED'};

 const key=playlistJobLockKey(plan),wait=typeof ctx.sleep==='function'?ctx.sleep:defaultSleep;let attempted=false,lastObservedAt=(ctx.now??Date.now)();if(!Number.isSafeInteger(lastObservedAt)||lastObservedAt<0)return {status:'BLOCKED'};
 const read=async strict=>{if(ctx.signal?.aborted)return null;const s=await ctx.adapter.readState(plan.target,ctx.signal);if(ctx.signal?.aborted||!isScopedObservation(s,plan,lastObservedAt,strict))return null;lastObservedAt=s.observedAt;return s.entries.slice();};
 const readExpected=async(expected,staleOrders=[])=>{for(let retry=0;;retry++){if(ctx.signal?.aborted)return null;const actual=await read(true);if(!actual)return null;if(eq(actual,expected))return actual;if(!staleOrders.some(order=>eq(actual,order))||retry>=readBackoff.length)return null;if(!await authorizeOrder(plan,ctx))return null;await abortableJobSleep(readBackoff[retry],ctx.signal,wait);if(ctx.signal?.aborted)return null;}};
 const uncertain=async i=>{await ctx.journal.transition(plan,'UNCERTAIN',i,lastObservedAt);return {status:'UNCERTAIN'};};
 try{return await ctx.withLock(key,async()=>{
  if(!await authorizeOrder(plan,ctx))return {status:'BLOCKED'};
  const initial=await read(false);if(!initial||!eq(initial,plan.expected)||!await authorizeOrder(plan,ctx))return {status:'BLOCKED'};
  await ctx.journal.begin(plan,lastObservedAt);
  for(let i=0;i<plan.effects.length;i++){const e=plan.effects[i],prior=[plan.expected,...plan.effects.slice(0,i).map(effect=>effect.after)],stale=prior.filter(order=>!eq(order,e.before));if(!await authorizeOrder(plan,ctx))return attempted?await uncertain(i):{status:'BLOCKED'};const fresh=await readExpected(e.before,stale);if(!fresh||!await authorizeOrder(plan,ctx))return attempted?await uncertain(i):{status:'BLOCKED'};await ctx.journal.transition(plan,'ATTEMPTING',i,lastObservedAt);if(!await authorizeOrder(plan,ctx))return attempted?await uncertain(i):{status:'BLOCKED'};attempted=true;try{await ctx.adapter.apply(e,plan,ctx.signal);}catch{return await uncertain(i);}if(!await authorizeOrder(plan,ctx))return await uncertain(i);const actual=await readExpected(e.after,prior);if(!actual||!await authorizeOrder(plan,ctx))return await uncertain(i);await ctx.journal.transition(plan,'ATTEMPTING',i,lastObservedAt);}
  if(!await authorizeOrder(plan,ctx))return attempted?await uncertain(null):{status:'BLOCKED'};const beforeFinal=[plan.expected,...plan.effects.slice(0,-1).map(effect=>effect.after)],final=await readExpected(plan.desired,beforeFinal);if(!final||!await authorizeOrder(plan,ctx))return await uncertain(null);await ctx.journal.transition(plan,'VERIFIED',null,lastObservedAt);return {status:'VERIFIED'};
 });}catch{return {status:attempted?'UNCERTAIN':'BLOCKED'};}
}


const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const unresolved=new Set(['PENDING','ATTEMPTING','UNCERTAIN']);
const terminal=new Set(['VERIFIED','RECONCILED']);

function createJournal(store){
  const key=plan=>'job:'+plan.jobId;
  const activeKey='active-live-job';
  const scoped=plan=>plan?.accountKey===store.accountKey&&isValidJobPlan(plan);

  async function clearActive(jobId){
    const active=await store.read(activeKey);
    if(active?.jobId===jobId)await store.remove(activeKey);
  }

  async function current(){
    const active=await store.read(activeKey);
    if(active===null)return null;
    if(typeof active?.jobId!=='string'||!active.jobId)throw Error('Invalid active job marker');
    const record=await store.read('job:'+active.jobId);
    if(!record||record.plan?.jobId!==active.jobId||!scoped(record.plan))throw Error('Active job record is missing or invalid');
    if(terminal.has(record.status)){
      await clearActive(active.jobId);
      return null;
    }
    if(!unresolved.has(record.status)||!Number.isSafeInteger(record.lastObservedAt))throw Error('Active job record is invalid');
    return record;
  }

  async function transition(plan,status,attempt=null,lastObservedAt){
    if(!scoped(plan)||!['ATTEMPTING','UNCERTAIN','VERIFIED','RECONCILED'].includes(status)||!Number.isSafeInteger(lastObservedAt))throw Error('Invalid journal transition');
    const record=await store.read(key(plan));
    const active=await store.read(activeKey);
    if(!record||!equal(record.plan,plan)||terminal.has(record.status)||active?.jobId!==plan.jobId||lastObservedAt<record.lastObservedAt)throw Error('Journal plan or observation mismatch');
    await store.writeVerified(key(plan),{plan,status,attempt,lastObservedAt});
    if(terminal.has(status))await clearActive(plan.jobId);
  }

  async function reconcile(plan,ctx){
    if(!scoped(plan)||ctx?.store?.accountKey!==plan.accountKey||typeof ctx?.withLock!=='function'||typeof ctx?.permit!=='function'||typeof ctx?.adapter?.readIdentity!=='function'||typeof ctx?.adapter?.readState!=='function'||typeof plan.origin!=='string'||!plan.origin||typeof plan.target!=='string'||!plan.target)return {status:'BLOCKED'};
    const result=status=>({status,action:plan.action,target:plan.target});
    try{
      return await ctx.withLock(playlistJobLockKey(plan),async()=>{
        const record=await store.read(key(plan));
        const active=await store.read(activeKey);
        if(!record||!equal(record.plan,plan)||active?.jobId!==plan.jobId||!unresolved.has(record.status)||!Number.isSafeInteger(record.lastObservedAt)||!await authorizeOrder(plan,ctx))return result('BLOCKED');
        if(ctx.signal?.aborted)return result('BLOCKED');
        const current=await ctx.adapter.readState(plan.target,ctx.signal);
        if(ctx.signal?.aborted)return result('UNCERTAIN');
        if(!await authorizeOrder(plan,ctx))return result('BLOCKED');
        if(!isScopedObservation(current,plan,record.lastObservedAt,true))return result('UNCERTAIN');
        if(equal(current.entries,plan.desired)){
          await transition(plan,'VERIFIED',record.attempt,current.observedAt);
          return result('VERIFIED');
        }
        const known=[plan.expected,...plan.effects.map(effect=>effect.after)];
        if(known.some(entries=>Array.isArray(entries)&&equal(current.entries,entries))){
          await transition(plan,'RECONCILED',record.attempt,current.observedAt);
          return result('RECONCILED');
        }
        await transition(plan,'UNCERTAIN',record.attempt,current.observedAt);
        return result('UNCERTAIN');
      });
    }catch{return result('UNCERTAIN');}
  }

  return {
    accountKey:store.accountKey,
    current,
    async begin(plan,lastObservedAt){
      if(!scoped(plan)||!Number.isSafeInteger(lastObservedAt))throw Error('Journal scope or plan required');
      if(await current())throw Error('Previous job must be reconciled');
      if(await store.read(key(plan))!==null)throw Error('Existing job must be reconciled');
      await store.writeVerified(key(plan),{plan,status:'PENDING',attempt:null,lastObservedAt});
      await store.writeVerified(activeKey,{jobId:plan.jobId});
      const check=await store.read(activeKey);
      if(check?.jobId!==plan.jobId)throw Error('Active job marker could not be verified');
    },
    transition,
    reconcile,
    async reconcileCurrent(ctx){
      const record=await current();
      if(!record)return {status:'NONE'};
      return reconcile(record.plan,ctx);
    }
  };
}

const sameList=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
async function applyPlaylist(plan,ctx){
  try{
    if(typeof plan?.target!=='string'||!(plan.target==='WL'||/^PL[\w-]+$/.test(plan.target))||typeof ctx?.canEdit!=='function'||await ctx.canEdit(plan.target)!==true||typeof ctx.permit!=='function'||!Array.isArray(plan.expected)||plan.expected.length>1000||!Array.isArray(plan.desired)||plan.desired.length>1000)return {status:'BLOCKED'};
    const effects=planDelta(plan.expected,plan.desired);
    const result=await runJob({...plan,effects},{...ctx,permit:async p=>await ctx.permit(p)===true&&await ctx.canEdit(p.target)===true});
    if(result.status!=='VERIFIED')return result;
    const owner={sessionIndex:plan.sessionIndex,pageId:plan.pageId,delegatedSessionId:plan.delegatedSessionId,sapisidFingerprint:plan.sapisidFingerprint};
    return {status:'VERIFIED',jobId:plan.jobId,accountKey:plan.accountKey,origin:plan.origin,action:plan.action,target:plan.target,...owner,expected:[...plan.expected],desired:[...plan.desired],...(plan.action==='sort'?{restorePlan:{jobId:plan.jobId+':restore',accountKey:plan.accountKey,origin:plan.origin,action:'restore',target:plan.target,...owner,expected:[...plan.desired],desired:[...plan.expected]}}:{})};
  }catch{return {status:'BLOCKED'};}
}
async function restore(receipt,ctx){
  const rp=receipt?.restorePlan;
  if(!receipt||typeof receipt!=='object'||receipt.status!=='VERIFIED'||(receipt.action!=null&&receipt.action!=='sort')||typeof receipt.jobId!=='string'||!receipt.jobId||typeof receipt.accountKey!=='string'||!receipt.accountKey||typeof receipt.origin!=='string'||!receipt.origin||typeof receipt.target!=='string'||!receipt.target||!Array.isArray(receipt.expected)||!Array.isArray(receipt.desired)||!rp||typeof rp!=='object'||rp.action!=='restore'||typeof rp.jobId!=='string'||!rp.jobId||rp.jobId===receipt.jobId||rp.accountKey!==receipt.accountKey||rp.origin!==receipt.origin||rp.target!==receipt.target||rp.sessionIndex!==receipt.sessionIndex||rp.pageId!==receipt.pageId||rp.delegatedSessionId!==receipt.delegatedSessionId||rp.sapisidFingerprint!==receipt.sapisidFingerprint||!Array.isArray(rp.expected)||!Array.isArray(rp.desired)||!sameList(rp.expected,receipt.desired)||!sameList(rp.desired,receipt.expected))return {status:'BLOCKED'};
  return applyPlaylist(rp,ctx);
}

// Live YouTube adapter for verified playlist sort jobs (src/recovery/jobs.mjs).
// Bundled for the guided sort flow. Browser flows are verified against synthetic offline fixtures;
// real-account live smoke checks covered v2.0.23 sort/undo (private 20-video QA playlist and Watch Later), while broader live YouTube coverage remains unverified.
const ORIGINS=new Set(['https://www.youtube.com','https://youtube.com','https://m.youtube.com']);
const TARGET=/^(WL|PL[\w-]+)$/;
const MAX_ENTRIES=1000,MAX_PAGES=40,BACKOFF=[1000,2000,4000];
const isObj=o=>o&&typeof o==='object';
const walkNodes=(o,fn)=>{if(Array.isArray(o)){for(const v of o)walkNodes(v,fn);}else if(isObj(o)){fn(o);for(const v of Object.values(o))walkNodes(v,fn);}};
const has=(o,key)=>isObj(o)&&Object.prototype.hasOwnProperty.call(o,key);
const abortBrowseError=()=>Error('Aborted');
const abortableBrowseSleep=(ms,signal,sleep)=>{
  if(signal?.aborted)return Promise.reject(abortBrowseError());
  return new Promise((resolve,reject)=>{
    let settled=false;
    const finish=(fn,value)=>{if(settled)return;settled=true;signal?.removeEventListener('abort',onAbort);fn(value);};
    const onAbort=()=>finish(reject,abortBrowseError());
    signal?.addEventListener('abort',onAbort,{once:true});
    Promise.resolve().then(()=>sleep(ms)).then(value=>finish(resolve,value),error=>finish(reject,error));
  });
};
const textOf=t=>typeof t==='string'?t:isObj(t)?(typeof t.simpleText==='string'?t.simpleText:Array.isArray(t.runs)?t.runs.map(r=>typeof r?.text==='string'?r.text:'').join(''):''):'';
const clock=t=>{const p=String(t).split(':');return p.length>=1&&p.length<=3&&p.every(x=>/^\d{1,2}$/.test(x))?p.reduce((a,x)=>a*60+Number(x),0):null;};
const secondsOf=r=>{const n=Number(r.lengthSeconds);if(Number.isSafeInteger(n)&&n>=0&&r.lengthSeconds!=='')return n;return clock(textOf(r.lengthText));};
const tokenOf=r=>{const c=r?.continuationEndpoint?.continuationCommand;return typeof c?.token==='string'&&c.token?c.token:null;};
async function sapisidHash(sapisid,origin,ts,sha1Hex){const stamp=String(ts);return 'SAPISIDHASH '+stamp+'_'+await sha1Hex(stamp+' '+sapisid+' '+origin);}
const subtleSha1=async s=>[...new Uint8Array(await globalThis.crypto.subtle.digest('SHA-1',new TextEncoder().encode(s)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const subtleSha256=async s=>[...new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(b=>b.toString(16).padStart(2,'0')).join('');
// One browse response -> entry ids (setVideoId), the list's own continuation token, and whether every entry could be identified.
function parsePlaylistPage(data,{continuationRequested=false}={}){
  const entries=[],items=[],rawLists=[];let complete=isObj(data),containers=0,token=null;
  const add=(parent,containerKey,listKey)=>{
    if(!has(parent,containerKey))return;
    containers++;
    const renderer=parent[containerKey];
    if(!isObj(renderer)||!Array.isArray(renderer[listKey]))complete=false;
    else rawLists.push(renderer[listKey]);
  };
  // First-page response shapes: a direct renderer (used by older layouts and
  // fixtures), or a renderer inside the known browse tab/section containers.
  add(data,'playlistVideoListRenderer','contents');
  const contents=data?.contents;
  add(contents,'playlistVideoListRenderer','contents');
  for(const name of ['twoColumnBrowseResultsRenderer','singleColumnBrowseResultsRenderer']){
    const browse=contents?.[name];
    if(!isObj(browse))continue;
    if(!Array.isArray(browse.tabs)){complete=false;continue;}
    for(const tab of browse.tabs){
      const sections=tab?.tabRenderer?.content?.sectionListRenderer?.contents;
      if(!Array.isArray(sections))continue;
      for(const section of sections){
        add(section,'playlistVideoListRenderer','contents');
        const rows=section?.itemSectionRenderer?.contents;
        if(Array.isArray(rows))for(const row of rows)add(row,'playlistVideoListRenderer','contents');
      }
    }
  }
  // Continuation containers are accepted only as direct response actions;
  // never discover them by walking arbitrary metadata descendants.
  for(const name of ['onResponseReceivedActions','onResponseReceivedEndpoints','onResponseReceivedCommands']){
    if(!has(data,name))continue;
    if(!Array.isArray(data[name])){complete=false;continue;}
    for(const action of data[name])if(continuationRequested)add(action,'appendContinuationItemsAction','continuationItems');
  }
  // If YouTube moves a recognized renderer somewhere outside those known
  // paths, or returns both container types on one page, fail closed.
  let allContainers=0;
  walkNodes(data,o=>{if(has(o,'playlistVideoListRenderer'))allContainers++;if(has(o,'appendContinuationItemsAction'))allContainers++;});
  if(containers!==1||allContainers!==containers)complete=false;
  for(const raw of rawLists)for(const item of raw){
    if(!isObj(item)){complete=false;continue;}
    const rendererKeys=Object.keys(item).filter(key=>key.endsWith('Renderer')||key.endsWith('Model'));
    const video=has(item,'playlistVideoRenderer'),continuation=has(item,'continuationItemRenderer');
    if(rendererKeys.length!==1||video===continuation){complete=false;continue;}
    if(video){
      const r=item.playlistVideoRenderer,id=r?.setVideoId;
      if(isObj(r)&&typeof id==='string'&&id){const v=r.videoId;entries.push(id);items.push({entryId:id,videoId:typeof v==='string'&&v?v:null,title:textOf(r.title)||null,channelTitle:textOf(r.longBylineText)||textOf(r.shortBylineText)||null,durationSeconds:secondsOf(r)});}else complete=false;
    }else{
      const next=isObj(item.continuationItemRenderer)?tokenOf(item.continuationItemRenderer):null;
      if(!next||token)complete=false;else token=next;
    }
  }
  if(continuationRequested&&containers===1&&rawLists[0]?.length===0)complete=false;
  return {entries,items,token,complete};
}
function createLiveAdapter({fetch:doFetch=globalThis.fetch?.bind(globalThis),config,cookie,origin,now=Date.now,sleep=ms=>new Promise(r=>setTimeout(r,ms)),sha1Hex=subtleSha1,sha256Hex=subtleSha256,maxEntries=MAX_ENTRIES}={}){
  if(typeof doFetch!=='function'||typeof config?.get!=='function'||typeof cookie!=='function'||!ORIGINS.has(origin)||!Number.isSafeInteger(maxEntries)||maxEntries<1||maxEntries>MAX_ENTRIES)throw Error('Live adapter needs fetch, page config, a cookie reader and a YouTube origin');
  let lastObserved=0;
  const identity=()=>{if(config.get('LOGGED_IN')!==true)return null;const d=config.get('DATASYNC_ID');const id=typeof d==='string'?d.split('||')[0]:'';if(!/^[\w-]+$/.test(id))return null;const nullable=k=>config.get(k)==null?null:String(config.get(k));return {accountKey:'ds:'+id,origin,sessionIndex:String(config.get('SESSION_INDEX')??'0'),pageId:nullable('PAGE_ID'),delegatedSessionId:nullable('DELEGATED_SESSION_ID')};};
  const sameContext=(a,b)=>Boolean(a&&b&&a.accountKey===b.accountKey&&a.origin===b.origin&&a.sessionIndex===b.sessionIndex&&a.pageId===b.pageId&&a.delegatedSessionId===b.delegatedSessionId);
  const sameOwner=(a,b)=>sameContext(a,b)&&a.sapisidFingerprint===b.sapisidFingerprint;
  const readOwner=async signal=>{if(signal?.aborted)return null;const before=identity();if(!before)return null;const sid=cookie('SAPISID');const sapisidFingerprint=sid?await sha256Hex('mega-youtube-session-v1 '+sid):null;if(signal?.aborted)return null;const after=identity();if(!sameContext(before,after)||cookie('SAPISID')!==sid)return null;return {...before,sapisidFingerprint};};
  const ownerOf=plan=>({accountKey:plan.accountKey,origin:plan.origin,sessionIndex:plan.sessionIndex,pageId:plan.pageId,delegatedSessionId:plan.delegatedSessionId,sapisidFingerprint:plan.sapisidFingerprint});
  const hasOwner=plan=>typeof plan?.sessionIndex==='string'&&/^\d+$/.test(plan.sessionIndex)&&(plan.pageId===null||typeof plan.pageId==='string')&&(plan.delegatedSessionId===null||typeof plan.delegatedSessionId==='string')&&typeof plan.sapisidFingerprint==='string'&&/^[0-9a-f]{64}$/.test(plan.sapisidFingerprint);
  const send=async(path,body,{edit=false,signal,expectedIdentity=null}={})=>{
    if(signal?.aborted)throw Error('Aborted');
    if(edit&&!cookie('SAPISID'))throw Error('No SAPISID cookie found, so playlist edits cannot be authenticated');
    const captured=await readOwner(signal);if(!captured)throw Error('The YouTube page session is unavailable or changed');
    if(expectedIdentity&&!sameOwner(captured,expectedIdentity))throw Error('The YouTube page session changed before the request');
    const key=config.get('INNERTUBE_API_KEY'),context=config.get('INNERTUBE_CONTEXT');
    if(typeof key!=='string'||!key||!isObj(context))throw Error('YouTube page config unavailable');
    const headers={'Content-Type':'application/json','X-Origin':origin,'X-Goog-AuthUser':captured.sessionIndex};
    if(captured.pageId)headers['X-Goog-PageId']=captured.pageId;
    const sapisid=cookie('SAPISID');
    if(sapisid)headers.Authorization=await sapisidHash(sapisid,origin,Math.floor(now()/1000),sha1Hex);
    else if(edit)throw Error('No SAPISID cookie found, so playlist edits cannot be authenticated');
    const fingerprint=sapisid?await sha256Hex('mega-youtube-session-v1 '+sapisid):null;
    if(signal?.aborted)throw Error('Aborted');
    const current=await readOwner(signal);
    if(!current||!sameOwner(current,captured)||cookie('SAPISID')!==sapisid||(expectedIdentity&&!sameOwner(current,expectedIdentity)))throw Error('The YouTube page session changed before the request could be sent');
    if(edit&&(!expectedIdentity||expectedIdentity.origin!==origin||!hasOwner(expectedIdentity)||fingerprint!==expectedIdentity.sapisidFingerprint))throw Error('The YouTube page session does not match the confirmed preview');
    if(signal?.aborted)throw Error('Aborted');
    const url=origin+path+'?key='+encodeURIComponent(key)+'&prettyPrint=false';
    for(let attempt=0;;attempt++){
      if(signal?.aborted)throw Error('Aborted');
      let res;
      try{res=await doFetch(url,{method:'POST',credentials:'include',headers,body:JSON.stringify({context,...body}),signal,redirect:'error'});}
      catch(e){if(edit||signal?.aborted||attempt>=BACKOFF.length)throw e;await abortableBrowseSleep(BACKOFF[attempt],signal,sleep);if(signal?.aborted)throw abortBrowseError();continue;}
      if(signal?.aborted)throw Error('Aborted');
      if(res.status===401||res.status===403)throw Error('YouTube API '+res.status+' on '+path);
      if(res.status===429||res.status>=500){if(edit||attempt>=BACKOFF.length)throw Error('YouTube API '+res.status+' on '+path);await abortableBrowseSleep(BACKOFF[attempt],signal,sleep);if(signal?.aborted)throw abortBrowseError();continue;}
      if(!res.ok)throw Error('YouTube API '+res.status+' on '+path);
      const data=await res.json();
      if(signal?.aborted)throw Error('Aborted');
      if(expectedIdentity&&!sameOwner(await readOwner(signal),expectedIdentity))throw Error('The YouTube page session changed while the response was being read');
      if(data?.error)throw Error('YouTube API error on '+path);
      return data;
    }
  };
  const scan=async(target,signal)=>{
    if(typeof target!=='string'||!TARGET.test(target))throw Error('Unsupported playlist target');
    const id=await readOwner(signal);if(signal?.aborted)throw Error('Aborted');if(!id)return {state:{complete:false,target,accountKey:null,origin,sessionIndex:null,pageId:null,delegatedSessionId:null,sapisidFingerprint:null,entries:[],observedAt:Math.max(now(),lastObserved+1)},items:[]};
    const entries=[],items=[],seen=new Set();let complete=true,token=null,body={browseId:'VL'+target};
    for(let page=0;;page++){
      if(signal?.aborted)throw Error('Aborted');
      if(page>=MAX_PAGES){complete=false;break;}
      const p=parsePlaylistPage(await send('/youtubei/v1/browse',body,{signal,expectedIdentity:id}),{continuationRequested:typeof body.continuation==='string'});
      if(!sameOwner(await readOwner(signal),id))complete=false;
      if(!p.complete)complete=false;entries.push(...p.entries);items.push(...p.items);
      if(entries.length>maxEntries||new Set(entries).size!==entries.length){complete=false;break;}
      token=p.token;if(!token)break;
      if(entries.length>=maxEntries){complete=false;break;}
      if(seen.has(token)){complete=false;break;}
      seen.add(token);body={continuation:token};
    }
    if(!complete){entries.length=0;items.length=0;}
    lastObserved=Math.max(now(),lastObserved+1);
    return {state:{complete,target,...id,entries,observedAt:lastObserved},items};
  };
  return {
    async readIdentity(signal){return readOwner(signal);},
    async readState(target,signal){return (await scan(target,signal)).state;},
    async readItems(target,signal){const {state,items}=await scan(target,signal);return {state,items:state.complete?items.map(i=>({...i,playlistId:target})):[]};},
    async apply(effect,plan,signal){
      const target=plan?.target;
      if(typeof target!=='string'||!TARGET.test(target)||plan?.origin!==origin||typeof plan?.accountKey!=='string'||!hasOwner(plan)||!Array.isArray(effect?.after)||!Number.isSafeInteger(effect.index)||effect.after[effect.index]!==effect.entryId)throw Error('Inconsistent move effect');
      const action={action:'ACTION_MOVE_VIDEO_AFTER',setVideoId:effect.entryId};
      if(effect.index>0)action.movedSetVideoIdPredecessor=effect.after[effect.index-1];
      const out=await send('/youtubei/v1/browse/edit_playlist',{playlistId:target,actions:[action]},{edit:true,signal,expectedIdentity:ownerOf(plan)});
      if(out?.status!=='STATUS_SUCCEEDED')throw Error('Playlist edit was not acknowledged');
    },
  };
}

// Builds the live environment from the page globals, or null when this is not a signed-in-capable YouTube page.
// Tab-scoped job storage only (sessionStorage); nothing is written to long-lived storage.
function createLiveEnv({win,doc,sessionStorage,fetch,sha1Hex=subtleSha1,sleep,now=Date.now,maxEntries=1000}={}){
  const cfg=win?.ytcfg;if(typeof cfg?.get!=='function'||typeof win.location?.origin!=='string')return null;
  const cookie=name=>{const m=String(doc?.cookie||'').match(new RegExp('(?:^|; )'+name.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'=([^;]*)'));if(!m)return null;try{return decodeURIComponent(m[1]);}catch{return null;}};
  let adapter;try{adapter=createLiveAdapter({fetch:fetch||win.fetch?.bind(win),config:cfg,cookie,origin:win.location.origin,now,sleep,sha1Hex,maxEntries});}catch{return null;}
  const backend={get:async k=>sessionStorage?.getItem(k)??null,set:async(k,v)=>{sessionStorage.setItem(k,v);},remove:async k=>{sessionStorage.removeItem(k);}};
  return {adapter,backend,win,origin:win.location.origin};
}

// Pure helpers behind the task-first home screen: no DOM, no network.
const sortChoices=[
  {id:'short',icon:'⚡',label:'Shortest first',by:'duration',dir:'asc'},
  {id:'long',icon:'🎞️',label:'Longest first',by:'duration',dir:'desc'},
  {id:'title',icon:'🔤',label:'A to Z',by:'title',dir:'asc'},
  {id:'channel',icon:'📺',label:'By channel',by:'channel',dir:'asc'},
  {id:'reverse',icon:'🔄',label:'Flip the order',by:'reverse',dir:'asc'},
  {id:'shuffle',icon:'🎲',label:'Shuffle',by:'shuffle',dir:'asc'}
];
const playlistIdPattern=/^PL[\w-]+$/;
const ownedListId=id=>id==='WL'||playlistIdPattern.test(id)?id:null;
// What kind of YouTube page is this, and which playlist (if one we can sort) does it name?
function detectContext(url){
  const path=url.pathname,list=ownedListId(url.searchParams.get('list')||'');
  if(path==='/playlist')return {kind:'playlist',listId:list};
  if(path==='/watch')return {kind:'watch',listId:list};
  if(path==='/results')return {kind:'results',listId:null};
  return {kind:'home',listId:null};
}
// Accepts Watch Later, a playlist id, or a pasted YouTube link; returns the id or null.
function parsePlaylistRef(text){
  const s=String(text??'').trim();if(!s)return null;
  if(ownedListId(s))return s;
  try{const u=new URL(s);if(u.protocol!=='https:'||!['www.youtube.com','youtube.com','m.youtube.com'].includes(u.hostname)||u.username||u.password||u.port)return null;return ownedListId(u.searchParams.get('list')||'');}catch{return null;}
}
// Builds a public-scope query from plain choices. Operator-looking words typed by the user are dropped.
function buildSearchQuery({text='',minutes=0,days=0,sort=''}={}){
  const words=String(text).replace(/[()"]/g,' ').split(/\s+/).filter(w=>w&&!w.includes(':')).join(' ').slice(0,120).trim();
  if(!words)return null;
  const parts=[words];
  if(minutes>0)parts.push('min:'+minutes+'m');
  if(days>0)parts.push('age:'+days+'d');
  if(['views','newest','duration-asc','duration-desc'].includes(sort))parts.push('sort:'+sort);
  return parts.join(' ');
}
// "12 min", "1 h 05 min", or null when the length is unknown.
function formatDuration(sec){if(!Number.isFinite(sec)||sec<0)return null;const m=Math.round(sec/60);if(m<60)return Math.max(m,1)+' min';const h=Math.floor(m/60),r=m%60;return h+' h '+String(r).padStart(2,'0')+' min';}
// "950 views", "1.2K views", "3.4M views", or null when unknown.
function formatViews(n){if(!Number.isFinite(n)||n<0)return null;const f=(v,u)=>(v>=10?String(Math.round(v)):v.toFixed(1).replace(/\.0$/,''))+u;return (n>=1e6?f(n/1e6,'M'):n>=1e3?f(n/1e3,'K'):String(n))+' views';}

// Sortable playlists the page already links to (names only as shown on the page); never Watch Later, never a mix.
function pagePlaylists(anchors,{skip=[],max=4}={}){
  const seen=new Set(['WL',...skip]),out=[];
  for(const a of anchors){
    if(out.length>=max)break;
    const id=parsePlaylistRef(a.href);if(!id||seen.has(id))continue;
    const raw=String(a.getAttribute?.('aria-label')||a.textContent||'').replace(/\s+/g,' ').trim();
    if(!raw)continue;seen.add(id);
    out.push({id,title:raw.length>26?raw.slice(0,25)+'…':raw});
  }
  return out;
}

// Headless "sort my playlist" flow: read -> preview -> ask -> apply -> verify -> undo.
// Nothing is edited until ask() has been called and then apply() runs; every outcome gets a plain-language message.
function createSortFlow({env,onChange=()=>{}}={}){
  const hasSafeLock=()=>typeof env?.win?.navigator?.locks?.request==='function';
  const lockMessage='This browser cannot safely sort playlists because its cross-tab lock is unavailable.';
  const state={phase:env?(hasSafeLock()?'idle':'unavailable'):'unavailable',message:env?(hasSafeLock()?'':lockMessage):'Sign in to YouTube and reload this page to sort a playlist.',count:0,moves:0,first:[],firstIds:[],canUndo:false,autoRecover:false};
  let pending=null,receipt=null,confirmed=false,aborter=null,previewGeneration=0;
  const set=(phase,message,extra={})=>{Object.assign(state,{phase,message,canUndo:Boolean(receipt),autoRecover:false},extra);onChange(state);};
  const labelFor=id=>id==='WL'?'Watch Later':'Playlist '+id;
  const journalFor=accountKey=>createJournal(createStore(env.backend,accountKey));
  const ctxFor=(accountKey,signal)=>{const store=createStore(env.backend,accountKey);return {adapter:env.adapter,store,journal:createJournal(store),withLock:createExclusiveLock(env.win?.navigator?.locks),signal,now:Date.now,permit:async()=>confirmed===true&&!signal.aborted,canEdit:async()=>true};};
  const sortLabel=({by,dir})=>({title:dir==='desc'?'Z to A':'A to Z',channel:dir==='desc'?'Channel Z to A':'Channel A to Z',duration:dir==='desc'?'Longest first':'Shortest first',reverse:'Flip the order',shuffle:'Shuffle'}[by]??'Selected order');
  async function preview(target,{by,dir}){
    if(!env)return set('unavailable',state.message);
    if(!hasSafeLock())return set('unavailable',lockMessage);
    if(state.phase==='running')return;
    const request=++previewGeneration;pending=null;confirmed=false;
    const options={by,dir},orderName=sortLabel(options);
    const id=parsePlaylistRef(target);
    if(!id)return set('error','That does not look like a playlist link. Paste a playlist link from YouTube. Nothing was changed.');
    aborter?.abort();const ac=new AbortController();aborter=ac;
    set('reading','Reading your playlist…',{target:null,sortSpec:null,targetLabel:null,sortLabel:null});
    try{
      const ident=await env.adapter.readIdentity(ac.signal);
      if(request!==previewGeneration)return;
      if(!ident)return set('error','Sign in to YouTube and reload this page. Nothing was changed.');
      const active=await journalFor(ident.accountKey).current();
      if(request!==previewGeneration)return;
      if(active){pending=null;const targetLabel=labelFor(active.plan.target),actionLabel=active.plan.action==='restore'?'restore':'sort';return set('uncertain','A previous '+actionLabel+' on '+targetLabel+' did not finish. Check its state before starting another sort.',{target:active.plan.target,targetLabel,autoRecover:true});}
      const {state:s,items}=await env.adapter.readItems(id,ac.signal);
      if(request!==previewGeneration)return;
      if(!s.complete||!items.length)return set('error','Could not read the whole playlist (it may be empty, very long, or shown in a layout this tool cannot read). Nothing was changed.');
      const desired=planOrder(items,{by,dir});const effects=planDelta(s.entries,desired);
      const ids=new Map(items.map(i=>[i.entryId,i.videoId]));const titles=new Map(items.map(i=>[i.entryId,i.title||i.videoId||'(unavailable video)']));
      const first=desired.slice(0,3).map(x=>titles.get(x));const firstIds=desired.slice(0,3).map(x=>ids.get(x)||null);
      const targetLabel=labelFor(id);
      const message=targetLabel+' · '+orderName+'. '+items.length+' videos. '+effects.length+' will move.';
      if(!effects.length)return set('sorted',targetLabel+' · '+orderName+'. Already in this order. Nothing to do.',{count:items.length,moves:0,first,firstIds,target:id,sortSpec:options,targetLabel,sortLabel:orderName});
      pending={accountKey:ident.accountKey,origin:ident.origin,sessionIndex:ident.sessionIndex,pageId:ident.pageId,delegatedSessionId:ident.delegatedSessionId,sapisidFingerprint:ident.sapisidFingerprint,target:id,expected:s.entries,desired,sortSpec:options,targetLabel,sortLabel:orderName,message};
      set('ready',message,{count:items.length,moves:effects.length,first,firstIds,target:id,sortSpec:options,targetLabel,sortLabel:orderName});
    }catch(e){if(request!==previewGeneration)return;set('error','Could not read the playlist ('+String(e?.message||'request failed')+'). Nothing was changed.');}finally{if(aborter===ac)aborter=null;}
  }
  function ask(){if(state.phase==='ready'&&pending)set('confirming','Sort '+pending.targetLabel+' · '+pending.sortLabel+'? This changes your real playlist. Undo is available after YouTube confirms the new order. If it cannot be confirmed, check the playlist state in this tab before refreshing (refreshing discards Undo).');}
  function back(){if(state.phase==='confirming'&&pending)set('ready',pending.message);}
  function invalidate(){
    if(state.phase==='running')return false;
    if(!pending&&state.phase!=='reading')return false;
    previewGeneration++;aborter?.abort();aborter=null;pending=null;confirmed=false;
    set('idle','The playlist or sort choice changed. Wait for a fresh preview before confirming.');
    return true;
  }
  async function apply(){
    if(state.phase!=='confirming'||!pending)return;
    const plan={jobId:'live-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8),accountKey:pending.accountKey,origin:pending.origin,sessionIndex:pending.sessionIndex,pageId:pending.pageId,delegatedSessionId:pending.delegatedSessionId,sapisidFingerprint:pending.sapisidFingerprint,action:'sort',target:pending.target,expected:pending.expected,desired:pending.desired};
    const label=pending.targetLabel;
    const ac=new AbortController();aborter=ac;confirmed=true;receipt=null;set('running','Sorting… keep this tab open.');
    let result;try{result=await applyPlaylist(plan,ctxFor(plan.accountKey,ac.signal));}catch{result={status:'BLOCKED'};}
    confirmed=false;if(aborter===ac)aborter=null;pending=null;
    if(result.status==='VERIFIED'){receipt={result,accountKey:plan.accountKey};set('done','Done. Your playlist is sorted and checked. Target: '+label+'.');}
    else if(result.status==='UNCERTAIN')set('uncertain','Not confirmed: the playlist may be partly sorted. Check it in this same tab. The check never replays a move.');
    else set('blocked','Nothing was changed on '+label+': the playlist or account is no longer the same as when you looked. Check its state before trying again.');
  }
  async function undo(){
    if(!receipt||state.phase==='running')return;
    const ac=new AbortController();aborter=ac;confirmed=true;set('running','Putting the old order back…');
    let result;try{result=await restore(receipt.result,ctxFor(receipt.accountKey,ac.signal));}catch{result={status:'BLOCKED'};}
    confirmed=false;if(aborter===ac)aborter=null;const had=receipt;
    if(result.status==='VERIFIED'){receipt=null;set('undone','Undone. Your old order is back.');}
    else if(result.status==='UNCERTAIN'){receipt=null;set('uncertain','Not confirmed: the playlist may be partly restored. Check it in this same tab. The check never replays a move.');}
    else{receipt=had;set('undo-blocked','Could not undo: the playlist order changed, another job is active, or permission was declined. Nothing was changed.');}
  }
  async function recover(){
    if(!env||!['uncertain','blocked'].includes(state.phase))return {status:'BLOCKED'};
    if(!hasSafeLock()){set('blocked',lockMessage+' Nothing was changed.');return {status:'BLOCKED'};}
    const request=++previewGeneration;pending=null;aborter?.abort();const ac=new AbortController();aborter=ac;confirmed=true;
    set('reading','Checking the current playlist order…');
    let result;
    try{
      const ident=await env.adapter.readIdentity(ac.signal);
      if(request!==previewGeneration)result={status:'BLOCKED'};
      else if(!ident){result={status:'BLOCKED'};}
      else result=await journalFor(ident.accountKey).reconcileCurrent(ctxFor(ident.accountKey,ac.signal));
    }catch{result={status:'UNCERTAIN'};}
    if(request===previewGeneration){confirmed=false;if(aborter===ac)aborter=null;}
    if(request!==previewGeneration)return result;
    const what=result.action==='restore'?'playlist restore':'sort';
    const where=result.target?' on '+labelFor(result.target):'';
    if(result.status==='VERIFIED')set('reconciled','The previous '+what+where+' is verified. It was not repeated. You can preview again.');
    else if(result.status==='RECONCILED')set('reconciled','The current order was checked after '+what+where+'. No earlier edit was replayed. Read the playlist again for a fresh preview.');
    else if(result.status==='NONE')set('reconciled','The playlist was not read. No unfinished sort was saved in this tab. Choose “Read the playlist again” to get a fresh preview.');
    else if(result.status==='UNCERTAIN')set('uncertain','The playlist'+where+' still does not match a known order. Nothing was changed during this check. Check again after YouTube finishes loading.');
    else set('blocked','Could not check the playlist'+where+'. Confirm you are signed in to the same account, then check its state again. Nothing was changed.');
    return result;
  }
  function stop(){
    previewGeneration++;
    aborter?.abort();
    if(state.phase==='reading'){aborter=null;confirmed=false;set('idle','Reading stopped. Nothing was changed.');}
  }
  return {state,preview,ask,back,apply,undo,recover,invalidate,stop};
}

const homeCss=`
[hidden]{display:none!important}
:host{all:initial;position:fixed;z-index:2147483646;left:0;right:0;bottom:0;display:flex;justify-content:center;pointer-events:none;
 --bg:#f7f4ee;--fg:#1a1816;--muted:#5a544c;--soft:#fffefb;--line:#7d776b;--accent:#2a6358;--on:#ffffff;--warn:#fff1d6;--ok:#0b6b2f;
 font:15px/1.35 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
:host(.dark){--bg:#1a1916;--fg:#e8e4dc;--muted:#a8a296;--soft:#24221e;--line:#8a8478;--accent:#8bc4b4;--on:#12110e;--warn:#3b2f12;--ok:#7be0a0}
*{box-sizing:border-box}
.sheet{pointer-events:auto;width:100%;max-width:440px;margin:0 max(6px,env(safe-area-inset-left,0px)) max(6px,env(safe-area-inset-bottom,0px));
 max-height:min(80dvh,80vh);overflow:auto;overscroll-behavior:contain;background:var(--bg);color:var(--fg);padding:0 10px 10px;
 border:1px solid var(--line);box-shadow:3px 3px 0 color-mix(in srgb,var(--fg) 22%,transparent)}
header{position:sticky;top:0;background:var(--bg);display:flex;align-items:center;gap:4px;min-height:44px;z-index:1}
h2{flex:1;min-width:0;overflow-wrap:anywhere;margin:0;font:600 1em/1.2 ui-monospace,"Cascadia Code","Segoe UI Mono","SF Mono",monospace;outline:none}
h2.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;flex:none}
button,input,select{font:inherit;color:inherit}
.tabs{display:flex;flex:1;gap:4px;min-width:0;flex-wrap:wrap}
.tab{flex:1 1 0;min-width:0;min-height:40px;padding:0 8px;border:1px solid var(--line);background:var(--soft);font-weight:600;cursor:pointer;overflow-wrap:anywhere}
.tab[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--on)}
.icon{flex:none;width:44px;height:44px;border:0;background:transparent;font-size:1.2em;cursor:pointer;color:var(--muted)}
.icon:hover{background:var(--soft)}
.btn{display:block;width:100%;min-width:0;min-height:44px;margin:6px 0 0;padding:0 12px;border:1px solid var(--line);background:var(--soft);font-weight:600;cursor:pointer;text-align:center;touch-action:manipulation;overflow-wrap:anywhere}
.btn:active{transform:translate(1px,1px)}.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--on)}
.btn[data-ico]::before{content:attr(data-ico) / "";margin-inline-end:8px;line-height:1}
.btn.quiet{background:transparent;color:var(--muted);font-weight:500}
.btn[disabled]{opacity:.5;cursor:default}
.hint{margin:2px 0 4px;color:var(--muted);overflow-wrap:anywhere}
fieldset{border:0;margin:6px 0 0;padding:0;min-width:0}
legend{padding:0;margin-bottom:2px;font-weight:600;font-size:.9em;color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:4px}
.chip{position:relative;flex:1 1 auto}
.chip input{position:absolute;inset:0;opacity:0;margin:0;width:100%;height:100%;cursor:pointer}
.chip span{display:flex;align-items:center;justify-content:center;min-height:40px;padding:0 10px;background:var(--soft);border:2px solid var(--line);text-align:center;overflow-wrap:anywhere}
.chip span i{font-style:normal;margin-right:5px}
.chip input:checked+span{background:var(--accent);color:var(--on);font-weight:600;border-color:var(--fg)}
.chip input:focus-visible+span,.tab:focus-visible,.btn:focus-visible,.icon:focus-visible,.field:focus-visible{outline:3px solid var(--fg);outline-offset:2px}
.field{font-size:15px;display:block;width:100%;min-height:40px;margin-top:2px;padding:0 8px;border:2px solid var(--line);background:var(--bg);border-radius:0}
label.lbl{display:block;min-width:0;margin-top:6px;font-weight:600;font-size:.9em;color:var(--muted);overflow-wrap:anywhere}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:6px}
.card{min-width:0;margin-top:8px;padding:6px 8px;background:var(--soft);overflow-wrap:anywhere}
.card.warn{background:var(--warn)}
.card p{margin:0}.card p+p{margin-top:4px}
.big{font-weight:700}
.first{margin:4px 0 0;padding-left:1.4em;color:var(--muted);font-size:.9em}
.first li{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ok{color:var(--ok);font-weight:700}
.row{display:flex;gap:6px}.row .btn{flex:1}@media(max-width:300px){.row{flex-direction:column}}
.videos{list-style:none;margin:6px 0 0;padding:0}
.videos li{margin:0 0 6px;min-width:0;overflow-wrap:anywhere}
.videos a{display:inline-block;min-height:24px;line-height:24px;color:var(--fg);font-weight:600;overflow-wrap:anywhere}
.videos small{display:block;color:var(--muted)}
details{margin-top:6px}summary{min-height:32px;cursor:pointer}
@media(forced-colors:active){.chip input:checked+span,.tab[aria-pressed=true]{outline:3px solid Highlight}}
.live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.warn-ico{color:#b45309;font-weight:700;margin-right:4px}:host(.dark) .warn-ico{color:#fbbf24}
`;
// One compact panel: tabs only for what the current page can use (Sort always; Filter on search results; Focus on a video).
function makeHome({doc=document,close,liveEnv=null,start='',pageUrl=()=>new URL(location.href),prefs=null}){
  const host=doc.createElement('div');host.id='playlist-sorter-panel';
  const root=host.attachShadow({mode:'open'});
  const html=doc.documentElement;
  const dark=html.hasAttribute('dark')||html.classList.contains('dark')||(!html.hasAttribute('light')&&Boolean(doc.defaultView?.matchMedia?.('(prefers-color-scheme: dark)').matches));
  if(dark)host.classList.add('dark');
  const style=doc.createElement('style');style.textContent=homeCss;
  const sheet=doc.createElement('section');sheet.className='sheet';sheet.setAttribute('role','dialog');sheet.setAttribute('aria-modal','true');sheet.setAttribute('aria-labelledby','sorter-title');
  root.append(style,sheet);
  const focusables=()=>[...sheet.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]')].filter(x=>{if(x.disabled||x.hidden||x.closest('[hidden]')||x.getAttribute('tabindex')==='-1')return false;const d=x.closest('details:not([open])');return !d||(x.tagName==='SUMMARY'&&x.parentElement===d);});
  const onKey=e=>{
    if(e.key==='Escape'&&!e.defaultPrevented&&!doc.fullscreenElement){e.preventDefault();close();return;}
    if(e.key==='Tab'){
      const items=focusables();if(!items.length)return;
      const active=root.activeElement,first=items[0],last=items[items.length-1];
      if(e.shiftKey&&(active===first||active===title||!sheet.contains(active))){e.preventDefault();last.focus({preventScroll:true});}
      else if(!e.shiftKey&&(active===last||!sheet.contains(active))){e.preventDefault();first.focus({preventScroll:true});}
    }
  };
  doc.addEventListener('keydown',onKey);
  const ctx=detectContext(pageUrl());
  const prefKey='mega-youtube-home-prefs-v1';
  const readPrefs=()=>{try{const p=JSON.parse((prefs||doc.defaultView.localStorage).getItem(prefKey)||'{}');return p&&typeof p==='object'?p:{};}catch{return {};}};
  const savePref=(k,v)=>{try{const s=prefs||doc.defaultView.localStorage;s.setItem(prefKey,JSON.stringify({...readPrefs(),[k]:v}));}catch{}};
  const known=(list,v,fallback)=>list.some(x=>String(x)===String(v))?v:fallback;
  const el=(tag,text,parent,cls)=>{const e=doc.createElement(tag);if(text!=null&&text!=='')e.textContent=text;if(cls)e.className=cls;if(parent)parent.append(e);return e;};
  const btn=(text,fn,parent,cls='')=>{const b=el('button',text,parent,'btn '+cls);b.type='button';const ic=buttonIcon(text);if(ic)b.dataset.ico=ic;b.addEventListener('click',fn);return b;};
  const header=el('header',null,sheet);
  const tabsBox=el('div',null,header,'tabs');
  const title=el('h2','Playlist Sorter',header);title.id='sorter-title';title.tabIndex=-1;
  const closeBtn=el('button','✕',header,'icon');closeBtn.type='button';closeBtn.setAttribute('aria-label','Close');closeBtn.addEventListener('click',()=>close());
  const main=el('div',null,sheet);
  const live=el('p',null,sheet,'live');live.setAttribute('role','status');
  const say=t=>{live.textContent='';live.textContent=t;};
  let teardown=()=>{};
  const tabs=[];if(ctx.kind==='results')tabs.push(['filter','Filter',()=>showFilter()]);if(ctx.kind==='watch')tabs.push(['focus','Focus',()=>showFocus()]);tabs.push(['sort','Sort',()=>showSort(ctx.listId||'WL')]);
  const tabButtons=new Map();
  if(tabs.length>1){title.classList.add('sr');for(const [id,label,fn] of tabs){const b=el('button',label,tabsBox,'tab');b.type='button';b.addEventListener('click',()=>fn());tabButtons.set(id,b);}}else tabsBox.hidden=true;
  const go=(name,heading,build)=>{teardown();teardown=()=>{};main.replaceChildren();title.textContent=heading;for(const [id,b] of tabButtons)b.setAttribute('aria-pressed',String(id===name));build();if(!tabButtons.size)title.focus({preventScroll:true});};
  const chips=(parent,legend,name,options,initial,onChange)=>{
    const fs=el('fieldset',null,parent);el('legend',legend,fs);const wrap=el('div',null,fs,'chips');let value=initial;
    for(const [v,t,ic] of options){const l=el('label',null,wrap,'chip');const i=el('input',null,l);i.type='radio';i.name=name;i.value=String(v);i.checked=String(v)===String(initial);const sp=el('span',null,l);if(ic)el('i',ic,sp).setAttribute('aria-hidden','true');sp.append(t);i.addEventListener('change',()=>{if(i.checked){value=v;onChange?.(v);}});}
    return {get:()=>value};
  };
  const select=(parent,label,options,initial,onChange)=>{
    const l=el('label',label,parent,'lbl');const s=el('select',null,l,'field');
    for(const [v,t] of options){const o=el('option',t,s);o.value=String(v);}
    s.value=String(initial);s.addEventListener('change',()=>onChange?.(s.value));return s;
  };

  function showFilter(){
    go('filter','Filter results',()=>{
      const pf=readPrefs();let minutes=Number(known([0,15,30,60],pf.minutes,0)),days=Number(known([0,1,7,30],pf.days,0)),order=known(['','views','newest','duration-asc','duration-desc'],pf.order,'');
      const form=el('form',null,main);form.noValidate=true;
      const lab=el('label','Search words',form,'lbl');const input=el('input',null,lab,'field');input.type='search';input.name='text';input.enterKeyHint='search';input.autocomplete='off';
      const q0=new URL(pageUrl()).searchParams.get('search_query');if(q0)input.value=q0;
      const cols=el('div',null,form,'cols');
      select(cols,'Length',[[0,'Any'],[15,'15+ min'],[30,'30+ min'],[60,'1+ hour']],minutes,v=>{minutes=Number(v);savePref('minutes',minutes);run();});
      select(cols,'Age',[[0,'Any time'],[1,'Today'],[7,'This week'],[30,'This month']],days,v=>{days=Number(v);savePref('days',days);run();});
      select(cols,'Order',[['','Best match'],['duration-asc','Shortest'],['duration-desc','Longest'],['views','Most viewed'],['newest','Newest']],order,v=>{order=v;savePref('order',v);run();});
      const summary=el('p',null,main,'big'),note=el('p',null,main,'hint'),list=el('ul',null,main,'videos');
      const unsure=el('details',null,main);const unsureSum=el('summary',null,unsure);const unsureList=el('ul',null,unsure,'videos');
      const card=(v,parent)=>{const li=el('li',null,parent);const title=String(v.title??v.videoId??'Video');
        if(/^[\w-]{11}$/.test(String(v.videoId))){const a=el('a',title,li);a.href='https://www.youtube.com/watch?v='+v.videoId;a.target='_blank';a.rel='noopener noreferrer';}else el('span',title,li);
        el('small',[formatDuration(v.durationSeconds),formatViews(v.viewCount)].filter(Boolean).join(' · ')||'Details not shown on this page',li);};
      let session=null,lastSig='',lastSummary='';
      const sig=r=>r.accepted.slice(0,60).map(v=>v.videoId+'\0'+(v.title??'')+'\0'+(v.channel??'')+'\0'+(v.durationSeconds??'')).join('\n')+'||'+r.uncertain.slice(0,60).map(v=>v.videoId+'\0'+(v.title??'')).join('\n')+'|'+r.accepted.length+'|'+r.uncertain.length;
      const render=()=>{
        if(!session)return;
        const r=session.update(scanPage(doc)),nextSig=sig(r);
        if(nextSig===lastSig)return;
        lastSig=nextSig;
        const activeHref=root.activeElement?.tagName==='A'&&sheet.contains(root.activeElement)?root.activeElement.getAttribute('href'):null;
        list.replaceChildren();unsureList.replaceChildren();
        for(const v of r.accepted.slice(0,60))card(v,list);
        summary.textContent=r.accepted.length?r.accepted.length+(r.accepted.length===1?' video matches':' videos match'):'No matches yet';
        note.textContent=r.accepted.length?'Only videos already loaded on this page are checked. Scroll down to check more.':'Scroll down on the page to load more videos, or change the filters.';
        unsure.hidden=!r.uncertain.length;unsureSum.textContent="Could not check "+r.uncertain.length+(r.uncertain.length===1?' video':' videos');
        for(const v of r.uncertain.slice(0,60))card(v,unsureList);
        if(summary.textContent!==lastSummary){lastSummary=summary.textContent;say(lastSummary);}
        if(activeHref){const vis=[...list.querySelectorAll('a'),...(unsure.open?[...unsureList.querySelectorAll('a')]:[])];const keep=vis.find(a=>a.getAttribute('href')===activeHref);(keep||list.querySelector('a')||title).focus({preventScroll:true});if(!root.activeElement||!sheet.contains(root.activeElement))title.focus({preventScroll:true});}
      };
      function run(){
        lastSig='';session=null;list.replaceChildren();unsureList.replaceChildren();unsure.hidden=true;
        const query=buildSearchQuery({text:input.value,minutes,days,sort:order});
        if(!query){summary.textContent='';note.textContent='Type what you are looking for.';return;}
        try{parseQuery(query);session=createSearchSession(query);}catch(e){summary.textContent='';note.textContent='That search could not be understood: '+String(e?.message||'invalid')+'.';return;}
        render();
      }
      let timer=null,obs=null,typing=null;
      form.addEventListener('submit',e=>{e.preventDefault();clearTimeout(typing);run();});
      input.addEventListener('input',()=>{clearTimeout(typing);typing=setTimeout(run,400);});
      if(typeof doc.defaultView?.MutationObserver==='function'){obs=new doc.defaultView.MutationObserver(changes=>{if(changes.every(c=>host.contains(c.target)))return;clearTimeout(timer);timer=setTimeout(render,300);});obs.observe(doc.body||doc.documentElement,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['href','datetime']});}
      teardown=()=>{obs?.disconnect();clearTimeout(timer);clearTimeout(typing);};
      run();
    });
  }

  function showSort(initialId){
    go('sort','Sort a playlist',()=>{
      let target=initialId==='WL'||!initialId?'WL':initialId;const mine=ctx.listId&&ctx.listId!=='WL'?ctx.listId:null;
      let choice=sortChoices.find(c=>c.id===readPrefs().sort)||sortChoices[0];let timer=null,reloadTimer=null,autoRecoveryAttempted=false,autoReloadStarted=false;
      const panel=el('div',null,main);const out=el('div',null,main);
      if(!liveEnv){panel.hidden=true;}
      const options=[['WL','Watch Later']];if(mine)options.push([mine,'This playlist']);for(const p of pagePlaylists(doc.querySelectorAll('a[href*="list=PL"]'),{skip:mine?[mine]:[]}))options.push([p.id,p.title]);options.push(['other','Another playlist…']);
      const startValue=options.some(o=>o[0]===target)?target:'other';
      let which=startValue;
      const whichSel=select(panel,'Playlist',options,startValue,v=>{which=v;other.hidden=v!=='other';refresh();});
      const other=el('div',null,panel);
      const otherLabel=el('label','Paste a playlist link',other,'lbl');const otherInput=el('input',null,otherLabel,'field');otherInput.type='url';otherInput.placeholder='https://www.youtube.com/playlist?list=…';otherInput.autocomplete='off';
      if(startValue==='other'&&target!=='WL')otherInput.value=target;
      other.hidden=which!=='other';
      const how=chips(panel,'Sort by','how',sortChoices.map(c=>[c.id,c.label,c.icon]),choice.id,v=>{choice=sortChoices.find(c=>c.id===v);savePref('sort',v);refresh();});
      let disposed=false,reloadCancelled=false,restoreFocusOnSettle=false;const flow=createSortFlow({env:liveEnv,onChange:render});teardown=()=>{disposed=true;flow.stop();clearTimeout(timer);clearTimeout(reloadTimer);};
      const ref=()=>which==='other'?otherInput.value:which;
      function refresh(){if(disposed)return;autoRecoveryAttempted=false;autoReloadStarted=false;reloadCancelled=false;clearTimeout(timer);clearTimeout(reloadTimer);if(flow.state.phase==='running')return;if(liveEnv)flow.invalidate();if(which==='other'&&!otherInput.value.trim()){out.replaceChildren();return;}timer=setTimeout(()=>{if(!disposed)flow.preview(ref(),choice);},otherInput===doc.activeElement?500:0);}
      otherInput.addEventListener('input',refresh);
      const checkAndRefresh=async()=>{if(disposed)return;const result=await flow.recover();if(disposed)return;if(['VERIFIED','RECONCILED','NONE'].includes(result.status)&&flow.state.phase==='reconciled'){await flow.preview(ref(),choice);if(disposed)return;}};
      const isCurrentPlaylist=targetId=>{const current=detectContext(pageUrl());return current.kind==='playlist'&&current.listId===targetId;};
      function render(s){
        if(disposed)return;
        const locked=s.phase==='running';for(const inp of panel.querySelectorAll('input,select'))inp.disabled=locked;
        const hadFocus=Boolean(root.activeElement&&out.contains(root.activeElement))||restoreFocusOnSettle;
        out.replaceChildren();const card=el('div',null,out,'card'+(s.phase==='confirming'?' warn':''));
        const msg=(t,cls='big')=>el('p',t,card,cls);
        if(s.phase==='reading'){restoreFocusOnSettle=hadFocus;msg(s.message);return say(s.message);}
        if(s.phase==='unavailable'){restoreFocusOnSettle=false;msg(s.message,'');if(hadFocus)title.focus({preventScroll:true});return say(s.message);}
        if(s.phase==='idle'){restoreFocusOnSettle=false;card.remove();if(hadFocus)title.focus({preventScroll:true});return;}
        restoreFocusOnSettle=false;
        if(['ready','confirming'].includes(s.phase)){
          msg(s.targetLabel+'. '+s.count+' videos. '+s.moves+' will move.');
          if(s.first.length){el('p','It will start with:',card,'hint');const ul=el('ol',null,card,'first');for(const t of s.first)el('li',t,ul);}
        }
        if(s.phase==='ready'){btn('Sort my playlist',()=>{flow.ask();},out,'primary');}
        if(s.phase==='confirming'){
          el('p','⚠️',card,'big').setAttribute('aria-hidden','true');msg(s.message,'');const r=el('div',null,out,'row');
          const no=btn('Not now',()=>flow.back(),r);btn('Yes, sort it',()=>flow.apply(),r,'primary');no.focus({preventScroll:true});
        }
        if(s.phase==='running'){msg(s.message);btn('Stop',()=>flow.stop(),out);}
        if(s.phase==='sorted'){msg(s.message,'big');}
        if(s.phase==='done'||s.phase==='undone'){const p=msg('','big');el('span','✓',p,'ok');p.append(' '+s.message);}
        if(s.phase==='undo-blocked'){const p=msg('','big');el('span','!',p,'warn-ico');p.append(' '+s.message);el('p','Check the playlist page before making changes. Refreshing discards Undo in this tab.',card,'hint');}
        if(s.phase==='done'){el('p','Check it on the playlist page. Refreshing discards Undo in this tab.',card,'hint');}
        if(['uncertain','error','blocked','reconciled'].includes(s.phase))msg(s.message,'big');
        if(s.phase==='uncertain'&&s.autoRecover&&!autoRecoveryAttempted){autoRecoveryAttempted=true;queueMicrotask(()=>{if(!disposed&&flow.state.phase==='uncertain')checkAndRefresh();});}
        if(s.phase==='reconciled'||s.phase==='undo-blocked')btn('Read the playlist again',()=>refresh(),out,'primary');
        if(s.phase==='undo-blocked'&&s.canUndo)btn('Try Undo again',()=>flow.undo(),out);
        if(s.phase==='undo-blocked')btn('Refresh the page',()=>doc.defaultView.location.reload(),out);
        if(s.phase==='uncertain'||s.phase==='blocked')btn('Check playlist state',()=>checkAndRefresh(),out,'primary');
        const reloadAfterUndo=s.phase==='undone'&&isCurrentPlaylist(s.target)&&!reloadCancelled;
        if(reloadAfterUndo){msg('Reloading this playlist in 10 seconds to show its restored order.','hint');btn('Stay here (cancel reload)',()=>{reloadCancelled=true;clearTimeout(reloadTimer);render(flow.state);},out);if(!autoReloadStarted){autoReloadStarted=true;reloadTimer=doc.defaultView.setTimeout(()=>{if(!disposed&&!reloadCancelled&&isCurrentPlaylist(s.target))doc.defaultView.location.reload();},10000);}}
        if(s.phase==='done'&&s.canUndo)btn('Undo',()=>flow.undo(),out);
        if(s.phase==='done'||(s.phase==='undone'&&!reloadAfterUndo)){btn('Refresh the page',()=>doc.defaultView.location.reload(),out,s.phase==='done'?'':'primary');}
        if(s.phase==='error')btn('Try again',()=>refresh(),out,'primary');
        if(hadFocus&&(!root.activeElement||!sheet.contains(root.activeElement)))(out.querySelector('button.primary')||out.querySelector('button,input')||title).focus({preventScroll:true});
        say(s.message||'');
      }
      if(!liveEnv)flow.preview('WL',choice);else refresh();
    });
  }

  function showFocus(){
    go('focus','Focus on a video',()=>{
      const session=viewingSession(doc),now=session.current();let profile=now.profile,speed=now.speed===null?'':String(now.speed);
      const note=el('p',profile==='native'&&speed===''?'Changes apply right away and end when you leave this video.':'On. Ends when you leave this video.',main,'hint');
      const apply=()=>{try{if(profile==='native'&&speed==='')session.restore();else session.apply({profile,speed:speed===''?null:Number(speed)});say(profile==='native'&&speed===''?'Back to normal.':'On.');note.textContent=profile==='native'&&speed===''?'Everything looks normal.':'On. Ends when you leave this video.';}
        catch{say('Open a video first, then try again.');note.textContent='Open a video first, then try again.';}};
      const cols=el('div',null,main,'cols');
      select(cols,'Hide',[['native','Nothing'],['study','Suggestions'],['focus','Suggestions and comments']],profile,v=>{profile=v;apply();});
      select(cols,'Speed',[['','Normal'],['1.25','1.25×'],['1.5','1.5×'],['2','2×']],speed,v=>{speed=v;apply();});
    });
  }
  host.cleanup=()=>{teardown();doc.removeEventListener('keydown',onKey);};
  (doc.body||doc.documentElement).append(host);
  const first=tabs.find(t=>t[0]===start)||tabs[0];first[2]();
  return host;
}

function mountSuite(env,{mode='userscript'}={}){const doc=env.document;let panel=null,disposed=false,previousFocus=null;function close(){if(panel){panel.cleanup?.();panel.remove();panel=null;if(previousFocus?.isConnected)previousFocus.focus?.({preventScroll:true});previousFocus=null;}}function open(command='search'){if(disposed||doc.fullscreenElement||panel||doc.getElementById?.('playlist-sorter-panel')||doc.getElementById?.('mega-youtube-focused-search'))return;previousFocus=doc.activeElement;panel=env.makePanel(command,close);}function full(){if(doc.fullscreenElement)close();}function nav(){close();}doc.addEventListener('fullscreenchange',full);doc.addEventListener('yt-navigate-start',nav);doc.addEventListener('webkitbeginfullscreen',close,true);doc.defaultView?.addEventListener('pagehide',close);return {open,close,isOpen:()=>Boolean(panel),dispose(){if(disposed)return;disposed=true;close();viewingSession(doc).restore();doc.removeEventListener('fullscreenchange',full);doc.removeEventListener('yt-navigate-start',nav);doc.removeEventListener('webkitbeginfullscreen',close,true);doc.defaultView?.removeEventListener('pagehide',close);}};}

const MEGA_SUITE_VERSION='2.1.1';
function mountLauncherButton(doc,onOpen){
 const existing=doc.getElementById('playlist-sorter-launcher');if(existing)return existing;
 const host=doc.createElement('div');host.id='playlist-sorter-launcher';
 const root=host.attachShadow({mode:'open'});
 const style=doc.createElement('style');style.textContent=':host([hidden]),[hidden]{display:none!important}:host{all:initial;position:fixed;z-index:2147483645;right:max(12px,env(safe-area-inset-right,0px));bottom:max(64px,calc(env(safe-area-inset-bottom,0px) + 60px));font:15px/1.2 system-ui}button{cursor:pointer;min-height:44px;min-width:44px;padding:0 12px;border-radius:0;background:#171717;color:#f6f6f6;border:1px solid #999;box-shadow:0 2px 12px #0008;font:inherit;font-weight:600;touch-action:manipulation}button:focus-visible{outline:2px solid #fff}';
 const btn=doc.createElement('button');btn.type='button';btn.textContent='Sort';btn.setAttribute('aria-label','Sort');
 btn.addEventListener('click',onOpen);
 root.append(style,btn);
 (doc.body||doc.documentElement).append(host);
 return host;
}
function launch(edition){
 if(!['www.youtube.com','youtube.com','m.youtube.com'].includes(location.hostname)||location.protocol!=='https:'||location.port||location.username||location.password)return;
 const key='__playlistSorter';const doc=document;
 const previous=window[key];if(previous){if(previous.marker!=='mega-youtube-v2-candidate')return;if(edition==='bookmarklet'&&previous.isOpen())previous.close();else previous.open();return;}
 const makeLiveEnv=()=>{try{return createLiveEnv({win:typeof unsafeWindow!=='undefined'?unsafeWindow:window,doc,sessionStorage:window.sessionStorage});}catch{return null;}};
 let launcher=null,disposed=false;const menus=[];
 const syncLauncher=()=>{if(launcher)launcher.hidden=Boolean(disposed||doc.fullscreenElement||doc.getElementById('playlist-sorter-panel'));};
 const suite=mountSuite({document:doc,makePanel:(command,close)=>{const closeAll=()=>{close();syncLauncher();};const host=makeHome({doc,close:closeAll,start:typeof command==='object'?command?.start:'',liveEnv:makeLiveEnv()});const prevCleanup=host.cleanup;host.cleanup=()=>{prevCleanup?.();queueMicrotask(syncLauncher);};return host;}},{mode:edition});
 const ensureLauncher=()=>{if(disposed||edition!=='userscript')return;if(!doc.body)return;if(!launcher||!launcher.isConnected)launcher=mountLauncherButton(doc,()=>{suite.open();syncLauncher();});syncLauncher();};
 const openCommand=cmd=>{suite.open(cmd);syncLauncher();};
 const resumeEvent=()=>ensureLauncher();const keyEvent=e=>{if(e.altKey&&e.shiftKey&&e.code==='KeyY'&&!e.repeat&&!doc.fullscreenElement&&!e.target?.closest?.('input,textarea,select,[contenteditable=true]')){e.preventDefault();openCommand();}};
 const handle={marker:'mega-youtube-v2-candidate',open:openCommand,close:()=>{suite.close();syncLauncher();},isOpen:suite.isOpen,dispose(){if(disposed)return;disposed=true;doc.removeEventListener('yt-navigate-finish',resumeEvent);doc.removeEventListener('keydown',keyEvent);doc.removeEventListener('fullscreenchange',syncLauncher);doc.removeEventListener('webkitbeginfullscreen',syncLauncher,true);doc.removeEventListener('DOMContentLoaded',ensureLauncher);launcher?.remove();launcher=null;if(typeof GM_unregisterMenuCommand==='function')for(const id of menus)try{GM_unregisterMenuCommand(id);}catch{}suite.dispose();if(window[key]===handle)delete window[key];}};window[key]=handle;
 if(edition==='bookmarklet'){suite.open();return;}
 ensureLauncher();if(!doc.body)doc.addEventListener('DOMContentLoaded',ensureLauncher,{once:true});
 doc.addEventListener('fullscreenchange',syncLauncher);doc.addEventListener('webkitbeginfullscreen',syncLauncher,true);
 doc.addEventListener('yt-navigate-finish',resumeEvent);
 if(typeof GM_registerMenuCommand==='function')try{const id=GM_registerMenuCommand('Playlist Sorter',()=>openCommand({}));if(id!=null)menus.push(id);}catch{/* manager unavailable */}
 doc.addEventListener('keydown',keyEvent);
}

launch("userscript");
})();
