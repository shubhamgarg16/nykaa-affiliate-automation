#!/usr/bin/env python3
"""describe.py - rebuild a YouTube description with a shop block of affiliate links.

    python3 describe.py --desc old.txt --products links.json [--config affiliate.json] > new.txt

links.json is a list, in the order the products appear in the video:
    [{"name": "MARS Edge Of Desire Lip Liner - 13 Cinnamon Roll", "url": "https://nykaa.onelink.me/...",
      "status": "in-stock" | "oos-shade-swap" | "oos-fallback", "note": "optional, shown after the name",
      "group": "optional subheading, e.g. "Dupes & comparisons from the video""}]
Products without a group come first; each group then gets its own subheading, in first-seen order.

This is the links-only path. A full rewrite goes through the yt-seo skill (see SKILL.md step 9), which
uses shop_block() from here for the product section.

By default the old product lines are REPLACED: lines that name a product now in the shop block (and the
bare URL line under each, and a "Products featured:" header left empty) are removed, and the shop block
is inserted after the opening (the first two non-empty lines, or the first one if it is already a
paragraph over 150 chars). Every other line stays exactly as it was and in the same order. The script
checks this before printing, exits if any non-product line changed or disappeared, and prints each
removed line to stderr so it can be shown to the creator.

    --keep-old-list      keep the old product lines too (insert only, nothing removed)
    --block-only         print just the shop block (input for the yt-seo rewrite)

It refuses to print a result longer than YouTube's 5,000-character limit.
"""
import json, re, sys, argparse

LIMIT = 5000
DEFAULT = {"disclosure": "Affiliate links below: I may earn a small commission at no extra cost to you.",
           "header": "🛍️ SHOP THE PRODUCTS", "oos_note": "(out of stock right now, link opens similar picks)"}

def norm(s): return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

def split_opening(lines):
    """The opening stays on top: two short lines, or one line if it is already a paragraph (>150 chars),
    so the shop block sits near the "...more" fold."""
    head, i = [], 0
    while i < len(lines):
        filled = [l for l in head if l.strip()]
        if len(filled) >= 2 or (filled and len(filled[0]) > 150): break
        head.append(lines[i]); i += 1
    return head, lines[i:]

def shop_block(products, cfg):
    block = [cfg["header"], cfg["disclosure"]]
    groups = [None] + list(dict.fromkeys(p["group"] for p in products if p.get("group")))
    for g in groups:
        items = [p for p in products if p.get("group") == g]
        if g and items: block += ["", g]
        for p in items:
            note = p.get("note") or (cfg["oos_note"] if p["status"] == "oos-fallback" else "")
            block.append(f"• {p['name']}{(' ' + note) if note else ''}: {p['url']}")
    return block

def dedupe(rest, products):
    """Opt-in only. Drop old lines that the shop block now repeats, and a list header left empty."""
    names = [set(norm(p["name"]).split()) for p in products]
    FILL = {"in", "the", "by", "shade", "from", "of", "and", "ft"}
    def is_dupe(l):
        toks = [t for t in norm(re.sub(r"https?://\S+", "", l)).split() if t not in FILL]
        if len(toks) < 2: return False
        return any(sum(t in m for t in toks) / len(toks) >= 0.75 for m in names)
    kept, removed, skip_url = [], [], False
    for l in rest:
        if skip_url and re.match(r"^\s*https?://\S+\s*$", l): skip_url = False; removed.append(l); continue
        skip_url = False
        if is_dupe(l): skip_url = not re.search(r"https?://", l); removed.append(l); continue
        kept.append(l)
    tidy = []
    for j, l in enumerate(kept):
        nxt = kept[j + 1] if j + 1 < len(kept) else ""
        if re.match(r"^\s*\W*\s*(products?|shop|items?)[a-z ]*:\s*$", l, re.I) and not nxt.strip():
            removed.append(l); continue
        tidy.append(l)
    return tidy, removed

def build(old, products, cfg, replace_old=False):
    lines = old.splitlines()
    head, rest = split_opening(lines)
    removed = []
    if replace_old: rest, removed = dedupe(rest, products)
    sep = [""] if head and head[-1].strip() else []
    after = [""] if rest and rest[0].strip() else []
    out_lines = head + sep + shop_block(products, cfg) + after + rest
    return "\n".join(out_lines) + ("\n" if old.endswith("\n") else ""), removed

def check_untouched(old, new, removed):
    """Every original line must still be there, unchanged and in order (bar the opt-in removals)."""
    want = [l for l in old.splitlines()]
    for r in removed:
        want.remove(r)
    it = iter(new.splitlines())
    missing = [l for l in want if not any(l == n for n in it)]
    return missing

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--desc", required=True); ap.add_argument("--products", required=True)
    ap.add_argument("--config"); ap.add_argument("--keep-old-list", action="store_true"); ap.add_argument("--block-only", action="store_true"); a = ap.parse_args()
    cfg = {**DEFAULT, **(json.load(open(a.config)) if a.config else {})}
    products = json.load(open(a.products))
    if a.block_only:
        sys.stdout.write("\n".join(shop_block(products, cfg)) + "\n"); return
    old = open(a.desc).read()
    out, removed = build(old, products, cfg, not a.keep_old_list)
    missing = check_untouched(old, out, removed)
    if missing: sys.exit("refusing: these original lines would change or disappear:\n" + "\n".join(missing))
    for r in removed: sys.stderr.write("removed (old product line): " + r + "\n")
    if len(out) > LIMIT: sys.exit(f"result is {len(out)} characters, over YouTube's {LIMIT}; trim the long version first")
    sys.stdout.write(out)

if __name__ == "__main__": main()
