"""Turn job newsletters into plain records. No network here, so tests can feed in saved text.

Each parser takes the plain-text body (and the subject where the list puts the role there) and
returns records shaped like parsers.record(). Contact details in the mail are never kept: e-mail
addresses and phone numbers are removed from every snippet, because list posts often carry a
private person's address.

Formats supported (all checked against real issues, Dec 2026):
  beehiiv_jobs   numbered lists: "**N - Title**", Organization:, Location:, Salary:, Deadline:, [Apply](url)
                 (Remote Jobs in Sustainability and other beehiiv job letters)
  ecolog_digest  ECOLOG-L daily digest: posts split by a dashed line, "Title by Name (address)"
  listserv_post  one post per mail with the role in the subject, e.g. "[meetyeti] Jobs | Project Fellows"
                 (YETI and other community lists)
  wildlabs       WILDLABS fortnightly digest, "Career Opportunities & Funding" section only
  job_agent      employer job-agent mails (SuccessFactors jobs2web, Workday, iCIMS): "[Title](url/job/...)"
"""
import re

from .parsers import clean, deadline_in_text, parse_date, record

EMAIL = re.compile(r"[\w.+-]+(?:@|\[at\])[\w-]+(?:\.|\[dot\])[\w.\-\[\]]+", re.I)
PHONE = re.compile(r"(?:\+\d{1,3}[\s-]?)?(?:\(?\d{1,5}\)?[\s.-]?){2,5}\d{3,5}")
MONEY_BEFORE = re.compile(r"(rs\.?|inr|₹|\$|€|£|salary|stipend|ctc|pay)\s*:?\s*$", re.I)
URL = re.compile(r"https?://[^\s<>()\"'\]]+")
LIST_INFRA = ("freelists.org", "meetyeti.net", "unsubscribe", "list-manage.com", "community.esa.org/confirm",
              "google.com/url", "mailchi.mp", "beehiiv.com", "facebook.com", "twitter.com", "instagram.com",
              "youtube.com", "x.com/", "doi.org")
ROLE_WORDS = re.compile(r"\b(job|jobs|vacanc|position|post|hiring|recruit|fellow|fellowship|internship|intern|"
                        r"phd|studentship|scholarship|assistantship|officer|associate|coordinator|manager|"
                        r"consultant|analyst|researcher|technician|biologist|lecturer|postdoc)", re.I)
NOT_A_ROLE = re.compile(r"\b(webinar|seminar|course|courses|workshop|conference|summit|symposium|call for "
                        r"(papers|abstracts|pitches)|survey|comments welcome|book|training)\b", re.I)


def _phone(m):
    digits = len(re.sub(r"\D", "", m.group(0)))
    money = MONEY_BEFORE.search(m.string[max(0, m.start() - 12):m.start()])
    return m.group(0) if digits < 9 or money or " - " in m.group(0) else "[phone removed]"


def scrub(text):
    """Remove contact details and squeeze whitespace."""
    text = EMAIL.sub("[address removed]", text or "")
    text = PHONE.sub(_phone, text)
    return clean(text)


def first_link(text, prefer=()):
    links = [u.rstrip(".,;*") for u in URL.findall(text or "")]
    links = [u for u in links if not any(bad in u for bad in LIST_INFRA)]
    for host in prefer:
        for u in links:
            if host in u:
                return u
    return links[0] if links else ""


def beehiiv_jobs(text, subject=""):
    out = []
    pattern = re.compile(
        r"\*\*\s*(\d+(?:\s*to\s*\d+)?)\s*-\s*(?P<title>.+?)\s*\*\*.*?\n"
        r"(?P<fields>(?:(?:Organi[sz]ation|Location|Salary|Budget|Deadline):[^\n]*\n)+)"
        r"\s*\[Apply\]\((?P<url>[^)\s]+)\)", re.I)
    for m in pattern.finditer(text or ""):
        fields = dict(re.findall(r"(Organi[sz]ation|Location|Salary|Budget|Deadline):\s*([^\n]*)", m.group("fields"), re.I))
        fields = {k.lower().replace("organisation", "organization"): v.strip() for k, v in fields.items()}
        pay = fields.get("salary") or fields.get("budget") or ""
        deadline_text = fields.get("deadline", "")
        snippet = "; ".join(f"{k.title()}: {v}" for k, v in fields.items() if v)
        out.append(record(m.group("title").strip("* "), m.group("url"), employer=fields.get("organization", ""),
                          location=fields.get("location", ""), deadline=parse_date(deadline_text) if re.search(r"\d", deadline_text) else None,
                          snippet=scrub(snippet), body=scrub(f"{m.group('title')} {snippet} {pay}")))
    return out


def ecolog_digest(text, subject=""):
    out = []
    for block in re.split(r"\n-{20,}\n", text or ""):
        m = re.search(r"^Date:[^\n]*\n(?P<head>.+?)\n\s*\n(?P<body>.*)$", block.strip(), re.S | re.M)
        if not m:
            continue
        head = clean(m.group("head"))
        title = re.sub(r"\s+by\s+[^()]+(?:\([^)]*\))?\s*$", "", head).strip()
        body = m.group("body")
        if not ROLE_WORDS.search(title) or NOT_A_ROLE.search(title):
            continue
        url = first_link(body, prefer=("/job", "jobs", "career", "vacanc", "findaphd", "jobs.ac.uk"))
        out.append(record(title, url or "https://community.esa.org/", deadline=deadline_in_text(body),
                          snippet=scrub(body)[:280], body=scrub(body)[:4000]))
    return out


def listserv_post(text, subject="", archive="https://www.freelists.org/"):
    """One post per mail; the list tag and category sit in the subject: "[list] Jobs | Role | Project"."""
    parts = [p.strip() for p in re.sub(r"^\s*(re|fw|fwd):\s*", "", subject or "", flags=re.I).split("|")]
    head = re.sub(r"^\[[^\]]+\]\s*", "", parts[0]) if parts else ""
    if not ROLE_WORDS.search(subject or "") or NOT_A_ROLE.search(head):
        return []
    title = " | ".join(p for p in ([head] if not re.fullmatch(r"jobs?|vacanc\w*|opportunit\w*", head, re.I) else [])
                       + parts[1:] if p) or head
    body = text or ""
    body = body.split("---------- Forwarded message", 1)[-1]
    url = first_link(body, prefer=("career", "job", "vacanc", "recruit", "apply"))
    return [record(title, url or archive, deadline=deadline_in_text(body),
                   snippet=scrub(body)[:280], body=scrub(body)[:4000])]


def wildlabs(text, subject=""):
    m = re.search(r"\*\*\s*Career Opportunities[^\n]*\n(.*?)(?:\n\*\*\s|\Z)", text or "", re.S)
    if not m:
        return []
    out = []
    for line in re.findall(r"^\*\s+(.+?\(https?://[^)]+\))\s*$", m.group(1), re.M):
        lm = re.match(r"(?P<title>.+?)\s*\((?P<url>https?://[^)]+)\)$", line)
        if not lm or "/career-opportunity/" not in lm.group("url"):
            continue
        title, _, employer = lm.group("title").rpartition(", ")
        out.append(record(title or lm.group("title"), lm.group("url"), employer=employer if title else "",
                          snippet="WILDLABS career opportunity"))
    return out


def job_agent(text, subject=""):
    out = []
    for title, url in re.findall(r"\[([^\]]{6,160})\]\((https?://[^)\s]+)\)", text or ""):
        if re.search(r"/job/|/jobs/\d|JobDetail|JobPosting|myworkdayjobs|icims\.com/jobs", url, re.I):
            out.append(record(title, url))
    return out


PARSERS = {"beehiiv_jobs": beehiiv_jobs, "ecolog_digest": ecolog_digest, "listserv_post": listserv_post,
           "wildlabs": wildlabs, "job_agent": job_agent}


def parse(kind, text, subject="", archive=None):
    if kind == "listserv_post" and archive:
        return listserv_post(text, subject, archive)
    return PARSERS[kind](text, subject)
