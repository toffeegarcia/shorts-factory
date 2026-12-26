"""Adds a finished video to review.xml, which Zapier watches to email you the review and approval links.
Usage: python announce.py <video id> <issue number> <path to issue.md>"""
import datetime as dt, email.utils, html, json, os, re, sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent

def confirm_link(repo, action, vid):
    """Opens a prefilled GitHub page. Nothing happens until the owner taps Create there."""
    q = urllib.parse.urlencode({"title": f"{action} {vid}", "body": f"Tap the green Create button to {action} this video."})
    return f"https://github.com/{repo}/issues/new?{q}"

def email_html(v, repo, issue_md):
    e = html.escape
    watch = f"https://github.com/{repo}/releases/download/videos/{v['id']}.mp4"
    review = f"https://github.com/{repo}/issues/{v['issue']}"
    script = [l[2:].strip() for l in issue_md.splitlines() if l.startswith("> ")]
    a = lambda url, text: f'<a href="{e(url)}">{e(text)}</a>'
    return (f"<p><b>{e(v['title'])}</b> ({round(v['seconds'])} seconds)</p>"
            f"<p>1. {a(watch, 'Watch the video')}<br>2. {a(v['source_url'], 'Check the source article')}</p>"
            f"<p><b>Trending:</b> {e(v.get('why') or 'no, picked as the best fit for the topic')}<br><b>Visuals:</b> {e(v.get('visuals') or 'stock footage')}</p>"
            f"<p><b>Script</b><br>{'<br>'.join(e(s) for s in script)}</p>"
            f"<p>{a(confirm_link(repo, 'approve', v['id']), 'APPROVE')} (goes public on YouTube)<br>"
            f"{a(confirm_link(repo, 'reject', v['id']), 'REJECT')}</p>"
            f"<p>Each link opens GitHub. Tap Create there to confirm.<br>"
            f"To change the title, comment <b>approve: Your new title</b> on the {a(review, 'review page')} instead.</p>")

def main():
    vid, issue, md = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3]).read_text()
    repo = os.environ["GITHUB_REPOSITORY"]
    path = ROOT / "videos" / f"{vid}.json"
    v = json.loads(path.read_text())
    v["issue"] = issue
    path.write_text(json.dumps(v, indent=2, ensure_ascii=False))

    feed = ROOT / "review.xml"
    old = ET.parse(feed).getroot().findall("channel/item") if feed.exists() else []
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    for tag, text in (("title", "Videos to review"), ("link", f"https://github.com/{repo}"), ("description", "Waiting for approval")):
        ET.SubElement(ch, tag).text = text
    it = ET.SubElement(ch, "item")
    for tag, text in (("title", v["title"]), ("link", f"https://github.com/{repo}/issues/{issue}"),
                      ("pubDate", email.utils.format_datetime(dt.datetime.now(dt.timezone.utc))),
                      ("description", email_html(v, repo, md))):
        ET.SubElement(it, tag).text = text
    ET.SubElement(it, "guid", isPermaLink="false").text = f"review-{vid}"
    ch.extend([i for i in old if i.findtext("guid") != f"review-{vid}"][:9])
    ET.indent(rss)
    ET.ElementTree(rss).write(feed, encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    main()
