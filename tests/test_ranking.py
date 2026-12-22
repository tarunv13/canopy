from datetime import date

from jobs4conservation import ranking

TODAY = date(2026, 12, 22)
P = ranking.load_profile()
P["known_supervisors"] = ["Tom August"]  # an example name for the exact-match test


def rank(title, employer="", location="", body="", deadline=None, **kw):
    item = {"title": title, "employer": employer, "location": location, "body": body, "deadline": deadline}
    item.update(kw)
    return ranking.rank(item, TODAY, P)


def verdict(result, gate):
    return next(g["verdict"] for g in result["gates"] if g["gate"] == gate)


def test_tracks():
    assert ranking.track({"title": "Fully funded PhD studentship in conservation"}) == "phd"
    assert ranking.track({"title": "Monitoring and Evaluation Officer"}) == "job"
    assert ranking.track({"title": "Postdoctoral PhD researcher"}) == "job"
    assert ranking.track({"title": "Wildlife photography tips"}) is None
    assert ranking.track({"title": "Post Doctoral Research Associate, Department of Geography"}) == "job"
    assert ranking.track({"title": "Doctor of Social Science (DSocSc) 2027"}) == "phd"
    assert ranking.track({"title": "Working Waters: Class and Belonging",
                          "url": "https://www.findaphd.com/phds/project/x/?p1"}) == "phd"


def test_india_job_above_floor_is_capped_at_competitive():
    r = rank("Monitoring and Evaluation Officer", "WWF-India", "New Delhi",
             "Full-time. Salary 12-15 LPA. Survey design, Python, Hindi.")
    assert r["track"] == "job" and r["score"] >= 75
    assert r["rating"] == "COMPETITIVE"  # a machine never says STRONG
    assert verdict(r, "pay") == "PASS" and verdict(r, "work rights") == "PASS"


def test_pay_below_one_lakh_fails():
    r = rank("Research Associate, Behaviour Change", "CSBC", "Delhi", "6-month contract, Rs 60,000 per month")
    assert r["rating"] == "LOW" and r["score"] == 0 and verdict(r, "pay") == "FAIL"


def test_salary_reading():
    assert ranking.monthly_inr("CTC 18 LPA", P) == 150000
    assert ranking.monthly_inr("INR 1,20,000 per month", P) == 120000
    assert ranking.monthly_inr("£38,000 per annum", P) == round(38000 * P["fx_to_inr"]["gbp"] / 12)
    assert ranking.monthly_inr("competitive salary", P) is None


def test_abroad_without_sponsorship_fails_and_silence_is_unverified():
    no = rank("Biodiversity Consultant", "ERM", "London, UK", "You must have the right to work in the UK.")
    assert no["rating"] == "LOW" and verdict(no, "work rights") == "FAIL"
    quiet = rank("Biodiversity Consultant", "ERM", "London, UK", "Salary £45,000 per annum.")
    assert verdict(quiet, "work rights") == "UNVERIFIED"


def test_postdoc_needs_phd():
    r = rank("Postdoctoral Researcher in the ERC project LIGHTSTAR", "University of Oldenburg", "Oldenburg")
    assert r["rating"] == "LOW" and r["blockers"] == ["Needs a completed PhD"]


def test_phd_gates():
    home = rank("PhD studentship in wildlife trade", "Uni", "UK", "Home fee status only.", "2027-02-10")
    assert verdict(home, "funding") == "FAIL" and home["rating"] == "LOW"
    good = rank("Fully funded PhD studentship: wildlife trade and behaviour change", "University of Kent", "Canterbury",
                "International students are eligible. Applicants need a first-class degree. IELTS 6.5.", "2027-02-10")
    assert verdict(good, "funding") == "PASS"
    assert verdict(good, "eligibility") == "FLAG" and verdict(good, "English test") == "FLAG"
    soon = rank("PhD studentship in conservation", deadline="2026-12-30")
    assert verdict(soon, "timing") == "FLAG"
    gone = rank("PhD studentship in conservation", deadline="2026-12-01")
    assert gone["rating"] == "LOW" and verdict(gone, "deadline") == "FAIL"


def test_language_gate():
    r = rank("PhD position in conservation", body="Fluent Swedish is required.", deadline="2027-03-01")
    assert verdict(r, "language") == "FAIL"
    ok = rank("PhD position in conservation", body="Knowledge of Swedish is an advantage.", deadline="2027-03-01")
    assert verdict(ok, "language") == "PASS"


def test_key_is_stable():
    a = ranking.key({"employer": "WWF-India", "title": "M&E Officer"})
    assert a == ranking.key({"employer": "wwf india", "title": "M&E officer "})


def test_supervisor_names_need_exact_match():
    month = rank("PhD studentship in biodiversity conservation", body="Starts in August 2027.", deadline="2027-03-01")
    assert month["dims"]["supervisor"] != 90
    named = rank("PhD studentship in biodiversity conservation", body="Supervised by Dr Tom August (UKCEH).",
                 deadline="2027-03-01")
    assert named["dims"]["supervisor"] == 90


def test_experience_minimum_and_internships():
    assert ranking.years_needed("A minimum of seven years of progressively responsible experience") == 7
    assert ranking.years_needed("at least 2 years of relevant experience with a master's, or 4 years with a bachelor's") == 2
    assert ranking.years_needed("A contract of at least two years.") is None
    assert ranking.years_needed("Two (2) years of relevant working experience") == 2
    assert ranking.years_needed("At least two years of experience in field work.", "Head of Office, P4") == 7
    item = {"title": "Programme Officer, Environment", "location": "Remote",
            "body": "A minimum of ten years of professional experience in environmental policy is required."}
    r = ranking.rank(item, TODAY, P)
    assert r["rating"] == "LOW" and "Asks for at least 10 years" in r["blockers"][0]
    item["body"] = "A minimum of six years of experience in evaluation."
    r = ranking.rank(item, TODAY, P)
    assert any(g["gate"] == "experience" and g["verdict"] == "FLAG" for g in r["gates"])
    assert r["rating"] in ("STRETCH", "LOW")
    intern = ranking.rank({"title": "Environmental Affairs Intern", "location": "Nairobi", "body": ""}, TODAY, P)
    assert intern["rating"] == "LOW"


def test_un_national_posts_need_that_nationality():
    assert verdict(rank("National Information Officer (NO-C), NOC", location="Algiers"), "work rights") == "FAIL"
    assert verdict(rank("Monitoring, Evaluation and Research Advisor (LICA 9)", location="Colombo"), "work rights") == "FAIL"
    assert verdict(rank("National Consultant, Evaluation", location="New Delhi, India"), "work rights") == "PASS"
