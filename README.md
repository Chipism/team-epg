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
