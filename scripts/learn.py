#!/usr/bin/env python3
"""The learning loop: every blocked application teaches the next run something.

When a form asks a required question that nothing in config/answers.md or config/profile.json answers,
the agent does not guess and does not stop the run. It saves the question here (record_apply.py
needs_human --question does this), applies elsewhere, and lists the open questions at the end of the
round. The person answers each one ONCE; the answer goes into config/answers.md and every lead that was
blocked on that question goes back into the queue. The same question never blocks a run again.

Form-filling tricks the agent works out the hard way (a widget that needs two clicks, a field that wipes
itself) are saved as lessons in data/ats-field-notes.md, which every run reads.

  python3 scripts/learn.py ask "<question exactly as the form words it>" --lead <pool-id> --company "<Company>"
  python3 scripts/learn.py list                     open questions, most-blocking first, each with a fixed number
  python3 scripts/learn.py answer <n> "<answer>"    saves it to config/answers.md and re-queues the blocked leads
  python3 scripts/learn.py skip <n> "<why>"         a question the person wants to keep answering by hand

A question's number never changes (Q1 stays Q1 after Q2 is answered), so several answers in one message are safe.
  python3 scripts/learn.py lesson "<one line>"      a form-filling lesson for data/ats-field-notes.md
"""
import datetime, json, os, re, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(R, 'state', 'questions.json')
HUMAN = os.path.join(R, 'logs', 'questions-for-you.md')
ANSWERS = os.path.join(R, 'config', 'answers.md')
NOTES = os.path.join(R, 'data', 'ats-field-notes.md')
TODAY = datetime.date.today().isoformat()
LEARNED = '## Learned answers (from blocked applications)'
LESSONS = '## Lessons learned on this machine'


def generic(text, company):
    """The company's name as a whole word becomes <company>, so one question covers every company."""
    if not company: return text
    return re.sub(r'(?<![A-Za-z0-9])' + re.escape(company.strip()) + r'(?![A-Za-z0-9])', '<company>', text, flags=re.I)


def key(q):
    """Same question, different company or punctuation -> same key."""
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9<> ]+', ' ', q.lower())).strip()[:140]


def load():
    try:
        with open(STORE, encoding='utf-8') as f: qs = json.load(f)
    except (OSError, ValueError):
        return []
    for n, q in enumerate(qs, 1): q.setdefault('id', n)
    return qs


def save(qs):
    os.makedirs(os.path.dirname(STORE), exist_ok=True)
    with open(STORE, 'w', encoding='utf-8') as f: json.dump(qs, f, indent=1, ensure_ascii=False)
    render(qs)


def open_qs(qs):
    return sorted([q for q in qs if q['status'] == 'open'], key=lambda q: -len(q['leads']))


def render(qs):
    """logs/questions-for-you.md: the person's to-do list, in plain words."""
    os.makedirs(os.path.dirname(HUMAN), exist_ok=True)
    lines = ['# Questions for you', '',
             'Each question below stopped at least one application because nothing on file answers it.',
             'Answer each one once (tell Claude "answer question 3: ..." using its number, or run',
             '`python3 scripts/learn.py answer 3 "your answer"`). Numbers never change. The answer is saved to config/answers.md,',
             'the blocked jobs go back in the queue, and that question never stops a run again.', '']
    oq = open_qs(qs)
    if not oq: lines.append('Nothing open. The agent is not blocked on any missing fact.')
    for q in oq:
        lines.append(f'- **Question {q["id"]}:** {q["question"]}  (blocked {len(q["leads"])} job(s): {", ".join(q["companies"][:6])})')
    done = [q for q in qs if q['status'] != 'open']
    if done:
        lines += ['', '## Already answered or kept manual', '']
        lines += [f'- {q["question"]} -> {q.get("answer") or q.get("why", "")} ({q["status"]} {q.get("closed", "")})' for q in done[-30:]]
    with open(HUMAN, 'w', encoding='utf-8', newline='\n') as f: f.write('\n'.join(lines) + '\n')


def opt(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else ''
    return ''


def append_under(path, heading, line, probe=None):
    try: s = open(path, encoding='utf-8').read()
    except OSError: s = ''
    if (probe or line).strip() in s: return False   # known already (any date)
    if heading not in s: s = s.rstrip('\n') + f'\n\n{heading}\n'
    i = s.index(heading) + len(heading)
    j = s.find('\n## ', i)
    j = len(s) if j < 0 else j
    s = s[:j].rstrip('\n') + '\n' + line + '\n' + s[j:]
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(s)
    return True


def requeue(lead_ids):
    """Blocked leads go back to ready. Their 'Apply yourself' rows say the agent is retrying."""
    sys.path.insert(0, os.path.join(R, 'scripts'))
    import pool as P
    urls, n = [], 0
    with P.locked():
        pool = P.load()
        for i in lead_ids:
            l = pool.get(i)
            if l and l.get('status') == 'needs_human':
                l['status'], l['note'], l['updated'] = 'ready', f'answer on file now (learned {TODAY})', P.now().isoformat()[:16]
                urls.append(l.get('url', '')); n += 1
        P.save(pool)
    try:
        t = open(P.TRACKER, encoding='utf-8').read().split('\n')
        for k, row in enumerate(t):
            if row.rstrip().endswith('| Open |') and any(u and u in row for u in urls):
                t[k] = row.rstrip()[:-len('| Open |')] + '| Agent retrying (you answered the question) |'
        open(P.TRACKER, 'w', encoding='utf-8', newline='\n').write('\n'.join(t))
    except OSError:
        pass
    return n


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else 'list'
    qs = load()
    if cmd == 'ask':
        lead, co = opt('--lead'), opt('--company')
        text = a[1].strip().rstrip('*').strip()
        text = generic(text, co)          # one question, every company
        k = key(text)
        q = next((x for x in qs if x['key'] == k), None)
        if q is None:
            q = {'id': max([x.get('id', 0) for x in qs] + [0]) + 1, 'key': k, 'question': text, 'status': 'open',
                 'leads': [], 'companies': [], 'first': TODAY}
            qs.append(q)
        if q['status'] != 'open':
            print(f'already {q["status"]}: {q.get("answer") or q.get("why")} (use it; this question should not block)')
        if lead and lead not in q['leads']: q['leads'].append(lead)
        if co and co not in q['companies']: q['companies'].append(co)
        save(qs)
        print(f'saved for the person: "{text[:90]}" (blocking {len(q["leads"])} job(s))')
    elif cmd == 'list':
        render(qs)
        oq = open_qs(qs)
        if not oq: print('No open questions.')
        for q in oq:
            print(f'Question {q["id"]}: {q["question"]}  [blocks {len(q["leads"])}: {", ".join(q["companies"][:5])}]')
    elif cmd in ('answer', 'skip'):
        q = next((x for x in qs if str(x.get('id')) == a[1].lstrip('Qq#') and x['status'] == 'open'), None)
        if q is None: sys.exit(f'no open question {a[1]}; run: python3 scripts/learn.py list')
        text = a[2].strip()
        if cmd == 'answer':
            q.update(status='answered', answer=text, closed=TODAY)
            append_under(ANSWERS, LEARNED, f'- **{q["question"]}** -> {text} (the person\'s own answer, {TODAY})', f'**{q["question"]}**')
            moved = requeue(q['leads'])
            print(f'saved to config/answers.md; {moved} blocked job(s) back in the queue')
        else:
            q.update(status='kept manual', why=text, closed=TODAY)
            print('kept manual: forms asking this keep going to "Apply yourself"')
        save(qs)
    elif cmd == 'lesson':
        line = f'- {a[1].strip()} ({TODAY})'
        print('lesson saved to data/ats-field-notes.md' if append_under(NOTES, LESSONS, line, a[1].strip()) else 'already known')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
