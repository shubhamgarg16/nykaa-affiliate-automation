---
name: yt-affiliate
description: >-
  Add affiliate links for every product a YouTube video mentions: build the
  product list from the description, the transcript (dupes and "smells like"
  comparisons included) and the existing Shopping tags, look each one up on
  Nykaa, check stock, generate the creator's Nykaa Affiliate (NAP) link,
  rebuild the description with a grouped shop block, and tag the same products
  in YouTube Shopping. Out-of-stock products get a
  shade swap or a brand/category/home fallback link. Use for "add affiliate
  links", "monetise my descriptions", "link the products", "my links are
  missing", "Nykaa links", "tag products", "YouTube Shopping", or any description that names products without links.
---

# yt-affiliate

A product video with no link in the description leaves money on the table, and the viewers who came
from search are the ones most ready to buy. This skill works for any creator. The only per-channel input
is a small config file.

## Inputs

- **Channel config** at `channels/<channel>/affiliate.json` (copy `affiliate.example.json`).
  It holds the affiliate portal, the link domains that count as "already affiliate", the fallback links,
  and the disclosure line in the creator's voice.
- **Video metadata**: `{"videos": {id: {title, description, keywords}}}`. Fetch the watch pages from a
  youtube.com tab in the creator's browser (the `ytInitialPlayerResponse.videoDetails` object). Studio
  data is not needed.
- **The creator's browser**: a Claude in Chrome profile signed in to the affiliate portal
  (Nykaa: https://affiliate.nykaa.com, "NAP"). **Never type a password or OTP.** If the portal shows a
  login screen, stop and ask the creator to sign in, then continue.

## Method

1. **Triage the channel.** `python3 products.py meta.json --csv audit.csv` gives each video one action:
   `ok` (every product linked), `add-links` (products named, links missing or plain), `name-products`
   (a product video whose description names nothing), or `skip` (travel, vlog, story). Work in this order:
   most search views first, then newest. Search viewers buy; feed viewers mostly don't.
2. **Get the full product list for one video from three sources, every time.** The description alone
   misses products, especially the dupes and "smells like / similar to" comparisons people search for.
   1. *Description*: `python3 products.py meta.json --id VIDEO_ID` (a triage tool, so correct it by reading).
   2. *Transcript* (required): on the watch page, expand the description, click **Show transcript**,
      then read `ytd-engagement-panel-section-list-renderer[visibility="ENGAGEMENT_PANEL_VISIBILITY_EXPANDED"]`
      `.innerText` (works even when extensions hide the side panel). Don't use the caption `baseUrl`
      fetch or `get_transcript`: they come back empty or 400 without YouTube's token. Auto-captions for
      Hinglish creators are in Devanagari, so search for brand names spelt in Devanagari too
      (बरबेरी, काइली, लताफा…) plus "dupe/ड्यूप", "smells like", "similar/सिमिलर", "compare", "combo".
      Note each product with its timestamp, and whether it was *reviewed*, *compared* ("X smells like Y"),
      *recommended as the dupe*, or only *named in passing*.
   3. *YouTube Shopping tags already on the video*: the product shelf on the watch page, or Studio →
      Details → tagged products. The creator often tags the dupes without naming them in the description.
   **Shorts and GRWMs that already carry Shopping tags: the tags *are* the product list** (creator's rule,
   Nov 2026). Don't mine the transcript or frames. Read the tag titles in Studio for names and shades,
   and take the exact Nykaa URLs from the logged-in watch page (`fetch('/watch?v=ID')` from a youtube.com
   tab, then match `nykaa.com/<slug>/p/<id>`). The logged-out page doesn't show Shorts tags.
   After saving a description full of links, YouTube auto-adds generic ✦ listings, sometimes the wrong
   variant (another shade, a stick instead of a powder). Reopen the tagger and remove them.
   Otherwise merge the three into one list. Link everything that was reviewed, compared or recommended. Skip
   things only named in passing unless the creator wants them. Write each product as
   **Brand + product line + shade/variant + size**. If a shade or size can't be identified, link the
   product page without a `skuId` (the viewer picks) or ask the creator. Never guess a shade.
3. **Find each product on Nykaa** (in the creator's browser):
   `https://www.nykaa.com/search/result/?q=<brand product shade>`. Take the first result whose name has
   the brand, the product line and the shade (`a[href*="/p/"]` holds name + URL). Open the product page,
   choose the shade, and copy the page URL with its `skuId`.
4. **Check stock** on the product page. JSON-LD `"availability":"InStock"` (or `"inStock":true`) means
   in stock. `OutOfStock` or a "Notify me" button means out. Don't grep the page for "out of stock":
   the text appears on in-stock pages too.
5. **Out of stock: pick the fallback in this order** and record which one you used:
   1. *Same product, nearest in-stock shade.* Name the swap in the line, e.g. "(Cinnamon Roll sold out,
      Mocha is the closest)". Only do this when the creator has swatched or used that shade, or approves it.
   2. *Brand page on Nykaa* (`nykaa.com/brands/<brand>/c/...`), so the click still lands on the brand.
   3. *Category page* (for example lip liners) when the brand isn't on Nykaa.
   4. *The Nykaa home or current-sale link* from the config, as a last resort.
   Status values: `in-stock`, `oos-shade-swap`, `oos-fallback`.
6. **Generate the affiliate link** in the portal. NAP: **Create Links → Create Page Link**
   (`affiliate.nykaa.com/create-page-link`). Give it a name like `YT <videoId> <product>`, paste the product (or
   fallback) URL **with `?skuId=`** so the shade is kept, click "Generate shareable link", and copy the
   `nykaa.onelink.me/...` link from the Shareable Link box. Don't use "Product Links": it only makes an HTML
   widget. Variants (shades, scents) of one product share a `/p/<id>`, and the search-result hrefs carry each
   variant's `skuId`. Generate one product at a time and
   check that the copied link opens the right product before using it. It must resolve to the same
   `/p/<id>?skuId=` with the creator's `affiliateId`. The first time you use a portal,
   record its exact clicks in the config's `portal_steps` so the next run doesn't have to rediscover them.
7. **Every Nykaa link must be younger than 28 days.** NAP only attributes a sale to a link created in the last
   28 days. An older link still redirects, carries the affiliate id and *looks* fine, but it earns nothing.
   So "it resolves" is not a pass. Regenerate every Nykaa link (`onelink`, old `nyk0.page.link`) on every
   video you touch, and log each one with today's date. To date a live link without the portal, resolve it
   and read `adId` from the redirect: it's a MongoDB ObjectId, and its first 8 hex digits are the creation
   time (`date -r $((16#<8hex>))`). `link_age.py` does this for a whole channel.
   Other networks (Myntra wishlinks, brand codes) follow their own rules. Keep them unless they're dead.
8. **Group the shop block.** The reviewed products come first. Dupes and comparisons go under their own
   subheading (`"group": "Dupes & comparisons from the video"` in links.json), each with a short note in
   the creator's own words and the timestamp, e.g. "(Rose Quartz reminded me of it, 3:51)". Add a set or
   combo link when the creator talks about buying the whole collection.
9. **Rewrite the description.** If a `yt-seo` skill is installed, use it for the steps below. If not, follow
   the same steps yourself, or use the links-only fallback at the end of this step.
   1. Build the shop block: `python3 describe.py --products links.json --config affiliate.json --desc /dev/null --block-only`.
   2. Invoke `yt-seo` with the video id, the creator's voice (their own existing description and the
      transcript), the transcript facts
      (what was said, the timestamps), and the shop block. yt-seo writes:
      - the first two lines for the 3 queries the video should win (product names, dupe questions);
      - the shop block straight under them (above the fold, disclosure first);
      - chapters from the transcript timestamps (`yt-chapters` rules: start at 0:00, at least 3, each
        ≥ 10 s);
      - the long version.
   3. **Old product lines are replaced** by the shop block. Everything else the creator wrote is kept:
      story, scent or product notes, socials, coupon codes, `#ad` / `#partnership`, hashtags. Typos and
      markdown that YouTube doesn't render (`**`) may be cleaned. Never add a claim, number or price
      the video doesn't make.
   4. **No repeats.** Keep what is unique in the creator's text (product notes, opinions, story). Cut
      lines that only preview something the opening, shop block or chapters now cover ("Here's what we're
      talking about", "Let's talk about it!", "I'll be sharing…"). Then check: no question, claim or
      product list appears more than twice outside the links and chapters, and no teaser comes after
      the shop block has already answered it.
   5. **Footer, always:** a subscribe nudge with the `?sub_confirmation=1` link, the socials, and the
      business email, from `affiliate.json` → `footer`. Put it before the hashtags. Check the handle
      first: fetch `/channel/<id>` and read `canonicalBaseUrl`, because handles change and an old
      `@handle` link 404s. Take the email and socials only from the config or the creator's own
      recent descriptions, never guessed.
   6. **Video tags (yt-seo's tags rule, always part of the rewrite):** up to 15 tags, in this order:
      the exact product + shade names from the shop block, the brand + product line, the spellings and
      short forms people type (e.g. "dalba", "lrp uvmune 400", "bbw"), then 2–3 topic queries. Replace
      keyword dumps and stale year/sale tags; never add unrelated trending tags. In Studio: remove each
      chip in the Tags field, focus the input and type the list comma-separated, save, then check
      `"keywords"` on the watch page.
   7. Run the query test (yt-seo) and check the 5,000-character limit.
   8. Show `diff old.txt new.txt`: every `<` line has to be either a replaced product line or a
      rewritten opening, and say which.
   Links-only fallback (when the creator wants no rewrite): `describe.py --desc old.txt --products
   links.json --config affiliate.json` replaces the old product lines in place and keeps every other line
   byte-for-byte. `--keep-old-list` inserts without removing anything.
10. **Tag the same products in YouTube Shopping: every store that sells it** (Studio → video → Details →
    tagged products → pencil → *Tag products*, or *Products* for videos with none yet). Viewers buy where
    they already shop, so tag **one listing per store per product** (Nykaa, Amazon, Flipkart, Myntra… as
    the dialog offers them), not just the highest-commission one.
    - Search by brand + product + shade/size, or paste the product link. Pick the listing that matches
      the exact variant. If a store only has a different size, tag it only if it's the same product.
    - Per store, pick the best listing: the exact variant, in stock, from the brand or the store's own
      listing rather than a reseller, then the higher "Est. % commission". The dialog only shows
      about 8 results, so search each product once by name and once with the size ("… 100ml").
    - Save the plan as `data/affiliate/<date>-<videoId>/shopping_tag_plan.csv`.
    - **Timestamp every tag** inside the part of the video where that product is discussed (step 2's
      transcript timestamps; dupes in the stretch where they're compared). Studio's timeline is
      **one lane: slots can't overlap** ("Can't add over other timestamps"), so stores for one product
      can't share a moment. Give each store its own back-to-back slot within that product's section.
      Studio rules found on 1 Nov 2026:
      - A slot runs from the playhead to the next slot, at most 60 s.
      - Slots under about 16 s are refused (15 s failed, 16 s worked).
      - A slot starting exactly where another ends is refused; start 1 s later.
      - No slot may start in the first 30 s ("Can't add in first 30s").
      - YouTube auto-places some tags at arbitrary times (e.g. a shade at another shade's chapter): check them and re-place.
      Place slots **from the end of a section backwards** so each one stops at the next. Set the
      playhead by typing `MM:SS:FF` into the time box + Enter, then click the product's "+".
      The trash buttons on the timeline only work by clicking the visible icon (scroll the timeline
      with its scrollbar). The ref-based "Remove" buttons do nothing.
    - **Dedupe after every description save.** Same product + same store tagged twice: keep the copy
      with the exact shade/size from the shop block (else the one with a timestamp, else the creator's
      own), and remove the rest. Also remove a tag that is a different product or shade from the one used
      in the video (e.g. the wrong Smashbox shade, a lip crayon tagged for a bullet lipstick). Keep the
      same product from *different* stores, and different sizes/formats (mini vs full, mist vs cream).
      In the *Tag products* dialog, each tag's row has a `ytcp-icon-button[aria-label="Delete"]` that
      works when clicked by script. Match on the row's first line (name) plus store.
    - **Timestamps where the transcript or chapters give them.** Keep sensible existing ones (YouTube
      auto-places some). If a chapter has no free gap of 16 s or more, leave the tag untimed and say so.
      Videos with unusable transcripts and no chapters get no timestamps.
    - **Saving a description with store links auto-tags those products** (marked ✦), and they can
      duplicate existing tags. After the description save, reopen the tag list and remove the duplicates.
    - Keep within the per-video tag limit Studio shows. If the full set doesn't fit, cover every product
      in at least one store first, then add stores in this order: Nykaa (the description links it),
      then the highest commission.
    - Remove nothing the creator tagged unless it's the wrong product.
    - This edits the live video. Show the plan (product → store → listing → commission → timestamp),
      and save (*Next* → *Save*) only after approval. If the channel has no Products section, it isn't
      in YouTube Shopping: say so and skip this step.
11. **Show the diff and wait.** For each video, show the creator the product table (name → link → stock
   status → fallback used) and the new description. Paste into Studio (Details → Description → Save) only
   after an explicit yes for that video, or for a batch the creator has named.
12. **Log it** in `channels/<channel>/affiliate_log.csv` with the date, video id, product,
    link, status and fallback, so stock can be rechecked later. Out-of-stock fallbacks are the first
    thing to revisit when a sale starts.

## Tools that make it fast (found 1 Nov 2026)

- **The creator's Shopping tags** give exact product URLs with `skuId`: read `ytInitialData` on the watch page.
- **Link health:** `curl -w '%{redirect_url}'` resolves onelinks. Firebase `nyk0.page.link` links need `?d=1` to show
  their target. Some old onelinks open the App Store on desktop, so test every old link; don't assume.
- **Stock checks run one at a time** (≥300 ms apart). Concurrent fetches return false 404s and false InStock results.
- **Studio quirks:** the first load of a video's edit page is often blocked for automation by a browser extension, so
  load it twice or use a fresh tab. A scripted Save click sometimes doesn't register: confirm `ytcp-button#save` is
  disabled, otherwise click it. Saving a description with store links **auto-tags** those products, so dedupe tags afterwards.

## Quick-fix mode (old videos)

Where most products are discontinued, don't rewrite. Replace only dead or App-Store links (successor or same-scent
product if one exists, else a Nykaa results page for brand + product type, labelled "(discontinued, link shows
similar)"), fix the footer handle, drop keyword dumps, and pick the 15 most searchable hashtags. Leave everything else as it is.

## Refresh cycle (every ~3 weeks)

NAP links stop attributing after 28 days, so a monetised description goes stale on a timer. Every 3 weeks:
1. Run `link_age.py` on the channel's live descriptions and list links that are older than 21 days or will be within 7 days.
2. Regenerate them in NAP for the same product URL. Recheck stock, because a sold-out product gets its fallback now.
3. Swap only the link codes in each description (same text), save in Studio, and log the new codes with the date.
Prioritise by views in the last 28 days: a stale link on a video nobody watches costs nothing.

## Rules

- No passwords, OTPs or account changes. The creator signs in, and the skill only reads and generates links.
- Never invent a product, a shade or a price. If it isn't in the video, the description or the creator's
  answer, it doesn't go in.
- One product, one link. Never point a named product at an unrelated product.
- Disclosure line on every description that carries affiliate links.
- Keep any `#ad` / `#partnership` marker the video already has.

## The gate

Nothing publishes on its own. The skill drafts the links and the description, and the creator approves
each paste into Studio. Every run ends with the product table (source: description / transcript timestamp / shelf), the new
description, the Shopping-tag changes, and the question:
**paste it, or change it?**
