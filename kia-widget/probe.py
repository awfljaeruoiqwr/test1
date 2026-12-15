#!/usr/bin/env python3
"""Discovery run 3: team roster page postback for KIA."""
import os, re, sys, requests
BASE = "https://www.koreabaseball.com"
URL = BASE + "/Player/Register.aspx"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15", "Referer": URL, "Accept-Language": "ko-KR,ko;q=0.9"})

def w(name, txt):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(txt[:40000])

r = S.get(URL, timeout=30)
html = r.text
scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
js = [s for s in scripts if "fnSearchChange" in s or "hfSearchTeam" in s or "doPostBack" in s]
w("register_js.txt", "\n=====\n".join(js))
inputs = re.findall(r"<input[^>]*>", html)
w("register_inputs.txt", "\n".join(re.sub(r'value="/wE[^"]*"', 'value="<VS>"', i) for i in inputs))

def hidden(h):
    d = {}
    for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', h):
        n = re.search(r'name="([^"]*)"', m.group(0)); v = re.search(r'value="([^"]*)"', m.group(0))
        if n:
            d[n.group(1)] = v.group(1) if v else ""
    return d

def compact(h):
    h = re.sub(r'value="/wE[^"]*"', 'value="<VS>"', h)
    i = h.find('class="date-select"')
    h = h[i:] if i >= 0 else h
    h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    return re.sub(r"\s+", " ", h)

# guess: team change posts hidden field named like hfSearchTeam
d = hidden(html)
w("register_hidden_names.txt", "\n".join(d.keys()))
for key in [k for k in d if "Team" in k or "team" in k or "hf" in k.lower()]:
    pass
cands = [k for k in d if "Team" in k or "hfSearch" in k]
d2 = dict(d)
for k in cands:
    d2[k] = "HT"
d2["__EVENTTARGET"] = ""
r2 = S.post(URL, data=d2, timeout=30)
w("register_ht_try1.txt", "STATUS %s cands=%s\n%s" % (r2.status_code, cands, compact(r2.text)))
