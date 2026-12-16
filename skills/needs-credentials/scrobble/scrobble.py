#!/usr/bin/env python3
"""Last.fm scrobbler, standard library only.

Run it by full path with an isolated interpreter, never from the project folder:

    /usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py scrobble --file /path/to/tracks.json
    /usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py scrobble < tracks.json
    /usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py auth      (one-time, see SETUP.md)
    /usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py test      (check the stored session)

`-I` keeps the current folder off the import path, so a file named like a module this script
imports (json.py, hashlib.py, urllib/) in whatever folder you are working in cannot run in this
process, which reads your Last.fm key, secret and session key.

Tracks file (JSON):

    {
      "album": "NTS: Show Name - Location (Date)",
      "start_time": 1765843200,            (optional, Unix seconds; default now minus total length)
      "tracks": [["Artist", "Track title", 180], ...]
    }

Credentials are read from ~/.config/secrets/lastfm/ (api-key, api-secret, session-key, username),
never from the command line or the environment.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API_URL = 'https://ws.audioscrobbler.com/2.0/'
SECRETS_DIR = Path.home() / '.config' / 'secrets' / 'lastfm'


def read_secret(name):
    return (SECRETS_DIR / name).read_text().strip()


def write_secret(name, value):
    """Write a new 0600 file beside the old one, then swap it in, so the value is never in a
    file anyone else can read (an older, looser file is replaced, not rewritten in place)."""
    SECRETS_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(SECRETS_DIR, 0o700)
    path = SECRETS_DIR / name
    tmp = SECRETS_DIR / f'.{name}.{os.getpid()}.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'w') as f:
            f.write(value + '\n')
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def get_sig(params, api_secret):
    sig_string = ''.join(f'{k}{params[k]}' for k in sorted(params))
    sig_string += api_secret
    return hashlib.md5(sig_string.encode()).hexdigest()


def api_call(method, params, api_key, api_secret, session_key=None, post=False):
    params = dict(params)
    params['method'] = method
    params['api_key'] = api_key
    if session_key:
        params['sk'] = session_key
    params['api_sig'] = get_sig(params, api_secret)
    params['format'] = 'json'
    data = urllib.parse.urlencode(params).encode()
    if post:
        req = urllib.request.Request(API_URL, data=data)
    else:
        req = urllib.request.Request(f'{API_URL}?{data.decode()}')
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def load_tracks(path):
    raw = sys.stdin.read() if path in (None, '-') else Path(path).read_text()
    spec = json.loads(raw)
    album = spec.get('album', '')
    tracks = spec.get('tracks')
    if not isinstance(album, str):
        raise SystemExit('album must be a string')
    if not isinstance(tracks, list) or not tracks:
        raise SystemExit('tracks must be a non-empty list of [artist, track, seconds]')
    clean = []
    for i, t in enumerate(tracks):
        if (not isinstance(t, (list, tuple)) or len(t) != 3 or not isinstance(t[0], str)
                or not isinstance(t[1], str) or not isinstance(t[2], int) or t[2] < 0):
            raise SystemExit(f'track {i + 1} must be [artist, track, seconds]')
        clean.append((t[0], t[1], t[2]))
    start = spec.get('start_time')
    if start is not None and not isinstance(start, int):
        raise SystemExit('start_time must be Unix seconds')
    if start is None:
        start = int(time.time()) - sum(t[2] for t in clean)
    return album, clean, start


def cmd_scrobble(args):
    album, tracks, current = load_tracks(args.file)
    if args.dry_run:
        for artist, track, seconds in tracks:
            print(f'DRY RUN {current} {artist} - {track} ({album})')
            current += seconds
        print(f'{len(tracks)} track(s) checked, nothing sent')
        return 0
    api_key, api_secret = read_secret('api-key'), read_secret('api-secret')
    session_key = read_secret('session-key')
    ok = 0
    for artist, track, seconds in tracks:
        result = api_call('track.scrobble', {'artist': artist, 'track': track, 'album': album,
                                             'timestamp': str(current)},
                          api_key, api_secret, session_key, post=True)
        accepted = int(result.get('scrobbles', {}).get('@attr', {}).get('accepted', 0))
        ok += accepted
        print(f"{'OK  ' if accepted else 'FAIL'} {artist} - {track}")
        current += seconds
        time.sleep(0.5)
    print(f'{ok} of {len(tracks)} scrobbled to "{album}"')
    try:
        print(f'https://www.last.fm/user/{read_secret("username")}')
    except OSError:
        pass
    return 0 if ok == len(tracks) else 1


def cmd_auth(_args):
    api_key, api_secret = read_secret('api-key'), read_secret('api-secret')
    token = api_call('auth.getToken', {}, api_key, api_secret)['token']
    print('Open this address in your browser and allow access:')
    print(f'https://www.last.fm/api/auth/?api_key={api_key}&token={token}')
    input('\nPress Enter after authorising in the browser...')
    session = api_call('auth.getSession', {'token': token}, api_key, api_secret)['session']
    write_secret('session-key', session['key'])
    write_secret('username', session['name'])
    print(f"Saved the session key for {session['name']} to {SECRETS_DIR} (not printed).")
    return 0


def cmd_test(_args):
    data = api_call('user.getInfo', {}, read_secret('api-key'), read_secret('api-secret'),
                    read_secret('session-key'))
    print(f"Connected as: {data['user']['name']} (playcount {data['user']['playcount']})")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Scrobble to Last.fm (standard library only)')
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('scrobble', help='scrobble a tracks file (JSON) or standard input')
    p.add_argument('--file', help='tracks JSON file; omit or "-" to read standard input')
    p.add_argument('--dry-run', action='store_true', help='check and print, send nothing')
    p.set_defaults(func=cmd_scrobble)
    sub.add_parser('auth', help='one-time: get and store a session key').set_defaults(func=cmd_auth)
    sub.add_parser('test', help='check the stored session works').set_defaults(func=cmd_test)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
