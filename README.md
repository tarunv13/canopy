# Jobs4Conservation

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25530778.svg)](https://doi.org/10.5281/zenodo.25530778)
[![tests](https://github.com/tarunv13/jobs4conservation/actions/workflows/ci.yml/badge.svg)](https://github.com/tarunv13/jobs4conservation/actions/workflows/ci.yml)
[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/tarunv13/jobs4conservation)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-2f6b45.svg)](LICENSE)

**Website:** [tarunv13.github.io/jobs4conservation](https://tarunv13.github.io/jobs4conservation/) · **Live demo:** [radar with made-up posts](https://tarunv13.github.io/jobs4conservation/radar/?feed=sample-feed.json) · **Brand kit:** [logo, colours, social images](https://tarunv13.github.io/jobs4conservation/brand/)

**A weekly job and PhD radar for wildlife, conservation and environment careers: an AI for social good initiative.**

Jobs4Conservation reads the job boards and the newsletters you already receive, throws out what you cannot take
(wrong language, no visa, pay below your floor, deadline passed), and scores the rest against your own
profile. Every Monday you get one short digest: the posts worth opening, why each one made the cut, and
what to check before you apply.

It runs free on GitHub Actions, uses only the Python standard library plus BeautifulSoup, and never
logs in to a job site or works around a bot check.

```
[COMPETITIVE] [JOB] Programme Officer, Wildlife Trade
  TRAFFIC; New Delhi, India; deadline 2027-01-20
  Job 78/100. Strengths: Employer on your list: TRAFFIC; Matches your wildlife trade and crime work;
  Skills named: monitoring; Pay about Rs 150,000 a month.

[STRETCH] [PhD] Fully funded PhD studentship: people, rivers and the values of a wild plant
  Example University; Christchurch, New Zealand; deadline 2027-01-31
  PhD 56/100. Strengths: Topic: conservation, biodiversity.
  Check: International fees and stipend not confirmed in the post.

[LOW] [JOB] Postdoctoral Research Scientist, Wetland Carbon
  Not scored: Needs a completed PhD.
```

*(Example output with made-up posts.)*

## Why does Jobs4Conservation exist?

Jobs4Conservation exists because conservation jobs are scarce, and the ones that exist are scattered across mailing lists, society digests,
newsletters and small organisations, and many roles never reach the big boards. Keyword alerts then bury you:
"wildlife" matches a zoo cleaning shift as readily as a policy post. Jobs4Conservation cannot create jobs. It
works on the other half of the problem, the linkage: every paid opening, wherever it is posted, should reach the
people who can take it, in time, with the facts that decide whether they can. Read the full
[vision and the evidence behind it](VISION.md).

Jobs4Conservation treats your inbox as a source, not a pile. It parses the newsletters line by line, then applies
the discipline a selection panel would: deal-breakers first, scoring second, and silence counted as
"not stated" rather than as a yes.

## What it reads

**Boards (public pages and APIs only):** jobs.ac.uk, AcademicTransfer, Nature Careers,
TU Delft, Varbi boards, Platsbanken (Sweden's public JobTech API), and Bluesky posts that announce
an opening. Add your own in `jobs4conservation/config.py`.

**UN and CGIAR portals (from v1.1.0):** UN Careers (the public list its own pages use), UNESCO
(its search page), UNICEF (its sitemap only, because its post pages answer with a bot check) and
CIMMYT (Workable's public jobs feed). A per-source `title_match` keeps these large portals to the
fields in your profile. UNV is not read: its listings sit behind its sign-in app.

**Newsletters and lists (from your own inbox, read-only):**

| Newsletter | What Jobs4Conservation takes from it |
| :--- | :--- |
| YETI (India's young ecologists list) and other list servers | One post per mail; the role comes from the subject line |
| ECOLOG-L daily digest (Ecological Society of America) | Each post; courses, webinars and conferences are dropped |
| Remote Jobs in Sustainability and other beehiiv job letters | Title, organisation, location, salary, deadline, link; adverts skipped |
| WILDLABS digest | The career opportunities section only |
| Employer job agents (SuccessFactors, Workday, iCIMS) | Each job link |
| FindAPhD, jobs.ac.uk, EURAXESS, LinkedIn and Google alerts | Title and link |

Adding a newsletter takes one line of config and, for a new layout, one small parser. See
[docs/ADDING_A_NEWSLETTER.md](docs/ADDING_A_NEWSLETTER.md).

## How a post is judged

Jobs4Conservation sorts each post into a **job** or a **PhD**, then runs two stages.

**1. Gates (pass, fail, flag or unverified).** A failed gate ends the scoring.

| Jobs | PhDs |
| :--- | :--- |
| Deadline not passed | Deadline not passed |
| Your degree is enough (posts that need a PhD are held back) | Funding covers international students, or says so is unverified |
| Experience: the minimum asked (or the UN grade's) against yours; two to three years over is a stretch | |
| Not an internship, and not a national or local-only post abroad | |
| You can work there: India, remote, or a visa the post offers | Time to apply (flagged under 17 days) |
| Fresh (posted within 14 days, when a date is given) | English test needed after yours expires (flagged) |
| Pay at or above your floor, converted to your currency | Grade bar stated (flagged, so you read their equivalence) |
| No language you do not speak | No language you do not speak |

**2. Rubric (0 to 100).** Jobs: skills 25, experience by line of work 25, career fit 25, security and pay 25.
PhDs: research fit 30, supervisor signal 20, funding certainty 20, eligibility 15, career 15.

Lines of work in the example profile: wildlife trade and crime; wildlife and protected areas; monitoring,
evaluation and research; behaviour change and engagement; biodiversity, sustainability and ESG;
conservation data, GIS and AI; climate, environment and policy; communication and media. A list of
target employers (WWF, WCS, TRAFFIC, IUCN, UNEP, ATREE, NCF and about fifty more) adds to career fit.

Bands: COMPETITIVE 60+, STRETCH 45 to 59, LOW below 45. **The machine never says STRONG.** That word is
kept for a person, or for Claude reading the whole posting (see below).

## Quick start

1. **Use this template** (or fork) to make your own copy.
2. Copy `jobs4conservation/profile.example.json` to `profile.json` at the repo root and make it yours: pay floor,
   languages, cities, lines of work, target employers, supervisors you would like flagged.
3. For newsletters: create a Gmail [app password](https://support.google.com/accounts/answer/185833)
   for the inbox that receives them, and add two repository secrets, `J4C_EMAIL_USER` and
   `J4C_EMAIL_APP_PASSWORD`. Skip this step and Jobs4Conservation reads the boards only.
4. Create an empty branch named `data` (it holds the feed, apart from your code).
5. Run the **weekly** workflow once from the Actions tab. After that it runs every Monday at 04:00 UTC
   and emails you the digest.

Try it without installing anything: the **Open in GitHub Codespaces** badge above starts a ready
Python setup in your browser and runs the tests.

Run it on your own machine:

```bash
pip install -r requirements.txt
python -m jobs4conservation.run --out out        # writes out/opportunities.json and out/digest.txt
python -m pytest tests -q             # 38 tests, no network
```

## The dashboard

`docs/radar/index.html` is a single-file dashboard: filter by jobs or PhDs, search, sort by score or deadline,
and see every gate as a coloured pill. Turn on GitHub Pages (Settings, Pages, branch `main`, folder
`/docs`) and the radar at `/radar/` finds your feed on the `data` branch by itself. Or open it locally and add
`?feed=out/opportunities.json`. To see it before you set anything up, open
`docs/radar/index.html?feed=sample-feed.json`, a demo feed of made-up posts.

## Read the best posts in full with Claude Code

A machine reading a listing line can only sift. `.claude/commands/rank.md` adds a `/rank` command for
[Claude Code](https://claude.com/claude-code): it opens your top twenty posts in full, runs the gates
again on the whole text, and writes a panel-style rating with its reasons. It never applies, messages
or signs in for you, and it stops at any bot check.

## Privacy and good manners

- **Only allowlisted senders are opened.** The inbox is searched sender by sender, read-only; no other
  mail is fetched.
- **Contact details are removed.** List posts often carry a private person's address or phone number;
  Jobs4Conservation strips both before anything is saved.
- **No anti-bot tools.** If a site asks for a check or a sign-in, Jobs4Conservation skips it and says so.
- **Broken sources are loud.** A source that returns nothing turns the weekly run red and tops the
  digest, so a quiet week never hides a dead parser. EURAXESS refuses automated readers (403), so its
  posts arrive through its job-alert emails instead.
- **Old posts are archived, not deleted.** A post whose deadline has passed, or with no deadline that no
  source has listed for 60 days, moves to `data/archive.json` on the data branch, with the date and reason.

Security reports go through private vulnerability reporting; see [SECURITY.md](SECURITY.md).

## Questions people ask

**How is Jobs4Conservation different from a conservation job board?**
It hosts no jobs. It reads many boards and newsletters at once and judges each post against your own
deal-breakers, with a score out of 100, its strengths and what to check.

**How do I find conservation and wildlife jobs in India?**
Many Indian openings are shared on lists such as YETI. Point
Jobs4Conservation at the inbox that receives them, set your pay floor in rupees, and it ranks those
posts with everything else each Monday.

**Where are conservation and wildlife PhD positions posted?**
Across jobs.ac.uk, EURAXESS, FindAPhD, Nature Careers, university boards and lists such as ECOLOG-L.
Jobs4Conservation reads all of these and checks whether the funding covers international students.

**Does it apply for jobs or read all my email?**
No. It never applies or signs in anywhere, opens only mail from senders you list, read-only, and removes
e-mail addresses and phone numbers before saving.

**How does Jobs4Conservation use AI?**
Plain, checkable rules do the gating and scoring. At the last step, Claude reads the top few posts in full and sets
out what each asks for (see the `/rank` section above). The AI never applies and never makes the final call; that bounded use is
what "an AI for social good initiative" means here.

**What can it not do yet?**
It cannot make paid roles less scarce, and it reads only the sources it is told about: today mostly English-language
lists and UK and European boards. India has one list of its own (YETI); Latin America, Africa and Southeast Asia have
none yet. [Suggest one](.github/ISSUE_TEMPLATE/new-source.md).

**How do I cite it?** Use the DOI [10.5281/zenodo.25530778](https://doi.org/10.5281/zenodo.25530778), see [CITATION.cff](CITATION.cff), or use "Cite this repository" on GitHub.

## Adapting it to your country

The example profile is set up for a job seeker in India (pay floor in rupees, Indian cities pass the
work-rights gate). To use it elsewhere, change the pay floor and `fx_to_inr` rates in your profile, and
the `INDIA` city pattern in `jobs4conservation/ranking.py`. A pull request that makes the home country a profile
setting would be very welcome.

## Contributing

New sources, newsletter parsers and better vocabulary for your corner of conservation are all welcome.
See [CONTRIBUTING.md](CONTRIBUTING.md). Every parser comes with a test built from a made-up issue in
the same layout, never from a real person's mail.

## Credits

The gates-then-rubric method, "silence is not permission" and the rule that dates are never guessed come
from [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) (MIT). The Platsbanken approach
was first seen in career-ops (MIT). No code was copied from either.

## Licence

MIT. See [LICENSE](LICENSE).
