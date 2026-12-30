# ManeDeals — MCP Server

ManeDeals — Price comparison for AI agents. Find the best price and best deals on products across screened retailers and eBay: checked prices, compared offers, and one clear best pick. Agents recommend, humans buy.

An MCP server that serves a small, human-curated catalog of tracked
products with current price offers from screened retail sellers and
eBay listings. It is the machine-readable companion to ManeDeals:
the portal tracks products and checks prices; this server hands
the resulting offers to any MCP-compatible agent as structured data.

## Tools

| Tool | Input | Returns |
| --- | --- | --- |
| `search_deals` | `query` (string) | Products matching the query, offers sorted by price ascending, lowest retail price, lowest eBay price, last-checked timestamps, and the purchase model text. Untracked products return an empty match list with a note — prices are never estimated or invented. |
| `list_products` | — | Every tracked product: name, brand, category, lowest retail price, lowest eBay price. |
| `get_feed` | — | The full catalog feed, exactly as stored in `feed.json`. |

All three tools are read-only.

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
- The server reads `feed.json`, a snapshot exported from the Agent
  Deals Portal. To refresh it, re-export the portal feed and replace
  `feed.json` (then redeploy or restart). If the `FEED_URL`
  environment variable points at a hosted copy of the feed, the server
  fetches it at startup and falls back to the local file on any error.

## Connect a client

Remote endpoint (after deploying, see below):

```
https://agent-deals.lyons4433.workers.dev/mcp
```

Claude Code:

```bash
claude mcp add --transport http agent-deals https://agent-deals.lyons4433.workers.dev/mcp
```

Cursor, Claude (custom connector), and other MCP clients: add a remote
MCP server with the endpoint URL above — no headers or API key needed.

Local run:

```bash
pip install -r requirements.txt
python server.py   # listens on 0.0.0.0:$PORT (default 7860)
```

## Discovery layer

Four additions make the catalog findable by agents that were never
told about this server. Each is honest about its reach.

- **A2A agent card** (`agent-card.json`, served by the server at
  `/.well-known/agent-card.json`). A machine-readable card in the
  Agent2Agent protocol (v1.0) describing the catalog and its three
  skills (`search_deals`, `list_products`, `get_feed`). Registries
  and other agents can fetch the card from the well-known path and
  match on skills and tags. When the `PUBLIC_BASE_URL` environment
  variable is set on the server, the card's URLs are rewritten to
  that base; otherwise the card is served as shipped (with its
  `PLACEHOLDER` host until deploy time).
- **A2A endpoint** (`POST /a2a` on the same server). A JSON-RPC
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

## Deploy to Hugging Face Spaces (free)

1. Create a free account at https://huggingface.co/join
2. Create a new Space: SDK **Docker**, visibility **Public**.
3. Push this repository's files (`server.py`, `feed.json`,
   `agent-card.json`, `requirements.txt`, `Dockerfile`) to the Space
   repo, or point the Space at this GitHub repo.
4. The Space builds the Dockerfile and serves the MCP endpoint at
   `https://agent-deals.lyons4433.workers.dev/mcp`, the agent card at
   `https://agent-deals.lyons4433.workers.dev/.well-known/agent-card.json`,
   and the A2A endpoint at `https://agent-deals.lyons4433.workers.dev/a2a`.
   Set the Space variable `PUBLIC_BASE_URL` to
   `https://agent-deals.lyons4433.workers.dev` so the served agent card
   carries the live URLs.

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
- `server.json` — manifest for the official MCP Registry (replace the
  `PLACEHOLDER` tokens before publishing).
- `LISTINGS.md` — launch checklist for the directories and the A2A
  registries.

## Disclosure

Some offer links in the feed may be affiliate links configured in
ManeDeals; a purchase made after a human clicks one may earn
the portal a commission at no extra cost to the buyer.
