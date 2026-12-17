#!/usr/bin/env python3
"""Record one outcome in ONE command, then (with --next) claim the next lead. Keeps rounds cheap and records consistent.

  python3 scripts/record_apply.py applied <pool-id> "<Company>" "<Role>" "<Location>" "<Pay>" "<posting url>" <doc-slug> --shot [--doc "<answers>"] [--next]
  python3 scripts/record_apply.py needs_human <pool-id> "<Company>" "<Role>" "<Location>" "<Pay>" "<posting url>" "<blocker>" "<what you need to do>" [--question "<the form's exact question>"] [--next]
  python3 scripts/record_apply.py skipped <pool-id> "<reason>" [--next]
  python3 scripts/record_apply.py closed <pool-id> "<reason>" [--next]

applied: copies the newest Claude screenshot to screenshots/<doc-slug>-<date>.jpg (--shot), writes
applications/<doc-slug>.md (header + the --doc text: every question and answer, one per line, plus
"injection trap ignored: ..." if there was one), marks the lead applied, adds the "Applied by the agent"
tracker row and the applications-log entry. --next then runs `pool.py take` and prints the next lead.
needs_human --question: the blocker was a question nothing on file answers. It is saved for the person
(scripts/learn.py); once they answer it, it never blocks a run again and the job goes back in the queue.
"""
import datetime, glob, json, os, shutil, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()
MD = os.path.join(R, 'logs', 'job-tracker.md')
LOG = os.path.join(R, 'logs', 'applications-log.md')

def pool(*a): subprocess.run([sys.executable, os.path.join(R, 'scripts', 'pool.py'), *a], cwd=R)

def resume_name():
    try:
        with open(os.path.join(R, 'config', 'profile.json'), encoding='utf-8') as f:
            return json.load(f).get('resume') or 'data/resume.pdf'
    except (OSError, ValueError):
        return 'data/resume.pdf'

def insert_row(row, nine):
    """Newest row at the top of the matching table (7 columns = agent, 9 = apply yourself)."""
    lines = open(MD, encoding='utf-8').read().split('\n')
    heading = '## Apply yourself' if nine else '## Applied by the agent'
    for i, l in enumerate(lines):
        if l.startswith(heading):
            j = i + 1
            while j < len(lines) and not lines[j].startswith('|') and not lines[j].startswith('## '): j += 1
            if j + 1 < len(lines) and lines[j + 1].startswith('|---'): j += 2   # table has a header row: go below it
            lines.insert(j, row); break
    open(MD, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))

def log_entry(text):
    """Newest entry first, just under the summary header, matching the '### [date Company]' format."""
    s = open(LOG, encoding='utf-8').read()
    i = s.find('\n### ')
    s = s + '\n' + text if i < 0 else s[:i + 1] + text + '\n' + s[i + 1:]
    open(LOG, 'w', encoding='utf-8', newline='\n').write(s)

def newest_shot():
    home = os.environ.get('USERPROFILE') or os.path.expanduser('~')   # Git Bash sets HOME=/c/Users/..., unreadable to Windows Python
    files = glob.glob(os.path.join(home, '.claude', 'projects', '*', '*', 'tool-results', '*.jpg'))
    return max(files, key=os.path.getmtime) if files else None

def opt(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else ''
    return None

def main():
    sys.path.insert(0, os.path.join(R, 'scripts'))
    import pool as P
    P.ensure_files()                      # fresh install: tracker, log and output folders
    k = sys.argv[1]
    if k in ('skipped', 'closed'):
        pool('mark', sys.argv[2], k, sys.argv[3])
    else:
        pid, co, role, loc, pay, url = sys.argv[2:8]
        cell = lambda s: str(s or '').replace('|', '/')
        if k == 'applied':
            slug = sys.argv[8]; shot = f'{slug}-{TODAY}.jpg'
            if '--shot' in sys.argv:
                src = newest_shot()
                if src: shutil.copy(src, os.path.join(R, 'screenshots', shot))
            doc = opt('--doc')
            path = os.path.join(R, 'applications', f'{slug}.md')
            if doc is not None and not os.path.exists(path):
                open(path, 'w', encoding='utf-8').write(
                    f'# {co} — {role}\n\n- **Date applied:** {TODAY} | **Status:** SUBMITTED\n- **URL:** {url}\n'
                    f'- **Location:** {loc} | **Pay band:** {pay or "not posted"}\n'
                    f'- **Resume:** {resume_name()} | **Screenshot:** screenshots/{shot}\n\n## Answers\n{doc}\n')
            pool('mark', pid, 'applied', f'submitted {TODAY}')
            insert_row(f'| {TODAY} | {cell(co)} | {cell(role)} | {cell(loc)} | {cell(pay) or "not posted"} | {url} | applications/{slug}.md, screenshots/{shot} |', False)
            log_entry(f'### [{TODAY} {co}] {co} — {role} — SUBMITTED\n- URL: {url}\n- Doc: applications/{slug}.md\n')
        elif k == 'needs_human':
            blocker, todo = sys.argv[8], sys.argv[9]
            pool('mark', pid, 'needs_human', blocker)
            insert_row(f'| {TODAY} | {cell(co)} | {cell(role)} | {cell(loc)} | {cell(pay) or "not posted"} | {url} | {cell(blocker)} | {cell(todo)} | Open |', True)
            log_entry(f'### [{TODAY} {co}] {co} — {role} — NEEDS HUMAN\n- URL: {url}\n- Blocker: {blocker}\n')
            q = opt('--question')
            if q: subprocess.run([sys.executable, os.path.join(R, 'scripts', 'learn.py'), 'ask', q, '--lead', pid, '--company', co], cwd=R)
    if '--next' in sys.argv: pool('take')

main()
