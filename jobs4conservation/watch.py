"""Monthly publication watch: who publishes on these topics now? A signal for an approach, never a vacancy."""
import collections
import json
import time
import urllib.parse
import urllib.request
from datetime import date

from . import config


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": config.UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.load(resp)


def rank(works_by_topic, country):
    people = collections.defaultdict(lambda: {"topics": set(), "last": 0, "inst": "", "title": ""})
    for topic, works in works_by_topic.items():
        for work in works:
            for author in work.get("authorships", []):
                insts = [i for i in author.get("institutions", []) if i.get("country_code") == country]
                if author.get("author_position") != "last" or not insts:
                    continue
                row = people[author["author"].get("display_name")]
                row["topics"].add(topic)
                row["inst"] = insts[0]["display_name"]
                year = work.get("publication_year") or 0
                if year >= row["last"]:
                    row["last"], row["title"] = year, work.get("display_name") or ""
    return [{"name": n, "country": country, "institution": r["inst"], "topics": sorted(r["topics"]),
             "latest_year": r["last"], "latest_title": r["title"][:160]} for n, r in people.items() if n]


def run(already_seen, today=None):
    today = today or date.today()
    since = f"{today.year - 2}-01-01"
    found, errors = [], 0
    for country in config.WATCH_COUNTRIES:
        by_topic = {}
        for topic in config.WATCH_TOPICS:
            url = ("https://api.openalex.org/works?per-page=30&search=" + urllib.parse.quote(topic) +
                   f"&filter=from_publication_date:{since},authorships.institutions.country_code:{country}")
            for attempt in (1, 2):
                try:
                    by_topic[topic] = _get(url).get("results", [])
                    break
                except Exception:
                    time.sleep(8)
            else:
                errors += 1
            time.sleep(1)
        found += rank(by_topic, country)
    fresh = [p for p in found if p["name"] not in already_seen and p["name"] not in config.WATCH_KNOWN]
    fresh.sort(key=lambda p: (len(p["topics"]), p["latest_year"]), reverse=True)
    return fresh[: config.WATCH_TOP_N], errors
