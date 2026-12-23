"""Turn one listing page into plain records. No network here, so tests can feed in saved markup."""
import re
from datetime import date
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def parse_date(text, today=None):
    """Read 2026-11-19, 8 Nov 2026, 17 Nov '26 or 08 Dec. A date with no year is the next such date."""
    today = today or date.today()
    text = clean(text)
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return m.group(0)
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3})[a-z]*\.?(?:[^\w]{1,3}(\d{4}|\d{2}))?\b", text)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    day, month = int(m.group(1)), MONTHS[m.group(2).lower()]
    try:
        if m.group(3):
            year = int(m.group(3))
            return date(year + 2000 if year < 100 else year, month, day).isoformat()
        found = date(today.year, month, day)
        return (found if found >= today else date(today.year + 1, month, day)).isoformat()
    except ValueError:
        return None


def record(title, url, employer="", location="", deadline=None, snippet="", body=""):
    return {"title": clean(title), "url": url.strip(), "employer": clean(employer), "location": clean(location),
            "deadline": deadline, "snippet": clean(snippet)[:280], "body": body}


def _text(node):
    return clean(node.get_text(" ")) if node else ""


def varbi(html, base):
    out = []
    for tr in BeautifulSoup(html, "html.parser").select("tr"):
        link = tr.select_one("td.pos-title a[href]")
        if link:
            out.append(record(_text(link), urljoin(base, link["href"]), _text(tr.select_one("td.pos-subcompany")),
                              _text(tr.select_one("td.pos-town")), parse_date(_text(tr.select_one("td.pos-ends")))))
    return out


def delft(html, base):
    out = []
    for tr in BeautifulSoup(html, "html.parser").select("tr.data-row"):
        link = tr.select_one("a.jobTitle-link[href]")
        if link:
            out.append(record(_text(link), urljoin(base, link["href"]), "TU Delft", "Delft, Netherlands",
                              parse_date(_text(tr)),
                              _text(tr.select_one(".jobFacility") or tr.select_one(".jobDepartment"))))
    return out


def academictransfer(html, base):
    out = []
    for art in BeautifulSoup(html, "html.parser").select("article"):
        link, head = art.select_one('a[href*="/jobs/"]'), art.select_one("h3")
        if not (link and head):
            continue
        parts = [clean(s) for s in art.stripped_strings]
        deadline, place, employer = None, "", ""
        if "Deadline" in parts and parts.index("Deadline") + 1 < len(parts):
            deadline = parse_date(parts[parts.index("Deadline") + 1])
        if "Published" in parts:
            place, employer = (parts[parts.index("Published") + 2:] + ["", ""])[:2]
        out.append(record(_text(head), urljoin(base, link["href"]), employer, place, deadline, _text(art.select_one("p"))))
    return out


def euraxess(html, base):
    out = []
    for art in BeautifulSoup(html, "html.parser").select("article"):
        stamp = art.select_one(".id-Application-Deadline time[datetime]")
        link = art.select_one('h3 a[href*="/jobs/"]') or art.select_one('a[href*="/jobs/"]:not([href*="search"])')
        if not (stamp and link):
            continue
        out.append(record(_text(link), urljoin(base, link["href"]),
                          _text(art.select_one(".ecl-content-block__primary-meta-item")),
                          _text(art.select_one(".id-Work-Locations .ecl-text-standard")),
                          stamp["datetime"][:10], _text(art.select_one(".ecl-content-block__description"))))
    return out


def jobsac(html, base, today=None):
    out = []
    for res in BeautifulSoup(html, "html.parser").select("div.j-search-result__result"):
        link = res.select_one('.j-search-result__text a[href^="/job/"]')
        if not link:
            continue
        place = next((_text(d)[9:].strip() for d in res.select(".j-search-result__text > div")
                      if _text(d).startswith("Location:")), "")
        out.append(record(_text(link), urljoin(base, link["href"]), _text(res.select_one(".j-search-result__employer")),
                          place, parse_date(_text(res.select_one(".j-search-result__date--blue")), today),
                          _text(res.select_one(".j-search-result__info"))))
    return out


def nature(html, base):
    out = []
    for li in BeautifulSoup(html, "html.parser").select("li.lister__item"):
        link = li.select_one("h3.lister__header a[href]")
        if link:
            out.append(record(_text(link), urljoin(base, link["href"].strip()).split("?")[0],
                              _text(li.select_one(".lister__meta-item--recruiter")),
                              _text(li.select_one(".lister__meta-item--location")), None,
                              _text(li.select_one(".lister__description"))))
    return out


def platsbanken(payload):
    out = []
    for hit in payload.get("hits", []):
        body = (hit.get("description") or {}).get("text") or ""
        place = (hit.get("workplace_address") or {}).get("municipality") or ""
        out.append(record(hit.get("headline", ""), hit.get("webpage_url") or "",
                          (hit.get("employer") or {}).get("name", ""), f"{place}, Sweden".strip(", "),
                          (hit.get("application_deadline") or "")[:10] or None, body[:280], body))
    return out


def bluesky(payload, announces, max_age_days, today=None):
    """Public posts that announce an opening. The post is only a pointer: the reader follows it to the advert."""
    today = today or date.today()
    out = []
    for post in payload.get("posts", []):
        text = (post.get("record") or {}).get("text") or ""
        handle = (post.get("author") or {}).get("handle") or ""
        rkey = (post.get("uri") or "").rsplit("/", 1)[-1]
        posted = (post.get("indexedAt") or "")[:10]
        if not (text and handle and rkey and posted) or not re.search(announces, text, re.I):
            continue
        if (today - date.fromisoformat(posted)).days > max_age_days:
            continue
        rec = record(clean(text)[:200], f"https://bsky.app/profile/{handle}/post/{rkey}", f"Bluesky post by {handle}",
                     "", deadline_in_text(text, date.fromisoformat(posted)), text, text)
        rec["links"] = post_links(post)
        out.append(rec)
    return out


def post_links(post):
    """The web links a Bluesky post carries: in its text, its link facets and its link card."""
    rec = post.get("record") or {}
    links = re.findall(r"https?://[^\s)\]]+", rec.get("text") or "")
    for facet in rec.get("facets") or []:
        links += [f["uri"] for f in facet.get("features") or [] if f.get("uri")]
    external = ((rec.get("embed") or {}).get("external") or {}).get("uri")
    return sorted(set(links + ([external] if external else [])))


def alert_links(html, hosts):
    """Pull job links out of one alert email. Only title and link are kept, never the mail text."""
    out = []
    for link in BeautifulSoup(html, "html.parser").select("a[href]"):
        title, href = _text(link), link["href"]
        if "google.com/url" in href:  # Google Alerts wraps each link in a redirect
            query = parse_qs(urlparse(href).query)
            href = (query.get("url") or query.get("q") or [href])[0]
        if 15 <= len(title) <= 200 and any(h in href for h in hosts):
            out.append(record(title, href))
    return out


def day_month_year(text):
    """Read 10/1/2027 as 10 January 2027 (the UN and UNESCO order)."""
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", text or "")
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat() if m else None
    except ValueError:
        return None


def unesco(html, base):
    """UNESCO careers search (SAP SuccessFactors): one table row per post; the fifth column is the closing date."""
    out = []
    for row in BeautifulSoup(html, "html.parser").select("tr.data-row"):
        link = row.select_one("a.jobTitle-link[href]")
        if not link:
            continue
        kind = " · ".join(t for t in (_text(row.select_one(".jobFacility")), _text(row.select_one(".jobDepartment"))) if t)
        out.append(record(_text(link), urljoin(base, link["href"]), "UNESCO",
                          _text(row.select_one("td.colLocation .jobLocation")),
                          day_month_year(_text(row.select_one("td.colShifttype"))), kind))
    return out


# UN job descriptions carry long standard sections (competencies, assessment, staff rules, a no-fee notice)
# that are the same on every post. Ranked on them, nearly every UN post matched the profile's skills and career terms,
# so only the sections that describe this job are kept for ranking.
UN_KEEP = re.compile(r"responsibilit|result of service|education|work experience|qualification|expected duration|"
                     r"languages|special notice|work location", re.I)


def un_body(description):
    soup = BeautifulSoup(description or "", "html.parser")
    items = soup.select("div.jobPostingItem")
    if not items:
        return visible_text(description or "")
    kept = []
    for it in items:
        head = _text(it.select_one(".jobPostingItemTitle"))
        if UN_KEEP.search(head):
            kept.append(f"{head}: {_text(it.select_one('.jobPostingItemContent'))}")
    return clean(" ".join(kept))


def un_careers(payload):
    """UN Careers (careers.un.org) public list: every Secretariat opening, with its full text."""
    out = []
    for jo in (payload.get("data") or {}).get("list", []):
        if not jo.get("jobId"):
            continue
        dept = (jo.get("dept") or {}).get("name", "")
        places = ", ".join(clean(d.get("description", "")).title() for d in jo.get("dutyStation") or [])
        family = (jo.get("jf") or {}).get("Name", "")
        body = un_body(jo.get("jobDescription"))
        out.append(record(jo.get("postingTitle") or jo.get("jobTitle", ""),
                          f"https://careers.un.org/jobSearchDescription/{jo['jobId']}?language=en",
                          f"United Nations, {dept}" if dept else "United Nations", places,
                          (jo.get("endDate") or "")[:10] or None,
                          " · ".join(t for t in (jo.get("jobLevel") or "", family) if t), body[:20000]))
    return out


def workable(payload):
    """An employer's public Workable widget feed (CIMMYT). A post listed in several towns is kept once."""
    out, seen = [], set()
    for job in payload.get("jobs", []):
        url = job.get("url") or job.get("shortlink") or ""
        if not url or url in seen:
            continue
        seen.add(url)
        place = ", ".join(t for t in (job.get("city"), job.get("country")) if t)
        body = visible_text(job.get("description") or "")
        out.append(record(job.get("title", ""), url, payload.get("name", ""), place, None,
                          job.get("department") or "", body[:20000]))
    return out


def sitemap_urls(xml, pattern):
    return [u.strip() for u in re.findall(r"<loc>([^<]+)</loc>", xml) if re.search(pattern, u, re.I)]


def sitemap_posts(xml, pattern, employer):
    """Posts named in a sitemap (UNICEF). Its post pages sit behind a bot check, so the title and country come
    from the address itself and the page is never opened here; the reader opens it."""
    out = []
    for url in sitemap_urls(xml, pattern):
        slug = url.rstrip("/").rsplit("/", 1)[-1]
        words = re.sub(r"\b\d{5,}\b", "", slug.replace("-", " "))
        title = clean(words)[:1].upper() + clean(words)[1:]
        out.append(record(title, url, employer, country_in_slug(slug), None, "", title))
    return out


# Country names as they appear in post addresses (lower case, words joined by spaces), with the name to show.
# The longest names come first so "state of palestine" wins over "palestine" and "south sudan" over "sudan".
COUNTRIES = {
    "afghanistan": "Afghanistan", "albania": "Albania", "algeria": "Algeria", "angola": "Angola", "argentina": "Argentina",
    "armenia": "Armenia", "australia": "Australia", "austria": "Austria", "azerbaijan": "Azerbaijan", "bangladesh": "Bangladesh",
    "belarus": "Belarus", "belgium": "Belgium", "belize": "Belize", "benin": "Benin", "bhutan": "Bhutan", "bolivia": "Bolivia",
    "bosnia and herzegovina": "Bosnia and Herzegovina", "botswana": "Botswana", "brazil": "Brazil", "bulgaria": "Bulgaria",
    "burkina faso": "Burkina Faso", "burundi": "Burundi", "cabo verde": "Cabo Verde", "cambodia": "Cambodia",
    "cameroon": "Cameroon", "canada": "Canada", "central african republic": "Central African Republic", "chad": "Chad",
    "chile": "Chile", "china": "China", "colombia": "Colombia", "comoros": "Comoros", "congo": "Congo",
    "democratic republic of the congo": "DR Congo", "democratic republic of congo": "DR Congo", "drc": "DR Congo",
    "costa rica": "Costa Rica", "cote d ivoire": "Cote d'Ivoire", "croatia": "Croatia", "cuba": "Cuba", "denmark": "Denmark",
    "djibouti": "Djibouti", "dominican republic": "Dominican Republic", "ecuador": "Ecuador", "egypt": "Egypt",
    "el salvador": "El Salvador", "equatorial guinea": "Equatorial Guinea", "eritrea": "Eritrea", "eswatini": "Eswatini",
    "ethiopia": "Ethiopia", "fiji": "Fiji", "finland": "Finland", "france": "France", "gabon": "Gabon", "gambia": "Gambia",
    "georgia": "Georgia", "germany": "Germany", "ghana": "Ghana", "greece": "Greece", "guatemala": "Guatemala",
    "guinea": "Guinea", "guinea bissau": "Guinea-Bissau", "guyana": "Guyana", "haiti": "Haiti", "honduras": "Honduras",
    "hungary": "Hungary", "india": "India", "indonesia": "Indonesia", "iran": "Iran", "iraq": "Iraq", "ireland": "Ireland",
    "italy": "Italy", "jamaica": "Jamaica", "japan": "Japan", "jordan": "Jordan", "kazakhstan": "Kazakhstan", "kenya": "Kenya",
    "kosovo": "Kosovo", "kyrgyzstan": "Kyrgyzstan", "lao": "Laos", "laos": "Laos", "lao people s democratic republic": "Laos",
    "lebanon": "Lebanon", "lesotho": "Lesotho", "liberia": "Liberia", "libya": "Libya", "madagascar": "Madagascar",
    "malawi": "Malawi", "malaysia": "Malaysia", "maldives": "Maldives", "mali": "Mali", "mauritania": "Mauritania",
    "mexico": "Mexico", "moldova": "Moldova", "mongolia": "Mongolia", "montenegro": "Montenegro", "morocco": "Morocco",
    "mozambique": "Mozambique", "myanmar": "Myanmar", "namibia": "Namibia", "nepal": "Nepal", "netherlands": "Netherlands",
    "nicaragua": "Nicaragua", "niger": "Niger", "nigeria": "Nigeria", "north macedonia": "North Macedonia", "norway": "Norway",
    "oman": "Oman", "pakistan": "Pakistan", "palestine": "State of Palestine", "state of palestine": "State of Palestine",
    "panama": "Panama", "papua new guinea": "Papua New Guinea", "paraguay": "Paraguay", "peru": "Peru",
    "philippines": "Philippines", "poland": "Poland", "portugal": "Portugal", "qatar": "Qatar", "romania": "Romania",
    "rwanda": "Rwanda", "samoa": "Samoa", "saudi arabia": "Saudi Arabia", "senegal": "Senegal", "serbia": "Serbia",
    "sierra leone": "Sierra Leone", "solomon islands": "Solomon Islands", "somalia": "Somalia", "south africa": "South Africa",
    "south sudan": "South Sudan", "spain": "Spain", "sri lanka": "Sri Lanka", "sudan": "Sudan", "suriname": "Suriname",
    "sweden": "Sweden", "switzerland": "Switzerland", "syria": "Syria", "syrian arab republic": "Syria",
    "tajikistan": "Tajikistan", "tanzania": "Tanzania", "thailand": "Thailand", "timor leste": "Timor-Leste", "togo": "Togo",
    "tunisia": "Tunisia", "turkey": "Turkiye", "turkiye": "Turkiye", "turkmenistan": "Turkmenistan", "uganda": "Uganda",
    "ukraine": "Ukraine", "united arab emirates": "United Arab Emirates", "united kingdom": "United Kingdom",
    "united states": "United States", "usa": "United States", "uruguay": "Uruguay", "uzbekistan": "Uzbekistan",
    "vanuatu": "Vanuatu", "venezuela": "Venezuela", "viet nam": "Vietnam", "vietnam": "Vietnam", "yemen": "Yemen",
    "zambia": "Zambia", "zimbabwe": "Zimbabwe",
}


def country_in_slug(slug):
    """The country a post address names, read from its last mention (UNICEF ends its addresses with the country,
    but a long address is cut short, so "state-of" or "re" can be the last word). Empty when none is named."""
    words = " " + re.sub(r"[^a-z]+", " ", slug.lower()).strip() + " "
    best, at = "", -1
    for name in sorted(COUNTRIES, key=len, reverse=True):
        pos = words.rfind(" " + name + " ")
        if pos > at:
            best, at = COUNTRIES[name], pos
    return best


PARSERS = {"varbi": varbi, "delft": delft, "academictransfer": academictransfer, "euraxess": euraxess,
           "jobsac": jobsac, "nature": nature, "unesco": unesco}


def visible_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript"]):
        tag.decompose()
    return clean(soup.get_text(" "))


def deadline_in_text(text, today=None):
    m = re.search(r"(?:application deadline|closing date|closes|deadline|last application date|apply by|"
                  r"last date(?: for| of| to)?(?: application| applying| apply| submission)?s?)\W{0,4}(.{0,40})",
                  text, re.I)
    return parse_date(m.group(1), today) if m else None
