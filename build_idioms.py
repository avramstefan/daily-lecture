"""Build data/idiom_pool.json from Wiktionary's English idioms. Run by hand, rarely.

Keeps idioms that state an origin, ranked by how many translations Wiktionary lists for
them (a rough sign of how established they are). Text is from Wiktionary, CC BY-SA 4.0.
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

API = "https://en.wiktionary.org/w/api.php"
AGENT = "daily-lecture-idiom-build/1.0 (https://github.com/avramstefan/daily-lecture)"
OUT = Path(__file__).parent / "data" / "idiom_pool.json"
LIMIT = 1500
UNWANTED = re.compile(r"\{\{(?:lb|lbl|label)\|en\|[^}]*\b(vulgar|offensive|derogatory|slur|obsolete|archaic)\b")


def query(session, **params):
    """One API request, waiting as long as the server asks when it is busy."""
    params |= {"action": "query", "format": "json", "formatversion": 2, "maxlag": 5}
    for attempt in range(8):
        r = session.get(API, params=params, timeout=60)
        if r.status_code == 200 and "error" not in (data := r.json()):
            time.sleep(5)
            return data
        wait = int(r.headers.get("Retry-After", 0)) or 60 * (attempt + 1)
        print(f"Asked to wait ({r.status_code}), sleeping {wait}s", flush=True)
        time.sleep(wait)
    sys.exit("Wiktionary kept refusing. Try again later.")


def english(text):
    m = re.search(r"(?ms)^==English==$(.*?)(?=^==[^=]|\Z)", text)
    return m[1] if m else ""


def entry(title, text):
    """Return the entry if it suits the paper, else None."""
    section = english(text)
    etymology = re.search(r"(?ms)^===+Etymology[^=]*===+$(.*?)(?=^==|\Z)", section)
    senses = [line for line in section.splitlines() if re.match(r"# (?!\{\{(alt|syn|abbr))", line)]
    if " " not in title or not etymology or not senses or UNWANTED.search(senses[0]):
        return None
    origin = etymology[1].strip()
    if len(re.sub(r"\{\{[^{}]*\}\}|<[^>]*>|[\[\]']", "", origin)) < 40:  # nothing but templates
        return None
    return {"phrase": title, "definition": "\n".join(senses[:3])[:600], "etymology": origin[:1200],
            "translations": len(re.findall(r"\{\{tt?\+?\|", section))}


def main():
    session = requests.Session()
    session.headers["User-Agent"] = AGENT
    titles, more = [], {}
    while True:
        data = query(session, list="categorymembers", cmtitle="Category:English idioms",
                     cmnamespace=0, cmlimit=500, **more)
        titles += [m["title"] for m in data["query"]["categorymembers"]]
        if not (more := data.get("continue")):
            break
    print(f"{len(titles)} idioms listed", flush=True)

    kept = []
    for start in range(0, len(titles), 50):
        more = {}
        while True:  # a large batch of pages can come back in parts
            data = query(session, titles="|".join(titles[start:start + 50]), prop="revisions",
                         rvprop="content", rvslots="main", **more)
            for page in data["query"]["pages"]:
                if "revisions" in page:
                    if e := entry(page["title"], page["revisions"][0]["slots"]["main"]["content"]):
                        kept.append(e)
            if not (more := data.get("continue")):
                break
        if start % 500 == 0:
            print(f"{start + 50} read, {len(kept)} usable", flush=True)

    kept.sort(key=lambda e: (-e["translations"], e["phrase"]))
    OUT.write_text(json.dumps(kept[:LIMIT], ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"Saved {len(kept[:LIMIT])} of {len(kept)} usable idioms", flush=True)


if __name__ == "__main__":
    main()
