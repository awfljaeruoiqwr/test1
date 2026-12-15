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
    out = []
    out.append("DATE " + str(re.findall(r'lblGameDate[^>]*>([^<]*)', h)) + " TEAM " + str(re.findall(r'hfSearchTeam"[^>]*value="([^"]*)"', h)))
    for m in re.finditer(r"<h4[^>]*>(.*?)</h4>\s*(<table.*?</table>)?", h, re.S):
        out.append("H4 " + re.sub(r"\s+", " ", m.group(1)))
        tb = m.group(2) or ""
        out.append("  TH " + " | ".join(re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", tb, re.S)))
        for tr in re.findall(r"<tr>(.*?)</tr>", tb, re.S)[1:60]:
            out.append("  TR " + " | ".join(re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)))
    return "\n".join(out)

def fetch(team, date):
    r = S.get(URL, timeout=30)
    d = hidden(r.text)
    d[P + "hfSearchTeam"] = team
    d[P + "hfSearchDate"] = date
    d["__EVENTTARGET"] = P + "btnCalendarSelect"
    d["__EVENTARGUMENT"] = ""
    r2 = S.post(URL, data=d, timeout=30)
    return "STATUS %s\n%s" % (r2.status_code, summarize(r2.text))

for date in ("", "20261012", "20260920", "20260921"):
    try:
        txt = fetch("HT", date or "20261215")
    except Exception as e:
        txt = "ERROR %r" % e
    with open(os.path.join(OUT, "ht_%s.txt" % (date or "default")), "w", encoding="utf-8") as f:
        f.write(txt[:40000])
