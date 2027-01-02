"""Handles your approve/reject comment, or the page opened from an email link. Approved videos are added to feed.xml, which Zapier watches."""
import datetime as dt, email.utils, json, os, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent

def write_feed(repo):
    done = [json.loads(p.read_text()) for p in (ROOT / "videos").glob("*.json")]
    done = sorted((v for v in done if v["status"] == "approved"), key=lambda v: v["approved_at"], reverse=True)[:20]
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    for tag, text in (("title", "Approved videos"), ("link", f"https://github.com/{repo}"), ("description", "Ready to upload")):
        ET.SubElement(ch, tag).text = text
    for v in done:
        url = f"https://github.com/{repo}/releases/download/videos/{v['id']}.mp4"
        it = ET.SubElement(ch, "item")
        ET.SubElement(it, "title").text = v["title"]
        ET.SubElement(it, "link").text = url
        ET.SubElement(it, "guid", isPermaLink="false").text = v["id"]
        ET.SubElement(it, "pubDate").text = email.utils.format_datetime(dt.datetime.fromisoformat(v["approved_at"]))
        ET.SubElement(it, "description").text = v["description"]
        ET.SubElement(it, "enclosure", url=url, type="video/mp4", length="0")
    ET.indent(rss)
    ET.ElementTree(rss).write(ROOT / "feed.xml", encoding="utf-8", xml_declaration=True)

def replacement_topic(v, now):
    """The topic to remake after a rejection, or None. Only for today's first video, and not late at night,
    when a new video would count as tomorrow's."""
    today = now.strftime("%Y%m%d")
    made = [json.loads(p.read_text()) for p in (ROOT / "videos").glob(f"{today}-*.json")]
    made = [x for x in made if x["status"] != "withdrawn"]
    return v["topic"] if v["id"].startswith(today) and len(made) == 1 and now.hour < 22 else None

def main():
    comment = os.environ["COMMENT"].strip()
    this_issue = os.environ["ISSUE"]
    if os.environ.get("FROM_EMAIL") == "true":       # the issue title is "approve <video id>"
        m = re.fullmatch(r"(?:approve|reject) (\d{8}-\d{6})", comment, re.I)
    else:
        m = re.search(r"<!-- video-id:(\d{8}-\d{6}) -->", os.environ["ISSUE_BODY"])
    cmd = re.match(r"(approve|reject)\b\s*:?\s*(.*)", comment, re.I)
    if not m or not cmd:
        sys.exit("Not a review command.")
    path = ROOT / "videos" / f"{m[1]}.json"
    v = json.loads(path.read_text())
    if v["status"] == "withdrawn":
        reply = "This version was withdrawn because of wrong visuals. Please review the newer one."
    elif v["status"] == "approved":
        reply = "This one was already approved."
    elif cmd[1].lower() == "approve":
        new_title = re.sub(r"[<>]", "", cmd[2]).strip()
        if ":" in comment[:9] and new_title:
            v["title"] = new_title[:95]
        v.update(status="approved", approved_at=dt.datetime.now(dt.timezone.utc).isoformat())
        reply = f"Approved: **{v['title']}**. Zapier checks about every 15 minutes, then uploads it."
    else:
        first_time = v["status"] == "waiting"
        v["status"] = "rejected"
        reply = "Rejected. It will not be uploaded."
        topic = replacement_topic(v, dt.datetime.now(ZoneInfo("Asia/Manila"))) if first_time else None
        if topic:
            (ROOT / "replace.txt").write_text(topic)
    path.write_text(json.dumps(v, indent=2, ensure_ascii=False))
    write_feed(os.environ["GITHUB_REPOSITORY"])
    (ROOT / "reply.txt").write_text(reply)
    (ROOT / "close.txt").write_text("\n".join(sorted({this_issue, str(v.get("issue", this_issue))})) + "\n")

if __name__ == "__main__":
    main()
