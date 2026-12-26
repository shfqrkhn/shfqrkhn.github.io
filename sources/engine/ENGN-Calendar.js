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
  // Optional on each event: time 'HH:MM' (the phone's own local time), alarm (minutes before the start) and
  // repeat ('DAILY', 'WEEKLY', 'MONTHLY' or 'YEARLY'). An event without them is a plain all-day entry.
  function calendarText(events) {
    const lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Omnevum//Local calendar//EN'];
    const stamp = new Date().toISOString().replace(/[-:]/g,'').split('.')[0]+'Z';
    const ids = new Set();
    for (const {uid,date,title,description,time,alarm,repeat} of events) {
      const day = new Date(date+'T00:00:00Z');
      if (!uid || !title || !/^\d{4}-\d\d-\d\d$/.test(date) || !Number.isFinite(+day) ||
          day.toISOString().slice(0,10) !== date ||
          (time && !/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) ||
          (alarm != null && !(Number.isInteger(alarm) && alarm >= 0)) ||
          (repeat && !/^(DAILY|WEEKLY|MONTHLY|YEARLY)$/.test(repeat))) throw Error('Invalid calendar event');
      if (ids.has(uid)) continue;
      ids.add(uid);
      day.setUTCDate(day.getUTCDate()+1);
      lines.push('BEGIN:VEVENT','UID:'+escapeText(uid),'DTSTAMP:'+stamp,
        ...(time ? ['DTSTART:'+date.replace(/-/g,'')+'T'+time.replace(':','')+'00', 'DURATION:PT15M']
                 : ['DTSTART;VALUE=DATE:'+date.replace(/-/g,''),
                    'DTEND;VALUE=DATE:'+day.toISOString().slice(0,10).replace(/-/g,'')]),
        'SUMMARY:'+escapeText(title));
      if (repeat) lines.push('RRULE:FREQ='+repeat);
      if (description) lines.push('DESCRIPTION:'+escapeText(description));
      if (alarm != null) lines.push('BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:'+escapeText(title),
        'TRIGGER:-PT'+alarm+'M','END:VALARM');
      lines.push('END:VEVENT');
    }
    return lines.concat('END:VCALENDAR','').map(fold).join('\r\n');
  }
  const api = {calendarText};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.OmnCalendar = api;
})(globalThis);
