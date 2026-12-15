#!/usr/bin/env python3
"""Discovery run 4: KIA roster by date via postback."""
import os, re, sys, requests
BASE = "https://www.koreabaseball.com"
URL = BASE + "/Player/Register.aspx"
P = "ctl00$ctl00$ctl00$cphContents$cphContents$cphContents$"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15", "Referer": URL, "Accept-Language": "ko-KR,ko;q=0.9"})

def hidden(h):
    d = {}
    for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', h):
        n = re.search(r'name="([^"]*)"', m.group(0)); v = re.search(r'value="([^"]*)"', m.group(0))
        if n:
            d[n.group(1)] = v.group(1) if v else ""
    return d

def summarize(h):
    h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    i = h.find("등/말소 현황")
    seg = h[i - 60:i + 6000] if i >= 0 else "NOT FOUND"
    return re.sub(r"\s+", " ", seg)

def fetch(team, date):
    r = S.get(URL, timeout=30)
    d = hidden(r.text)
    d[P + "hfSearchTeam"] = team
    d[P + "hfSearchDate"] = date
    d["__EVENTTARGET"] = P + "btnCalendarSelect"
    d["__EVENTARGUMENT"] = ""
    r2 = S.post(URL, data=d, timeout=30)
    return "STATUS %s\n%s" % (r2.status_code, summarize(r2.text))

for date in ("20260921", "20260920", "20260919", "20260918", "20260917", "20260916", "20260915", "20260914", "20260913", "20260912", "20260911", "20260910", "20261001", "20261005", "20260901", "20260825"):
    try:
        txt = fetch("HT", date)
    except Exception as e:
        txt = "ERROR %r" % e
    with open(os.path.join(OUT, "mv_%s.txt" % date), "w", encoding="utf-8") as f:
        f.write(txt[:9000])
