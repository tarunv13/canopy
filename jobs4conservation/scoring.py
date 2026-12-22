"""Score a post against the profile in config. The result is a first sift for a person to read, not a judgement."""
import re

from . import config

DOCTORAL = re.compile(r"\b(ph\.?\s?d|doctoral|doctorate|doktorand\w*|promovendus|early[- ]stage researcher|studentship)\b", re.I)
NOT_DOCTORAL = re.compile(r"\b(post-?doc\w*|postdoctoral|post-?ph\.?d|professor|lecturer|research fellow|technician|manager|officer|administrator|coordinator)\b", re.I)
LANGS = "swedish|german|dutch|portuguese|finnish|danish|norwegian|french|spanish|italian"
LANG_NEED = re.compile(rf"(?:fluen\w+|proficien\w+|command of|knowledge of|mastery of|speak\w*|skills? in|c1|b2)\W+(?:\w+\W+){{0,5}}?({LANGS})\b", re.I)
SOFT = re.compile(r"advantage|merit|desirable|beneficial|asset|a plus|not required|preferred|welcome", re.I)
FEE_LIMIT = re.compile(
    r"(?:only|solely) (?:be )?(?:open|available|eligible)[^.]{0,30}\b(?:uk|home|eu|eea)\b"
    r"|\b(?:uk|home|eu/eea|eu|eea) (?:students?|applicants?|nationals?|citizens?|residents?) only"
    r"|\bhome (?:fee|fees) (?:status|rate) only"
    r"|\bmust (?:be|hold) (?:a |an )?(?:uk|eu|eea|us) (?:citizen|national|passport)", re.I)


def is_doctoral(title):
    return bool(DOCTORAL.search(title)) and not NOT_DOCTORAL.search(title)


def _words(terms, text):
    return [t for t in terms if re.search(r"\b" + re.escape(t) + r"(?:s|es)?\b", text, re.I)]


def _stems(terms, text):
    return [t for t in terms if re.search(r"\b" + re.escape(t), text, re.I)]


def find_blockers(text):
    found = []
    if FEE_LIMIT.search(text):
        found.append("Funding or entry reads as limited by nationality or fee status")
    for m in LANG_NEED.finditer(text):
        if not SOFT.search(text[max(0, m.start() - 120): m.end() + 80]):
            found.append(f"{m.group(1).capitalize()} language looks required")
            break
    return found


def score(item):
    title, body = item["title"], " ".join([item.get("snippet", ""), item.get("body", "")])
    core_t, adj_t = _words(config.CORE_TERMS, title), _words(config.ADJACENT_TERMS, title)
    core_b, adj_b = _words(config.CORE_TERMS, body), _words(config.ADJACENT_TERMS, body)
    points = 6 * len(core_t) + 2 * len(adj_t) + 2 * min(len(core_b), 4) + min(len(adj_b), 3)
    if _stems(config.OFF_FIELD_STEMS, title):
        points = 0
    blockers = find_blockers(title + " " + body)
    terms = list(dict.fromkeys(core_t + adj_t + core_b + adj_b))[:6]
    if blockers:
        rating = "LOW"
    elif core_t and points >= config.COMPETITIVE_SCORE and re.search(config.SOCIAL_SIGNAL, title, re.I):
        rating = "COMPETITIVE"
    else:
        rating = "STRETCH"
    why = "Matches: " + ", ".join(terms) + "." if terms else "No topic match."
    if blockers:
        why += " " + " ".join(b + "." for b in blockers)
    return {"score": points, "rating": rating, "provisional": True, "why": why, "blockers": blockers,
            "keep": points >= config.MIN_SCORE}
