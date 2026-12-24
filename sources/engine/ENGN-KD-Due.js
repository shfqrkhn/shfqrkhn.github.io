// When a saved answer comes due. One copy, used by the courses and by the Library.
(function(g){
function addDays(s,n){var a=s.split('-'),d=new Date(+a[0],+a[1]-1,+a[2]+n),p=function(x){return (x<10?'0':'')+x};return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())}
// A date further ahead than its own interval allows means the clock was wrong: treat it as due.
function far(o,t){if(!o)return false;if(o.s&&o.last)return o.d>addDays(t,365);var mx=typeof o.s==='number'&&isFinite(o.s)&&o.s>0?Math.max(1,Math.min(365,Math.round(o.s))):([1,3,7,21,60][o.b-1]||60);return o.d>addDays(t,mx)}
function dueDay(rating,card,today){return rating==='review'||!card||card.d<today||far(card,today)?today:card.d}
// An answer saved before cards had dates.
function legacyCard(first){return {b:2,d:addDays(first,3)}}
g.OmnevumKdDue=Object.freeze({far:far,dueDay:dueDay,legacyCard:legacyCard});
})(typeof globalThis!=='undefined'?globalThis:this);
