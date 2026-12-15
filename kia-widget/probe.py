#!/usr/bin/env python3
"""Discovery run: dump raw KBO responses so the parsers can be written against real data."""
import json, os, sys, requests
BASE = "https://www.koreabaseball.com"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15", "Referer": BASE + "/", "Accept-Language": "ko-KR,ko;q=0.9"})

def save(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(text[:60000])

def get(name, url):
    try:
        r = S.get(url, timeout=30)
        save(name, "STATUS %s\n%s" % (r.status_code, r.text))
        return r
    except Exception as e:
        save(name, "ERROR %r" % e)

def post(name, url, data):
    try:
        r = S.post(url, data=data, timeout=30)
        save(name, "STATUS %s\n%s" % (r.status_code, r.text))
        return r
    except Exception as e:
        save(name, "ERROR %r" % e)

get("standings.html", BASE + "/Record/TeamRank/TeamRankDaily.aspx")
get("register.html", BASE + "/Player/RegisterAll.aspx")
get("schedule.html", BASE + "/Schedule/Schedule.aspx")
for d in ("20261017", "20260920", "20261215"):
    r = post("games_%s.json" % d, BASE + "/ws/Main.asmx/GetKboGameList", {"leId": "1", "srId": "0,1,3,4,5,7,8,9", "date": d})
    if d == "20261017" and r is not None:
        try:
            txt = r.text
            data = json.loads(txt)
            games = data.get("game") if isinstance(data, dict) else None
            if games is None and isinstance(data, dict) and "d" in data:
                games = json.loads(data["d"]).get("game")
            for g in games or []:
                gid = g.get("G_ID")
                if gid:
                    post("lineup_%s.json" % gid, BASE + "/ws/Schedule.asmx/GetLineUpAnalysis", {"leId": "1", "srId": str(g.get("SR_ID", "0")), "seasonId": str(g.get("SEASON_ID", "2026")), "gameId": gid})
        except Exception as e:
            save("games_parse_error.txt", repr(e))
