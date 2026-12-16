"""Print the LinkedIn GraphQL queryIds found in a passe capture file. Standard library only.

Run it by full path with an isolated interpreter, never inline and never from the project folder:

    /usr/bin/python3 -I ~/.claude/skills/linkedin-posts/extract_query_ids.py /path/to/comments-capture.jsonl

`-I` keeps the current folder off the import path, so a planted json.py there cannot run while
this reads a capture of signed-in LinkedIn traffic. It prints only the two query ids, never
cookies, headers or response bodies.
"""

import json
import sys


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
            u = r.get('url', '') if isinstance(r, dict) else ''
            if 'queryId=' not in u:
                continue
            qid = u.split('queryId=', 1)[1].split('&', 1)[0]
            if 'voyagerFeedDashProfileUpdates' in u:
                found['COMMENTS_QUERY_ID'] = qid
            if 'voyagerIdentityDashProfiles.' in u and 'memberIdentity' in u:
                found['PROFILES_QUERY_ID'] = qid
    for name in ('PROFILES_QUERY_ID', 'COMMENTS_QUERY_ID'):
        print(f'{name} = {found[name]!r}' if name in found else f'{name}: not found in capture')
    return 0 if len(found) == 2 else 1


if __name__ == '__main__':
    sys.exit(main())
