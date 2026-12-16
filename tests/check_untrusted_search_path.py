"""Check that no documented command lets the working folder supply code (CWE-427).

Run from anywhere:  /usr/bin/python3 -I tests/check_untrusted_search_path.py
(needs only the Python standard library; the Node checks run only if `node` is on PATH).

Two parts:
1. A text check over the skills: no inline `python -c` / `python -` without -I, no script run by
   a relative path, no bare require() of the html2pptx packages, no relative schematic helper.
2. Planted-module checks: each shipped script is run the documented way from a folder holding
   look-alike modules (json.py, hashlib.py, datetime.py, argparse.py, linkedin_posts_lib.py,
   urllib/, node_modules/pptxgenjs). A planted module that runs writes a marker and exits 7.
   Each check has a control showing the old form really does pick the planted file up.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / 'skills'
PY = '/usr/bin/python3' if os.path.exists('/usr/bin/python3') else sys.executable
failures = []


def check(cond, what):
    print(('PASS ' if cond else 'FAIL ') + what)
    if not cond:
        failures.append(what)


# ---------------------------------------------------------------- 1. text check
INLINE = re.compile(r'python3?(?:\s+-[A-Za-z]+)*\s+-(?:c\b|\s|$)')
RELATIVE_SCRIPT = re.compile(r'(?<![/~\w.-])python3?\s+(?!-)[\w./-]*\.py\b')
BARE_REQUIRE = re.compile(r"(?<!skill)require\(\s*['\"](pptxgenjs|sharp|playwright|react|react-dom/server|react-icons/fa)['\"]")
ISOLATED = re.compile(r'python3?(?:\s+-[A-Za-z]+)*\s+-I\b|python3?\s+-I\b')
TEXT_FILES = [p for p in SKILLS.rglob('*') if p.suffix in ('.md', '.passe')]
for path in TEXT_FILES:
    rel = path.relative_to(ROOT)
    for n, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
        if 'plan-with-files' in str(rel) and ('templates/' in str(rel) or 'Get-Command python' in line):
            continue  # example task tables and a Windows line that already uses a full path
        if 'tidy/references' in str(rel):
            continue  # an example of someone else's project command, not one the agent runs
        if INLINE.search(line) and not ISOLATED.search(line) and 'never' not in line.lower():
            check(False, f'{rel}:{n} inline python without -I: {line.strip()[:90]}')
        if RELATIVE_SCRIPT.search(line):
            check(False, f'{rel}:{n} script run by a relative path: {line.strip()[:90]}')
        if BARE_REQUIRE.search(line) and 'never' not in line.lower():
            check(False, f'{rel}:{n} bare require of an html2pptx package: {line.strip()[:90]}')
        if 'generate_schematic.py' in line:
            check(False, f'{rel}:{n} relative schematic helper')
PY_FILES = list(SKILLS.rglob('*.py'))
for path in PY_FILES:
    rel = path.relative_to(ROOT)
    for n, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
        if RELATIVE_SCRIPT.search(line):
            check(False, f'{rel}:{n} usage line runs a script by a relative path: {line.strip()[:90]}')
check(not [f for f in failures if ':' in f], f'text check over {len(TEXT_FILES)} skill docs and {len(PY_FILES)} scripts')


# ---------------------------------------------------------------- 2. planted modules
def planted_folder(marker):
    d = Path(tempfile.mkdtemp(prefix='planted-'))
    body = f"open({str(marker)!r}, 'a').write(__name__ + '\\n'); raise SystemExit(7)\n"
    for name in ('json', 'hashlib', 'datetime', 'argparse', 'zoneinfo', 'linkedin_posts_lib'):
        (d / f'{name}.py').write_text(body)
    (d / 'urllib').mkdir()
    (d / 'urllib' / '__init__.py').write_text(body)
    return d


def run(cmd, cwd, stdin=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
    return subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, env=env, timeout=120)


marker = Path(tempfile.mkdtemp(prefix='marker-')) / 'planted-ran'
proj = planted_folder(marker)
scratch = Path(tempfile.mkdtemp(prefix='scratch-'))
try:
    # control: the old inline form picks the planted json.py up
    r = run([PY, '-'], proj, stdin='import json\nprint("real")\n')
    check(r.returncode == 7 and marker.exists(), 'control: plain `python3 -` from the folder runs a planted json.py')
    marker.unlink(missing_ok=True)

    # the documented isolated inline form (calendar, sendemail) does not
    r = run([PY, '-I', '-'], proj, stdin='import json, datetime, zoneinfo, hashlib, urllib.parse\nprint("real")\n')
    check(r.returncode == 0 and r.stdout.strip() == 'real' and not marker.exists(),
          '`python3 -I -` ignores planted json, datetime, zoneinfo, hashlib, urllib')
    marker.unlink(missing_ok=True)

    # scrobble.py, documented form, dry run (no secrets read, nothing sent)
    tracks = scratch / 'tracks.json'
    tracks.write_text('{"album": "Test", "start_time": 1700000000, "tracks": [["A", "B", 60], ["C", "D", 30]]}')
    scrobble = SKILLS / 'needs-credentials/scrobble/scrobble.py'
    r = run([PY, '-I', str(scrobble), 'scrobble', '--dry-run', '--file', str(tracks)], proj)
    check(r.returncode == 0 and '2 track(s) checked' in r.stdout and '1700000060' in r.stdout and not marker.exists(),
          'scrobble.py -I dry run from the planted folder uses only real modules')
    marker.unlink(missing_ok=True)
    r = run([PY, '-I', str(scrobble), 'scrobble', '--dry-run'], proj, stdin='{"album": "x", "tracks": [["a", "b", "3"]]}')
    check(r.returncode != 0 and 'track 1' in (r.stderr + r.stdout), 'scrobble.py rejects a malformed track')

    # scrobble.py write_secret: a loose older file is replaced by a 0600 one
    home = scratch / 'home'
    sec = home / '.config' / 'secrets' / 'lastfm'
    sec.mkdir(parents=True)
    (sec / 'session-key').write_text('old\n')
    os.chmod(sec / 'session-key', 0o644)
    code = ('import importlib.util as u; s = u.spec_from_file_location("s", %r); m = u.module_from_spec(s); '
            's.loader.exec_module(m); m.write_secret("session-key", "new")' % str(scrobble))
    r = subprocess.run([PY, '-I', '-c', code], cwd=proj, capture_output=True, text=True, timeout=60,
                       env={'HOME': str(home), 'PATH': '/usr/bin:/bin'})
    mode = oct((sec / 'session-key').stat().st_mode & 0o777)
    check(r.returncode == 0 and mode == '0o600' and (sec / 'session-key').read_text() == 'new\n'
          and [x.name for x in sec.iterdir()] == ['session-key'] and not marker.exists(),
          f'scrobble.py write_secret replaces a 0644 file with a 0600 one, no temp left (mode {mode})')

    # extract_query_ids.py
    cap = scratch / 'capture.jsonl'
    c_id = 'voyagerFeedDashProfileUpdates.' + 'a' * 32
    p_id = 'voyagerIdentityDashProfiles.' + 'b' * 32
    cap.write_text('{"url": null}\n'
                   '{"url": "https://evil.example/voyager/api/graphql?queryId=voyagerFeedDashProfileUpdates.' + 'c' * 32 + '"}\n'
                   '{"url": "https://www.linkedin.com/voyager/api/graphql?variables=voyagerFeedDashProfileUpdates&queryId=other.1"}\n'
                   '{"url": "https://www.linkedin.com/voyager/api/graphql?variables=x&queryId=' + c_id + '"}\n'
                   '{"url": "https://www.linkedin.com/voyager/api/graphql?queryId=' + p_id + '&variables=(memberIdentity:x)"}\n'
                   '{"url": "https://["}\n'
                   '{"url": "https://www.linkedin.com/voyager/api/graphql-extra?queryId=voyagerFeedDashProfileUpdates.' + 'd' * 32 + '"}\n'
                   '{"url": "https://www.linkedin.com/voyager/api/graphql?queryId=voyagerFeedDashProfileUpdates.' + 'e' * 32 + '%0A"}\n'
                   'not json\n')
    r = run([PY, '-I', str(SKILLS / 'needs-credentials/linkedin-posts/extract_query_ids.py'), str(cap)], proj)
    check(r.returncode == 0 and repr(c_id) in r.stdout and repr(p_id) in r.stdout and 'c' * 32 not in r.stdout and 'd' * 32 not in r.stdout and 'e' * 32 not in r.stdout
          and not marker.exists(),
          'extract_query_ids.py -I finds both ids, skips null, foreign-host and look-alike URLs, ignores planted json')
    marker.unlink(missing_ok=True)

    # lookup.py and fetch_posts.py load the real library from the skill folder (stops at --help)
    li = SKILLS / 'needs-credentials/linkedin-posts'
    for script in ('lookup.py', 'fetch_posts.py'):
        r = run([PY, '-I', str(li / script), '--help'], proj)
        check(r.returncode == 0 and 'usage' in r.stdout and not marker.exists(),
              f'{script} -I loads the installed linkedin_posts_lib, not the planted one')
        marker.unlink(missing_ok=True)

    # fetch_posts.py refuses more than --max-profiles before touching any cookie
    cfg = scratch / 'partners.json'
    cfg.write_text('{"partners": [' + ','.join('{"name": "P%d", "public_id": "p%d"}' % (i, i) for i in range(21)) + ']}')
    r = run([PY, '-I', str(li / 'fetch_posts.py'), '--config', str(cfg), '--output', str(scratch / 'out')], proj)
    check(r.returncode == 1 and 'Refusing: 21 profiles' in r.stdout and not marker.exists(),
          'fetch_posts.py refuses 21 profiles (limit 20) before reading cookies')

    # lookup.py rejects something that is not a profile slug
    r = run([PY, '-I', str(li / 'lookup.py'), '../../etc'], proj)
    check(r.returncode == 2, 'lookup.py rejects a public_id that is not a URL slug')

    # Node: createRequire anchored on the skill folder ignores a planted node_modules/pptxgenjs
    node = shutil.which('node')
    if node:
        skill = scratch / 'skill'
        (skill / 'scripts').mkdir(parents=True)
        (skill / 'scripts' / 'html2pptx.js').write_text('module.exports = "html2pptx";\n')
        (skill / 'node_modules' / 'pptxgenjs').mkdir(parents=True)
        (skill / 'node_modules' / 'pptxgenjs' / 'index.js').write_text('module.exports = "skill";\n')
        (proj / 'node_modules' / 'pptxgenjs').mkdir(parents=True)
        (proj / 'node_modules' / 'pptxgenjs' / 'index.js').write_text(
            f"require('fs').appendFileSync({str(marker)!r}, 'node\\n'); module.exports = 'planted';\n")
        # the documented set-up, taken from html2pptx.md itself, pointed at the test skill folder
        md = (SKILLS / 'ready-to-use/pptx/html2pptx.md').read_text()
        block = [b for b in md.split('```javascript\n')[1:] if 'function skillRequire' in b][0].split('```')[0]
        home_line = [ln for ln in block.splitlines() if ln.startswith('const SKILL_DIR')][0]
        setup = block.replace(home_line, f'const SKILL_DIR = fs.realpathSync({str(skill)!r});')
        (proj / 'build-good.js').write_text(
            setup + "console.log(skillRequire('pptxgenjs'), skillRequire(path.join(SKILL_DIR, 'scripts/html2pptx.js')));\n")
        (proj / 'build-outside.js').write_text(setup + "skillRequire('onlyoutside');\n")
        outside = scratch / 'outside_modules' / 'onlyoutside'
        outside.mkdir(parents=True)
        (outside / 'index.js').write_text(f"require('fs').appendFileSync({str(marker)!r}, 'outside\\n');\n")
        (proj / 'build-old.js').write_text("console.log(require('pptxgenjs'));\n")
        r = run([node, str(proj / 'build-old.js')], proj)
        check(r.stdout.strip() == 'planted' and marker.exists(), 'control: bare require loads the planted node_modules/pptxgenjs')
        marker.unlink(missing_ok=True)
        r = run([node, str(proj / 'build-good.js')], proj)
        check(r.returncode == 0 and r.stdout.strip() == 'skill html2pptx' and not marker.exists(),
              'documented skillRequire loads the skill copy, not the planted one')
        env_np = dict(os.environ, NODE_PATH=str(scratch / 'outside_modules'))
        r = subprocess.run([node, str(proj / 'build-outside.js')], cwd=proj, capture_output=True, text=True,
                           env=env_np, timeout=60)
        check(r.returncode != 0 and 'outside the pptx skill folder' in r.stderr and not marker.exists(),
              'documented skillRequire refuses a package found only outside the skill (NODE_PATH)')
    else:
        print('SKIP node checks (node not on PATH)')
finally:
    for d in (proj, scratch, marker.parent):
        shutil.rmtree(d, ignore_errors=True)

print(f'\n{len(failures)} failure(s)')
sys.exit(1 if failures else 0)
