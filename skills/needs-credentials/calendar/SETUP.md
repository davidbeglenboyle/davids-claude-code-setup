# Calendar Skill Setup

How to set up Google Calendar API access for this skill.

## Overview

This skill uses Google Calendar API with OAuth 2.0 authentication. You'll need:
1. A Google Cloud project with Calendar API enabled
2. OAuth credentials (credentials.json)
3. An authenticated token (token.json) — generated on first run

## Setup Steps

### 1. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use existing)
3. Note the project name

### 2. Enable Calendar API

1. Go to **APIs & Services** → **Library**
2. Search for "Google Calendar API"
3. Click **Enable**

### 3. Create OAuth Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth client ID**
3. If prompted, configure OAuth consent screen first:
   - User Type: **External** (or Internal if using Google Workspace)
   - Add your email as a test user
4. Application type: **Desktop app**
5. Name: "Calendar CLI" (or your preference)
6. Click **Create**
7. Download the JSON file

### 4. Install Credentials

```bash
# Create config directory
mkdir -p ~/.config/google-calendar

# Move downloaded credentials (rename to credentials.json)
mv ~/Downloads/client_secret_*.json ~/.config/google-calendar/credentials.json

# Set permissions
chmod 600 ~/.config/google-calendar/credentials.json
```

### 5. First Authentication

Create this auth script:

```python
#!/usr/bin/env python3
"""One-time authentication for Google Calendar API."""
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ['https://www.googleapis.com/auth/calendar']
CONFIG_DIR = Path.home() / '.config' / 'google-calendar'
CREDS_PATH = CONFIG_DIR / 'credentials.json'
TOKEN_PATH = CONFIG_DIR / 'token.json'

def authenticate():
    creds = None

    if TOKEN_PATH.exists():
        os.chmod(TOKEN_PATH, 0o600)  # repair a token an older version left readable by others
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)

        # Create the token file private (0600) from the first byte, not chmod afterwards
        fd = os.open(TOKEN_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(creds.to_json())
        os.chmod(TOKEN_PATH, 0o600)  # repairs an older token file that was created more openly
        print(f"✅ Token saved to {TOKEN_PATH}")

    print("✅ Authentication successful!")

if __name__ == '__main__':
    authenticate()
```

Save as `~/.config/google-calendar/auth.py`. Then give the skill its own Python environment,
outside any project folder and outside anything you sync, and run the script with it by full path:

```bash
# Run from your home folder: creating an environment from inside a project folder lets files
# planted there run during the install.
cd ~
/usr/bin/python3 -I -m venv ~/.local/venvs/google-calendar
~/.local/venvs/google-calendar/bin/python -I -m pip install google-auth google-auth-oauthlib google-api-python-client
~/.local/venvs/google-calendar/bin/python -I ~/.config/google-calendar/auth.py
```

`-I` (isolated mode) keeps the current folder off Python's import path, so a file named like one
of the modules above in whatever folder you are in cannot run in place of the real one while your
token is loaded. Every calendar command in SKILL.md uses this same interpreter and flag.

This opens a browser. Sign in and grant calendar access. The token is saved automatically.

### 6. Verify Setup

Run it with the isolated interpreter, on standard input:

```bash
~/.local/venvs/google-calendar/bin/python -I - <<'CALENDAR_PY'
```

```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import os

TOKEN_PATH = os.path.expanduser("~/.config/google-calendar/token.json")
os.chmod(TOKEN_PATH, 0o600)  # keep the token private
creds = Credentials.from_authorized_user_file(TOKEN_PATH, ['https://www.googleapis.com/auth/calendar'])
service = build('calendar', 'v3', credentials=creds)

# List calendars
calendars = service.calendarList().list().execute()
for cal in calendars['items']:
    print(f"- {cal['summary']}")
```

```bash
CALENDAR_PY
```

## Multi-Machine Setup

If you sync credentials between machines:

1. **credentials.json** — Can be synced (it's your OAuth client config)
2. **token.json** — Can be synced (same Google account)

Both files can live in your synced secrets directory:

```bash
ln -s ~/Dropbox/.secrets/google-calendar ~/.config/google-calendar
```

## Token Refresh

The token auto-refreshes when expired. If you get authentication errors:

1. Delete `~/.config/google-calendar/token.json`
2. Re-run `auth.py` (`~/.local/venvs/google-calendar/bin/python -I ~/.config/google-calendar/auth.py`)
3. Re-authenticate in browser

## AI Agent Instructions

If setting this up via Claude Code:

1. Check if `~/.config/google-calendar/` exists
2. Look for `credentials.json` — if missing, tell user to follow steps 1-4 above
3. Check `~/.local/venvs/google-calendar/bin/python` exists; if not, create it as in step 5, from the home folder
4. Look for `token.json`; if missing, run the auth script by full path with that isolated interpreter (requires browser)
5. Test with the step 6 query, run as `~/.local/venvs/google-calendar/bin/python -I -`, never with a bare `python3` from the project folder

The browser-based OAuth flow must be done interactively — an AI agent cannot complete this step automatically.
