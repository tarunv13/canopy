# Adding a newsletter

Jobs4Conservation reads a newsletter in three steps: find the mail by sender, check the subject, hand the plain-text
body to a parser.

## 1. If its layout is one Jobs4Conservation already knows

Add one entry to `NEWSLETTERS` in `jobs4conservation/config.py`:

```python
{"name": "My list", "from": "lists.example.org", "subject": "[mylist]", "parser": "listserv_post",
 "archive": "https://lists.example.org/archive/mylist"},
```

- `from`: part of the sender address. Only mail from it is opened.
- `subject`: text the subject must contain (leave empty to take every issue). Use it when one sender
  carries several lists.
- `parser`: one of `listserv_post`, `ecolog_digest`, `beehiiv_jobs`, `wildlabs`, `job_agent`.
- `archive`: for list posts with no link of their own, where the post can be read.

## 2. If its layout is new

Write a function in `jobs4conservation/newsletters.py` that takes `(text, subject="")` and returns a list of
`record(title, url, employer=..., location=..., deadline=..., snippet=..., body=...)`. Pass any free text
through `scrub()`, which removes e-mail addresses and phone numbers. Register it in `PARSERS`.

## 3. Test it with an invented issue

Copy the layout of a real issue, then replace every name, address, number and link with made-up ones.
Add a test to `tests/test_newsletters.py` that checks the titles, links and deadlines it finds, and that
adverts, courses and events are left out.
