# WebMCP Snippet — `webmcp.js`

WebMCP is a draft browser API (W3C Web Machine Learning Community
Group) that lets a web page hand AI agents a short list of callable
tools, each with a name, a description, and an input schema, instead
of leaving the agent to scrape the rendered page. `webmcp.js`
registers one tool, `search_deals`, which runs the portal's catalog
search in the visitor's browser against the exported feed
(`feed.json`).

## Where it goes

Put the snippet on the portal's public web page — the page a person
(or an agent) lands on for the deals catalog:

1. Serve `feed.json` next to the page (or edit the `FEED_URL`
   constant at the top of `webmcp.js` to point at the hosted feed).
2. Include the script near the end of the page:

   ```html
   <script src="/webmcp.js" defer></script>
   ```

3. If you register the site for the Chrome / Edge origin trial (see
   below), also add the trial token to the page head, replacing the
   placeholder with the token issued for your origin:

   ```html
   <meta http-equiv="origin-trial" content="YOUR_ORIGIN_TRIAL_TOKEN">
   ```

   Origin-trial tokens are free; they are issued per origin from
   Chrome's origin trials dashboard and expire with the trial.

## Who can call the tool today

State of support as of late December 2026:

| Agent / browser | Status |
| --- | --- |
| ChatGPT desktop app (built-in browser) | Calls WebMCP tools registered by the open page |
| Opera AI / Opera Neon | Calls WebMCP tools registered by the open page (since 10 Dec 2026) |
| Chrome 149+ | Origin trial: works for sites holding a free origin-trial token; a general release of the newer API shape is planned but not shipped |
| Edge 150+ | Origin trial, with its own registration |
| Firefox | Mozilla is positive about the proposal; nothing shipped |
| Safari | The WebKit team is against the proposal; nothing shipped |

Two limits to understand:

- **The tool exists only while the page is open.** WebMCP tools run
  in the visitor's tab, in their session, and disappear when the tab
  closes. This is not remote discovery — it helps an agent that has
  already arrived at the page. Remote callers are served by the MCP
  server and the A2A endpoint instead.
- **The API is a moving draft.** The registration surface has been
  renamed three times (`navigator.modelContext`, then
  `document.modelContext`, now `window.toolManager` in the current
  draft). `webmcp.js` feature-detects all three, in that order, and
  passes a tool object carrying both the top-level fields the trial
  builds expect and the `naturalLanguageProperties` shape the
  current draft uses.

## Behavior everywhere else

In any browser or agent without WebMCP, the script finds no API,
registers nothing, and exits silently — the page is unchanged. A
failed feed fetch likewise returns an honest "feed could not be
loaded" result from the tool rather than invented prices, and a
query for an untracked product returns an explicit not-tracked note.

## What the tool returns

The same structured result as the MCP server's `search_deals`:
matching products with offers sorted by price ascending, the lowest
retail price and lowest eBay price per product, `lastCheckedAt`
timestamps, the feed's purchase-model text (recommendation only — a
human clicks the offer link and buys on the merchant's own site),
and the not-tracked note when nothing matches.
