#!/usr/bin/env python3
"""Builds sports-cable.xml(.gz): an XMLTV guide for national cable sports channels
(plus the Atlanta regional feeds that carry the Hawks/Braves), from Gracenote's
public tvlistings grid, DirecTV Atlanta lineup USA-DITV524-X. Python 3 stdlib only.

Usage: python sports_cable.py [outdir]
"""
import gzip, json, sys, time, urllib.parse, urllib.request
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import escape

ZIP = "30328"
LINEUP = "USA-DITV524-X"
HEADEND = "DITV524"
DAYS = 5
CHUNK_H = 6
BASE = "https://tvlistings.gracenote.com/api/grid"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
UTC = dt.timezone.utc

# output id -> (source callSign, display names). Order = order in the guide.
CHANNELS = [
    ("ESPN.us",        "ESPN",     ["ESPN"]),
    ("ESPN2.us",       "ESPN2",    ["ESPN2"]),
    ("ESPNU.us",       "ESPNU",    ["ESPNU"]),
    ("ESPNews.us",     "ESPNEWS",  ["ESPNews"]),
    ("SECNetwork.us",  "SEC",      ["SEC Network"]),
    ("ACCNetwork.us",  "ACC",      ["ACC Network"]),
    ("FS1.us",         "FS1",      ["FS1", "Fox Sports 1"]),
    ("FS2.us",         "FS2",      ["FS2", "Fox Sports 2"]),
    ("NFLNetwork.us",  "NFLNET",   ["NFL Network"]),
    ("NFLRedZone.us",  "NFLRZ",    ["NFL RedZone"]),
    ("NBATV.us",       "NBATV",    ["NBA TV"]),
    ("MLBNetwork.us",  "MLBN",     ["MLB Network"]),
    ("GolfChannel.us", "GOLF",     ["Golf Channel"]),
    ("TennisChannel.us","TENNIS",  ["Tennis Channel"]),
    ("CBSSportsNetwork.us", "CBSSN", ["CBS Sports Network"]),
    ("BigTenNetwork.us","BIGTEN",  ["Big Ten Network", "BTN"]),
    ("NBCSN.us",       "NBCSN",    ["NBC Sports Network", "NBCSN"]),
    ("TNT.us",         "TNT",      ["TNT"]),
    ("TBS.us",         "TBS",      ["TBS"]),
    ("truTV.us",       "TRUTV",    ["truTV"]),
    ("USANetwork.us",  "USA",      ["USA Network", "USA"]),
    ("FanDuelSportsNetworkSouth.us", "FDSOGA1",
        ["FanDuel Sports Network South", "FanDuel Sports South", "FDSN South", "Bally Sports South"]),
    ("FanDuelSportsNetworkSoutheast.us", "FDSE",
        ["FanDuel Sports Network Southeast", "FanDuel Sports Southeast", "FDSN Southeast", "Bally Sports Southeast"]),
    ("BravesVision.us", "ATLB",    ["BravesVision", "Atlanta Braves", "Braves TV"]),
]

def fetch(t, tries=4):
    q = urllib.parse.urlencode([
        ("lineupId", LINEUP), ("timespan", str(CHUNK_H)), ("headendId", HEADEND), ("country", "USA"),
        ("timezone", ""), ("device", "X"), ("postalCode", ZIP), ("isOverride", "true"), ("time", str(t)),
        ("pref", "16,128"), ("userId", "-"), ("aid", "chi"), ("languagecode", "en-us")])
    for i in range(tries):
        try:
            req = urllib.request.Request(f"{BASE}?{q}", headers={"User-Agent": UA})
            return json.load(urllib.request.urlopen(req, timeout=45))["channels"]
        except Exception as e:
            err = e; time.sleep(2 * (i + 1))
    print(f"chunk {t} failed: {err}", file=sys.stderr)
    return None

def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC).strftime("%Y%m%d%H%M%S +0000")

def build(outdir="."):
    start = int(time.time()) // 3600 * 3600
    times = [start + h * 3600 for h in range(0, DAYS * 24, CHUNK_H)]
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(fetch, times))
    ok = [r for r in results if r is not None]
    if len(ok) < len(times) * 0.9:
        sys.exit(f"too many failed chunks: {len(ok)}/{len(times)}")
    chans, progs = {}, {}
    for r in ok:
        for c in r:
            chans.setdefault(c["callSign"], {k: v for k, v in c.items() if k != "events"})
            for e in c["events"]:
                progs.setdefault(c["callSign"], {})[e["startTime"]] = e
    missing = [src for _, src, _ in CHANNELS if src not in chans or not progs.get(src)]
    if missing:
        print("WARNING missing channels:", ", ".join(missing), file=sys.stderr)
    present = [(cid, src, nm) for cid, src, nm in CHANNELS if src in chans and progs.get(src)]
    if len(present) < 18:
        sys.exit(f"only {len(present)} sports channels found; not publishing")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<tv generator-info-name="team-epg sports-cable" generator-info-url="https://github.com/Chipism/team-epg">']
    for cid, src, nm in present:
        s = f'<channel id="{escape(cid)}">' + "".join(f"<display-name>{escape(n)}</display-name>" for n in nm)
        th = chans[src].get("thumbnail") or ""
        if th and "generic_sources" not in th:
            s += f'<icon src="{escape("https:" + th.split("?")[0] if th.startswith("//") else th)}"/>'
        out.append(s + "</channel>")
    n = 0
    for cid, src, nm in present:
        for st in sorted(progs[src]):
            e = progs[src][st]; p = e["program"]
            x = f'<programme start="{ts(st)}" stop="{ts(e["endTime"])}" channel="{escape(cid)}"><title lang="en">{escape(p["title"] or "")}</title>'
            if p.get("episodeTitle"): x += f'<sub-title lang="en">{escape(p["episodeTitle"])}</sub-title>'
            if p.get("shortDesc"): x += f'<desc lang="en">{escape(p["shortDesc"])}</desc>'
            for f in e.get("filter") or []:
                x += f'<category lang="en">{escape(f.replace("filter-", "").capitalize())}</category>'
            if p.get("releaseYear"): x += f'<date>{escape(str(p["releaseYear"]))}</date>'
            flags = e.get("flag") or []
            if "New" in flags: x += "<new/>"
            if "Live" in flags: x += "<live/>"
            if e.get("rating"): x += f'<rating system="MPAA"><value>{escape(e["rating"])}</value></rating>'
            out.append(x + "</programme>"); n += 1
    out.append("</tv>")
    data = ("\n".join(out) + "\n").encode()
    open(f"{outdir}/sports-cable.xml", "wb").write(data)
    with gzip.GzipFile(f"{outdir}/sports-cable.xml.gz", "wb", mtime=0) as g: g.write(data)
    print(f"ok: {len(present)} channels, {n} programmes, {len(data)/1e6:.2f} MB, chunks {len(ok)}/{len(times)}")

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ".")
