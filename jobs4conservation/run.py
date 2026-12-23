"""Jobs4Conservation weekly run: read sources, sift, keep new posts, write the feed and digest. Exit 1 if any source is broken."""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

from . import config, mail, parsers, ranking, scoring, watch

DETAIL_CAP = 60
JUNK = re.compile(r"skip to main content|^(apply|read more|view job|unsubscribe)", re.I)
TOPIC_HINT = re.compile(r"environment|sustainab|climate|nature|ecolog|social|behavio|communicat|policy|governance|"
                        r"plastic|forest|marine|landscape|human", re.I)


def fetch(url, accept="text/html,application/json", data=None):
    """GET a page, or POST a JSON body when data is given (the UN Careers list takes a filter body)."""
    headers = {"User-Agent": config.UA, "Accept": accept}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data.encode() if data is not None else None, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read().decode("utf-8", "replace")


def read_source(cfg):
    kind, items, errors, tried = cfg["kind"], [], [], 0
    if kind == "platsbanken":
        for q in cfg["queries"]:
            for offset in (0, 100, 200):
                tried += 1
                url = f"https://jobsearch.api.jobtechdev.se/search?limit=100&offset={offset}&q={urllib.parse.quote(q)}"
                try:
                    items += parsers.platsbanken(json.loads(fetch(url, "application/json")))
                except Exception as exc:
                    errors.append(f"{type(exc).__name__}: {exc}")
        return items, errors, tried
    if kind == "bluesky":
        for q in cfg["queries"]:
            tried += 1
            url = f"https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?limit=50&sort=latest&q={urllib.parse.quote(q)}"
            try:
                items += parsers.bluesky(json.loads(fetch(url, "application/json")), config.ANNOUNCES,
                                         config.SOCIAL_MAX_AGE_DAYS)
            except Exception as exc:
                errors.append(f"{type(exc).__name__}: {exc}")
            time.sleep(1)
        return items, errors, tried
    if kind == "un_careers":
        page, total = 0, None
        while total is None or page * 100 < min(total, 1000):
            tried += 1
            body = json.dumps({"filterConfig": {}, "pagination": {"page": page, "itemPerPage": 100,
                                                                   "sortBy": "startDate", "sortDirection": -1}})
            try:
                payload = json.loads(fetch(cfg["url"], "application/json", data=body))
                total = (payload.get("data") or {}).get("count") or 0
                items += parsers.un_careers(payload)
            except Exception as exc:
                errors.append(f"{type(exc).__name__}: {exc}")
                break
            page += 1
            time.sleep(1)
        return items, errors, tried
    if kind == "workable":
        for account in cfg["accounts"]:
            tried += 1
            url = f"https://apply.workable.com/api/v1/widget/accounts/{account}?details=true"
            try:
                items += parsers.workable(json.loads(fetch(url, "application/json")))
            except Exception as exc:
                errors.append(f"{type(exc).__name__}: {exc}")
        return items, errors, tried
    if kind == "sitemap":
        tried += 1
        try:
            items += parsers.sitemap_posts(fetch(cfg["sitemap"], "application/xml,text/xml"), cfg["match"],
                                           cfg.get("employer", ""))
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")
        return items, errors, tried
    urls = cfg.get("urls") or [cfg["template"].format(q=urllib.parse.quote_plus(q)) for q in cfg["queries"]]
    for url in urls:
        tried += 1
        try:
            items += parsers.PARSERS[kind](fetch(url), url)
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")
        time.sleep(1)
    return items, errors, tried


def item_id(item):
    key = re.sub(r"[?#].*$", "", item["url"]).rstrip("/").lower()
    return hashlib.sha1(key.encode()).hexdigest()[:12]


def title_key(item):
    return re.sub(r"\W+", " ", item["title"].lower()).strip()


def _link_ids(url):
    """Host and the long numbers in a link: academictransfer.com/366593/ and
    academictransfer.com/en/jobs/366593/phd-position-... name the same post."""
    parts = urllib.parse.urlparse(url.strip().lower())
    host = parts.netloc.removeprefix("www.")
    return host, set(re.findall(r"\d{5,}", parts.path)), host + parts.path.rstrip("/")


def bluesky_duplicates(items):
    """Ids of Bluesky posts that point to an opening a board already gave us. The board's record is kept: it
    has the employer, the place and the deadline, and the Bluesky post is only a pointer to it."""
    boards = [i for i in items if i.get("source") != "bluesky"]
    titles = [f" {t} " for t in (title_key(i) for i in boards) if len(t.split()) >= 4]
    board_links = [_link_ids(i["url"]) for i in boards if i.get("url")]
    dup = set()
    for i in items:
        if i.get("source") != "bluesky":
            continue
        text = f" {title_key(i)} "
        links = [_link_ids(u) for u in (i.get("links") or []) + re.findall(r"https?://\S+", i.get("title") or "")]
        same_link = any(h == bh and (path == bpath or ids & bids) for h, ids, path in links for bh, bids, bpath in board_links)
        if same_link or any(t in text for t in titles):
            dup.add(i["id"])
    return dup


def enrich(item, today):
    """Read the posting itself, so blockers and deadlines come from its text and not the listing line."""
    try:
        text = parsers.visible_text(fetch(item["url"]))
    except Exception:
        item["detail_read"] = False
        return
    item["body"], item["detail_read"] = text[:20000], True
    item["deadline"] = item.get("deadline") or parsers.deadline_in_text(text, today)


def health_entry(name, cfg, raw, errors, tried, valid, previous):
    if tried and len(errors) == tried:
        status = "failed"
    elif valid < cfg.get("min_items", 1):
        status = "too_few"
    elif errors:
        status = "partial"
    else:
        status = "ok"
    fails = 0 if status in ("ok", "partial") else previous.get(name, {}).get("consecutive_failures", 0) + 1
    return {"status": status, "items": valid, "raw_items": raw, "requests": tried, "errors": errors[:3],
            "consecutive_failures": fails}


def archive_split(items, today, unseen_days):
    """Split posts into those still open and those to archive: a deadline that has passed, or (with no
    deadline) a post no source has listed for unseen_days. Archived posts keep every field, plus when and why."""
    today_s = today.isoformat()
    cut = (today - timedelta(days=unseen_days)).isoformat()
    keep, gone = [], []
    for i in items:
        if i.get("deadline") and i["deadline"] < today_s:
            reason = "deadline passed"
        elif not i.get("deadline") and (i.get("last_seen") or i.get("first_seen") or today_s) < cut:
            reason = f"not listed for {unseen_days} days"
        else:
            keep.append(i)
            continue
        gone.append(dict(i, archived_on=today_s, archive_reason=reason))
    return keep, gone


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def digest_text(today, new, health, people, total_open):
    lines = [f"Opportunity digest, {today.isoformat()}", ""]
    broken = {k: v for k, v in health.items() if v["status"] in ("failed", "too_few")}
    if broken:
        lines.append("SOURCES NOT WORKING THIS WEEK (a quiet list may mean a broken source):")
        for name, row in broken.items():
            note = f"{name}: {row['status']}, {row['items']} items, {row['consecutive_failures']} run(s) in a row"
            lines.append("  " + note + (f"; {row['errors'][0][:120]}" if row["errors"] else ""))
        lines.append("")
    if new:
        lines.append(f"{len(new)} new post(s) in your fields this week, closing soonest first. Duplicates, courses, "
                     "volunteer posts and posts that break your deal-breakers are already out. Read each post in full "
                     "before you apply.")
        for it in sorted(new, key=lambda x: x.get("deadline") or "9999"):
            label = {"job": "JOB", "phd": "PhD"}.get(it.get("track"), "?")
            lines += ["", f"[{label}] {it['title']}",
                      f"  {it['employer'] or 'Employer not given'}; {it['location'] or 'place not given'}; "
                      f"deadline {it['deadline'] or 'NOT FOUND, check the post'}",
                      f"  from {it.get('newsletter') or it.get('source') or 'unknown source'}: {it['url']}"]
    else:
        lines.append("No new post in your fields this week.")
    if people:
        lines += ["", "Publication watch (recent last authors on your topics; no vacancy implied, "
                      "so check each person before any approach):"]
        for p in people:
            lines.append(f"  {p['name']}, {p['institution']} ({p['country']}), {p['latest_year']}: {p['latest_title']}")
    lines += ["", f"{total_open} post(s) still open in the feed.",
              "Full feed: data/opportunities.json on the data branch."]
    return "\n".join(lines) + "\n"


def run(out_dir, send=False, force_watch=False, today=None):
    today = today or date.today()
    today_s = today.isoformat()
    os.makedirs(out_dir, exist_ok=True)
    state_path = os.path.join(out_dir, "opportunities.json")
    state = load_json(state_path, {"items": [], "watch_seen": [], "health": {}})
    previous = state.get("health", {})
    known = {i["id"]: i for i in state.get("items", [])}
    archive_path = os.path.join(out_dir, "archive.json")
    archive = load_json(archive_path, {"items": []})
    archived_ids = {i["id"] for i in archive["items"]}
    seen_titles = {title_key(i) for i in known.values()}
    health, candidates = {}, []

    for name, cfg in config.SOURCES.items():
        raw, errors, tried = read_source(cfg)
        valid = [r for r in raw if r["title"] and r["url"].startswith("http") and not JUNK.search(r["title"])]
        health[name] = health_entry(name, cfg, len(raw), errors, tried, len(valid), previous)
        if cfg.get("title_match"):  # large portals: keep posts whose title or job family is in the profile's field
            valid = [r for r in valid if re.search(cfg["title_match"], r["title"] + " " + r["snippet"], re.I)]
        for r in valid:
            r["source"] = name
        candidates += valid

    user, password = os.environ.get("J4C_EMAIL_USER"), os.environ.get("J4C_EMAIL_APP_PASSWORD")
    mail_row = {"status": "failed", "items": 0, "raw_items": 0, "requests": 1, "errors": [],
                "consecutive_failures": previous.get("email_alerts", {}).get("consecutive_failures", 0) + 1}
    if user and password:
        try:
            alerts = mail.read_alerts(user, password)
            for r in alerts:
                r["source"] = "newsletter" if r.get("newsletter") else "email_alert"
            candidates += alerts
            mail_row.update(status="ok", items=len(alerts), raw_items=len(alerts), consecutive_failures=0)
        except Exception as exc:
            mail_row["errors"] = [type(exc).__name__]
    else:
        mail_row.update(status="off", errors=["email not set up"], consecutive_failures=0)
    health["email_alerts"] = mail_row

    profile = ranking.load_profile()
    new, details, run_titles = [], 0, set()
    for item in candidates:
        iid, tkey = item_id(item), title_key(item)
        if iid in known:
            known[iid]["last_seen"] = today_s
            known[iid]["deadline"] = known[iid].get("deadline") or item.get("deadline")
            if item.get("location"):  # a fixed reader corrects the place on posts stored before the fix
                known[iid]["location"] = item["location"]
            continue
        if iid in archived_ids:  # archived before: a post that is still listed stays in the archive
            continue
        kind = ranking.track(item)
        if tkey in seen_titles or tkey in run_titles or kind is None:
            continue
        if item.get("deadline") and item["deadline"] < today_s:
            continue
        worth = (scoring.score(item)["keep"] if kind == "phd" else ranking.rank(item, today, profile)["relevant"]) \
            or TOPIC_HINT.search(item["title"])
        if not item.get("body") and details < DETAIL_CAP and worth:
            details += 1
            enrich(item, today)
            time.sleep(0.5)
        result = scoring.score(item)
        ranked = ranking.rank(item, today, profile)
        keep = result["keep"] if kind == "phd" else ranked["relevant"]
        if not keep or (item.get("deadline") and item["deadline"] < today_s):
            continue
        ranked.pop("relevant", None)
        result.update(ranked)  # gates and rubric replace the keyword rating; the pipeline still never says STRONG
        if item.get("source") == "bluesky" and result["rating"] == "COMPETITIVE":
            result["rating"] = "STRETCH"  # a short post is too little to rate higher
        run_titles.add(tkey)
        item.pop("body", None)
        item.update(result, id=iid, first_seen=today_s, last_seen=today_s)
        item.pop("keep", None)
        new.append(item)
        known[iid] = item

    people, watch_seen = [], state.get("watch_seen", [])
    if force_watch or today.day <= 7:
        people, watch_errors = watch.run(set(watch_seen), today)
        watch_seen = sorted(set(watch_seen) | {p["name"] for p in people})
        health["publication_watch"] = {
            "status": "failed" if watch_errors and not people else "ok", "items": len(people), "raw_items": len(people),
            "requests": len(config.WATCH_TOPICS) * len(config.WATCH_COUNTRIES),
            "errors": [f"{watch_errors} request(s) failed"] if watch_errors else [], "consecutive_failures": 0}

    for i in known.values():  # items from before the rubric: rank them once from what was kept
        if "track" not in i:
            ranked = ranking.rank(i, today, profile)
            ranked.pop("relevant", None)
            i.update(ranked)
    dup = bluesky_duplicates(list(known.values()))
    for d in dup:
        known.pop(d, None)
    new = [i for i in new if i["id"] not in dup]
    openings, gone = archive_split(known.values(), today, config.ARCHIVE_UNSEEN_DAYS)
    archive["items"] += [g for g in gone if g["id"] not in archived_ids]
    archive["updated_at"] = today_s
    with open(archive_path, "w", encoding="utf-8") as fh:
        json.dump(archive, fh, ensure_ascii=False, indent=1)
    openings.sort(key=lambda i: (i.get("deadline") or "9999", -i["score"]))
    text = digest_text(today, new, health, people, len(openings))
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "health": health,
               "new_this_run": [i["id"] for i in new], "archived_this_run": len(gone), "items": openings, "people": people, "watch_seen": watch_seen}
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "digest.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)

    broken = [k for k, v in health.items() if v["status"] in ("failed", "too_few")]
    if send:
        subject = f"Jobs4Conservation digest {today_s}: {len(new)} new" + (f", {len(broken)} source(s) broken" if broken else "")
        try:
            mail.send_digest(user, password, subject, text)
            print("digest email sent")
        except Exception as exc:
            print(f"digest email failed: {type(exc).__name__}", file=sys.stderr)
            broken.append("digest_email")
    return broken


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args()
    broken = run(args.out, args.send, args.watch)
    if broken:
        print("BROKEN SOURCES: " + ", ".join(broken), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
