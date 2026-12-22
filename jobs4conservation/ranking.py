"""Gates first, then a weighted rubric, for jobs and PhDs.

Adapted from ai-job-search (github.com/ai-job-search-dev/ai-job-search, MIT), 04-job-evaluation.md:
gates are pass or fail and are never scored past; a posting's silence on visas or funding is UNVERIFIED,
not a pass; dates are never guessed; every score carries its strengths and gaps.

Standard library only, so any other tool can import this one file.
A machine rating is a first sift: it is capped at COMPETITIVE, and only a person (or Claude reading
the whole posting with the /rank command) can call a post STRONG.
"""
import hashlib
import json
import os
import re
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))

DOCTORAL = re.compile(r"\b(ph\.?\s?d|doctoral|doctorate|doctor of|doktorand\w*|promovendus|early[- ]stage researcher|studentship|dphil)\b", re.I)
PHD_HOSTS = re.compile(r"findaphd\.com|phdportal|scholarshipdb", re.I)
NEEDS_PHD = re.compile(r"\b(post[- ]?doc\w*|post[- ]?doctoral|post-?ph\.?d|assistant professor|associate professor|"
                       r"professor|lecturer|ph\.?\s?d\.? (?:is )?required|hold(?:s|ing)? a ph\.?\s?d|completed (?:a |your )?ph\.?\s?d)\b", re.I)
JOBLIKE = re.compile(r"\b(associate|assistant|analyst|officer|consultant|coordinator|specialist|manager|lead|"
                     r"executive|advisor|adviser|researchers?|scientists?|fellows?|intern|trainer|evaluator|editor|"
                     r"biologists?|ecologists?|technicians?|directors?|officers|associates|consultants|"
                     r"programme|program|project)\b", re.I)
OTHER_LANGS = ("swedish|german|dutch|portuguese|finnish|danish|norwegian|french|spanish|italian|japanese|"
               "mandarin|chinese|arabic|russian|polish|indonesian|bahasa|korean|thai|vietnamese|turkish")
LANG_NEED = re.compile(rf"(?:fluen\w+|proficien\w+|command of|knowledge of|mastery of|speak\w*|skills? in|c1|b2)"
                       rf"\W+(?:\w+\W+){{0,5}}?({OTHER_LANGS})\b", re.I)
SOFT = re.compile(r"advantage|merit|desirable|beneficial|asset|a plus|not required|preferred|welcome", re.I)
FEE_LIMIT = re.compile(
    r"(?:only|solely) (?:be )?(?:open|available|eligible)[^.]{0,30}\b(?:uk|home|eu|eea)\b"
    r"|\b(?:uk|home|eu/eea|eu|eea) (?:students?|applicants?|nationals?|citizens?|residents?) only"
    r"|\bhome (?:fee|fees) (?:status|rate) only"
    r"|\bmust (?:be|hold) (?:a |an )?(?:uk|eu|eea|us) (?:citizen|national|passport)"
    r"|\binternational (?:students?|applicants?) (?:are )?(?:not eligible|cannot|will (?:only )?(?:be )?(?:charged|pay))", re.I)
FUND_INTL = re.compile(r"international (?:students?|applicants?|candidates?) (?:are )?(?:eligible|welcome|may apply|can apply)"
                       r"|open to (?:all nationalities|applicants of any nationality|international)"
                       r"|(?:covers?|including|includes) (?:the )?(?:full )?international (?:tuition )?fees?"
                       r"|fully funded (?:for|to) (?:all|international)", re.I)
FUND_ANY = re.compile(r"fully[- ]funded|stipend|studentship|scholarship|tuition (?:fees? )?(?:waiver|covered)|salary", re.I)
NO_SPONSOR = re.compile(r"(?:no|not|unable to|cannot|can't|will not|won't) (?:provide |offer )?(?:visa )?sponsor"
                        r"|without (?:the need for )?(?:visa )?sponsorship|must (?:already )?have (?:the )?right to work"
                        r"|(?:eligible|authori[sz]ed|permitted) to work in the (?:uk|us|eu|united kingdom|united states)"
                        r"|security clearance|citizens? only|must be a (?:uk|us|eu) citizen", re.I)
SPONSOR_YES = re.compile(r"visa sponsorship (?:is )?(?:available|provided|offered)|we (?:will |can )?sponsor"
                         r"|sponsorship (?:is )?available|relocation (?:support|package)", re.I)
REMOTE = re.compile(r"\bremote\b|work from home|\bwfh\b|anywhere", re.I)
INDIA = re.compile(r"\bindia\b|delhi|ncr|gurgaon|gurugram|noida|mumbai|bombay|bengaluru|bangalore|hyderabad|chennai|"
                   r"kolkata|pune|ahmedabad|jaipur|udaipur|dehradun|bhopal|lucknow|guwahati|bhubaneswar|kochi|"
                   r"thiruvananthapuram|chandigarh|goa|mysuru|mysore|coimbatore|indore|nagpur|patna|ranchi|raipur|"
                   r"shimla|srinagar|\bdelhi\b|rajasthan|gujarat|maharashtra|karnataka|kerala|tamil nadu|assam", re.I)
ENGLISH_TEST = re.compile(r"\bielts\b|\btoefl\b|english language (?:test|requirement|qualification)|\bpte\b", re.I)
GRADE_BAR = re.compile(r"first[- ]class|upper second|\b2[:.]1\b|\bgpa\b|distinction|minimum (?:grade|mark)", re.I)
MASTERS_OK = re.compile(r"master'?s|\bmsc\b|\bm\.sc\b|\bmphil\b|postgraduate degree", re.I)
WORDNUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                         "fourteen fifteen".split())}
YEARS_NEED = re.compile(r"(?:minimum of|at least|minimum|not less than|a minimum of)\s+(\w+)(?:\s*\(\d+\))?\+?\s+years?\b"
                        r"[^.]{0,80}?experience"
                        r"|\b(\d{1,2})\+?\s+years?\b(?: of)?[^.]{0,40}?experience"
                        r"|\b[a-z]+\s*\((\d{1,2})\)\s*years?\b[^.]{0,40}?experience", re.I)
# UN Secretariat grades carry fixed minimums with an advanced degree (P-2 two years up to D-1 fifteen).
UN_GRADE = re.compile(r"\b(P|D)-?([1-5])\b")
GRADE_YEARS = {("P", "2"): 2, ("P", "3"): 5, ("P", "4"): 7, ("P", "5"): 10, ("D", "1"): 15, ("D", "2"): 15}
# UN national-officer grades, national consultancies and local contractor (LICA) posts are open only to
# nationals or residents of the duty-station country.
NATIONAL_POST = re.compile(r"\bnational (?:officer|consultant|information officer|professional|project)|\bNO-?[A-D]\b|\bNO[A-D]\b"
                           r"|\bLICA\b|nationals only|for (?:local )?nationals", re.I)
SENIOR = re.compile(r"\b(senior|head of|chief|director|principal)\b", re.I)
INTERN = re.compile(r"\bintern(?:ship)?s?\b", re.I)
SUPERVISOR = re.compile(r"supervis(?:or|ors|ed by|ion)|principal investigator|\bPI\b|lab of|group of", re.I)


NUM = r"(\d[\d,]*(?:\.\d+)?)"
PER_MONTH = r"(?:per month|/\s*month|/\s*mo\b|p\.?m\.?\b|a month|monthly)"
PER_YEAR = r"(?:per annum|per year|/\s*year|/\s*yr|p\.?a\.?\b|a year|annually|annual)"
CUR = {"£": "gbp", "€": "eur", "$": "usd", "gbp": "gbp", "eur": "eur", "usd": "usd", "aud": "aud",
       "cad": "cad", "chf": "chf", "sek": "sek", "dkk": "dkk", "nok": "nok"}


def _num(s):
    return float(s.replace(",", ""))


def monthly_inr(text, profile):
    """Stated pay as rupees a month, or None. Takes the top of a range. Never guesses a missing period."""
    t = text.lower()
    m = re.search(NUM + r"\s*(?:-|to)?\s*(?:" + NUM + r"\s*)?(?:lpa|lakhs? per annum|lakhs? p\.?a|lakhs? a year|lakhs? annually)", t)
    if m:
        return round(_num(m.group(2) or m.group(1)) * 100000 / 12)
    m = re.search(NUM + r"\s*(?:-|to)?\s*(?:" + NUM + r"\s*)?lakhs?\s*" + PER_MONTH, t)
    if m:
        return round(_num(m.group(2) or m.group(1)) * 100000)
    m = re.search(r"(?:\u20b9|rs\.?|inr)\s*" + NUM + r"(?:\s*(?:-|to)\s*(?:\u20b9|rs\.?|inr)?\s*" + NUM + r")?\s*(?:/-)?\s*(" + PER_MONTH + "|" + PER_YEAR + ")", t)
    if m:
        v = _num(m.group(2) or m.group(1))
        return round(v if re.match(PER_MONTH, m.group(3)) else v / 12)
    m = re.search(r"(\u00a3|\u20ac|\$|gbp|eur|usd|aud|cad|chf|sek|dkk|nok)\s*" + NUM + r"(k)?(?:\s*(?:-|to)\s*(?:\u00a3|\u20ac|\$)?\s*" + NUM + r"(k)?)?\s*(?:\w+\s+){0,2}?(" + PER_MONTH + "|" + PER_YEAR + ")?", t)
    if m and m.group(6):
        v = _num(m.group(4) or m.group(2)) * (1000 if (m.group(5) or m.group(3)) else 1)
        v = v * profile["fx_to_inr"].get(CUR[m.group(1)], 0)
        return round(v if re.match(PER_MONTH, m.group(6)) else v / 12) or None
    return None


def load_profile(path=None):
    """Your profile: J4C_PROFILE, else profile.json in the working folder, else the bundled example."""
    path = path or os.environ.get("J4C_PROFILE") or next(
        (p for p in ("profile.json", os.path.join(HERE, "profile.example.json")) if os.path.exists(p)), None)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def key(item):
    """One stable key per posting (company and title), so one job found by two sources is stored once."""
    slug = f"{_slug(item.get('employer'))}_{_slug(item.get('title'))}"
    if len(slug) > 80:
        slug = slug[:70] + "-" + hashlib.sha1(slug.encode()).hexdigest()[:8]
    return slug


def _has(terms, text):
    return [t for t in terms if t.strip() and re.search(r"(?<![a-z])" + re.escape(t.lower()), text)]


def _text(item):
    return " ".join(str(item.get(k) or "") for k in ("title", "snippet", "body", "employer", "location")).lower()


def track(item):
    """'phd', 'job', or None when the post is neither."""
    title = item.get("title") or ""
    if NEEDS_PHD.search(title):
        return "job"
    if DOCTORAL.search(title):
        return "phd"
    if JOBLIKE.search(title):
        return "job"
    if PHD_HOSTS.search(item.get("url") or "") or DOCTORAL.search(item.get("snippet") or ""):
        return "phd"  # alert emails often carry only the project title
    return None


def _gate(name, verdict, note):
    return {"gate": name, "verdict": verdict, "note": note}


def _days_until(deadline, today):
    try:
        return (date.fromisoformat(deadline[:10]) - today).days
    except (TypeError, ValueError):
        return None


def _language_gate(text):
    for m in LANG_NEED.finditer(text):
        if not SOFT.search(text[max(0, m.start() - 120): m.end() + 80]):
            return _gate("language", "FAIL", f"{m.group(1).capitalize()} looks required, and it is not one of your working languages")
    return _gate("language", "PASS", "No language beyond English or Hindi required")


def years_needed(text, label=""):
    """Years of experience a post asks for, or None. The first minimum stated counts: in UN and most job posts
    it is the main requirement, and later figures are side conditions ("of which two years in the field").
    A UN grade in the title or job line (label) sets a floor."""
    need = None
    for m in YEARS_NEED.finditer(text):
        word = (m.group(1) or m.group(2) or m.group(3) or "").lower()
        n = int(word) if word.isdigit() else WORDNUM.get(word)
        if n is not None and 0 < n <= 30:
            need = n
            break
    grades = [GRADE_YEARS[g] for g in UN_GRADE.findall(label) if g in GRADE_YEARS]
    if grades:
        need = max(need or 0, max(grades))
    return need


def gates(item, today, profile):
    t, title = _text(item), item.get("title") or ""
    kind, out = track(item), []
    deadline = item.get("deadline")
    days = _days_until(deadline, today) if deadline else None
    if days is not None and days < 0:
        out.append(_gate("deadline", "FAIL", f"Deadline {deadline} has passed"))
    if kind == "job":
        if NEEDS_PHD.search(title) or NEEDS_PHD.search(t):
            out.append(_gate("degree", "FAIL", "Needs a completed PhD"))
        if INTERN.search(title):
            out.append(_gate("career stage", "FAIL", "Internship: below your career stage and your pay floor"))
        need = years_needed(t, f"{title} {item.get('snippet') or ''}")
        have = profile.get("experience_years")
        if need is None and SENIOR.search(title):
            out.append(_gate("experience", "FLAG", "Senior title; years asked not stated"))
        if need is not None and have is not None:
            if need <= have + 1:
                out.append(_gate("experience", "PASS", f"Asks for {need} years; you have about {have}"))
            elif need <= have + 3:
                out.append(_gate("experience", "FLAG", f"Asks for {need} years, above your {have}: a stretch"))
            else:
                out.append(_gate("experience", "FAIL", f"Asks for at least {need} years; you have about {have}"))
        place = (item.get("location") or "") + " " + title
        if NATIONAL_POST.search(title) and not INDIA.search(place):
            out.append(_gate("work rights", "FAIL", "National or local post: open to people of that country"))
        elif REMOTE.search(place) or REMOTE.search(t[:600]):
            out.append(_gate("work rights", "PASS" if not NO_SPONSOR.search(t) else "UNVERIFIED",
                             "Remote; check the countries it hires from" if NO_SPONSOR.search(t) else "Remote role"))
        elif INDIA.search(place):
            cities = [c.lower() for c in profile["location"]["india_cities"]]
            ok = not cities or any(c in place.lower() for c in cities)
            out.append(_gate("work rights", "PASS" if ok else "FAIL",
                             "In India" if ok else "In India, but outside the cities you chose"))
        elif NO_SPONSOR.search(t):
            out.append(_gate("work rights", "FAIL", "Abroad and says it will not sponsor a visa"))
        elif SPONSOR_YES.search(t):
            out.append(_gate("work rights", "PASS", "Abroad; says it sponsors visas or supports relocation"))
        else:
            where = (item.get("location") or "place not given").strip()
            out.append(_gate("work rights", "UNVERIFIED", f"{where}: silence is not permission; check visa sponsorship"))
        posted = item.get("posted_date")
        if posted:
            age = -(_days_until(posted, today) or 0)
            if age > profile["freshness_days"]:
                out.append(_gate("freshness", "FAIL", f"Posted {posted}, over {profile['freshness_days']} days ago"))
        pay = monthly_inr(t, profile)
        in_india = bool(INDIA.search(place)) and not REMOTE.search(place)
        floor = profile.get("pay_floor_inr_month") if in_india else profile.get("pay_floor_abroad_inr_month")
        if pay is None:
            out.append(_gate("pay", "UNVERIFIED", "Pay not stated; ask before applying"))
        elif floor and pay < floor:
            out.append(_gate("pay", "FAIL", f"Pays about Rs {pay:,} a month, under your floor of Rs {floor:,}"))
        else:
            out.append(_gate("pay", "PASS", f"Pays about Rs {pay:,} a month"))
    elif kind == "phd":
        if FEE_LIMIT.search(t):
            out.append(_gate("funding", "FAIL", "Funding or entry reads as limited by nationality or fee status"))
        elif FUND_INTL.search(t):
            out.append(_gate("funding", "PASS", "Says international students are funded or eligible"))
        else:
            out.append(_gate("funding", "UNVERIFIED", "International fees and stipend not confirmed in the post"))
        if days is not None and 0 <= days < profile["deadline_buffer_days"]:
            out.append(_gate("timing", "FLAG", f"{days} days left: you submit 10 days early and referees need 7"))
        elif days is None:
            out.append(_gate("timing", "UNVERIFIED", "Deadline not found; check the post"))
        if ENGLISH_TEST.search(t) and (deadline or "9999") > profile["english_test_valid_until"]:
            out.append(_gate("English test", "FLAG", f"Asks for an English test; yours is valid to {profile['english_test_valid_until']}"))
        if GRADE_BAR.search(t):
            out.append(_gate("eligibility", "FLAG", f"States a grade bar; read their India equivalence ({profile['degrees']})"))
    out.append(_language_gate(t))
    return out


def _clamp(x):
    return max(0, min(100, int(round(x))))


def dims(item, profile, gate_list):
    t, kind = _text(item), track(item)
    title = (item.get("title") or "").lower()
    if kind == "job":
        lanes = [(name, lane["fit"]) for name, lane in profile["job_lanes"].items() if _has(lane["terms"], title)]
        lanes_body = [(name, lane["fit"] - 10) for name, lane in profile["job_lanes"].items() if _has(lane["terms"], t)]
        best = max(lanes + lanes_body, key=lambda x: x[1], default=(None, 35))
        skills = _has(profile["job_skill_terms"], t)
        career = _has(profile["career_terms"], t)
        plus, minus = _has(profile["security_plus"], t), _has(profile["security_minus"], t)
        pay = monthly_inr(t, profile)
        floor = profile.get("pay_floor_inr_month") or 100000
        pay_pts = 0 if pay is None else 30 if pay >= 2 * floor else 20 if pay >= floor else -20
        raw = " ".join(str(item.get(k) or "") for k in ("title", "employer", "snippet"))
        target = [n for n in profile.get("target_employers", [])
                  if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", raw)]
        short = any(g["gate"] == "experience" and g["verdict"] == "FLAG" and g["note"].startswith("Asks for")
                    for g in gate_list)
        d = {"skills": _clamp(35 + 12 * len(skills)), "experience": best[1] - (25 if short else 0),
             "career": _clamp(35 + 12 * len(career) + (15 if target else 0)),
             "security": _clamp(45 + 10 * len(plus) - 20 * len(minus) + pay_pts)}
        strengths = ([f"Matches your {best[0].lower()} work"] if best[0] else []) + \
                    ([f"Skills named: {', '.join(s.strip() for s in skills[:4])}"] if skills else [])
        if target:
            strengths.insert(0, f"Employer on your list: {target[0]}")
        if pay:
            strengths.append(f"Pay about Rs {pay:,} a month")
        gaps = ([f"Short or unpaid terms ({', '.join(minus[:2])})"] if minus else []) + \
               ([] if plus else ["Contract length not stated"])
        return d, strengths, gaps
    core_t, core_b = _has(profile["phd_core_terms"], title), _has(profile["phd_core_terms"], t)
    adj = _has(profile["phd_adjacent_terms"], t)
    raw = " ".join(str(item.get(k) or "") for k in ("title", "snippet", "body"))
    named = [n for n in profile["known_supervisors"] if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", raw)]
    funding = next((g["verdict"] for g in gate_list if g["gate"] == "funding"), "UNVERIFIED")
    grade_flag = any(g["gate"] == "eligibility" for g in gate_list)
    d = {"research": _clamp(30 + 20 * len(core_t) + 8 * min(len(core_b), 3) + 5 * min(len(adj), 4)),
         "supervisor": 90 if named else 60 if SUPERVISOR.search(t) else 40,
         "funding": 90 if funding == "PASS" else 60 if FUND_ANY.search(t) else 35,
         "eligibility": 45 if grade_flag else 75 if MASTERS_OK.search(t) else 65,
         "career": _clamp(40 + 12 * len(_has(profile["phd_career_terms"], t)))}
    strengths = ([f"Topic: {', '.join(dict.fromkeys(core_t + core_b))}"] if core_t or core_b else []) + \
                ([f"Supervisor you know of: {', '.join(named)}"] if named else [])
    return d, strengths, []


def rate(score, profile, cap="COMPETITIVE"):
    b = profile["bands"]
    band = "STRONG" if score >= b["STRONG"] else "COMPETITIVE" if score >= b["COMPETITIVE"] else \
        "STRETCH" if score >= b["STRETCH"] else "LOW"
    order = ["LOW", "STRETCH", "COMPETITIVE", "STRONG"]
    return order[min(order.index(band), order.index(cap))]


def rank(item, today=None, profile=None):
    """Return the ranking fields for one posting. Never changes the item itself."""
    today, profile = today or date.today(), profile or load_profile()
    kind = track(item)
    out = {"key": key(item), "track": kind, "provisional": True}
    if kind is None:
        out.update(gates=[], dims={}, score=0, rating="LOW", strengths=[], gaps=["No role in the title"],
                   why="No role in the title (often only an employer or project name): open it to see what it is.",
                   relevant=False)
        return out
    gate_list = gates(item, today, profile)
    failed = [g for g in gate_list if g["verdict"] == "FAIL"]
    d, strengths, gaps = dims(item, profile, gate_list)
    weights = profile["weights"][kind]
    score = _clamp(sum(d[k] * w for k, w in weights.items()) / sum(weights.values()))
    gaps += [g["note"] for g in gate_list if g["verdict"] in ("UNVERIFIED", "FLAG") and g["note"] not in gaps]
    if failed:
        rating, score = "LOW", 0
        why = "Not scored: " + "; ".join(g["note"] for g in failed) + "."
    else:
        stretch = any(g["gate"] == "experience" and g["verdict"] == "FLAG" for g in gate_list)
        rating = rate(score, profile, cap="STRETCH" if stretch else "COMPETITIVE")
        why = (f"{'PhD' if kind == 'phd' else 'Job'} {score}/100. "
               + (("Strengths: " + "; ".join(strengths) + ". ") if strengths else "")
               + (("Check: " + "; ".join(gaps[:3]) + ".") if gaps else ""))
    relevant = bool(failed) is False and (score >= profile["bands"]["STRETCH"] or bool(strengths))
    out.update(gates=gate_list, dims=d, score=score, rating=rating, strengths=strengths[:3], gaps=gaps[:3],
               why=why.strip(), relevant=relevant, blockers=[g["note"] for g in failed])
    return out
