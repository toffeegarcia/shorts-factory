"""Looks for approved videos on the public YouTube channel and records the result in status.xml.
Zapier watches status.xml and emails each new entry."""
import datetime as dt, email.utils, json, re, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path
import requests, yaml

ROOT = Path(__file__).parent
NOW = dt.datetime.now(dt.timezone.utc)

def key(title):
    return re.sub(r"\W+", "", title).casefold()

def channel_videos(channel_id):
    """Newest public videos as {title key: link}. Raises if YouTube can't be read."""
    for attempt in range(4):
        r = requests.get("https://www.youtube.com/feeds/videos.xml", params={"channel_id": channel_id}, timeout=30)
        if r.ok:
            ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
            return {key(e.findtext("a:title", "", ns)): "https://youtu.be/" + e.findtext("yt:videoId", "", ns)
                    for e in ET.fromstring(r.content).findall("a:entry", ns)}
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"YouTube feed answered {r.status_code}")

def deadline(approved):
    """When to worry: an hour after the first 08:15 UTC (4:15 PM Manila) retry that follows approval."""
    retry = approved.replace(hour=8, minute=15, second=0, microsecond=0)
    if retry <= approved:
        retry += dt.timedelta(days=1)
    return retry + dt.timedelta(hours=1)

def review(videos, live, now):
    """Updates the videos in place and returns the new events."""
    events = []
    for v in videos:
        if v["status"] != "approved" or v.get("result") == "uploaded" or v.get("notify") is False:
            continue
        approved = dt.datetime.fromisoformat(v["approved_at"])
        link = live.get(key(v["title"]))
        if link:
            v.update(result="uploaded", youtube_url=link)
            events.append({"id": v["id"] + "-uploaded", "title": f"Uploaded: {v['title']}", "link": link,
                           "text": f"Your video is live on YouTube.\n\n{v['title']}\n{link}"})
        elif now > deadline(approved) and not v.get("result"):
            v["result"] = "late"
            events.append({"id": v["id"] + "-late", "title": f"Not uploaded yet: {v['title']}", "link": v["file_url"],
                           "text": "This approved video is not public on your channel yet. Zapier may still retry at "
                                   "4:15 PM Manila time. You will get another email if it goes up.\n\n"
                                   f"{v['title']}\n\nTo upload it yourself, download it here:\n{v['file_url']}\n\n"
                                   "If you do, use the same title."})
    return events

def write_status(events, repo):
    path = ROOT / "status.json"
    log = (json.loads(path.read_text()) if path.exists() else []) + [
        {**e, "date": email.utils.format_datetime(NOW)} for e in events]
    log = log[-30:]
    path.write_text(json.dumps(log, indent=2, ensure_ascii=False))
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    for tag, text in (("title", "Upload results"), ("link", f"https://github.com/{repo}"), ("description", "Upload results")):
        ET.SubElement(ch, tag).text = text
    for e in reversed(log):
        it = ET.SubElement(ch, "item")
        for tag, text in (("title", e["title"]), ("link", e["link"]), ("pubDate", e["date"]), ("description", e["text"])):
            ET.SubElement(it, tag).text = text
        ET.SubElement(it, "guid", isPermaLink="false").text = e["id"]
    ET.indent(rss)
    ET.ElementTree(rss).write(ROOT / "status.xml", encoding="utf-8", xml_declaration=True)

def main():
    import os
    repo = os.environ["GITHUB_REPOSITORY"]
    live = channel_videos(yaml.safe_load((ROOT / "config.yaml").read_text())["youtube_channel_id"])
    print(f"{len(live)} recent public videos on the channel")
    paths = sorted((ROOT / "videos").glob("*.json"))
    videos = [json.loads(p.read_text()) for p in paths]
    for v in videos:
        v["file_url"] = f"https://github.com/{repo}/releases/download/videos/{v['id']}.mp4"
    events = review(videos, live, NOW)
    for p, v in zip(paths, videos):
        v.pop("file_url")
        if any(e["id"].startswith(v["id"]) for e in events):
            p.write_text(json.dumps(v, indent=2, ensure_ascii=False))
    if events or not (ROOT / "status.xml").exists():
        write_status(events, repo)
    print("events:", [e["title"] for e in events])

if __name__ == "__main__":
    main()
