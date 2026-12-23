from datetime import date

from jobs4conservation import parsers, scoring, watch
from jobs4conservation.run import digest_text, health_entry

TODAY = date(2026, 11, 4)


def test_dates():
    assert parsers.parse_date("8 Nov 2026") == "2026-11-08"
    assert parsers.parse_date("17 Nov ’26") == "2026-11-17"
    assert parsers.parse_date("08 Dec", TODAY) == "2026-12-08"
    assert parsers.parse_date("08 Jan", TODAY) == "2027-01-08"
    assert parsers.parse_date("no date") is None


def test_varbi():
    html = ('<table><tr><td class="pos-title"><a href="https://uef.varbi.com/en/what:job/jobID:1/">Doctoral Researcher</a></td>'
            '<td class="pos-town">Joensuu</td><td class="pos-subcompany">Geography</td><td class="pos-ends"><a>2026-11-10</a></td></tr></table>')
    row = parsers.varbi(html, "https://uef.varbi.com/en/")[0]
    assert (row["title"], row["location"], row["deadline"]) == ("Doctoral Researcher", "Joensuu", "2026-11-10")


def test_jobsac():
    html = ('<div class="j-search-result__result"><div class="j-search-result__text"><a href="/job/D1/phd">PhD Studentship: wild</a>'
            '<div class="j-search-result__employer"><b>University of Exeter</b></div><div>Location: Exeter </div></div>'
            '<span class="j-search-result__date--blue">08 Dec</span></div>')
    row = parsers.jobsac(html, "https://www.jobs.ac.uk/search/", TODAY)[0]
    assert row["url"] == "https://www.jobs.ac.uk/job/D1/phd"
    assert (row["employer"], row["location"], row["deadline"]) == ("University of Exeter", "Exeter", "2026-12-08")


def test_nature_strips_tracking():
    html = ('<ul><li class="lister__item"><h3 class="lister__header"><a href=" /naturecareers/job/1/x/?LinkSource=P "><span>PhD x</span></a></h3>'
            '<span class="lister__meta-item--recruiter">Lab</span></li></ul>')
    row = parsers.nature(html, "https://www.nature.com/naturecareers/jobs/")[0]
    assert row["url"] == "https://www.nature.com/naturecareers/job/1/x/"
    assert row["employer"] == "Lab"


def test_platsbanken():
    row = parsers.platsbanken({"hits": [{"headline": "PhD student", "webpage_url": "https://a.se/1",
                                         "employer": {"name": "SLU"}, "application_deadline": "2026-11-27T23:59:59",
                                         "description": {"text": "Conservation."}}]})[0]
    assert (row["employer"], row["deadline"], row["body"]) == ("SLU", "2026-11-27", "Conservation.")


def test_alert_links_keep_only_allowed_hosts():
    html = ('<a href="https://findaphd.com/x">PhD in Wildlife Conservation</a>'
            '<a href="https://other.com/y">PhD in Something Else</a>')
    assert [r["title"] for r in parsers.alert_links(html, ["findaphd.com"])] == ["PhD in Wildlife Conservation"]


def test_alert_links_unwrap_google_redirects():
    html = '<a href="https://www.google.com/url?rct=j&url=https://www.findaphd.com/phds/project/x/">PhD in Wildlife Conservation</a>'
    assert parsers.alert_links(html, ["findaphd.com"])[0]["url"] == "https://www.findaphd.com/phds/project/x/"


def _post(text, posted="2026-11-02T10:00:00Z"):
    return {"record": {"text": text}, "author": {"handle": "lab.bsky.social"},
            "uri": "at://did:plc:a/app.bsky.feed.post/abc", "indexedAt": posted}


def test_bluesky_keeps_recent_announcements_only():
    posts = {"posts": [_post("Fully funded PhD position in wildlife conservation. Deadline: 8 Dec 2026"),
                       _post("I defended my PhD on wildlife today!"),
                       _post("PhD position in wildlife", "2026-01-01T10:00:00Z")]}
    rows = parsers.bluesky(posts, "position|funded", 30, TODAY)
    assert len(rows) == 1
    assert rows[0]["url"] == "https://bsky.app/profile/lab.bsky.social/post/abc"
    assert rows[0]["deadline"] == "2026-12-08"


def test_bluesky_reads_a_yearless_deadline_from_the_post_date():
    posts = {"posts": [_post("PhD position in wildlife. Deadline: 29 Oct", "2026-10-12T10:00:00Z")]}
    assert parsers.bluesky(posts, "position", 30, TODAY)[0]["deadline"] == "2026-10-29"


def test_doctoral_filter():
    assert scoring.is_doctoral("PhD student in Landscape Governance")
    assert not scoring.is_doctoral("Postdoctoral researcher in conservation")
    assert not scoring.is_doctoral("Lecturer in Conservation (PhD required)")
    assert not scoring.is_doctoral("Communications Manager, Centre for Doctoral Training")


def test_fit_and_off_field():
    good = scoring.score({"title": "PhD on wildlife conservation behaviour change", "body": ""})
    assert good["keep"] and good["rating"] == "COMPETITIVE"
    off = scoring.score({"title": "PhD in protein chemistry", "body": "biodiversity conservation wildlife"})
    assert not off["keep"]


def test_media_does_not_match_mediation():
    assert not scoring.score({"title": "PhD on mediation", "body": ""})["keep"]


def test_blockers():
    assert scoring.find_blockers("Applicants need fluency in Swedish.")
    assert not scoring.find_blockers("Knowledge of Swedish is an advantage.")
    assert not scoring.find_blockers("Desirable qualifications: Good communication skills in Swedish, written and spoken")
    assert scoring.find_blockers("Strong writing skills, with fluency in both Dutch and English.")
    assert scoring.find_blockers("Funding is for UK students only.")
    low = scoring.score({"title": "PhD on wildlife conservation", "body": "Must have fluency in German."})
    assert low["rating"] == "LOW"


def test_ecology_alone_is_not_competitive():
    assert scoring.score({"title": "PhD on biodiversity forecasts", "body": "conservation wildlife"})["rating"] == "STRETCH"


def test_never_strong():
    res = scoring.score({"title": "PhD conservation wildlife biodiversity", "body": "conservation marketing"})
    assert res["rating"] != "STRONG" and res["provisional"]


def test_health_flags_silent_failures():
    cfg = {"min_items": 5}
    assert health_entry("x", cfg, 0, ["403"], 1, 0, {})["status"] == "failed"
    assert health_entry("x", cfg, 2, [], 1, 2, {})["status"] == "too_few"
    assert health_entry("x", cfg, 9, [], 1, 9, {"x": {"consecutive_failures": 2}})["consecutive_failures"] == 0
    assert health_entry("x", cfg, 1, [], 1, 1, {"x": {"consecutive_failures": 2}})["consecutive_failures"] == 3


def test_digest_leads_with_broken_sources():
    text = digest_text(TODAY, [], {"a": {"status": "failed", "items": 0, "errors": ["403"], "consecutive_failures": 2}}, [], 0)
    assert text.index("SOURCES NOT WORKING") < text.index("No new post")


def test_watch_ranks_last_authors_only():
    works = {"t": [{"publication_year": 2026, "display_name": "P", "authorships": [
        {"author_position": "last", "author": {"display_name": "A"},
         "institutions": [{"country_code": "CH", "display_name": "ETH"}]},
        {"author_position": "first", "author": {"display_name": "B"},
         "institutions": [{"country_code": "CH", "display_name": "ETH"}]}]}]}
    assert [p["name"] for p in watch.rank(works, "CH")] == ["A"]


def test_unesco_reads_closing_date_day_first():
    html = ('<table><tr class="data-row"><td class="colTitle"><a class="jobTitle-link" href="/job/New-Delhi-PA/1/">'
            'Programme Assistant</a></td><td class="colLocation"><span class="jobLocation">New Delhi, India</span></td>'
            '<td><span class="jobFacility">Service Contract</span></td><td><span class="jobDepartment">SC6</span></td>'
            '<td class="colShifttype">10/1/2027</td></tr></table>')
    row = parsers.unesco(html, "https://careers.unesco.org/search/")[0]
    assert row["url"] == "https://careers.unesco.org/job/New-Delhi-PA/1/"
    assert (row["employer"], row["location"], row["deadline"]) == ("UNESCO", "New Delhi, India", "2027-01-10")


def test_un_careers_record():
    payload = {"data": {"count": 1, "list": [{"jobId": 7, "postingTitle": "Environmental Affairs Officer, P3",
               "dept": {"name": "UN Environment Programme"}, "dutyStation": [{"description": "NAIROBI"}],
               "endDate": "2027-02-05T04:59:59.000Z", "jobLevel": "P-3", "jf": {"Name": "Environmental Affairs"},
               "jobDescription": "<div class='jobPostingItem'><div class='jobPostingItemTitle'>Responsibilities</div>"
                                 "<div class='jobPostingItemContent'>Work on <b>biodiversity</b> policy.</div></div>"
                                 "<div class='jobPostingItem'><div class='jobPostingItemTitle'>Competencies</div>"
                                 "<div class='jobPostingItemContent'>Communication: research and evaluation.</div></div>"}]}}
    row = parsers.un_careers(payload)[0]
    assert row["url"] == "https://careers.un.org/jobSearchDescription/7?language=en"
    assert (row["location"], row["deadline"]) == ("Nairobi", "2027-02-05")
    assert "biodiversity" in row["body"] and row["employer"] == "United Nations, UN Environment Programme"
    assert "Competencies" not in row["body"] and "evaluation" not in row["body"]


def test_workable_keeps_one_row_per_post():
    job = {"title": "Assistant Wheat Breeder", "url": "https://apply.workable.com/j/F1", "city": "Pusa", "country": "India",
           "description": "<p>Field trials.</p>"}
    rows = parsers.workable({"name": "CIMMYT", "jobs": [job, dict(job, city="Ludhiana")]})
    assert len(rows) == 1 and rows[0]["location"] == "Pusa, India" and rows[0]["employer"] == "CIMMYT"


def test_sitemap_posts_from_the_address():
    xml = ("<urlset><url><loc>https://jobs.unicef.org/jobs/social-behavior-change-specialist-00139933-bhubaneshwar-india</loc></url>"
           "<url><loc>https://jobs.unicef.org/jobs/driver-zagreb-croatia</loc></url></urlset>")
    rows = parsers.sitemap_posts(xml, r"india", "UNICEF")
    assert len(rows) == 1
    assert (rows[0]["title"], rows[0]["location"], rows[0]["employer"]) == \
        ("Social behavior change specialist bhubaneshwar india", "India", "UNICEF")


def test_archive_split_keeps_open_posts_and_files_old_ones():
    from jobs4conservation.run import archive_split
    today = date(2026, 12, 22)
    items = [{"id": "a", "deadline": "2026-12-01"},                       # deadline passed
             {"id": "b", "deadline": "2027-01-10"},                       # still open
             {"id": "c", "last_seen": "2026-10-01"},                      # no deadline, unlisted 82 days
             {"id": "d", "last_seen": "2026-12-15"}]                      # no deadline, listed last week
    keep, gone = archive_split(items, today, 60)
    assert [i["id"] for i in keep] == ["b", "d"]
    assert {(g["id"], g["archive_reason"]) for g in gone} == {("a", "deadline passed"), ("c", "not listed for 60 days")}
    assert all(g["archived_on"] == "2026-12-22" for g in gone)


def test_country_in_slug_reads_long_and_cut_addresses():
    assert parsers.country_in_slug("programme-officer-no-2-ta-364-days-vientiane-lao-apr-open-to-lao-nationals-lao-people-s-democratic-republic") == "Laos"
    assert parsers.country_in_slug("communication-officer-no-1-ta-364-days-east-jerusalem-palestine-mena-state-of-palestine-sop-palestine-state-of") == "State of Palestine"
    assert parsers.country_in_slug("programme-officer-no-2-ft-ha-noi-viet-nam-apr-for-vietnamese-nationals-candidates-who-have-already-applied-do-not-need-to-re") == "Vietnam"
    assert parsers.country_in_slug("social-behavior-change-specialist-00139933-bhubaneshwar-india") == "India"
    assert parsers.country_in_slug("driver-somewhere") == ""


def test_bluesky_post_pointing_to_a_board_post_is_dropped():
    from jobs4conservation.run import bluesky_duplicates
    board = {"id": "a", "source": "academictransfer", "title": "PhD position in low-power edge AI for wildlife monitoring",
              "url": "https://www.academictransfer.com/en/jobs/366593/phd-position-in-low-power-edge-ai-for-wildlife-monitoring/"}
    by_link = {"id": "b", "source": "bluesky", "title": "New PhD on edge computing https://www.academictransfer.com/366593/",
                "url": "https://bsky.app/profile/x/post/1"}
    by_title = {"id": "c", "source": "bluesky", "title": "PhD position in low power edge AI for wildlife monitoring, apply now",
                 "url": "https://bsky.app/profile/y/post/2"}
    other = {"id": "d", "source": "bluesky", "title": "PhD position in amphibian conservation", "url": "https://bsky.app/profile/z/post/3",
              "links": ["https://www.academictransfer.com/999999/"]}
    assert bluesky_duplicates([board, by_link, by_title, other]) == {"b", "c"}


def test_bluesky_keeps_the_links_a_post_carries():
    payload = {"posts": [{"record": {"text": "PhD position open, see link", "facets": [{"features": [{"uri": "https://example.org/job/123456"}]}],
                                     "embed": {"external": {"uri": "https://example.org/card"}}},
                          "author": {"handle": "lab.bsky.social"}, "uri": "at://x/app.bsky.feed.post/abc", "indexedAt": "2026-12-20T10:00:00Z"}]}
    rows = parsers.bluesky(payload, r"phd position", 30, date(2026, 12, 22))
    assert rows[0]["links"] == ["https://example.org/card", "https://example.org/job/123456"]
