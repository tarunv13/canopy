# Contributing to Jobs4Conservation

Thank you for helping people find work that looks after the living world.

## Good first contributions

- **A newsletter you read.** Add it to `NEWSLETTERS` in `jobs4conservation/config.py`; if its layout is new, add a
  parser to `jobs4conservation/newsletters.py`. Guide: [docs/ADDING_A_NEWSLETTER.md](docs/ADDING_A_NEWSLETTER.md).
- **A job board.** Add it to `SOURCES` in `jobs4conservation/config.py` with a parser in `jobs4conservation/parsers.py`. Public
  pages and public APIs only.
- **Vocabulary for your field.** Marine, forestry, climate finance, wildlife health: add a line of work to
  `jobs4conservation/profile.example.json` with the words its job titles really use.
- **A home-country setting.** The work-rights gate knows Indian cities; make the home country a profile
  setting so Jobs4Conservation works anywhere out of the box.

## Rules every change keeps

1. **Tests with made-up data.** Each parser gets a test fed with an invented issue in the real layout.
   Never commit a real person's mail, name, address or phone number.
2. **No anti-bot workarounds.** No headless tricks, captcha solvers or login scraping. If a site blocks
   scripts, leave it out.
3. **Silence is not permission.** A gate that cannot find the fact says UNVERIFIED, never PASS.
4. **Never guess a date.** A deadline or posting date comes from the text or stays empty.
5. **The machine never says STRONG.**

## Running the checks

```bash
pip install -r requirements.txt
python -m pytest tests -q
```

Open a pull request with what you changed, why, and one line on how you tested it.
