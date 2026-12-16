# Scrobble Skill Setup (Last.fm)

How to set up Last.fm API access for scrobbling music.

## Overview

This skill uses the Last.fm API to scrobble (record) your music listening. You'll need:
1. A Last.fm account
2. An API application (API key + secret)
3. A session key (authenticated access to your account)

## Setup Steps

### 1. Create Last.fm Account

If you don't have one:
1. Go to [Last.fm](https://www.last.fm/)
2. Sign up for a free account
3. Note your username

### 2. Create an API Application

1. Go to [Last.fm API Account](https://www.last.fm/api/account/create)
2. Fill in:
   - **Application name**: "Claude Code Scrobbler" (or your choice)
   - **Application description**: "Personal scrobbling tool"
   - **Application homepage**: Can be blank or your website
   - **Callback URL**: Can be blank
3. Click **Submit**
4. You'll see your **API Key** and **Shared Secret**
5. Save both securely

### 3. Store the API Key and Secret

Create the files private from the start (`umask 077`), so they are never readable by other
accounts on the Mac, even for a moment:

```bash
(umask 077 && mkdir -p ~/.config/secrets/lastfm)
chmod 700 ~/.config/secrets/lastfm
```

Copy the **API Key** to the clipboard, then run:

```bash
(umask 077 && pbpaste > ~/.config/secrets/lastfm/api-key)
```

Copy the **Shared Secret** to the clipboard, then run:

```bash
(umask 077 && pbpaste > ~/.config/secrets/lastfm/api-secret)
chmod 600 ~/.config/secrets/lastfm/*
```

(Pasting from the clipboard keeps the secret out of your shell history. Clear the clipboard
afterwards.)

### 4. Get a Session Key

The session key authenticates your account. This is a one-time process. Run the shipped script
by full path with an isolated interpreter; it reads the key and secret from the files above (no
secret pasted into a script left on disk), opens nothing by itself, and saves the session key and
username as 0600 files. It prints the sign-in address (which carries the public API key and a
one-time token) and your username, never the shared secret or the session key:

```bash
/usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py auth
```

Open the address it prints, allow access, then press Enter.

### 5. Test the Setup

```bash
/usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py test
```

It prints the account name and play count. Run it from any folder: `-I` keeps that folder off
Python's import path, so nothing planted there can run while your secrets are loaded.

## Multi-Machine Setup

All credentials are account-based, not machine-specific — sync them:

```bash
# Move to synced secrets
mv ~/.config/secrets/lastfm ~/Dropbox/.secrets/

# Symlink (if not already done)
ln -s ~/Dropbox/.secrets ~/.config/secrets
```

## Session Key Validity

Session keys are **permanent** unless:
- You revoke API access in Last.fm settings
- You change your Last.fm password
- The application is deleted

If your session key stops working, re-run the auth process.

## Troubleshooting

### "Invalid session key"
1. Re-run the authentication process
2. Verify session key is stored correctly (no extra whitespace)

### "Invalid API key"
1. Check API key is correct
2. Verify application still exists at last.fm/api/accounts

### "Scrobbles not appearing"
1. Last.fm has a ~2 minute delay for scrobbles to appear
2. Check your recent tracks: `https://www.last.fm/user/USERNAME`
3. Verify timestamps are in the past (not future)

## AI Agent Instructions

When setting this up via Claude Code:

1. Cannot create Last.fm account — user must do this
2. Cannot authorize API access — requires browser interaction
3. Can help store credentials once user provides them (never by putting a secret on a command line)
4. Can test the connection and run scrobbles, always with `/usr/bin/python3 -I ~/.claude/skills/scrobble/scrobble.py`, never inline or from the project folder

Tell the user: "Please create a Last.fm API application and save its API key and shared secret as in step 3. Then run the auth step and I can check everything works."
