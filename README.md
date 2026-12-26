# nykaa-affiliate-automation

A Claude Code skill that turns the products named in a YouTube video into working affiliate links.

Beauty creators talk about ten products in a video and link two of them. The links that do exist expire quietly: as of November 2026, Nykaa's affiliate programme credits sales only to links created in the last 28 days. An older link still opens the right page and earns nothing.

## What it does

1. **Finds every product** from the description, the transcript and the video's existing Shopping tags, including comparisons such as "smells like" and "dupe for".
2. **Finds each one on Nykaa** and checks stock, down to the shade.
3. **Creates the affiliate link** in the creator's own signed-in browser. If an item is sold out, it falls back to a close shade, then the brand, then the category.
4. **Rebuilds the description** with a grouped shop block, disclosure first, and keeps the creator's own words.
5. **Plans YouTube Shopping tags** with timestamps.
6. **Finds expired links** across a channel so they can be refreshed.

Nothing is published automatically. The creator sees the product table and the new description, and approves each video.

## Install

```
/plugin marketplace add shubhamgarg16/nykaa-affiliate-automation
/plugin install nykaa-affiliate-automation@shubham-creator-tools
```

Then ask: "add affiliate links to this video". Finding products and creating links uses [Claude in Chrome](https://claude.com/chrome) with the creator signed in to their affiliate account. The skill never handles passwords.

## The scripts also work alone

They need Python 3 and nothing else.

| Script | Use |
|---|---|
| [`products.py`](skills/yt-affiliate/products.py) | Audit a channel: which videos name products without links |
| [`describe.py`](skills/yt-affiliate/describe.py) | Insert the shop block; refuses to run if any other line would change |
| [`link_age.py`](skills/yt-affiliate/link_age.py) | Date every Nykaa link in live descriptions: fresh, refresh soon or expired |

Run the tests with `python3 -m unittest discover -s tests`.

## Limits

- Built for Nykaa and Indian beauty brands. Edit [`brands.txt`](skills/yt-affiliate/brands.txt) for another niche.
- YouTube Studio and the affiliate portal change their pages, so some steps will need updating.
- Follow your affiliate programme's terms, and disclose affiliate links.

Not affiliated with Nykaa or YouTube. MIT licence.
