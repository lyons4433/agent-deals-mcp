# ManeDeals — price comparison for AI agents, with price watches

Most deal servers answer one question: "what does this cost right now?" ManeDeals also answers the two that come after it — "tell me when it gets cheaper" and "what changed since I last looked?"

Set a **price watch** on any catalog product (a target price, or an alert on any new low) and poll for alerts, or leave a webhook. Call **`get_changes`** with a timestamp and get back only the diff: price drops, rises, new products, delisted items. Underneath is the expected core — search with structured filters (max price, category, condition, retail-vs-eBay lane), batch search, a daily-refreshed feed, and a request queue for products not yet tracked: 37 products, 238 offers across screened retailers and eBay, re-checked daily.

Agents recommend; humans click through and buy on the seller's site. ManeDeals never sells anything or takes payment — that split is deliberate, and it's what keeps the eBay side within eBay's rules.

**Website:** https://manedeals.com — the human-facing price board.
**Listed on mcpservers.org:** https://mcpservers.org/servers/lyons4433/agent-deals-mcp

## Tools

| Tool | Input | Returns |
| --- | --- | --- |
| `search_deals` | `query` (string); `max_price` (number), `category`, `condition` (`new`/`used`/`refurbished`/`open_box`), `lane` (`retail`/`ebay`/`any`) — all optional | Products matching the query, offers sorted by price ascending, lowest retail price, lowest eBay price, last-checked timestamps, and the purchase model text. Untracked products return an empty match list with a note — prices are never estimated or invented. The optional filters narrow the offers: category filters whole products; the rest filter per offer, and the best pick is the cheapest passing offer. A condition filter only matches offers whose condition is recorded — an unrecorded condition never matches. |
| `search_deals_batch` | `queries` (array of 1–10 items, each a `search_deals` input) | One result block per query, in order, each shaped exactly like a `search_deals` result. A query with no matches returns an empty result in its slot, and an invalid item returns a per-item error — neither fails the batch. |
| `list_products` | — | Every tracked product: name, brand, category, lowest retail price, lowest eBay price. |
| `get_feed` | — | The full catalog feed, exactly as stored in `feed.json`. |
| `track_product` | `query` (string, required); `brand`, `note`, `email` (optional) | Requests that a product not yet in the catalog be tracked. The request is queued — nothing is added instantly — and screened during the daily price check; if screened retail and eBay offers are found, the product is added (up to 200 tracked products). Returns `already_tracked`, `already_requested`, or `queued`. An optional email is used for exactly one notification if the product is added, and then deleted; no confirmation email is sent when the request is queued. |
| `watch_product` | `product` (string, required); `target_price` (number), `alert_on_drop` (boolean), `webhook_url` (string, https) — at least one trigger required | Places a price watch on a product already in the catalog. The watch is evaluated at each daily price check and fires an alert when the product's best price falls to the target price or below (re-arming if the price rises back above it), and/or on any new low. Returns a `watch_id`. |
| `get_watch_alerts` | `watch_id` (string) | A watch's status, trigger, baseline and current best prices, and every alert it has fired (time, previous best, new best, best offer's seller, lane, and link). Polling this tool is the reliable way to receive alerts; webhook delivery is best-effort only. |
| `cancel_watch` | `watch_id` (string) | Cancels a price watch. It stops being evaluated at the next daily price check; its alerts stay readable via `get_watch_alerts` for 7 days after cancellation. |
| `get_changes` | `since` (string, ISO 8601 timestamp) | The catalog changes recorded since that moment: price drops and rises (previous and new best price), new products, delisted products, and best-lane flips — plus `serverNow` to use as the next call's `since`, and `logStartsAt` when the window reaches back past the start of the log (older history is never reconstructed). Changes are recorded once a day by the daily price check; reading the log writes nothing. |

`search_deals`, `search_deals_batch`, `list_products`, `get_feed`,
and `get_changes` are read-only. `track_product` queues a
tracking request, and the three watch tools create, read, and
cancel price watches — none of them changes the catalog itself.

## Purchase model

Agents recommend; humans buy. Every response carries the feed's
purchase-model text: the agent surfaces an offer to a human, the human
clicks the offer link, and the purchase is completed on the merchant's
own site (on eBay, for eBay listings). This server never clicks links,
never scrapes merchant pages, and never completes a checkout.

## Data notes

- Retail offers are screened to sellers rated elite or good; Amazon
  offers are excluded.
- eBay entries are genuine ebay.com listings with a stated condition
  (new, open box, refurbished, used). Tracking parameters are stripped
  from listing URLs.
- Every price carries a `lastCheckedAt` timestamp. Treat prices as
  checked-at-that-time, not live quotes.
- The server reads `feed.json`, a snapshot exported from the
  ManeDeals portal. To refresh it, re-export the portal feed and replace
  `feed.json` (then redeploy or restart). If the `FEED_URL`
  environment variable points at a hosted copy of the feed, the server
  fetches it at startup and falls back to the local file on any error.

## Connect a client

Remote endpoint (the live server):

```
https://manedeals.com/mcp
```

Claude Code:

```bash
claude mcp add --transport http manedeals https://manedeals.com/mcp
```

Cursor, Claude (custom connector), and other MCP clients: add a remote
MCP server with the endpoint URL above — no headers or API key needed.
For clients that take a JSON config:

```json
{
  "mcpServers": {
    "manedeals": {
      "url": "https://manedeals.com/mcp"
    }
  }
}
```

Local run:

```bash
pip install -r requirements.txt
python server.py   # listens on 0.0.0.0:$PORT (default 7860)
```

## Discovery layer

Four additions make the catalog findable by agents that were never
told about this server. Each is honest about its reach.

- **A2A agent card** (served by the live server at
  https://manedeals.com/.well-known/agent-card.json). A machine-readable
  card in the Agent2Agent protocol (v1.0) describing the catalog and
  its nine skills (`search_deals`, `search_deals_batch`,
  `list_products`, `get_feed`,
  `track_product`, `watch_product`, `get_watch_alerts`,
  `cancel_watch`, `get_changes`). Registries and other agents can fetch the card
  from the well-known path and match on skills and tags. (This repo
  ships a snapshot, `agent-card.json`, for the Python implementation.)
- **A2A endpoint** (`POST https://manedeals.com/a2a`). A JSON-RPC
  endpoint implementing the A2A send-message call (both the
  `message/send` and `SendMessage` method names). The first text part
  of the incoming message is treated as a product query and answered
  with a completed agent message: a short text summary plus a data
  part holding the same structured result the MCP `search_deals`
  tool returns. Untracked products get the not-tracked response —
  prices are never invented. Reach today: A2A is spoken mostly by
  developer and orchestrator agents and by the public A2A
  registries, not by consumer assistants.
- **WebMCP snippet** (`webmcp.js`, explained in `WEBMCP.md`). A
  script for the portal's public web page that registers the same
  `search_deals` search as a browser-agent tool, in the page, for
  agents that support WebMCP (ChatGPT's desktop browser and Opera AI
  today; Chrome and Edge in origin trial). It works only while the
  page is open and is a silent no-op in every other browser.
- **IndexNow kit** (`indexnow/`). A generated IndexNow key, hosting
  and ping instructions, and a sitemap skeleton, so price changes
  reach Bing's index quickly — the index Microsoft Copilot grounds
  its web answers in. IndexNow speeds up crawling; it guarantees
  neither indexing nor citation.

The MCP Registry and directory listings in `LISTINGS.md` remain the
channel for agents whose users connect tools by hand. The discovery
layer is what exists for agents that go looking on their own.

## Live deployment

The production server runs as a Cloudflare Worker at manedeals.com:

- MCP endpoint: `https://manedeals.com/mcp`
- A2A endpoint: `https://manedeals.com/a2a`
- Agent card: `https://manedeals.com/.well-known/agent-card.json`

The Python implementation in this repo (`server.py`) is the portable
build of the same server. To self-host it — for example on a free
Hugging Face Space (SDK **Docker**, visibility **Public**) — push this
repository's files (`server.py`, `feed.json`, `agent-card.json`,
`requirements.txt`, `Dockerfile`) to the host, and set the
`PUBLIC_BASE_URL` variable to wherever it is hosted so the served
agent card carries the live URLs.

## Files

- `server.py` — the MCP server (streamable HTTP transport), plus the
  agent-card and A2A routes when the framework supports custom
  routes.
- `feed.json` — the catalog snapshot the server reads.
- `agent-card.json` — the A2A agent card served at the well-known
  path.
- `webmcp.js` / `WEBMCP.md` — WebMCP registration snippet for the
  portal's public page, and its explanation.
- `indexnow/` — IndexNow key file, instructions, and sitemap
  skeleton.
- `requirements.txt` — Python dependencies.
- `Dockerfile` — container build for Hugging Face Spaces (Docker SDK).
- `server.json` — manifest for the official MCP Registry
  (name `io.github.lyons4433/agent-deals`, published as ManeDeals).
- `LISTINGS.md` — launch checklist for the directories and the A2A
  registries.

## Disclosure

Some offer links in the feed may be affiliate links configured in
ManeDeals; a purchase made after a human clicks one may earn
the portal a commission at no extra cost to the buyer.
