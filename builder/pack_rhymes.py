"""Rebuild the Word Wombat rhyme data embedded in ClueCaboodle (run by hand, not by the build).

python -I -B pack_rhymes.py <folder holding cmudict.dict and scowl/package/> 60 <out file>
Sources: cmusphinx/cmudict 74790861f652b15e4ac49015a90074ad62a27690; npm wordlist-english 1.2.1."""
import sys, json, gzip, base64, re, collections
d, top = sys.argv[1], int(sys.argv[2])
words = set()
for lv in (10, 20, 35, 40, 50, 55, 60, 70):
    if lv > top: break
    for v in ("english", "american", "british"):
        words.update(json.load(open(f"{d}/scowl/package/{v}-words-{lv}.json", encoding="utf-8")))
import codecs
bad = {codecs.decode(x,"rot13") for x in "avttre avttref avttn avttnf snttbg snttbgf snt sntf xvxr xvxrf fcvp fcvpf puvax puvaxf jrgonpx jrgonpxf tbbx tbbxf pbba pbbaf qnexl qnexvrf ergneq ergneqf ergneqrq genaal genaavrf qlxr qlxrf cnxv cnxvf".split()}
print("removed", len(words & bad))
words -= bad
pron = collections.defaultdict(list)
for line in open(f"{d}/cmudict.dict", encoding="utf-8"):
    parts = line.split("#")[0].split()
    w = re.sub(r"\(\d+\)$", "", parts[0])
    if w in words and re.fullmatch(r"[a-z]+(?:'[a-z]+)*", w):
        ph = parts[1:]
        if w.endswith("'s") or not any(p[-1].isdigit() for p in ph): continue
        i = max((k for k, p in enumerate(ph) if p[-1] in "12"), default=None)
        if i is None:
            i = max(k for k, p in enumerate(ph) if p[-1] == "0")
        key = " ".join(re.sub(r"\d", "", p) for p in ph[i:])
        syl = min(9, sum(p[-1].isdigit() for p in ph))
        if (key, syl) not in pron[w]: pron[w].append((key, syl))
keys = {}
groups = collections.defaultdict(list)
for w, ps in pron.items():
    for key, syl in ps: groups[(key)].append((w, syl))
lines = []
for key in sorted(groups):
    prev = ""; out = []
    for w, syl in sorted(groups[key]):
        n = 0
        while n < min(len(prev), len(w), 35) and prev[n] == w[n]: n += 1
        out.append("%d%s%s" % (syl, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij"[n], w[n:]))
        prev = w
    lines.append(key + ":" + "".join(out))
text = "\n".join(lines)
b = base64.b64encode(gzip.compress(text.encode(), 9, mtime=0)).decode()
print(len(words), "words", len(pron), "packed", len(groups), "keys", len(text), "raw", len(b), "b64")
if len(sys.argv) > 3:
    open(sys.argv[3], "w", newline="").write(b)
