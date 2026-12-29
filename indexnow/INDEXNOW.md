# IndexNow Kit — Agent Deals Portal

IndexNow is a free protocol for telling search engines that a URL
was added, changed, or deleted, instead of waiting for a crawler to
notice. For this portal it matters because Microsoft Copilot grounds
its web answers in Bing's index: a page Bing has not indexed cannot
be retrieved or cited by Copilot, and IndexNow shortens the time
before Bing comes to look.

**What IndexNow does and does not do:** it speeds up Bing (and the
other participating engines) discovering changed pages. It
guarantees neither indexing nor citation — each engine still decides
what to crawl, index, and cite.

## The key

This kit's key (generated for this portal; treat it as the site's
IndexNow identity, not a secret password):

```
841b7cce603372ebdcc8038306e63e00
```

The file `841b7cce603372ebdcc8038306e63e00.txt` in this folder
contains exactly the key and nothing else.

**Host the key file at the site root** of the public site, so it is
reachable at:

```
https://YOUR-DOMAIN/841b7cce603372ebdcc8038306e63e00.txt
```

Engines fetch that file to confirm the key belongs to the site
before accepting pings signed with it. If the key is ever rotated,
generate a new one (32 hex characters), host the new file, and use
the new key in pings from then on.

## Pinging

Send one GET per changed URL to either endpoint (they share
submissions with the other participating engines, which include
Bing, Yandex, Seznam, Naver, and Yep; Google does not participate):

```
https://api.indexnow.org/indexnow?url=<url-encoded URL>&key=841b7cce603372ebdcc8038306e63e00&keyLocation=https://YOUR-DOMAIN/841b7cce603372ebdcc8038306e63e00.txt
https://www.bing.com/indexnow?url=<url-encoded URL>&key=841b7cce603372ebdcc8038306e63e00&keyLocation=https://YOUR-DOMAIN/841b7cce603372ebdcc8038306e63e00.txt
```

The `keyLocation` parameter can be omitted when the key file sits at
the site root under its default name, as above. For batches, the
same endpoints accept a POST with a JSON body of up to 10,000 URLs
(`host`, `key`, `keyLocation`, `urlList`) — see indexnow.org.

Copy-paste example (replace `YOUR-DOMAIN` with the real domain; run
it once per changed product page):

```bash
curl "https://api.indexnow.org/indexnow?url=https%3A%2F%2FYOUR-DOMAIN%2Fproducts%2Fsony-wh-1000xm5-wireless-headphones&key=841b7cce603372ebdcc8038306e63e00&keyLocation=https://YOUR-DOMAIN/841b7cce603372ebdcc8038306e63e00.txt"
```

A `200` or `202` response means the submission was accepted for
processing — not that the page was indexed.

## When to ping

- **After each daily price refresh** — ping every product page whose
  prices changed, so the fresh numbers are what an index picks up.
- **When a product is added** to the tracked catalog — ping its new
  page.
- **When a product is removed** — ping its old URL once so engines
  learn it is gone.

Do not ping unchanged URLs on a schedule; IndexNow is a change
notification, and engines discount sites that cry wolf.

## Sitemap guidance

Keep an XML sitemap at `https://YOUR-DOMAIN/sitemap.xml` (a filled
starting point is `sitemap-template.xml` in this folder):

- List **canonical product URLs only** — one clean URL per product,
  no tracking parameters, no duplicates, no removed products.
- Keep `lastmod` **honest**: the time that page's content actually
  last changed (for this portal, the price-check time), in full ISO
  8601 with timezone. Do not stamp every URL with "now" on each
  build; Bing uses `lastmod` to prioritise recrawling and ignores
  sites whose dates are unreliable.
- Reference the sitemap from `robots.txt` (`Sitemap:` line) and
  submit it in Bing Webmaster Tools.

## Bing Webmaster Tools (where Copilot citations show up)

1. Verify the site in Bing Webmaster Tools (free) — by importing
   from Google Search Console, or with the XML file / meta tag /
   DNS methods it offers.
2. Submit the sitemap there and watch for crawl errors.
3. Use the **AI Performance** report: it shows how often the site's
   pages are cited as sources in Copilot (and other Microsoft AI)
   answers, which pages get cited, and the grounding queries behind
   the citations. That report is the only direct evidence of whether
   this discovery route is working.
