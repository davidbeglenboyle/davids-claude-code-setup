"""Print the LinkedIn GraphQL queryIds found in a passe capture file. Standard library only.

Run it by full path with an isolated interpreter, never inline and never from the project folder:

    /usr/bin/python3 -I ~/.claude/skills/linkedin-posts/extract_query_ids.py /path/to/comments-capture.jsonl

`-I` keeps the current folder off the import path, so a planted json.py there cannot run while
this reads a capture of signed-in LinkedIn traffic. It prints only the two query ids, never
cookies, headers or response bodies.
"""

import json
import re
import sys
from urllib.parse import parse_qs, urlsplit

WANTED = {
    'COMMENTS_QUERY_ID': re.compile(r'^voyagerFeedDashProfileUpdates\.[0-9a-f]{32}$'),
    'PROFILES_QUERY_ID': re.compile(r'^voyagerIdentityDashProfiles\.[0-9a-f]{32}$'),
}


def query_id(url):
    """The queryId of a LinkedIn GraphQL request, or None."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return None, ''
    if host not in ('www.linkedin.com', 'linkedin.com') or parts.path != '/voyager/api/graphql':
        return None, ''
    q = parse_qs(parts.query)
    ids = q.get('queryId', [])
    return (ids[0] if len(ids) == 1 else None), ''.join(q.get('variables', []))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        print('usage: extract_query_ids.py CAPTURE.jsonl', file=sys.stderr)
        return 2
    found = {}
    with open(argv[0]) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            u = r.get('url') if isinstance(r, dict) else None
            if not isinstance(u, str):
                continue
            qid, variables = query_id(u)
            if not qid:
                continue
            if WANTED['COMMENTS_QUERY_ID'].fullmatch(qid):
                found['COMMENTS_QUERY_ID'] = qid
            if WANTED['PROFILES_QUERY_ID'].fullmatch(qid) and 'memberIdentity' in variables:
                found['PROFILES_QUERY_ID'] = qid
    for name in ('PROFILES_QUERY_ID', 'COMMENTS_QUERY_ID'):
        print(f'{name} = {found[name]!r}' if name in found else f'{name}: not found in capture')
    return 0 if len(found) == 2 else 1


if __name__ == '__main__':
    sys.exit(main())
