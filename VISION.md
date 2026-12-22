# Why Jobs4Conservation exists

Jobs4Conservation is an AI for social good initiative: a free, open-source weekly radar that brings wildlife,
conservation and environment jobs and PhDs from many boards and newsletters into one ranked list. It is part of a
wider effort to build a community network that links conservation work to the people who can do it.

## What is the vision of Jobs4Conservation?

Every paid opening in wildlife, conservation and environment work reaches the people who can take it, in time,
with the facts that decide whether they can: the pay, the visa, the funding and the deadline.

## Why is it so hard to find a job in conservation?

There are two reasons, and only the first is about numbers.

The first is scarcity. In a survey of 492 early-career marine scientists and conservationists, only 57.11% of the
work time people reported was paid, fewer than half (43.90%) held a paid job in their field, and 79.47% expected
high competition to stand in their way (Osiecka et al., 2022). In a Conservation Careers survey that Mongabay
reported in 2017, 94% of conservationists said it had become harder to get a conservation job; the same article
noted that "there is no hard data on conservation employment or pay" (Hance, 2017).

The second is linkage, and it gets less attention. Most conservation organisations are small (many "employ fewer
than twenty people"), and a significant share of roles "never reach the major job boards at all" (Barlow, n.d.).
The rest arrive through mailing lists and digests, mixed in with courses and volunteer placements. On 22 December
2026, one ECOLOG-L daily digest carried 16 posts: two were courses and three were volunteer or teaching placements,
set among the jobs, the PhDs and a postdoc. A reader who follows five such lists a week, perhaps in a second
language and beside another job, will miss some. Mongabay found most conservation jobs and NGO headquarters in the
US, Canada, the UK, South Africa, Australia and New Zealand, and for a reader outside those countries the post may
also leave out the facts that decide whether they can apply at all: a visa, funding that covers international fees,
or pay that works at home.

## What does Jobs4Conservation do about it?

Jobs4Conservation works on linkage. Every week it reads the public boards and the newsletters you already receive,
and puts them in one list. It checks the deal-breakers first; when a post says nothing about visas or funding, it
records "not stated" rather than a yes. It then scores the rest out of 100 against your own profile, so the few
posts worth an evening's work reach the top. Three choices shape it:

1. **Free and open.** The code is MIT licensed and the weekly run fits in GitHub's free tier.
2. **Honest about silence.** A missing fact is shown as missing, and the tool never rates a post above COMPETITIVE.
3. **Set by the user, not by one country.** Pay floor, currency and home country are settings. The first profile
   was written in India, for a job seeker in India.

## How does Jobs4Conservation use AI?

Plain, checkable rules do the gating and the scoring, so anyone can see why a post ranked where it did. AI comes in
at the last step: Claude reads the top few posts in full and sets out what each one asks for, so a person can choose
which applications to write. The AI never applies for anything and never makes the final call on a post.

## What can Jobs4Conservation not do yet?

It cannot make paid roles less scarce. It reads only the sources it is told about, and today those lean towards
English-language lists and UK and European boards; roles shared by word of mouth or in private groups never reach
it. India has one list of its own in the sources (YETI), and Latin America, Africa and Southeast Asia have none yet.
Which newsletters and boards in your region should it read? Open an issue, or see
[Adding a newsletter](docs/ADDING_A_NEWSLETTER.md); each new source takes one line of configuration.

## Sources

- Barlow, A. (n.d.). *Why is it so hard to get a job in wildlife conservation?* WildTeam.
  https://training.wildteam.org.uk/blog/why-is-it-so-hard-to-get-a-job-in-wildlife-conservation
- Hance, J. (2017, August 16). A rich person's profession? Young conservationists struggle to make it. *Mongabay*.
  https://news.mongabay.com/2017/08/a-rich-persons-profession-young-conservationists-struggle-to-make-it/
- Osiecka, A. N., Wróbel, A., Hendricks, I.-W., & Osiecka-Brzeska, K. (2022). Being ECR in marine science: Results of
  a survey among early-career marine scientists and conservationists. *Frontiers in Marine Science, 9*.
  https://doi.org/10.3389/fmars.2022.835692
- ECOLOG-L daily digest, 22 December 2026 (Ecological Society of America list), read by the author.
