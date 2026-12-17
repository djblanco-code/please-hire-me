#!/usr/bin/env python3
"""Is this install ready to apply? Lists anything missing in plain words, before a form is ever touched.

  python3 scripts/check_setup.py           full report: what is missing, and what will send some forms to you
  python3 scripts/check_setup.py --fix     also fills in what can be worked out (the resume's full path)
  python3 scripts/check_setup.py --quiet   only problems that stop a run; one line when ready (used by /round)

Exit code 0 = ready, 1 = something must be fixed first.
"""
import json, os, re, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUIET, FIX = '--quiet' in sys.argv, '--fix' in sys.argv
CFG = os.path.join(R, 'config')

# Without these, almost every form fails.
REQUIRED = {
    'first_name': 'your first name', 'last_name': 'your last name', 'email': 'your email',
    'phone': 'your phone number', 'location': 'your city and state', 'resume': 'where your resume PDF is',
    'work_authorized_us': 'whether you can work in the US', 'visa_needs_sponsorship': 'whether you need visa sponsorship',
}
# Asked by many forms. Empty is allowed: those forms go to your "Apply yourself" list instead of a guess.
COMMON = {
    'name_pronunciation': 'how to say your name', 'current_title': 'your current job title',
    'years_experience_answer': 'your years of experience', 'time_zone': 'your time zone',
    'relocation_answer': 'whether you would relocate', 'in_office_answer': 'how many office days are fine',
    'earliest_start_answer': 'your earliest start date', 'notice_period_answer': 'your notice period',
    'felony_indictment_answer': 'the criminal-record question', 'government_official_answer': 'the government-official question',
    'non_compete_answer': 'whether you have a non-compete', 'security_clearance_answer': 'whether you hold a clearance',
    'military_service_answer': 'military service', 'languages_spoken': 'languages you speak', 'over_18_answer': 'whether you are 18+',
    'linkedin': 'your LinkedIn link',
}


def load_json(name):
    try:
        with open(os.path.join(CFG, name), encoding='utf-8') as f: return json.load(f)
    except OSError:
        return None
    except ValueError as e:
        return {'__error__': str(e)}


def main():
    stop, later, fixed = [], [], []
    for f in ('profile.json', 'answers.md', 'settings.json'):
        if not os.path.exists(os.path.join(CFG, f)):
            stop.append(f'config/{f} does not exist yet: open this folder in Claude and say "set me up".')
    if stop:
        return report(stop, later, fixed)
    p, s = load_json('profile.json'), load_json('settings.json')
    for name, d in (('profile.json', p), ('settings.json', s)):
        if '__error__' in d: stop.append(f'config/{name} is not valid JSON ({d["__error__"]}).')
    if stop:
        return report(stop, later, fixed)

    for k, what in REQUIRED.items():
        if not str(p.get(k) or '').strip(): stop.append(f'profile.json "{k}" is empty ({what}).')
    resume = os.path.join(R, p.get('resume') or '')
    if p.get('resume') and not os.path.isfile(resume):
        stop.append(f'The resume file is not at {p["resume"]}: copy your PDF there.')
    elif p.get('resume'):
        absolute = os.path.abspath(resume)
        if os.path.normcase(str(p.get('resume_absolute_path') or '')) != os.path.normcase(absolute):
            if FIX:
                p['resume_absolute_path'] = absolute
                with open(os.path.join(CFG, 'profile.json'), 'w', encoding='utf-8') as f:
                    json.dump(p, f, indent=2, ensure_ascii=False)
                fixed.append(f'resume_absolute_path set to {absolute}')
            elif not (p.get('resume_absolute_path') and os.path.isfile(p['resume_absolute_path'])):
                stop.append('profile.json "resume_absolute_path" is not the resume\'s full path (run with --fix).')
    for k, what in COMMON.items():
        if k in p and not str(p.get(k) or '').strip(): later.append(f'{what} ({k})')

    t, srch = s.get('targets', {}), s.get('search', {}) or {}
    if not t.get('locations'): stop.append('settings.json targets.locations is empty: where would you work?')
    for k in ('title_include', 'title_reject', 'title_off_field', 'title_core', 'core_skills', 'home_state'):
        if srch.get(k):
            try: re.compile(srch[k])
            except re.error as e: stop.append(f'settings.json search.{k} is not a valid pattern ({e}).')
    for k in ('skills_have', 'skills_gaps', 'required_gaps', 'location_patterns'):
        for rx in (srch.get(k) or {}).keys() if k != 'location_patterns' else (srch.get(k) or {}).values():
            try: re.compile(rx)
            except re.error as e: stop.append(f'settings.json search.{k} has a bad pattern "{rx}" ({e}).')
    for rx, _ in srch.get('title_points') or []:
        try: re.compile(rx)
        except re.error as e: stop.append(f'settings.json search.title_points has a bad pattern "{rx}" ({e}).')

    answers = open(os.path.join(CFG, 'answers.md'), encoding='utf-8').read()
    # A template line still waiting for the person's words: its content starts with a [bracket], e.g.
    # "- Sponsorship: [Yes / No]." or "[One paragraph about ...". Slots inside a quoted "Shape:" example are fine.
    slot = re.compile(r'^\s*(?:[-*]\s+)?(?:\*\*[^*]+\*\*\s*|[A-Z][^:\[\]"]{0,80}:\s*)?\[[^\]]{3,}\](?!\()')
    holes = [l.strip() for l in answers.splitlines() if slot.search(l)]
    if holes:
        stop.append(f'config/answers.md still has {len(holes)} template placeholder(s) in [brackets], e.g. "{holes[0][:90]}". '
                    'Fill them in or delete those lines.')
    return report(stop, later, fixed)


def report(stop, later, fixed):
    for f in fixed: print('fixed: ' + f)
    if stop:
        print('NOT READY. Fix these first:')
        for x in stop: print('  - ' + x)
    elif QUIET:
        print('setup OK')
    else:
        print('READY to apply.')
    if later and not QUIET:
        print('\nNot on file yet (forms that ask these go to your "Apply yourself" list; add them any time):')
        print('  ' + '; '.join(later))
    return 1 if stop else 0


if __name__ == '__main__':
    sys.exit(main())
