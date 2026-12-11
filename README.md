# Team EPG

An XMLTV guide for TiviMate with two channels that only list games:

- `hawks.games`: Atlanta Hawks
- `braves.games`: Atlanta Braves

Games that are exclusive to a national broadcaster are marked `[NATIONAL: ... - likely blacked out locally]`. The rest of the time each channel shows "No Hawks game" or "No Braves game".

The guide covers roughly the next three weeks and is rebuilt automatically every 6 hours by GitHub Actions.

**TiviMate EPG URL:**

```
https://raw.githubusercontent.com/Chipism/team-epg/main/team-games.xml
```

Add it under Settings, then EPG, then Add source. Then open each team channel, go to its EPG settings, and assign it to `Atlanta Hawks` or `Atlanta Braves`.

## Atlanta local channels (over-the-air, ZIP 30328)

A second guide covers every Atlanta over-the-air station and subchannel (about 156 channels: ABC, FOX, NBC, CBS, CW, MyNetworkTV, PBS/GPB, Telemundo, Univision, independents and diginets), about 5 days ahead, with channel logos. Listings come from Gracenote's public TV listings grid.

**TiviMate EPG URL** (plain XML or gzipped, same content):

```
https://raw.githubusercontent.com/Chipism/team-epg/guide/atlanta-locals.xml.gz
https://raw.githubusercontent.com/Chipism/team-epg/guide/atlanta-locals.xml
```

Full channel list: [CHANNELS.md](CHANNELS.md).

It is rebuilt twice a day by `.github/workflows/atlanta-locals.yml` using `atlanta_locals.py`, and published as a single commit on the `guide` branch so the repo doesn't fill up with history. Channel ids look like `WSBDT.atl`, and display names look like `WSB 2.1 ABC`.

## Cable sports channels

A third guide covers 24 cable sports channels from Gracenote's DirecTV Atlanta lineup: ESPN, ESPN2, ESPNU, ESPNews, SEC Network, ACC Network, FS1, FS2, NFL Network, NFL RedZone, NBA TV, MLB Network, Golf Channel, Tennis Channel, CBS Sports Network, Big Ten Network, NBC Sports Network, TNT, TBS, truTV, USA Network, FanDuel Sports Network South and Southeast, and BravesVision. It covers about 5 days ahead and includes channel logos. Channel ids look like `ESPN.us` and `ESPN2.us`.

```
https://raw.githubusercontent.com/Chipism/team-epg/guide/sports-cable.xml.gz
https://raw.githubusercontent.com/Chipism/team-epg/guide/sports-cable.xml
```

It is rebuilt twice a day by the same workflow as the Atlanta locals guide (`atlanta-locals.yml`, using `sports_cable.py`).
