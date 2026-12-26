#!/usr/bin/env python3
"""products.py - find the products a YouTube description mentions and audit the links next to them.

    python3 products.py meta.json                 # meta.json: {"videos": {id: {title, description, keywords}}}
    python3 products.py meta.json --id VIDEO_ID   # one video, full detail
    python3 products.py meta.json --csv out.csv   # one row per video: products found, link status, action

Input is the watch-page metadata (title, shortDescription, keywords). The script does not touch any
website: it only reads text, so it is safe to run over a whole channel before deciding what to fix.

Action per video:
  ok               every named product sits next to an affiliate link
  add-links        products are named but at least one has no affiliate link
  name-products    the title or tags say it is a product video, but the description names no product
  skip             not a product video (travel, vlog, story)
"""
import json, re, sys, csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
AFFILIATE = {  # domain fragment -> label. Add a creator's own shortener here.
    "nykaa.onelink.me": "nykaa-affiliate", "nyk0.page.link": "nykaa-affiliate", "bitli.in": "nykaa-affiliate",
    "wishlink.com": "wishlink", "amzn.to": "amazon-affiliate", "fkrt.it": "flipkart-affiliate",
    "fktr.in": "flipkart-affiliate", "myntr.it": "myntra-affiliate", "bit.ly": "shortlink",
}
PLAIN = {"nykaa.com": "nykaa-plain", "amazon.in": "amazon-plain", "flipkart.com": "flipkart-plain"}
PRODUCT_HINT = re.compile(r"swatch|review|lipstick|mist|perfume|serum|sunscreen|foundation|concealer|mascara|"
                          r"palette|blush|haul|sale|dupe|kajal|liner|moisturi|cream|balm|tint|lip combo|"
                          r"skincare|haircare|products?|favourites?|favorites?", re.I)
SECTION = re.compile(r"^\s*(?:🛍️?\s*)?(products?( featured| used| mentioned| reviewed)?|shop( the [a-z ]+)?|"
                     r"perfumes reviewed|what i used|lipsticks?|items?)\s*[:\-]?\s*$", re.I)

def load_brands():
    out = []
    for line in open(os.path.join(HERE, "brands.txt")):
        line = line.split("#")[0].strip()
        if not line: continue
        name, _, al = line.partition("=")
        names = [name.strip().lower()] + [a.strip().lower() for a in al.split(",") if a.strip()]
        out.append((name.strip(), sorted(set(names), key=len, reverse=True)))
    return out
BRANDS = load_brands()

def link_kind(url):
    host = url.split("/")[2].lower() if "://" in url else url
    for k, v in {**AFFILIATE, **PLAIN}.items():
        if k in host: return v
    return "other"

def products(desc):
    """Return [(product_text, link_or_None)]. A product is a line (or a line plus the next line's URL)
    that names a known brand, or any line inside a 'Products:' style section."""
    lines = [l.strip(" -•*–\t") for l in desc.splitlines()]
    found, in_section = [], False
    for i, l in enumerate(lines):
        if not l: in_section = False; continue
        if SECTION.match(l): in_section = True; continue
        if l.startswith("#") or l.lower().startswith(("instagram", "follow", "business", "email", "for collab")): continue
        url = re.search(r"https?://\S+", l)
        text = re.sub(r"https?://\S+", "", l).strip(" :-–|")
        if not text: continue
        low = text.lower()
        if re.search(r"\bcode\b|% off|coupon|discount", low) or any(low == a for _, al in BRANDS for a in al): continue
        branded = any(re.search(r"(?<![a-z])" + re.escape(a) + r"(?![a-z])", low) for _, al in BRANDS for a in al)
        if not (branded or in_section) or len(text) > 90 or len(text.split()) > 12 or text.endswith(("?", "!", ".")): continue
        if not url and i + 1 < len(lines) and re.match(r"^https?://\S+$", lines[i + 1]): url = re.match(r"\S+", lines[i + 1])
        found.append((text, url.group(0) if url else None))
    return found

def audit(v):
    title, desc = v.get("title", ""), v.get("description") or ""
    items = products(desc)
    links = re.findall(r"https?://\S+", desc)
    kinds = sorted({link_kind(u) for u in links})
    is_product = bool(PRODUCT_HINT.search(title + " " + " ".join(v.get("keywords", []))))
    brand_in_title = [b for b, al in BRANDS if any(re.search(r"(?<![a-z])" + re.escape(a) + r"(?![a-z])", title.lower()) for a in al)]
    unlinked = [p for p, u in items if not u or link_kind(u) in ("nykaa-plain", "amazon-plain", "flipkart-plain")
                or re.search(r"youtu|instagram", u)]
    if items and not unlinked: action = "ok"
    elif items: action = "add-links"
    elif is_product or brand_in_title: action = "name-products"
    else: action = "skip"
    return {"products": items, "unlinked": unlinked, "link_kinds": kinds, "brands_in_title": brand_in_title, "action": action}

def main(a):
    meta = json.load(open(a[0]))["videos"]
    if "--id" in a:
        vid = a[a.index("--id") + 1]
        if "description" not in meta[vid]: sys.exit(f"{vid}: no description in this file (status {meta[vid].get('status')}) - refetch it")
        r = audit(meta[vid])
        print(meta[vid]["title"]); print("action:", r["action"], "| links:", ", ".join(r["link_kinds"]) or "none")
        for p, u in r["products"]: print(f"  {'LINK ' if u else 'NONE '} {p}" + (f"  -> {u}" if u else ""))
        if r["brands_in_title"] and not r["products"]: print("  brands in title:", ", ".join(r["brands_in_title"]))
        return
    out = []
    for vid, v in meta.items():
        if "description" not in v: continue
        r = audit(v)
        out.append({"video_id": vid, "title": v["title"], "action": r["action"], "n_products": len(r["products"]),
                    "n_unlinked": len(r["unlinked"]), "link_kinds": " ".join(r["link_kinds"]),
                    "brands_in_title": " ".join(r["brands_in_title"]),
                    "products": " || ".join(p for p, _ in r["products"])[:500]})
    if "--csv" in a:
        with open(a[a.index("--csv") + 1], "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    from collections import Counter
    print(Counter(o["action"] for o in out))

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1:])
