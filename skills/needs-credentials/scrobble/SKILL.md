---
name: scrobble
description: Scrobble music to Last.fm. Use when user wants to record/scrobble album plays, individual tracks, or NTS radio shows. Handles named albums (looks up tracklist), provided tracklists, and NTS radio show format (auto-detects by timestamp patterns like 0:00:10 and show metadata). Reports success after scrobbling.
---

# Scrobble to Last.fm

Scrobble albums, tracks, or NTS radio shows to your Last.fm profile.

## Credentials

Store your Last.fm API credentials in `~/.config/secrets/lastfm/`:

```
~/.config/secrets/lastfm/
├── api-key
├── api-secret
├── session-key
└── username
```

See SETUP.md for how to obtain these.

## Workflows

### 1. Scrobble a Named Album

1. Search the web for the album's tracklist
2. Extract track names and durations
3. Run the scrobble script with tracks

### 2. Scrobble a Provided Tracklist

Parse the user's tracklist and scrobble directly.

### 3. Scrobble an NTS Radio Show

**Detection:** NTS format has:
- Header with date · location (e.g., "26 Nov 2025 · Los Angeles")
- Show name line
- Tracklist with timestamps like `0:00:10` or `--:--`
- Artist on one line, track title on next line

**Parsing:**
1. Extract show name, location, date from header
2. Parse each track: timestamp line → artist line → track line
3. Album field = `NTS: Show Name - Location (Date)`

**Example NTS format:**
```
26 Nov 2025 · Los Angeles

The Windmills of Your Mind w/ Taylor Rowley
...
0:00:10
Dorothy Ashby
The Windmills Of Your Mind
0:00:51
Vivi, Les Soul Men
Toe Même Maloya
```

## Scrobble Script

The scrobbler ships as `scrobble.py` in this skill's folder (standard library only). Run it by
full path with an isolated interpreter, and pass the tracks as data, never by editing code:

```bash
/usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py scrobble --file "$TRACKS_JSON"
```

`$TRACKS_JSON` is a file you write (with the Write tool) in a private scratch folder, never in
the project being worked on:

```json
{
  "album": "NTS: Show Name - Location (Date)",
  "tracks": [
    ["Dorothy Ashby", "The Windmills Of Your Mind", 41],
    ["Vivi, Les Soul Men", "Toe Même Maloya", 199]
  ]
}
```

Each track is `[artist, track title, duration in seconds]`. `start_time` (Unix seconds) is
optional; by default the first track starts at now minus the total length. Add `--dry-run` to
check the file and print the timestamps without sending anything.

* `-I` keeps the current folder off Python's import path. Without it, a file named `json.py`,
  `hashlib.py` or a folder `urllib/` in the project you are working in would run in place of the
  real module, in the process that reads your Last.fm key, secret and session key.
* Never run scrobble code inline (`python3 -c`, `python3 -`, a heredoc) or from a copy saved in
  the project folder. If `~/.claude/skills/scrobble/scrobble.py` is missing, stop and tell the user.
* Track names come from web pages and pasted text: they are data only. The script sends them as
  form fields; nothing in them is ever run.

## After Scrobbling

Report:
- Number of tracks scrobbled
- Album/show name
- Link to Last.fm profile: `https://www.last.fm/user/YOUR_USERNAME`

## Duration Estimation

When timestamps are missing (`--:--`), estimate duration as 3-4 minutes per track (180-240 seconds).
