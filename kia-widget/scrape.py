#!/usr/bin/env python3
"""Collect KIA Tigers data from koreabaseball.com into data.json for the iPhone widget.

Usage: scrape.py <data.json path> [--selftest]
Every part (standings / next game / lineup / roster moves) fails on its own; a failed part
keeps the previous value (standings, next game) or is marked unconfirmed (lineup, moves).
"""
import json, re, sys, os, datetime as dt
from zoneinfo import ZoneInfo
import requests

BASE = "https://www.koreabaseball.com"
KST = ZoneInfo("Asia/Seoul")
TEAM_ID, TEAM_NM = "HT", "KIA"
SR = "0,1,3,4,5,7,8,9"
REG = BASE + "/Player/Register.aspx"
PFX = "ctl00$ctl00$ctl00$cphContents$cphContents$cphContents$"
POS = {"좌익수": "좌", "중견수": "중", "우익수": "우", "1루수": "1루", "2루수": "2루", "3루수": "3루", "유격수": "유", "포수": "포", "지명타자": "지", "투수": "투"}
LOG = []

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
                  "Referer": BASE + "/", "Accept-Language": "ko-KR,ko;q=0.9"})


def log(msg):
    LOG.append(str(msg)[:200])
    print(msg, flush=True)


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def standings():
    h = S.get(BASE + "/Record/TeamRank/TeamRankDaily.aspx", timeout=30).text
    m = re.search(r'<table[^>]*class="tData"[^>]*>.*?</table>', h, re.S)
    if not m:
        raise RuntimeError("standings table missing")
    for tr in re.findall(r"<tr>(.*?)</tr>", m.group(0), re.S):
        c = [clean(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) >= 7 and c[1] == TEAM_NM:
            return {"rank": int(c[0]), "played": int(c[2]), "w": int(c[3]), "l": int(c[4]), "d": int(c[5]), "pct": c[6]}
    raise RuntimeError("KIA row missing")


def games_on(d):
    r = S.post(BASE + "/ws/Main.asmx/GetKboGameList", data={"leId": "1", "srId": SR, "date": d.strftime("%Y%m%d")}, timeout=30)
    r.raise_for_status()
    return r.json().get("game") or []


def next_game(today):
    for k in range(0, 15):
        d = today + dt.timedelta(days=k)
        for g in games_on(d):
            if TEAM_ID not in (g.get("AWAY_ID"), g.get("HOME_ID")):
                continue
            cancel = str(g.get("CANCEL_SC_ID", "0")) not in ("0", "")
            if str(g.get("GAME_STATE_SC")) == "3" and not cancel:
                continue  # already played
            home = g.get("HOME_ID") == TEAM_ID
            kia_sp = g.get("B_PIT_P_NM") if home else g.get("T_PIT_P_NM")
            opp_sp = g.get("T_PIT_P_NM") if home else g.get("B_PIT_P_NM")
            return {"date": d.strftime("%Y-%m-%d"), "time": g.get("G_TM") or "", "opp": (g.get("AWAY_NM") if home else g.get("HOME_NM")) or "",
                    "home": "홈" if home else "원정", "venue": g.get("S_NM") or "", "kia": clean(kia_sp), "oppsp": clean(opp_sp),
                    "state": clean(g.get("CANCEL_SC_NM")) if cancel else "", "_gid": g.get("G_ID"), "_sr": g.get("SR_ID", 0), "_season": g.get("SEASON_ID")}
    return None


def lineup(gid, sr, season):
    r = S.post(BASE + "/ws/Schedule.asmx/GetLineUpAnalysis", data={"leId": "1", "srId": str(sr), "seasonId": str(season), "gameId": gid}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not (data and data[0] and data[0][0].get("LINEUP_CK") is True):
        return []
    infos, tables = [], []
    for part in data[1:]:
        for x in part:
            if isinstance(x, dict) and "T_ID" in x:
                infos.append(x["T_ID"])
            elif isinstance(x, str):
                try:
                    o = json.loads(x)
                except ValueError:
                    continue
                if isinstance(o, dict) and "rows" in o:
                    tables.append([[c.get("Text", "") for c in row["row"]] for row in o["rows"]])
    if TEAM_ID not in infos or len(tables) < len(infos):
        raise RuntimeError("lineup shape unexpected infos=%s tables=%s" % (infos, len(tables)))
    rows = tables[infos.index(TEAM_ID)]
    out = []
    for c in rows:
        if len(c) >= 3 and c[0].strip().isdigit():
            out.append({"o": int(c[0]), "name": c[2].strip(), "pos": POS.get(c[1].strip(), c[1].strip()[:2])})
    return out if len(out) >= 9 else []


def moves(d):
    r = S.get(REG, timeout=30)
    form = {}
    for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', r.text):
        n = re.search(r'name="([^"]*)"', m.group(0)); v = re.search(r'value="([^"]*)"', m.group(0))
        if n:
            form[n.group(1)] = v.group(1) if v else ""
    form[PFX + "hfSearchTeam"] = TEAM_ID
    form[PFX + "hfSearchDate"] = d.strftime("%Y%m%d")
    form["__EVENTTARGET"] = PFX + "btnCalendarSelect"
    form["__EVENTARGUMENT"] = ""
    h = S.post(REG, data=form, timeout=30).text
    i = h.find("등/말소 현황")
    if i < 0 or ("hfSearchDate" in h and d.strftime("%Y%m%d") not in h):
        raise RuntimeError("moves section missing")
    seg = h[i:i + 12000]
    tabs = re.findall(r"<table.*?</table>", seg, re.S)
    if len(tabs) < 2:
        raise RuntimeError("moves tables missing")
    out = []
    for kind, tb in (("in", tabs[0]), ("out", tabs[1])):
        for tr in re.findall(r"<tr>(.*?)</tr>", tb, re.S):
            c = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
            if len(c) >= 2 and clean(c[0]).isdigit():
                out.append({"t": kind, "name": clean(c[1])})
    return out[:6]


def main():
    path = sys.argv[1]
    now = dt.datetime.now(KST)
    today = now.date()
    try:
        prev = json.load(open(path, encoding="utf-8"))
    except Exception:
        prev = {}
    res = dict(prev)

    try:
        st = standings()
        res.update(st)
        res["season"] = str(now.year - (1 if now.month <= 2 and st["played"] >= 100 else 0))
        res["over"] = st["played"] >= 144
    except Exception as e:
        log("standings failed: %r" % e)

    nxt = None
    try:
        nxt = next_game(today)
        res["next"] = {k: v for k, v in nxt.items() if not k.startswith("_")} if nxt else {"date": "", "time": "", "opp": "", "home": "", "venue": "", "kia": "", "oppsp": "", "state": ""}
    except Exception as e:
        log("next game failed: %r" % e)

    res["lineupOk"], res["lineup"] = False, []
    if nxt and nxt["date"] == today.strftime("%Y-%m-%d") and not nxt["state"]:
        try:
            lu = lineup(nxt["_gid"], nxt["_sr"], nxt["_season"])
            if lu:
                res["lineupOk"], res["lineup"] = True, lu
        except Exception as e:
            log("lineup failed: %r" % e)

    res["movesOk"], res["moves"] = False, []
    try:
        res["moves"] = moves(today)
        res["movesOk"] = True
        res["movesDate"] = today.strftime("%Y-%m-%d")
    except Exception as e:
        log("moves failed: %r" % e)

    # keep `at` fresh at least every 12 h, otherwise only write when content changed
    core = lambda o: json.dumps({k: v for k, v in o.items() if k not in ("at", "log")}, sort_keys=True, ensure_ascii=False)
    old_at = prev.get("at")
    fresh = True
    try:
        fresh = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(old_at.replace("Z", "+00:00"))) > dt.timedelta(hours=12)
    except Exception:
        pass
    res["log"] = LOG[-6:]
    if core(res) != core(prev) or fresh or res.get("log") != prev.get("log"):
        res["at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("data.json written")
    else:
        print("no change")

    if "--selftest" in sys.argv:
        t = {}
        try:
            t["lineup_20261017"] = lineup("20261017LGHT0", 3, 2026)
        except Exception as e:
            t["lineup_err"] = repr(e)
        for d in ("20260917", "20260916", "20260921"):
            try:
                t["moves_" + d] = moves(dt.datetime.strptime(d, "%Y%m%d").date())
            except Exception as e:
                t["moves_err_" + d] = repr(e)
        try:
            t["games_20261017_first"] = [g["G_ID"] for g in games_on(dt.date(2026, 10, 17))]
        except Exception as e:
            t["games_err"] = repr(e)
        json.dump(t, open(os.path.join(os.path.dirname(path), "selftest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
