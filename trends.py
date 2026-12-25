"""Marks which stories people are talking about right now. Uses only free, official sources:
how many news sites cover a story, Wikipedia's most-viewed pages, and the Hacker News front page (AI and IT)."""
import datetime as dt, re
from urllib.parse import urlparse
import requests

HEADERS = {"User-Agent": "shorts-factory/1.0 (https://github.com/toffeegarcia/shorts-factory)"}
STOP = set("""a an and are as at be been but by can could for from has have how in into is it its just may more most
new not now of off on or our out over says say said she he her his so than that the their them they this to up us was we
were what when where which who why will with would you your after about before first year years day days week today
best top latest news video watch live vs amid against""".split())

# Holidays and dates are always busy pages, so they say nothing about a story
SEASONAL = re.compile(r"\b(christmas|xmas|boxing day|new year|easter|halloween|thanksgiving|hanukkah|valentine|ramadan|eid|diwali|"
                      r"january|february|march|april|may|june|july|august|september|october|november|december)\b", re.I)

def words(text):
    return {re.sub(r"(?:'s|s)$", "", w) for w in re.findall(r"[a-z0-9][a-z0-9'-]+", text.lower().replace("\u2019", "'"))
            if w not in STOP and len(w) > 2}

def same_story(a, b):
    """True when two headlines look like the same event."""
    shared = len(a & b)
    return shared >= 3 and shared / min(len(a), len(b)) >= 0.5

def outlet(url):
    host = (urlparse(url).hostname or "").split(".")
    return ".".join(host[-3:] if len(host) > 2 and host[-2] in ("co", "com") else host[-2:])

def wikipedia_top():
    """Most-viewed English Wikipedia pages of the latest available day, as {title: rank}."""
    for back in (1, 2):
        day = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=back)
        r = requests.get("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/"
                         + day.strftime("%Y/%m/%d"), headers=HEADERS, timeout=25)
        if r.ok:
            top = {}
            for a in r.json()["items"][0]["articles"][:600]:
                t = a["article"].replace("_", " ")
                if ":" in t or re.match(r"(Main Page|List of|Deaths in|\d+$)", t):
                    continue
                t = re.sub(r"\s*\(.*?\)$", "", t)
                # A plain single word ("Artificial") is too vague; names like "ChatGPT" are fine
                if not SEASONAL.search(t) and (" " in t or re.search(r"[A-Z0-9]", t[1:])) and len(t) >= 4:
                    top.setdefault(t, a["rank"])
            return top
    r.raise_for_status()

def hacker_news():
    r = requests.get("https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=60", headers=HEADERS, timeout=25)
    r.raise_for_status()
    return [(words(h["title"]), h.get("points") or 0) for h in r.json()["hits"] if h.get("title")]

def attempt(name, fn, empty):
    try:
        got = fn()
        print(f"trend source {name}: {len(got)} entries")
        return got
    except Exception as e:                    # trends are a bonus, never a reason to stop
        print(f"trend source skipped: {name} ({e})")
        return empty

def rank(stories, topic_key):
    """Merges copies of the same story, adds 'why' notes and a score, and puts trending stories first."""
    wiki = attempt("Wikipedia", wikipedia_top, {})
    hn = attempt("Hacker News", hacker_news, []) if topic_key in ("ai", "it") else []
    merged = []
    for s in stories:
        s["_w"] = words(s["title"])
        twin = next((m for m in merged if same_story(m["_w"], s["_w"])), None)
        if twin:
            twin["copies"].append(s)
        else:
            merged.append({**s, "copies": []})
    for m in merged:
        m["why"], m["score"] = [], 0
        sites = {outlet(m["url"])} | {outlet(c["url"]) for c in m["copies"]}
        if len(sites) > 1:
            m["score"] += 3 * (len(sites) - 1)
            m["why"].append(f"covered by {len(sites)} news sites")
        hits = [(r, t) for t, r in wiki.items() if re.search(rf"\b{re.escape(t)}\b", m["title"])]
        if hits:
            r, t = min(hits)
            m["score"] += 3 if r <= 100 else 2
            m["why"].append(f"\"{t}\" is number {r} of Wikipedia's most-viewed pages")
        points = max((p for w, p in hn if same_story(w, m["_w"])), default=0)
        if points:
            m["score"] += 3 if points >= 200 else 2
            m["why"].append(f"on the Hacker News front page with {points} points")
    return sorted(merged, key=lambda m: -m["score"])
