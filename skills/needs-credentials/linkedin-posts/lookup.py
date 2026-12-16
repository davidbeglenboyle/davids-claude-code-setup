"""Quick lookup: what is one person posting on LinkedIn? Prints a short listing; writes nothing.

Run it by full path with the skill's own isolated interpreter, never from the project folder:

    ~/.local/venvs/linkedin-posts/bin/python -I ~/.claude/skills/linkedin-posts/lookup.py example-slug
    ~/.local/venvs/linkedin-posts/bin/python -I ~/.claude/skills/linkedin-posts/lookup.py example-slug --max-posts 10

`-I` keeps the current folder off the import path, so a planted linkedin_posts_lib.py, datetime.py
or requests/ in whatever folder you are working in cannot run inside the process that reads
Chrome's cookie store. This file adds only its own folder (the installed skill) to the path.
"""

import argparse
import os
import re
import sys

# The installed skill folder, by this file's own location: never the working folder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linkedin_posts_lib import get_linkedin_cookies, create_api, extract_post_data  # noqa: E402

SLUG = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_%-]{0,99}$')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Print one person\'s recent LinkedIn posts')
    parser.add_argument('public_id', help='the URL slug: linkedin.com/in/<public_id>')
    parser.add_argument('--max-posts', type=int, default=20, help='max posts (default 20, at most 50)')
    args = parser.parse_args(argv)
    if not SLUG.match(args.public_id):
        parser.error('public_id must be the profile URL slug, for example example-slug')
    max_posts = max(1, min(args.max_posts, 50))

    api = create_api(get_linkedin_cookies())
    raw = api.get_profile_updates(public_id=args.public_id, max_results=max_posts)
    posts = [extract_post_data(p) for p in raw]
    for p in posts:
        marker = '[RESHARE]' if p['is_reshare'] else '[ORIGINAL]'
        print(f"{marker} {p['date_text']:<8} {p['likes']:>4} likes  {p['permalink']}")
        print(f"  {p['text'][:200]}")
    print(f'{len(posts)} post(s) for {args.public_id}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
