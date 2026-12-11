#!/usr/bin/env python3
"""Builds an XMLTV guide for the Atlanta over-the-air lineup (ZIP 30328) from
Gracenote's public tvlistings grid. Python 3 standard library only.

Usage: python atlanta_locals.py [outdir]   -> writes atlanta-locals.xml and atlanta-locals.xml.gz
"""
import gzip, json, re, sys, time, urllib.parse, urllib.request
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import escape

ZIP = "30328"
DAYS = 5                      # guide window
CHUNK_H = 6                   # Gracenote returns at most ~6h per request
BASE = "https://tvlistings.gracenote.com/api/grid"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
UTC = dt.timezone.utc

NETWORKS = {
    "AMERICAN BROADCASTING COMPANY": "ABC", "FOX ENTERTAINMENT": "FOX", "NATIONAL BROADCASTING COMPANY": "NBC",
    "CBS TELEVISION NETWORK": "CBS", "THE CW TELEVISION NETWORK": "CW", "PUBLIC BROADCASTING SERVICE": "PBS",
    "MYNETWORKTV": "MyNetworkTV", "INDEPENDENT": "",
}
KEEP_UPPER = {"TV", "HD", "ION", "PBS", "LATV", "KBS", "NHK", "YTA", "TBN", "TCT", "HSN", "HSN2", "CBS", "NBC", "ABC",
              "FOX", "CW", "DIYA", "ONTV4U", "LAFF", "HSN2", "365BLK"}
# Friendly aliases added as extra <display-name>s so TiviMate can match / you can find them by name
ALIASES = {
    "WSBDT": ["WSB-TV", "WSB Atlanta", "Channel 2 Atlanta"],
    "WAGADT": ["WAGA-TV", "FOX 5 Atlanta"],
    "WXIADT": ["WXIA-TV", "11Alive", "NBC Atlanta"],
    "WATLDT4": ["11Alive NBC (11.11)"],
    "WUPADT": ["WUPA", "CBS Atlanta", "CBS News Atlanta"],
    "WANFDT": ["WANF", "Atlanta News First", "WGCL"],
    "WPCHDT": ["WPCH", "Peachtree TV", "CW Atlanta"],
    "WATLDT": ["WATL", "MyNetworkTV Atlanta", "ATL 36"],
    "WGTVDT": ["WGTV", "GPB Atlanta", "Georgia Public Broadcasting"],
    "WABEDT": ["WABE", "PBS Atlanta", "WPBA"],
    "WUVGDT": ["WUVG", "Univision Atlanta"],
    "WKTBCD": ["WKTB", "Telemundo Atlanta"],
    "WANFDT8": ["Telemundo Atlanta (WANF 47.1)"],
}

def fetch(t, tries=4):
    q = urllib.parse.urlencode([
        ("lineupId", "USA-lineupId-DEFAULT"), ("timespan", str(CHUNK_H)), ("headendId", "lineupId"), ("country", "USA"),
        ("timezone", ""), ("device", "-"), ("postalCode", ZIP), ("isOverride", "true"), ("time", str(t)),
        ("pref", "16,128"), ("userId", "-"), ("aid", "chi"), ("languagecode", "en-us")])
    for i in range(tries):
        try:
            req = urllib.request.Request(f"{BASE}?{q}", headers={"User-Agent": UA})
            return json.load(urllib.request.urlopen(req, timeout=45))["channels"]
        except Exception as e:
            err = e; time.sleep(2 * (i + 1))
    print(f"chunk {t} failed: {err}", file=sys.stderr)
    return None

def pretty(s):
    return " ".join(w if w in KEEP_UPPER else w.capitalize() for w in s.split())

def station(call):
    m = re.match(r"^([WK][A-Z]{2,3}?)(DT|LD|CD|XD|D)\d*$", call)
    return m.group(1) if m else call

def names(c):
    label = NETWORKS.get((c.get("affiliateName") or "").strip().upper())
    if label is None:
        label = pretty((c.get("affiliateName") or "").strip())
    main = " ".join(x for x in (station(c["callSign"]), c["channelNo"], label) if x)
    return [main] + ALIASES.get(c["callSign"], [])

def ts(s):  # "2026-12-11T21:00:00Z" -> XMLTV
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
            cid = c["callSign"]
            chans.setdefault(cid, {k: v for k, v in c.items() if k != "events"})
            for e in c["events"]:
                progs.setdefault(cid, {})[e["startTime"]] = e
    if len(chans) < 100:
        sys.exit(f"only {len(chans)} channels returned")
    def key(c):
        a, _, b = c["channelNo"].partition("."); return (int(a or 0), int(b or 0), c["callSign"])
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<tv generator-info-name="team-epg atlanta-locals" generator-info-url="https://github.com/Chipism/team-epg">']
    for c in sorted(chans.values(), key=key):
        cid = f'{c["callSign"]}.atl'
        s = f'<channel id="{escape(cid)}">' + "".join(f"<display-name>{escape(n)}</display-name>" for n in names(c))
        th = c.get("thumbnail") or ""
        if th and "generic_sources" not in th:
            s += f'<icon src="{escape("https:" + th.split("?")[0] if th.startswith("//") else th)}"/>'
        out.append(s + "</channel>")
    n = 0
    for c in sorted(chans.values(), key=key):
        cid = f'{c["callSign"]}.atl'
        for st in sorted(progs.get(c["callSign"], {})):
            e = progs[c["callSign"]][st]; p = e["program"]
            end = e["endTime"]
            x = f'<programme start="{ts(st)}" stop="{ts(end)}" channel="{escape(cid)}"><title lang="en">{escape(p["title"] or "")}</title>'
            if p.get("episodeTitle"): x += f'<sub-title lang="en">{escape(p["episodeTitle"])}</sub-title>'
            if p.get("shortDesc"): x += f'<desc lang="en">{escape(p["shortDesc"])}</desc>'
            for f in e.get("filter") or []:
                x += f'<category lang="en">{escape(f.replace("filter-", "").capitalize())}</category>'
            try:
                se, ep = int(p.get("season") or 0), int(p.get("episode") or 0)
                if se and ep: x += f'<episode-num system="onscreen">S{se:02d}E{ep:02d}</episode-num><episode-num system="xmltv_ns">{se-1}.{ep-1}.</episode-num>'
            except ValueError: pass
            if p.get("releaseYear"): x += f'<date>{escape(str(p["releaseYear"]))}</date>'
            if "New" in (e.get("flag") or []): x += "<new/>"
            if e.get("rating"): x += f'<rating system="MPAA"><value>{escape(e["rating"])}</value></rating>'
            out.append(x + "</programme>"); n += 1
    out.append("</tv>")
    data = ("\n".join(out) + "\n").encode()
    open(f"{outdir}/atlanta-locals.xml", "wb").write(data)
    with gzip.GzipFile(f"{outdir}/atlanta-locals.xml.gz", "wb", mtime=0) as g: g.write(data)
    print(f"ok: {len(chans)} channels, {n} programmes, {len(data)/1e6:.1f} MB, chunks {len(ok)}/{len(times)}")

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ".")
