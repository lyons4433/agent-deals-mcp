# Launch Checklist — Agent Deals MCP Server

Everything in this package is built and tested. The remaining steps
need free accounts held by the owner personally; each is marked
**[owner]** or **[anyone with the repo]**.

ChatGPT plugin submission is intentionally out of scope for now.

## Already done

- [x] MCP server (`server.py`) with `search_deals`, `list_products`,
      and `get_feed` tools, read-only, streamable HTTP transport.
- [x] Catalog snapshot (`feed.json`) exported from the Agent Deals
      Portal — screened retail offers plus eBay listings, tracking
      parameters stripped from eBay URLs.
- [x] `Dockerfile` for a Hugging Face Spaces Docker deploy.
- [x] `server.json` registry manifest (placeholders not yet filled).
- [x] README with client setup snippets and deploy steps.
- [x] Discovery layer: A2A agent card (`agent-card.json`) served at
      the well-known path, A2A JSON-RPC endpoint (`POST /a2a`) in
      `server.py`, WebMCP snippet (`webmcp.js` + `WEBMCP.md`) for
      the portal's public page, and the IndexNow kit in `indexnow/`
      (key file, instructions, sitemap skeleton).

## Step A — Hugging Face Spaces (the public endpoint)

1. **[owner]** Create a free account at https://huggingface.co/join
   (email + password; no payment method).
2. **[owner]** Create a new Space: name `agent-deals`, SDK **Docker**,
   visibility **Public**.
3. **[anyone with the repo]** Push this package's files to the Space
   repository (`git push`), or link the Space to the GitHub repo from
   Step B. The files must include `agent-card.json` — the Dockerfile
   copies it into the image, and the server serves it at the
   well-known path. The Space builds the Dockerfile automatically.
   Set the Space variable `PUBLIC_BASE_URL` to the Space's own URL
   (`https://agent-deals.lyons4433.workers.dev`) so the served agent
   card carries live URLs instead of the shipped placeholders.
4. **[anyone with the repo]** Confirm the endpoints answer:
   `https://agent-deals.lyons4433.workers.dev/mcp`,
   `https://agent-deals.lyons4433.workers.dev/.well-known/agent-card.json`,
   and `https://agent-deals.lyons4433.workers.dev/a2a`.
   The `/mcp` URL is the one every directory listing and client
   config uses; the well-known URL is what Step E registers.

## Step B — GitHub (the code home directories crawl)

1. **[owner]** Create a free account at https://github.com/join if
   needed, and a public repository, e.g. `agent-deals-mcp`.
2. **[anyone with the repo]** Push this package to that repository,
   including `README.md` and `server.json`.
3. Nothing else to file: Glama (glama.ai) auto-indexes public GitHub
   repositories that contain MCP servers. Check the listing appears
   after a few days; claim it under the owner's Glama account if
   offered.

## Step C — Official MCP Registry

1. **[anyone with the repo]** Install the publisher CLI:
   download `mcp-publisher` from the MCP Registry GitHub releases
   (https://github.com/modelcontextprotocol/registry/releases).
2. **[owner]** Authenticate: `mcp-publisher login github`
   (interactive GitHub OAuth — this is why the owner does it).
3. **[anyone with the repo]** In `server.json`, replace every
   `PLACEHOLDER` with the owner's GitHub username (the server name
   becomes `io.github.<username>/agent-deals`, the repository URL
   points at the Step B repo, and the remotes URL should match the
   Step A endpoint with the owner's Hugging Face username).
4. **[anyone with the repo]** Validate and publish:
   `mcp-publisher publish`
   The registry listing is free and unvetted; it goes live on publish.

## Step D — PulseMCP

1. **[anyone with the repo]** Submit the server through the PulseMCP
   submission form at https://www.pulsemcp.com/submit
   (name, endpoint URL from Step A, GitHub repo from Step B, the
   factual description from `server.json`).
2. **[owner]** If PulseMCP asks for ownership verification of the
   endpoint or repo, complete it from the owner's accounts.

## Step E — A2A registries (only after the endpoint is live)

Both registrations point at the live agent card, so both require
Step A finished and the well-known URL answering over HTTPS first.
Neither can be done against the local package or a placeholder URL.

1. **[anyone with the repo]** Register with the A2A Registry
   (a2aregistry.org). It fetches the agent card from its well-known
   URI and registers the agent automatically; it then re-checks the
   card's health about every 30 minutes.

   ```bash
   curl -X POST https://a2aregistry.org/api/agents/register \
     -H "Content-Type: application/json" \
     -d '{"wellKnownURI": "https://agent-deals.lyons4433.workers.dev/.well-known/agent-card.json"}'
   ```

   (Field name per the registry's README; if registration is
   rejected, check https://www.a2aregistry.org for the current
   request shape.)
2. **[anyone with the repo]** List the same discovery URL at
   a2acards.com, the public A2A directory. It crawls listed discovery
   URLs daily and republishes the whole catalog as JSON, including
   each card's validation and reachability status, so a correct card
   at a reachable URL is all the listing needs.
3. **[anyone with the repo]** After registering, confirm the agent
   appears in the registry search (by name or by the
   `price-comparison` skill tag) and that its card validates as A2A
   v1.0.

## Step F — IndexNow and WebMCP on the public site

These belong to the portal's public web page rather than the Space,
and need the site's real domain (the package ships placeholders).

1. **[anyone with the repo]** Host the IndexNow key file from
   `indexnow/` at the site root, fill in `indexnow/sitemap-template.xml`
   with the real domain and honest `lastmod` values, and wire the
   ping into the daily price refresh — full instructions in
   `indexnow/INDEXNOW.md`.
2. **[anyone with the repo]** Add `webmcp.js` to the public deals
   page per `WEBMCP.md` (and an origin-trial token if the site joins
   the Chrome / Edge trial).

## Who has to do what

| Step | Owner personally | Anyone with the repo |
| --- | --- | --- |
| Hugging Face account + Space creation | ✔ | |
| Push files to the Space | | ✔ |
| GitHub account + repo creation | ✔ | |
| Push package to GitHub | | ✔ |
| `mcp-publisher login github` | ✔ | |
| Fill `server.json` placeholders, publish | | ✔ |
| PulseMCP submission form | | ✔ |
| PulseMCP ownership verification (if asked) | ✔ | |
| A2A registry registrations (Step E) | | ✔ |
| IndexNow key hosting + pings, WebMCP snippet (Step F) | | ✔ |

## After launch

- Refresh prices by re-exporting the portal feed into `feed.json` and
  pushing the update (or set `FEED_URL` on the Space to a hosted copy
  of the feed so restarts pick it up).
- When the owner's eBay Partner Network campaign ID is configured in
  the portal, re-export the feed so eBay links carry it, and refresh
  `feed.json` the same way.
