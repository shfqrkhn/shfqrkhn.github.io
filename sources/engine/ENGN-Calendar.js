(function (root) {
  'use strict';
  const escapeText = s => String(s).replace(/([\\;,])/g, '\\$1').replace(/\r\n?|\n/g, '\\n');
  const utf8 = new TextEncoder();
  function fold(line) {
    let n = 0, result = '';
    for (const c of line) {
      const width = utf8.encode(c).length;
      if (n + width > 75) { result += '\r\n '; n = 1; }
      result += c;
      n += width;
    }
    return result;
  }
  function calendarText(events) {
    const lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Omnevum//Local calendar//EN'];
    const stamp = new Date().toISOString().replace(/[-:]/g,'').split('.')[0]+'Z';
    const ids = new Set();
    for (const {uid,date,title,description} of events) {
      const day = new Date(date+'T00:00:00Z');
      if (!uid || !title || !/^\d{4}-\d\d-\d\d$/.test(date) || !Number.isFinite(+day) ||
          day.toISOString().slice(0,10) !== date) throw Error('Invalid calendar event');
      if (ids.has(uid)) continue;
      ids.add(uid);
      day.setUTCDate(day.getUTCDate()+1);
      lines.push('BEGIN:VEVENT','UID:'+escapeText(uid),'DTSTAMP:'+stamp,
        'DTSTART;VALUE=DATE:'+date.replace(/-/g,''),
        'DTEND;VALUE=DATE:'+day.toISOString().slice(0,10).replace(/-/g,''),
        'SUMMARY:'+escapeText(title));
      if (description) lines.push('DESCRIPTION:'+escapeText(description));
      lines.push('END:VEVENT');
    }
    return lines.concat('END:VCALENDAR','').map(fold).join('\r\n');
  }
  const api = {calendarText};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.OmnCalendar = api;
})(globalThis);
