"""Everything a person would want to change lives here: sources, topics, blockers."""

UA = "jobs4conservation/1.0 (+https://github.com/tarunv13/jobs4conservation)"

AT = "https://www.academictransfer.com/en/jobs/?q={q}"
# The site ignores ?keywords=; only this filter form changes the results (checked 4 Nov 2026).
EURAXESS = "https://euraxess.ec.europa.eu/jobs/search?f%5B0%5D=keywords%3A{q}"
JOBSAC = "https://www.jobs.ac.uk/search/?keywords={q}"
NATURE = "https://www.nature.com/naturecareers/jobs/rss?keywords={q}"

# min_items: a run below this count is reported as a broken source, not as a quiet week.
SOURCES = {
    "platsbanken": {"kind": "platsbanken", "queries": ["PhD student", "doktorand"], "min_items": 20},
    "uef_varbi": {"kind": "varbi", "urls": ["https://uef.varbi.com/en/"], "min_items": 1},
    "tu_delft": {"kind": "delft", "urls": ["https://careers.tudelft.nl/search/?q=PhD&locale=en_GB"], "min_items": 5},
    "academictransfer": {"kind": "academictransfer", "template": AT, "min_items": 5,
                         "queries": ["PhD conservation", "PhD biodiversity social", "PhD sustainability behaviour",
                                     "PhD environmental communication", "PhD science communication"]},
    "euraxess": {"kind": "euraxess", "template": EURAXESS, "min_items": 5,
                 "queries": ["conservation", "biodiversity", "wildlife", "sustainability", "communication"]},
    "jobs_ac_uk": {"kind": "jobsac", "template": JOBSAC, "min_items": 3,
                   "queries": ["PhD conservation", "PhD environmental behaviour", "PhD science communication",
                               "PhD biodiversity"]},
    # Jobs (from 22 Dec 2026): research, evaluation and consulting posts; ranking.py gates visa and pay.
    "jobs_ac_uk_jobs": {"kind": "jobsac", "template": JOBSAC, "min_items": 3,
                        "queries": ["monitoring and evaluation", "impact evaluation", "behaviour change research",
                                    "research associate conservation", "biodiversity consultant",
                                    "wildlife trade analyst"]},
    "bluesky": {"kind": "bluesky", "min_items": 1,
                "queries": ["PhD position conservation", "PhD position biodiversity", "PhD position wildlife",
                            "PhD position environmental behaviour", "PhD studentship conservation",
                            "PhD position science communication", "PhD position sustainability social"]},
    "nature_careers": {"kind": "nature", "template": NATURE, "min_items": 3,
                       "queries": ["phd conservation", "phd biodiversity", "phd sustainability"]},
}

# Only mail from these senders is ever opened. Nothing else in the inbox is read.
ALERT_SENDERS = ["findaphd.com", "academicpositions.com", "jobs.ac.uk", "euraxess.ec.europa.eu",
                 "jobalerts-noreply@linkedin.com", "googlealerts-noreply@google.com"]
ALERT_LINK_HOSTS = ["findaphd.com", "academicpositions.com", "jobs.ac.uk", "euraxess.ec.europa.eu",
                    "linkedin.com/comm/jobs", "linkedin.com/jobs"]
# Job newsletters and list digests. Each is read only from its own sender (and subject, where the
# list shares a sender with others), then handed to one parser in newsletters.py.
NEWSLETTERS = [
    {"name": "YETI (India wildlife list)", "from": "freelists.org", "subject": "[meetyeti]", "parser": "listserv_post",
     "archive": "https://www.freelists.org/archive/meetyeti"},
    {"name": "ECOLOG-L digest (ESA)", "from": "community.esa.org", "subject": "Ecolog-L", "parser": "ecolog_digest"},
    {"name": "Remote Jobs in Sustainability", "from": "remote-jobs-in-sustainability@mail.beehiiv.com",
     "subject": "", "parser": "beehiiv_jobs"},
    {"name": "WILDLABS digest", "from": "community@wildlabs.net", "subject": "Digest", "parser": "wildlabs"},
    {"name": "Employer job agents", "from": "jobs2web.com", "subject": "", "parser": "job_agent"},
]
# A social post counts only if it announces something open, not "I defended my PhD".
ANNOUNCES = r"position|studentship|scholarship|vacanc|hiring|apply|applications|fully funded|recruit|looking for"
SOCIAL_MAX_AGE_DAYS = 30

CORE_TERMS = [
    "conservation", "wildlife", "biodiversity", "human-wildlife", "behaviour change", "behavior change",
    "pro-environmental", "environmental behaviour", "environmental behavior", "environmental communication",
    "science communication", "social marketing", "conservation marketing", "demand reduction", "wildlife trade",
    "plastic pollution", "single-use plastic", "environmental education", "nature documentary", "wildlife film",
    "impact evaluation",
]
ADJACENT_TERMS = [
    "sustainability", "environmental social science", "environmental policy", "environmental governance",
    "environmental justice", "environmental psychology", "consumer behaviour", "consumer behavior", "nudge",
    "framing", "news media", "citizen science", "field experiment", "randomised", "randomized", "science for policy",
    "serious game", "art-science", "public engagement", "plastic", "landscape governance", "social science",
]
# A title with one of these stems is a different discipline, whatever the body mentions.
OFF_FIELD_STEMS = [
    "aerospace", "aircraft", "catalys", "quantum", "semiconductor", "genomic", "protein", "photonic", "battery",
    "turbine", "molecular", "biochem", "microbio", "machine learning", "robot", "medicine", "clinical", "cancer",
    "physics", "polymer", "electr", "mechanical", "horticultur", "cropping", "energy conservation",
]

# COMPETITIVE also needs one of these in the title: the example profile is the social side of conservation, not ecology alone.
SOCIAL_SIGNAL = r"behavio|social|communicat|marketing|policy|policies|governance|psycholog|human|public|engagement|education|media|film|art"
# Topic terms stay English on purpose: a Swedish-only advert normally means the post runs in Swedish.

MIN_SCORE = 4           # below this, a post stays out of the digest and the tracker
COMPETITIVE_SCORE = 10  # with a core term in the title; the pipeline never awards STRONG

WATCH_TOPICS = [
    "conservation marketing", "conservation behaviour change intervention", "wildlife demand reduction campaign",
    "pro-environmental behaviour intervention field experiment", "environmental communication media framing nature",
    "wildlife documentary film conservation attitudes", "art and environmental conservation",
    "human-wildlife coexistence social science", "digital conservation social media wildlife",
    "environmental education evaluation plastic behaviour",
]
WATCH_COUNTRIES = ["GB", "NL", "CH", "FI", "SE", "DE", "AT", "DK", "NO", "AU", "NZ", "CA"]
WATCH_TOP_N = 10
# People you already know, so they do not take up places in the monthly list.
WATCH_KNOWN = []
