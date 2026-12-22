"""Newsletter parsers, fed with made-up issues in the same layout as the real ones."""
from email.message import EmailMessage

from jobs4conservation import mail, newsletters, ranking

BEEHIIV = """# 12 Remote Jobs in Sustainability

**1 - Impact Assessment and Evaluation Manager**
Organization: Example Advisory
Location: Remote (worldwide)
Salary: €60k - 70k / year
Deadline: On a rolling basis
[Apply](https://example.org/jobs/123)

==_**#ad**_==
### Some advert
[Get the guide](https://ads.example.com/x)

**20 to 31 - Conservation Reporting Fellowship** [12 roles]
Organization: Example News
Location: Remote (tropical countries)
Salary: US $500 / month
Deadline: 5 February 2027
[Apply](https://example.org/fellowship)
"""

ECOLOG = """ Fully funded PhD scholarship - values of a river plant, Jane Doe
 ONLINE COURSE: Insect identification, Course Team

----------------------------------------------------------------------

Date: 16 Dec 2026 16:44 EST
Fully funded PhD scholarship - values of a river plant by Jane Doe (jane.doe@uni.example.ac.nz)

A transdisciplinary PhD on cultural and ecological values.
Funding: fully funded with a stipend plus tuition fees.
Application deadline: 31 January 2027.
Details: https://uni.example.ac.nz/phd-river.pdf
Enquiries: jane.doe@uni.example.ac.nz or +64 3 369 3999

------------------------------

Date: 16 Dec 2026 18:30 EST
ONLINE COURSE: Insect identification by Course Team (info@course.example)

Learn insect identification. https://course.example/insects

------------------------------

Date: 17 Dec 2026 10:58 EST
Two Postdoctoral Positions - Wetland Carbon by John Roe (john@uni.example.edu)

See https://uni.wd5.myworkdayjobs.com/Careers/job/Hall/Postdoc_2026-1
"""

YETI_BODY = """Forwarded by Team YETI <https://www.meetyeti.net/>
S <https://www.freelists.org/list/meetyeti>ubscribe

---------- Forwarded message ---------
From: A Foundation <someone@gmail.com>

The Centre invites applications for Project Fellow positions under its Biodiversity Assessment Project.
Eligibility: Graduate or postgraduate in Zoology, Wildlife Biology or Environmental Science.
Send your CV to apply.person@gmail.com
Last Date for Application: 18 December 2026
Contact: +91 97470 36984
www.foundation.example.net https://foundation.example.net/careers
"""

WILDLABS = """** The Inventory
------------------------------------------------------------
* Movebank (https://wildlabs.net/en/inventory/products/movebank) | Data

** Career Opportunities & Funding
------------------------------------------------------------
New and updated:
* IoT Platform Engineer, Conservation X Labs (https://wildlabs.net/en/career-opportunity/iot-platform-engineer)
* Funding for Emerging Areas, Accelerator ($10,000) (https://wildlabs.net/en/funding-opportunity/funding-x)
* Conservation Technology Officer, Six Rivers Africa (https://wildlabs.net/en/career-opportunity/ct-officer)

** What is WILDLABS?
"""

AGENT = """*Your Job Agent (Human Dimensions Research Coordinator) matched the following jobs.*
[Post Doc Research Associate](https://careers.example.edu/job/Post-Doc-Research-Associate/45546-en_US/?from=email)
[Facilities Assistant](https://careers.example.edu/job/Facilities-Assistant/45301-en_US/?from=email)
[Change the job agent frequency.](https://career8.successfactors.com/careers?site=&company=x)
"""


def test_beehiiv_reads_fields_and_skips_ads():
    items = newsletters.beehiiv_jobs(BEEHIIV)
    assert [i["title"] for i in items] == ["Impact Assessment and Evaluation Manager",
                                           "Conservation Reporting Fellowship"]
    first = items[0]
    assert first["employer"] == "Example Advisory" and first["location"] == "Remote (worldwide)"
    assert first["url"] == "https://example.org/jobs/123"
    assert items[1]["deadline"] == "2027-02-05"


def test_beehiiv_salary_feeds_the_pay_gate():
    item = newsletters.beehiiv_jobs(BEEHIIV)[0]
    assert ranking.monthly_inr(ranking._text(item), ranking.load_profile()) > 100000


def test_ecolog_keeps_roles_drops_courses_and_scrubs_contacts():
    items = newsletters.ecolog_digest(ECOLOG)
    titles = [i["title"] for i in items]
    assert titles == ["Fully funded PhD scholarship - values of a river plant",
                      "Two Postdoctoral Positions - Wetland Carbon"]
    phd = items[0]
    assert phd["deadline"] == "2027-01-31"
    assert phd["url"] == "https://uni.example.ac.nz/phd-river.pdf"
    assert "@" not in phd["body"] and "369 3999" not in phd["body"]
    assert "myworkdayjobs" in items[1]["url"]


def test_listserv_post_reads_role_from_subject():
    items = newsletters.listserv_post(YETI_BODY, "[meetyeti] Jobs | Project Fellows | Biodiversity Assessment Project")
    assert len(items) == 1
    post = items[0]
    assert post["title"] == "Project Fellows | Biodiversity Assessment Project"
    assert post["deadline"] == "2026-12-18"
    assert post["url"] == "https://foundation.example.net/careers"
    assert "gmail.com" not in post["body"] and "36984" not in post["body"]


def test_listserv_post_skips_events():
    assert newsletters.listserv_post("Join us online.", "[meetyeti] Webinar | Birds of the Thar") == []


def test_wildlabs_takes_only_career_posts():
    items = newsletters.wildlabs(WILDLABS)
    assert [(i["title"], i["employer"]) for i in items] == [
        ("IoT Platform Engineer", "Conservation X Labs"), ("Conservation Technology Officer", "Six Rivers Africa")]


def test_job_agent_keeps_job_links_only():
    items = newsletters.job_agent(AGENT)
    assert [i["title"] for i in items] == ["Post Doc Research Associate", "Facilities Assistant"]


def test_mail_dispatch_checks_subject_and_tags_source():
    msg = EmailMessage()
    msg["Subject"] = "[meetyeti] Jobs | Project Fellows | Biodiversity Assessment Project"
    msg.set_content(YETI_BODY)
    spec = {"name": "YETI", "from": "freelists.org", "subject": "[meetyeti]", "parser": "listserv_post"}
    items = mail.newsletter_items(msg, spec)
    assert items and items[0]["newsletter"] == "YETI"
    other = EmailMessage()
    other["Subject"] = "[otherlist] Jobs | Something"
    other.set_content(YETI_BODY)
    assert mail.newsletter_items(other, spec) == []


def test_project_fellows_rank_as_wildlife_job():
    item = newsletters.listserv_post(YETI_BODY, "[meetyeti] Jobs | Project Fellows | Biodiversity Assessment Project")[0]
    from datetime import date
    out = ranking.rank(item, today=date(2026, 12, 10))
    assert out["track"] == "job"
    assert any("wildlife and protected areas" in s for s in out["strengths"])


def test_target_employer_is_named():
    from datetime import date
    item = {"title": "Programme Officer, Wildlife Trade", "employer": "TRAFFIC", "location": "New Delhi",
            "snippet": "Full-time role. Salary INR 1,50,000 per month.", "url": "https://example.org/j"}
    out = ranking.rank(item, today=date(2026, 12, 22))
    assert out["strengths"][0] == "Employer on your list: TRAFFIC"
