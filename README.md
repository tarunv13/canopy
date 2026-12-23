# Jobs4Conservation

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25530778.svg)](https://doi.org/10.5281/zenodo.25530778)
[![tests](https://github.com/tarunv13/jobs4conservation/actions/workflows/ci.yml/badge.svg)](https://github.com/tarunv13/jobs4conservation/actions/workflows/ci.yml)
[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/tarunv13/jobs4conservation)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-2f6b45.svg)](LICENSE)

**Website:** [tarunv13.github.io/jobs4conservation](https://tarunv13.github.io/jobs4conservation/) · **This week's jobs:** [the live list](https://tarunv13.github.io/jobs4conservation/radar/)

**A weekly job and PhD radar for wildlife, conservation and environment careers: an AI for social good initiative.**

Jobs4Conservation reads the job boards and the newsletters you already receive, removes duplicates, courses,
volunteer posts and everything outside your fields, and throws out what you cannot take (wrong language,
no visa, pay below your floor, deadline passed). Every Monday you get one short list, closing soonest
first, with a link to each post.

It runs free on GitHub Actions, uses only the Python standard library plus BeautifulSoup, and never
logs in to a job site or works around a bot check.

```
[JOB] Programme Officer, Wildlife Trade
  TRAFFIC; New Delhi, India; deadline 2027-01-20
  from YETI: https://example.org/programme-officer

[PhD] Fully funded PhD studentship: people, rivers and the values of a wild plant
  Example University; Christchurch, New Zealand; deadline 2027-01-31
  from jobs.ac.uk: https://example.org/phd-rivers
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
your own deal-breakers, with silence counted as "not stated" rather than as a yes.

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

## Which posts stay on the list

Jobs4Conservation sorts each post into a **job** or a **PhD**. A post stays when it is in one of your
lines of work and breaks none of your deal-breakers:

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

Lines of work in the example profile: wildlife trade and crime; wildlife and protected areas; monitoring,
evaluation and research; behaviour change and engagement; biodiversity, sustainability and ESG;
conservation data, GIS and AI; climate, environment and policy; communication and media. Change them in
your profile, and add the employers you would like to hear from.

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
python -m pytest tests -q             # 45 tests, no network
```

## The list page

`docs/radar/index.html` is a single-file page that works like a job board for the week's posts:

- **Filters with counts:** closing date (7 days, 30 days, no date listed), field, region, source, new this week, and
  jobs or PhDs. Each filter shows how many posts it would leave, and the address bar keeps your filters, so a link
  shares the same view.
- **Match to your CV:** paste your CV or open a `.docx`, `.txt` or `.md` file. The page picks out the skills and fields
  it names (you can remove or add words), then puts the posts that name them first and shows which words matched.
  It is read in your browser only: there is no server and nothing is uploaded. Matching uses each post's title and
  summary, so open the post before you decide.
- **Tailor my CV:** on any post, see what your CV and the post share and what the post names that your CV does not,
  with three plain steps and a prompt you can copy into Claude or another assistant.
- **My shortlist:** save posts, set a status (saved, drafted, applied, interview, offer, hired, rejected, no response,
  withdrawn) and add notes. It stays in your browser, and it downloads as a CSV in the same columns as the
  [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) tracker.

Turn on GitHub Pages (Settings, Pages, branch `main`, folder `/docs`) and the page at `/radar/` finds your feed on the
`data` branch by itself. Or open it locally and add `?feed=out/opportunities.json`. To see it before you set anything
up, open `docs/radar/index.html?feed=sample-feed.json`, a demo feed of made-up posts.

## Read posts in full and tailor your CV with Claude Code

A machine reading a listing line can only sift. Two commands for [Claude Code](https://claude.com/claude-code) do the
reading:

- **`/read`** (`.claude/commands/read.md`) opens the posts you pick in full, checks your deal-breakers again on the
  whole text, and sets out what each one asks for.
- **`/tailor <post URL>`** (`.claude/commands/tailor.md`) follows the `/apply` idea from ai-job-search: put your CV in
  `me/` (ignored by git), and it reads the post in full, shows what you have and what is not shown, then drafts a
  tailored CV and cover letter in `applications/` from your own files only. Every claim is checked against `me/`.

Neither command applies, messages or signs in for you, and both stop at any bot check.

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
It hosts no jobs. It reads many boards and newsletters at once, keeps the posts in your fields, drops the
ones that break your deal-breakers, and gives you one list, closing soonest first.

**How do I find conservation and wildlife jobs in India?**
Many Indian openings are shared on lists such as YETI. Point
Jobs4Conservation at the inbox that receives them, set your pay floor in rupees, and it lists those
posts with everything else each Monday.

**Where are conservation and wildlife PhD positions posted?**
Across jobs.ac.uk, EURAXESS, FindAPhD, Nature Careers, university boards and lists such as ECOLOG-L.
Jobs4Conservation reads all of these and checks whether the funding covers international students.

**Does it apply for jobs or read all my email?**
No. It never applies or signs in anywhere, opens only mail from senders you list, read-only, and removes
e-mail addresses and phone numbers before saving.

**How does Jobs4Conservation use AI?**
Plain, checkable rules do the gating and scoring. At the last step, Claude reads the top few posts in full and sets
out what each asks for (see the `/read` section above). The AI never applies and never makes the final call; that bounded use is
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

The deal-breakers-first method, "silence is not permission" and the rule that dates are never guessed come
from [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) (MIT). The Platsbanken approach
was first seen in career-ops (MIT). No code was copied from either.

## Licence

MIT. See [LICENSE](LICENSE).
