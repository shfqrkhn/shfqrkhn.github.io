"""Hub extras built into the home page: holiday calendar files (Holiday Hopper), reminder files with an alarm
(Alarm Albatross), easier reading (Legible Llama), action links, the big screen (Wall Walrus) and ready-made
starters (Taster Tray). The script is sources/engine/ENGN-Hub-Extras.js. Holiday dates come only from
builder/holidays.json, which records where and when each list was fetched."""
import html
import json
import os

from paths import V

OM = os.path.dirname(os.path.abspath(__file__))
E = html.escape


def holidays():
    with open(os.path.join(OM, "holidays.json"), encoding="utf-8") as fh:
        return json.load(fh)


def write_history(folder):
    """One small file per month of builder/onthisday.json, read by the big screen only when its box is ticked."""
    with open(os.path.join(OM, "onthisday.json"), encoding="utf-8") as fh:
        days = json.load(fh)["days"]
    os.makedirs(folder, exist_ok=True)
    for month in range(1, 13):
        part = {key[3:]: events for key, events in days.items() if int(key[:2]) == month}
        with open(os.path.join(folder, "%02d.json" % month), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(part, fh, ensure_ascii=False, separators=(",", ":"))


def script():
    """The calendar writer, the holiday lists and the extras, as one piece of the hub's pinned inline script."""
    def read(name):
        with open(os.path.join(V, "engine", name), encoding="utf-8") as fh:
            return fh.read().replace("\r\n", "\n")
    data = {c["id"]: {"name": c["name"], "source": c["source"], "days": c["days"]} for c in holidays()["calendars"]}
    text = "\n" + read("ENGN-Calendar.js") + "\nvar OMN_HOLIDAYS=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n" + read("ENGN-Hub-Extras.js")
    assert "</script" not in text.lower() and "<!--" not in text
    return text


def write_calendars(folder):
    """One .ics per holiday list. The same holidays.json gives the same bytes, so a rebuild changes nothing."""
    data = holidays()
    stamp = data["fetched"].replace("-", "") + "T000000Z"

    def text(value):
        return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")

    def fold(line):
        out, width = "", 0
        for ch in line:
            size = len(ch.encode("utf-8"))
            if width + size > 75:
                out, width = out + "\r\n ", 1
            out, width = out + ch, width + size
        return out

    os.makedirs(folder, exist_ok=True)
    for cal in data["calendars"]:
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Omnevum//Holiday Hopper//EN", "CALSCALE:GREGORIAN",
                 "X-WR-CALNAME:" + text(cal["name"])]
        for day, title in cal["days"]:
            start = day.replace("-", "")
            lines += ["BEGIN:VEVENT", "UID:omnevum-%s-%s" % (cal["id"], start), "DTSTAMP:" + stamp,
                      "DTSTART;VALUE=DATE:" + start, "SUMMARY:" + text(title),
                      "DESCRIPTION:" + text("Source: %s, %s (%s). Fetched %s." % (cal["source"], cal["url"], cal["licence"], data["fetched"])),
                      "TRANSP:TRANSPARENT", "END:VEVENT"]
        lines += ["END:VCALENDAR", ""]
        with open(os.path.join(folder, cal["id"] + ".ics"), "wb") as fh:
            fh.write("\r\n".join(fold(x) for x in lines).encode("utf-8"))


def settings_html(site_url):
    """The Settings blocks. Controls are filled and wired by the script."""
    data = holidays()
    host = site_url.split("://", 1)[1].rstrip("/")
    rows = "".join(
        '<li><span>%s <small>%s to %s. Source: <a href="%s" rel="noopener noreferrer">%s</a>, %s.</small></span>'
        '<span class="omn-acts"><a class="omn-btn" href="webcal://%s/library/calendars/%s.ics" aria-label="Subscribe to %s">Subscribe</a>'
        '<a class="omn-btn" href="./library/calendars/%s.ics" download="%s.ics" aria-label="Download %s">Download</a></span></li>'
        % (E(c["name"]), c["days"][0][0][:4], c["days"][-1][0][:4], E(c["url"]), E(c["source"]), E(c["licence"]),
           E(host), c["id"], E(c["name"]), c["id"], c["id"], E(c["name"]))
        for c in data["calendars"])
    regions = "".join('<option value="%s">%s</option>' % (c["id"], E(c["name"])) for c in data["calendars"])
    wall = "".join('<label class="omn-check"><input type="checkbox" data-wall="%s"> %s</label>' % (k, v) for k, v in
                   (("time", "Clock"), ("date", "Date"), ("facts", "Day facts"), ("history", "On this day (Wikipedia)"), ("quote", "Quote of the day")))
    return (
        '<section class="omn-pointer" id="omnActions"><h4>Action Antelope: links that start a task</h4>'
        '<p>A home page address ending in #do=find&amp;q=soup opens that search. A link saves and sends nothing. '
        '<a href="./llms.txt">List of links</a></p></section>\n'
        '<section class="omn-pointer" id="omnEasy"><h4>Legible Llama: easier reading</h4>'
        '<label class="omn-check"><input type="checkbox" id="easyOn"> Larger text and roomier lines on every page</label>'
        '<p id="easyNote" role="status"></p></section>\n'
        '<section class="omn-pointer" id="omnCalendars"><h4 id="calTitle" tabindex="-1">Holiday Hopper: holiday calendars</h4>'
        '<p>Subscribe in your calendar app, or download the file. Dates were fetched on ' + E(data["fetched"]) + ' and change only when this site is rebuilt. '
        'Check the source before relying on a date. Subscribed calendars often ignore alarms.</p><ul class="omn-rows">' + rows + '</ul></section>\n'
        '<section class="omn-pointer" id="omnRemind"><h4 id="remindTitleHead" tabindex="-1">Alarm Albatross: a reminder your calendar rings</h4>'
        '<p>Makes a calendar file with an alarm. Open it and add it to your calendar app, which can then ring while this site is closed. '
        'Nothing is sent or saved here. Whether it rings depends on that app and its notification settings, so try one first.</p>'
        '<form id="remindForm" class="omn-form" novalidate>'
        '<label>What <input id="remindWhat" maxlength="120" autocomplete="off"></label>'
        '<label>Date <input id="remindDate" type="date"></label>'
        '<label>Time <input id="remindAt" type="time"></label>'
        '<label>Ring <select id="remindBefore"><option value="0">at the time</option><option value="10">10 minutes before</option>'
        '<option value="60">1 hour before</option><option value="1440">1 day before</option></select></label>'
        '<label>Repeat <select id="remindRepeat"><option value="">once</option><option value="DAILY">daily</option><option value="WEEKLY">weekly</option>'
        '<option value="MONTHLY">monthly</option><option value="YEARLY">yearly</option></select></label>'
        '<button class="omn-btn" type="submit">Make reminder file</button></form><p id="remindNote" role="status"></p></section>\n'
        '<section class="omn-pointer" id="omnWall"><h4 id="wallTitle" tabindex="-1">Wall Walrus: big screen</h4>'
        '<p>A split-flap board for a wall screen. Only what you switch on is shown, because a wall is public.</p>'
        '<div class="omn-form">' + wall + '<label>Next holiday <select id="wallHoliday"><option value="">off</option>' + regions + '</select></label>'
        '<button class="omn-btn" type="button" id="wallOpen">Open big screen</button></div></section>\n'
    )


TRAY_HTML = (
    '<details class="sec arch" data-s="tray" id="omnTray"><summary><span class="sic" style="--h:200">@@ICON@@</span>'
    '<h2>Taster Tray: ready to try</h2>@@CHEV@@</summary><p>Ready-made starters. Change the words, then show, print or download. Nothing is saved.</p>'
    '<ul class="omn-rows" id="trayRows"></ul></details>'
)

DIALOGS = (
    '<dialog class="omn-wall" id="wallDlg" aria-label="Big screen"><div id="wallBoard"></div>'
    '<button class="omn-btn" type="button" id="wallClose">Close big screen</button></dialog>\n'
    '<dialog class="omn-tray" id="trayDlg" aria-labelledby="trayName"><h2 id="trayName"></h2><p id="trayHint"></p>'
    '<label>Text <textarea id="trayText" rows="8" spellcheck="true"></textarea></label>'
    '<div id="trayOut" tabindex="0" aria-live="polite"></div>'
    '<div class="omn-form"><button class="omn-btn" type="button" id="trayPrev">Previous slide</button>'
    '<button class="omn-btn" type="button" id="trayNext">Next slide</button>'
    '<button class="omn-btn" type="button" id="trayPrint">Print</button>'
    '<button class="omn-btn" type="button" id="traySave">Download text</button>'
    '<button class="omn-btn" type="button" id="trayClose">Close</button></div></dialog>\n'
)

# The easier-reading rules for the generated group and Library pages; app pages get theirs from personalize.js.
EASY_CSS = (
    "\nhtml[data-easy]{font-size:118.75%!important}"
    "\nhtml[data-easy] body{line-height:1.7!important;letter-spacing:.02em;word-spacing:.08em;overflow-wrap:break-word;"
    "font-family:'Atkinson Hyperlegible Next','Atkinson Hyperlegible',Verdana,Tahoma,sans-serif!important}\n"
)

CSS = EASY_CSS + """
.omn-btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;padding:6px 12px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit;font-size:.9rem;text-decoration:none;cursor:pointer}
.omn-rows{list-style:none;margin:0;padding:0}.omn-rows li{display:flex;flex-wrap:wrap;gap:8px;align-items:center;min-height:44px;margin:0 0 var(--s2)}
.omn-rows li>span{flex:1 1 14rem;min-width:0;overflow-wrap:anywhere}.omn-rows small{display:block;color:var(--mut)}
.omn-form{display:flex;flex-wrap:wrap;gap:var(--s2);align-items:end}.omn-form label{display:flex;flex-direction:column;gap:2px;min-width:0;max-width:100%}
.omn-form input:not([type=checkbox]),.omn-form select,.omn-tray textarea{min-height:44px;max-width:100%;box-sizing:border-box;padding:6px 10px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--fg);font:inherit}
.omn-check,.omn-form label.omn-check{display:inline-flex;flex-direction:row;align-items:center;gap:8px;min-height:44px}.omn-check input{width:22px;height:22px}
.omn-wall,.omn-tray{box-sizing:border-box;border:1px solid var(--line);border-radius:var(--r);background:var(--bg);color:var(--fg);padding:var(--s4)}
.omn-wall{width:100vw;height:100vh;height:100dvh;max-width:100vw;max-height:100dvh;overflow:auto;text-align:center}
.omn-wall[open]{display:flex;flex-direction:column;justify-content:safe center;align-items:center;gap:var(--s4)}
.flap-row{display:flex;flex-wrap:wrap;justify-content:center;gap:.25rem .7rem;font-size:clamp(1rem,3.5vw,2.6rem);margin:0 0 .6rem}
.flap-row.flap-long{font-size:clamp(.85rem,2vw,1.5rem)}
.flap-word{display:inline-flex;flex-wrap:wrap;justify-content:center;gap:2px;max-width:100%}
.flap{display:inline-block;min-width:.95em;padding:.15em .05em;border-radius:3px;background:var(--fg);color:var(--bg);font-family:ui-monospace,Consolas,monospace;text-align:center;box-shadow:inset 0 -.04em 0 color-mix(in srgb,var(--bg) 35%,transparent)}
@media (prefers-reduced-motion:no-preference){.flap{animation:omn-flap .35s ease-in both;animation-delay:calc(var(--n)*18ms)}@keyframes omn-flap{from{transform:rotateX(90deg)}to{transform:rotateX(0)}}}
.omn-tray{width:min(94vw,44rem);max-height:92dvh;overflow:auto}.omn-tray label{display:flex;flex-direction:column;gap:2px}.omn-tray textarea{width:100%}
#trayOut{margin:var(--s2) 0;padding:var(--s3);border:1px solid var(--line);border-radius:var(--r);overflow-wrap:anywhere;white-space:pre-wrap}
#trayOut.slide{font-size:clamp(1.2rem,4vw,2.2rem);min-height:8em}#trayOut ol{margin:0;padding-left:1.4em;white-space:normal}
#trayPrintSheet{display:none}
@media print{html[data-tray-print] body>*{display:none!important}html[data-tray-print] body>#trayPrintSheet{display:block!important;white-space:pre-wrap;color:#000;background:#fff}}
"""


def llms_lines(site_url):
    """What an assistant may link to. These links only open a view or fill a form; the person still presses the button."""
    lines = ["## Action links", "",
             "Each link opens a view or fills in a form on the home page. It saves, sends and downloads nothing by itself. Words go after # and are URL-encoded; that part is not sent to the server.", "",
             "- `/#do=find&q=WORDS`: search the pages and the Library.",
             "- `/#do=remind&title=TEXT&date=YYYY-MM-DD&time=HH:MM&before=MINUTES&repeat=DAILY|WEEKLY|MONTHLY|YEARLY`: fill in a reminder; before is 0, 10, 60 or 1440. The person then makes the calendar file.",
             "- `/#do=calendars`: the holiday calendars.",
             "- `/#do=easy`: the easier-reading setting.",
             "- `/#do=wall`: the big-screen settings.",
             "- `/#do=try`: the ready-made starters.", "",
             "## Holiday calendars", ""]
    for c in holidays()["calendars"]:
        lines.append("- [%s](/library/calendars/%s.ics): iCalendar file, %s to %s, from %s (%s)." % (
            c["name"], c["id"], c["days"][0][0][:4], c["days"][-1][0][:4], c["source"], c["url"]))
    return lines + [""]
