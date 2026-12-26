#!/usr/bin/env python3
"""Date every Nykaa affiliate link in live YouTube descriptions.

NAP (Nykaa Affiliate Program) only attributes sales to links created in the last 28 days. A
link's creation time is the ObjectId in the `adId` query param of its redirect: the first 8 hex
digits are a Unix timestamp. This script reads each video's public description, resolves every
`nykaa.onelink.me` / `nyk0.page.link` link, and reports its age.

Usage:
    python3 nap_link_age.py VIDEO_ID [VIDEO_ID ...] > ages.tsv
    python3 nap_link_age.py --ids-file ids.txt --warn-days 21 > ages.tsv

Output (TSV): video_id, link, created (YYYY-MM-DD or 'unknown'), age_days, status, target
status: fresh | refresh-soon (age >= warn-days) | expired (age >= 28) | unknown (no adId)
"""
import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36"
LINK_RE = re.compile(r"https://(?:nykaa\.onelink\.me/\w+/\w+|nyk0\.page\.link/\w+)")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def description(video_id):
    req = urllib.request.Request(
        f"https://www.youtube.com/watch?v={video_id}&hl=en",
        headers={"User-Agent": UA, "Accept-Language": "en"},
    )
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    m = re.search(r"var ytInitialPlayerResponse = (\{.+?\});(?:var|</script)", html, re.S)
    if not m:
        return ""
    return json.loads(m.group(1)).get("videoDetails", {}).get("shortDescription", "")


def resolve(link):
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(urllib.request.Request(link, headers={"User-Agent": "curl/8"}), timeout=20)
        return ""
    except urllib.error.HTTPError as e:
        return e.headers.get("Location", "") or ""
    except Exception:
        return ""


def created(target):
    m = re.search(r"adId=([0-9a-f]{8})", target)
    if not m:
        return None
    return dt.datetime.utcfromtimestamp(int(m.group(1), 16)).date()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--ids-file")
    ap.add_argument("--warn-days", type=int, default=21)
    a = ap.parse_args()
    ids = list(a.ids)
    if a.ids_file:
        ids += [l.strip() for l in open(a.ids_file) if l.strip()]
    today = dt.date.today()
    print("video_id\tlink\tcreated\tage_days\tstatus\ttarget")
    seen = {}
    for vid in ids:
        try:
            desc = description(vid)
        except Exception as e:
            print(f"{vid}\t-\t-\t-\terror\t{e}", flush=True)
            continue
        for link in sorted(set(LINK_RE.findall(desc))):
            if link not in seen:
                seen[link] = resolve(link)
                time.sleep(0.15)
            target = seen[link]
            c = created(target)
            if c is None:
                age, status = "", "unknown"
            else:
                age = (today - c).days
                status = "expired" if age >= 28 else "refresh-soon" if age >= a.warn_days else "fresh"
            short = re.sub(r"\?.*", "", target.replace("https://www.nykaa.com/", ""))[:90]
            print(f"{vid}\t{link}\t{c or 'unknown'}\t{age}\t{status}\t{short}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
