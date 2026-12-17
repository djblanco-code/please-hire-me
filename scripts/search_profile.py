"""Who this search is for: job titles, skills and places, read from config/settings.json -> "search".

The collector, every sweep and the fit score ask this module instead of hard-coding software-engineering
words, so someone looking for product, data, design, operations or any other role points the whole
pipeline at their field by editing settings (setup writes it for them). Every function takes the caller's
own built-in default, so a settings file with no "search" block behaves exactly like the original
software-engineering version.

Keys (all optional; see config/settings.example.json for a filled-in example):
  field               plain-words label, e.g. "product management"
  title_include       regex: a job title must match this to be considered at all
  title_reject        regex: a title matching this is dropped (seniority words, other fields)
  title_off_field     regex: extra "not my field" words, dropped too
  title_core          regex: titles that are clearly in the field even when the description lists few skills
  title_points        [[regex, points], ...]: fit points for the role (0-25), first match wins; others in scope get 14
                      (unset with a custom title_include: every in-scope title gets 22)
  skills_have         {regex: label}: skills on the resume (fit score; the agent's brief)
  skills_gaps         {regex: label}: skills NOT on the resume (lower the fit score)
  required_gaps       {regex: label}: skip a posting that REQUIRES one of these (stated as a requirement)
  core_skills         regex: if a requirement sentence also names one of these, it is not a hard gap
  location_patterns   {targets.locations entry: regex}: how to recognise each of your locations
  home_state          regex: skip postings that say they cannot hire in this state, e.g. "new york|NY"
  home_state_label    plain words for that state, used in the skip reason
  portal_queries      search phrases for the big-company portals (Amazon, Workday)
  job_function        JobDataLake department: eng | data | design | sales | ops | marketing | security | product |
                      finance | hr | legal | other (default eng). Its search phrases: collector.jobdatalake_rest_queries.
"""
import json, os, re

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEVER = r'(?!x)x'          # a regex that matches nothing

try:
    with open(os.path.join(R, 'config', 'settings.json'), encoding='utf-8') as _f:
        _S = json.load(_f)
except Exception:
    _S = {}
SEARCH = _S.get('search') or {}
TARGETS = _S.get('targets') or {}


def _rx(pattern):
    return re.compile(pattern, re.I)


def custom():
    """True when the user set their own title scope (any field other than the default software search)."""
    return bool(SEARCH.get('title_include'))


def title_include(default):
    return _rx(SEARCH.get('title_include') or default)


def title_reject(default):
    return _rx(SEARCH.get('title_reject') or default)


def title_off_field(default):
    """The default "not software" list only applies to the default software search."""
    if SEARCH.get('title_off_field'):
        return _rx(SEARCH['title_off_field'])
    return _rx(NEVER if custom() else default)


def title_core(default):
    return _rx(SEARCH.get('title_core') or SEARCH.get('title_include') or default)


def title_points(default):
    """-> [(compiled regex, points)]. `default` is a list of [regex, points]."""
    rows = SEARCH.get('title_points') or ([[SEARCH['title_include'], 22]] if custom() else default)
    return [(_rx(p), int(n)) for p, n in rows]


def skills_have(default=None):
    return dict(SEARCH.get('skills_have') or default or {})


def skills_gaps(default=None):
    return dict(SEARCH.get('skills_gaps') or default or {})


def required_gaps(default=None):
    return dict(SEARCH.get('required_gaps') or default or {})


def core_skills(default=None):
    return _rx(SEARCH.get('core_skills') or default or NEVER)


def home_state():
    """-> (compiled "cannot hire in <state>" regex, label) or (None, '')."""
    st = SEARCH.get('home_state') or ''
    if not st:
        return None, ''
    rx = _rx(r"(?:not|n't|unable to|cannot)\s+(?:currently\s+)?(?:be\s+)?(?:hire|hiring|employ|eligible to be hired|"
             r"able to hire|consider)[^.;]{0,90}\b(?:" + st + r")\b")
    return rx, SEARCH.get('home_state_label') or st.split('|')[0].title()


def location_rx(rules, extra=''):
    """A regex over a posting's location built from targets.locations.

    `rules` maps a locations entry to the caller's own pattern. An entry the caller does not know (say
    "Atlanta, GA") is matched by search.location_patterns, else by its own city name, so a new city is
    never silently dropped. -> compiled regex, or None when no locations are set."""
    own = SEARCH.get('location_patterns') or {}
    parts = []
    for loc in TARGETS.get('locations', []) or []:
        pat = own.get(loc) or rules.get(loc)
        if not pat:
            city = re.split(r'[,(]', loc)[0].strip()
            pat = re.escape(city) if city else ''
        if pat:
            parts.append(pat)
    if extra:
        parts.append(extra)
    return _rx('|'.join(parts)) if parts else None


def portal_queries(default):
    return list(SEARCH.get('portal_queries') or default)
