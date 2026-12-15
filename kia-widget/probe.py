#!/usr/bin/env python3
"""Discovery run 2: roster-move pages (compact dumps)."""
import os, re, sys, requests
BASE = "https://www.koreabaseball.com"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15", "Referer": BASE + "/", "Accept-Language": "ko-KR,ko;q=0.9"})

def compact(t):
    t = re.sub(r'value="/wE[^"]*"', 'value="<VS>"', t)
    i = t.find('id="mainForm"')
    t = t[i:] if i >= 0 else t
    t = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
    return re.sub(r"\s+", " ", t)

for name, path in (("register", "/Player/Register.aspx"), ("trade", "/Player/Trade.aspx"), ("registerall_main", "/Player/RegisterAll.aspx")):
    try:
        r = S.get(BASE + path, timeout=30)
        txt = "STATUS %s\n%s" % (r.status_code, compact(r.text))
        t = re.search(r"<title>(.*?)</title>", r.text, re.S)
        txt = "TITLE %s\n%s" % (t.group(1).strip() if t else "", txt)
    except Exception as e:
        txt = "ERROR %r" % e
    with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8") as f:
        f.write(txt[:40000])
