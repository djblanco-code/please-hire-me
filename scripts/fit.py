"""Fit score (0-100) of a lead against the user's resume. Used by collect.py to skip off-target roles before
the agent ever claims them, and by pool.py to order work (fresh first, then best fit).

Parts: role 25 + skills 30 + experience 25 + location 10 + pay 10. Skills, role points and locations come
from config/settings.json -> "search" (see scripts/search_profile.py); setup fills them from the resume.
With no skills on file the skills part is a neutral 14, so nothing is skipped for a missing list.
"""
import re
import search_profile as SP

HAVE = SP.skills_have()      # {regex: label} skills on the resume
GAPS = SP.skills_gaps()      # {regex: label} skills not on the resume
TITLE_POINTS = SP.title_points([[r'software engineer|software development engineer|\bsde\b|developer', 22]])
LOC_RULES = {'New York': r'new york|nyc|brooklyn|manhattan', 'Chicago': r'chicago', 'Remote (US)': r'remote|anywhere',
             'Seattle': r'seattle|bellevue|redmond|kirkland',
             'San Francisco Bay Area': r'san francisco|bay area|palo alto|mountain view|sunnyvale|san jose|oakland'}
LOC = SP.location_rx(LOC_RULES)

def title_score(t):
    for rx, pts in TITLE_POINTS:
        if rx.search(t): return pts
    return 14

def level_penalty(t):
    return -6 if re.search(r'\biii\b|\bsenior\b|\bstaff\b|lead\b|principal', t.lower()) else 0

def skills(desc):
    d = (desc or '').lower()
    return [lab for rx, lab in HAVE.items() if re.search(rx, d)], sorted({lab for rx, lab in GAPS.items() if re.search(rx, d)})

def exp_score(y, title):
    if y is None: s = 17
    elif y <= 2: s = 25
    elif y == 3: s = 20
    elif y == 4: s = 14
    elif y == 5: s = 10
    else: s = 4
    if re.search(r'\bii\b|mid.?level', title.lower()) and y is None: s = 19
    return s

def loc_score(loc):
    l = (loc or '').lower()
    if LOC is not None and LOC.search(l): return 10
    if not l or 'see' in l or l == 'united states': return 7
    return 3

PAY = SP.TARGETS.get('min_annual_comp_usd') or 120000   # pay is scored against the person's own floor

def pay_score(hi, lo):
    if hi is None: return 6
    f = PAY
    return 10 if lo >= 1.25 * f else 8 if hi >= 1.5 * f else 6 if hi >= 1.25 * f else 4 if hi >= f else 2

def score(title, desc, years, location, band_lo, band_hi):
    have, gaps = skills((desc or '') + ' ' + title)
    ss = max(0, min(30, round(30 * min(1.0, len(have) / 6))) - min(10, 2 * len(gaps))) if desc and HAVE else 14
    total = title_score(title) + level_penalty(title) + ss + exp_score(years, title) + loc_score(location) + pay_score(band_hi, band_lo)
    return max(0, min(100, total))
