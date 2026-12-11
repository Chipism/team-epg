#!/usr/bin/env python3
"""Builds team-games.xml: an XMLTV guide with one channel per team that only
lists real games, with 'No game' filler in between. Sources: ESPN (Hawks), MLB StatsAPI (Braves)."""
import json, urllib.request, datetime as dt
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
def get(u): return json.load(urllib.request.urlopen(u, timeout=30))
def hawks():
    d = get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/atl/schedule")
    out = []
    for e in d["events"]:
        s = dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00"))
        c = e["competitions"][0]
        bs = c.get("broadcasts", [])
        tv = sorted({b.get("media", {}).get("shortName") for b in bs if b.get("media", {}).get("shortName")})
        nat = sorted({b.get("media", {}).get("shortName") for b in bs if (b.get("market") or {}).get("type") == "National" and (b.get("type") or {}).get("shortName") != "Radio"})
        out.append((s, s + dt.timedelta(hours=2, minutes=30), e["name"].replace("Atlanta Hawks", "Hawks"), tv, nat))
    return out
def braves():
    now = dt.date.today(); out = []
    for season in {now.year, now.year + 1}:
        d = get(f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=144&season={season}&gameType=S,R,F,D,L,W&hydrate=broadcasts")
        for day in d.get("dates", []):
            for g in day["games"]:
                s = dt.datetime.fromisoformat(g["gameDate"].replace("Z", "+00:00"))
                a = g["teams"]["away"]["team"]["name"]; h = g["teams"]["home"]["team"]["name"]
                bs = [b for b in g.get("broadcasts", []) if b.get("type") == "TV"]
                tv = sorted({b["name"] for b in bs})
                nat = sorted({b["name"] for b in bs if b.get("isNational")})
                out.append((s, s + dt.timedelta(hours=3), f"{a} at {h}".replace("Atlanta Braves", "Braves"), tv, nat))
    return out
def fmt(t): return t.astimezone(UTC).strftime("%Y%m%d%H%M%S +0000")
def programmes(cid, games, filler):
    now = dt.datetime.now(UTC) - dt.timedelta(days=1); end = now + dt.timedelta(days=21)
    games = sorted(g for g in games if g[1] > now and g[0] < end); out = []; cur = now
    def fill(a, b):
        while a < b:  # split filler at local midnight so the guide reads cleanly
            nxt = (a.astimezone(ET) + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            nxt = min(nxt.astimezone(UTC), b)
            out.append(f'<programme start="{fmt(a)}" stop="{fmt(nxt)}" channel="{cid}"><title>{filler}</title></programme>')
            a = nxt
    for s, e, title, tv, nat in games:
        s = max(s, cur); fill(cur, s)
        desc = f"On TV: {', '.join(tv)}" if tv else "Game"
        # NBA TV / MLB Network national games usually still air locally; others are national exclusives
        excl = [n for n in nat if n not in ("NBA TV", "MLB Network", "MLBN")]
        if excl:
            title += f" [NATIONAL: {', '.join(excl)} - likely blacked out locally]"
            desc = f"National exclusive on {', '.join(excl)}; the local team channel usually won't carry it. " + desc
        elif nat:
            title += f" ({', '.join(nat)} national)"
        out.append(f'<programme start="{fmt(s)}" stop="{fmt(e)}" channel="{cid}"><title>{escape(title)}</title><desc>{escape(desc)}</desc><category>Sports</category></programme>')
        cur = e
    fill(cur, end); return out
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="team-epg">',
 '<channel id="hawks.games"><display-name>Atlanta Hawks</display-name></channel>',
 '<channel id="braves.games"><display-name>Atlanta Braves</display-name></channel>']
xml += programmes("hawks.games", hawks(), "No Hawks game")
xml += programmes("braves.games", braves(), "No Braves game")
xml.append("</tv>")
open("team-games.xml", "w").write("\n".join(xml) + "\n")
print("ok")
