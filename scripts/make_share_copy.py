#!/usr/bin/env python3
"""Build a clean copy of this project to give to someone else, with none of your personal information.

  python3 scripts/make_share_copy.py [--out share/please-hire-me] [--repo-url https://github.com/you/repo.git] [--no-git]

What it does:
  1. Copies only shared files: everything git tracks or would track, minus the personal files .gitignore
     already excludes (config, resume, logs, state, applications, screenshots, profiles) and the paths in
     PRIVATE below.
  2. Points the README's clone instructions at --repo-url (or a placeholder).
  3. Scans EVERY copied file for your own values: name, email, phone, address, school, links and handles
     from config/profile.json, your git name and email, your Windows/macOS user folder, the names of
     profiles/ you run for others, and any extra words in config/share-denylist.txt (one per line). One hit
     anywhere and it stops with the file and line, and makes no commit.
  4. Starts a brand-new git history (one commit, neutral author), so nothing from your own history,
     commit emails included, travels with it.

The copy is a folder you can zip or push. Nothing in this repository is changed.
"""
import json, os, re, shutil, stat, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[1:]


def opt(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS and ARGS.index(name) + 1 < len(ARGS) else default


OUT = os.path.abspath(opt('--out', os.path.join(R, 'share', 'please-hire-me')))
REPO_URL = opt('--repo-url', 'https://github.com/<your-account>/please-hire-me.git')
# Not gitignored, but personal or unrelated to applying: never shipped.
PRIVATE = {'docs/PLAN-v2.md', 'scripts/export_jobs_sql.py', 'docs/job-tracker-snapshot.md', 'data/my-field-notes.md'}
PRIVATE_DIRS = ('profiles/', 'share/', 'applications/', 'screenshots/', 'logs/', 'state/', 'data/archive/')
PERSONAL_CONFIG = {'config/profile.json', 'config/answers.md', 'config/settings.json', 'config/recall.json'}
GENERIC = {'yes', 'no', 'none', 'english', 'united states', 'us citizen', 'prefer not to say', 'remote',
           'computer science', "bachelor's", "master's", 'new york', 'new york, ny', 'ny'}


def git(*a):
    return subprocess.run(['git', *a], cwd=R, capture_output=True, text=True, encoding='utf-8').stdout


def shared_files():
    files = set(git('ls-files').splitlines()) | set(git('ls-files', '--others', '--exclude-standard').splitlines())
    keep = []
    for f in sorted(files):
        f = f.replace('\\', '/')
        if f in PRIVATE or f in PERSONAL_CONFIG or f.startswith(PRIVATE_DIRS) or '__pycache__' in f:
            continue
        if not os.path.isfile(os.path.join(R, f)):
            continue                       # deleted in the working tree
        keep.append(f)
    return keep


def deny_terms():
    """Your own values, each with why it is on the list."""
    terms = {}
    try:
        p = json.load(open(os.path.join(R, 'config', 'profile.json'), encoding='utf-8'))
    except (OSError, ValueError):
        p = {}
    for k in ['name_combined', 'name_legal', 'first_name', 'last_name', 'middle_name', 'legal_first_name',
              'preferred_first_name', 'name_preferred', 'name_native_language', 'email', 'school_email',
              'mailing_address_street', 'mailing_address_zip', 'mailing_address_full', 'linkedin', 'github',
              'website', 'high_school_name']:
        v = str(p.get(k) or '').strip()
        if len(v) >= 3 and v.lower() not in GENERIC:
            terms[v] = f'profile.json {k}'
            if k in ('linkedin', 'github', 'website'):     # the handle on its own
                h = v.rstrip('/').rsplit('/', 1)[-1]
                if len(h) >= 4: terms[h] = f'profile.json {k} handle'
    phone = re.sub(r'\D', '', str(p.get('phone') or ''))
    if len(phone) >= 7:
        terms['__phone__'] = phone
    for k in ('user.name', 'user.email'):
        v = git('config', k).strip()
        if v: terms[v] = f'git {k}'
    home = os.path.basename(os.path.expanduser('~'))
    if home:
        for form in (f'Users/{home}/', f'Users\\{home}\\', f'Users\\\\{home}\\\\', f'/home/{home}/'):
            terms[form] = 'your user folder'
    if os.path.isdir(os.path.join(R, 'profiles')):
        for d in os.listdir(os.path.join(R, 'profiles')):
            if len(d) >= 3: terms[d] = 'a profiles/ folder name'
    try:
        for line in open(os.path.join(R, 'config', 'share-denylist.txt'), encoding='utf-8'):
            if line.strip() and not line.startswith('#'): terms[line.strip()] = 'config/share-denylist.txt'
    except OSError:
        pass
    return terms


def org_terms():
    """Employer and schools: public names that also appear in job data and code (company tags, portal hosts),
    so they are listed for a human look in prose files, not treated as leaks."""
    try:
        p = json.load(open(os.path.join(R, 'config', 'profile.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {str(p[k]).strip(): f'profile.json {k}' for k in ('current_employer', 'school', 'school_full_name', 'graduate_school')
            if len(str(p.get(k) or '').strip()) >= 3}


def scan(root, files, terms):
    phone = terms.pop('__phone__', None)
    phone_rx = re.compile(r'\D?'.join(phone)) if phone else None
    word = {t: re.compile(r'(?<![a-z0-9])' + re.escape(t.lower()) + r'(?![a-z0-9])') for t in terms}
    hits = []
    for f in files:
        try:
            text = open(os.path.join(root, f), encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue                       # binary (images, fonts): nothing personal is generated into these
        low = text.lower()
        for t, why in terms.items():
            for m in word[t].finditer(low):
                hits.append((f, low.count('\n', 0, m.start()) + 1, t, why))
        if phone_rx:
            for m in phone_rx.finditer(text):
                hits.append((f, text.count('\n', 0, m.start()) + 1, 'your phone number', 'profile.json phone'))
    return hits


def main():
    if os.path.abspath(OUT).startswith(os.path.abspath(R) + os.sep) and not OUT.startswith(os.path.join(R, 'share')):
        sys.exit('--out must be outside the repo or under share/')
    if os.path.exists(OUT):            # the previous build of this same copy
        def writable(func, path, _):       # git marks its object files read-only on Windows
            os.chmod(path, stat.S_IWRITE); func(path)
        shutil.rmtree(OUT, onerror=writable)
    files = shared_files()
    must = ['CLAUDE.md', 'START-HERE.md', 'docs/ONBOARDING.md', 'docs/ARCHITECTURE.md', 'config/profile.example.json',
            'config/answers.example.md', 'config/settings.example.json', 'config/spec.md', 'data/queue.example.md',
            '.claude/commands/round.md', '.claude/settings.json', 'scripts/collect.py', 'scripts/pool.py',
            'scripts/record_apply.py', 'scripts/learn.py', 'scripts/search_profile.py', 'scripts/fix_windows_python.sh']
    missing = [m for m in must if m not in files]
    if missing:
        sys.exit(f'STOPPED: the copy would be missing files setup needs: {missing}')
    for f in files:
        dst = os.path.join(OUT, f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(R, f), dst)
    # Clone instructions point at the new home, not at this checkout's remote.
    readme = os.path.join(OUT, 'README.md')
    if os.path.exists(readme):
        s = open(readme, encoding='utf-8').read()
        name = REPO_URL.rstrip('/').rsplit('/', 1)[-1].removesuffix('.git')
        s = re.sub(r'git clone https://github\.com/[^\s]+\.git\ncd [^\n]+', f'git clone {REPO_URL}\ncd {name}', s)
        open(readme, 'w', encoding='utf-8', newline='\n').write(s)
    hits = scan(OUT, files, deny_terms())
    print(f'copied {len(files)} files to {OUT}')
    if hits:
        print(f'\nSTOPPED: {len(hits)} personal value(s) found in the copy. Nothing was committed.')
        for f, n, t, why in hits[:40]:
            print(f'  {f}:{n}  "{t}"  ({why})')
        print('\nRemove them from the shared file (or move that file to PRIVATE) and run this again.')
        sys.exit(1)
    print('privacy scan: clean (no name, email, phone, address, links, user folder or listed words)')
    review = [h for h in scan(OUT, [f for f in files if f.endswith('.md')], org_terms())]
    if review:
        print(f'\nFor a human look ({len(review)}): your employer or school named in a guide. Fine when it is a generic')
        print('mention ("Workday, Google, Amazon, Oracle"); move it out if it is about you. Add a word to')
        print('config/share-denylist.txt to make it a hard stop.')
        for f, n, t, why in review[:20]:
            print(f'  {f}:{n}  "{t}"')
    if '--no-git' in ARGS:
        return
    import datetime
    when = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+0000')   # no local time zone
    env = dict(os.environ, GIT_AUTHOR_NAME='please-hire-me', GIT_AUTHOR_EMAIL='please-hire-me@users.noreply.github.com',
               GIT_COMMITTER_NAME='please-hire-me', GIT_COMMITTER_EMAIL='please-hire-me@users.noreply.github.com',
               GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    run = lambda *a: subprocess.run(['git', *a], cwd=OUT, env=env, check=True, capture_output=True, text=True)
    run('init', '-q', '-b', 'main')
    run('add', '-A')
    for f in files:                         # so ./run.sh and ./scripts/*.sh run on Mac and Linux
        if f.endswith('.sh'): run('update-index', '--chmod=+x', f)
    run('commit', '-q', '-m', 'please-hire-me: shareable copy')
    print(f'new git history: 1 commit, author please-hire-me. Next: create an empty repo and push {OUT}')


if __name__ == '__main__':
    main()
