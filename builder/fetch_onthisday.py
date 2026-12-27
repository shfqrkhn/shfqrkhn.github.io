"""Make builder/onthisday.json, the "on this day" lines for the big screen (Wall Walrus), from Wikipedia's curated anniversaries.
  python builder/fetch_onthisday.py                download the 366 days and write the file
  python builder/fetch_onthisday.py <folder>       use files already saved as MM-DD.json instead of downloading
The text is Wikipedia's, CC BY-SA 4.0. It is adapted here: "(pictured)" notes are removed, entries over 150 characters or with
a grim word are left out, and at most three a day are kept. The grim filter is a word list, so it can miss a sad event."""
import datetime, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/%02d/%02d"
GRIM = re.compile(r"(?i)\b(massacres?d?|kill\w*|murder\w*|assassinat\w*|bomb\w*|attack\w*|shooting|shot|execut\w*|hang(ed|ing)|beheaded|"
                  r"stabbed|died|dies|dead|deaths?|war|wars|warfare|battle\w*|invad\w*|invasion|troops|genocide|holocaust|deport\w*|"
                  r"slaughter\w*|lynch\w*|terror\w*|hijack\w*|riots?|suicide|fatal\w*|drown\w*|crash\w*|sank|sinking|explo\w*|"
                  r"disaster|earthquake|tsunami|hurricane|cyclone|flood\w*|famine|epidemic|plague|erupt\w*|collaps\w*|raped?|abus\w*|"
                  r"slave\w*|victims?|wounded|injur\w*|arrest\w*|convicted|prison\w*|"
                  r"assault\w*|insurgen\w*|uprising|rebellion|revolt|coups?|crack(ed|s)? down|crackdown|massac\w*|military|army|militants?|"
                  r"protest\w*|crisis|oil spill|disease|aids|virus|pandemic|cemetery|occupation|persecut\w*|expel\w*|annex\w*)\b")


# The privacy gate reads a maker followed by a person's name as a credit line, so such entries are left out.
BYLINE = re.compile(r"(?i)\b(designed|created|written|built|made|edited|compiled|photographed|developed) by\b")


def clean(words):
    words = re.sub(r"\s*\([^()]*\bpictured\b[^()]*\)", "", words)
    return re.sub(r"\s+([,.;:])", r"\1", " ".join(words.split()))


def pick(events):
    """Up to three short, calm entries of one day, oldest first."""
    ok = []
    for event in events:
        year, words = event.get("year"), clean(event.get("text", ""))
        if isinstance(year, int) and year > 0 and words and len(words) <= 150 and not GRIM.search(words) and not BYLINE.search(words):
            ok.append([year, words])
    return sorted(sorted(ok, key=lambda e: len(e[1]))[:3])


def read(folder, day):
    if folder:
        with open(os.path.join(folder, day.strftime("%m-%d") + ".json"), encoding="utf-8") as fh:
            return json.load(fh)
    request = urllib.request.Request(URL % (day.month, day.day), headers={"User-Agent": "static-site-data-build/1.0"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def main(folder):
    days, day = {}, datetime.date(2024, 1, 1)  # a leap year, so 29 February is in
    while day.year == 2024:
        events = pick(read(folder, day).get("selected", []))
        if not events:
            sys.exit("no calm entry for " + day.strftime("%m-%d"))
        days[day.strftime("%m-%d")] = events
        day += datetime.timedelta(days=1)
    out = {"source": "Wikipedia selected anniversaries, CC BY-SA 4.0, adapted", "fetched": datetime.date.today().isoformat(), "days": days}
    with open(os.path.join(HERE, "onthisday.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(len(days), "days,", sum(map(len, days.values())), "entries")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
