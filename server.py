#!/usr/bin/env python3
"""Agent Deals Portal MCP server.

Serves a small, human-curated catalog of tracked products with price
offers from screened retail sellers and eBay listings. Purchase model:
agents recommend, humans click the offer link and buy on the merchant's
own site. This server never clicks links, scrapes merchant pages, or
completes a checkout.

Data comes from feed.json next to this file. If the FEED_URL
environment variable is set, the server tries to fetch a fresh feed
from that URL at startup and falls back to the local file on any error.

Discovery layer: when the framework supports custom routes, the same
process also serves the A2A agent card at
/.well-known/agent-card.json (from agent-card.json next to this file,
with URLs rewritten to PUBLIC_BASE_URL when that variable is set) and
an A2A JSON-RPC endpoint at /a2a.
"""

import json
import os
import re
import sys
import urllib.request
import uuid
from pathlib import Path

FEED_PATH = Path(__file__).resolve().parent / "feed.json"
AGENT_CARD_PATH = Path(__file__).resolve().parent / "agent-card.json"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "7860"))

NOT_TRACKED_NOTE = (
    "No tracked product matches this query. The product is not tracked "
    "yet; new products are added through the Agent Deals Portal, and "
    "prices are never estimated or invented for untracked products."
)


# ---------------------------------------------------------------------------
# Plain catalog logic (no MCP SDK required; unit-testable on its own)
# ---------------------------------------------------------------------------

def load_feed():
    """Load the catalog feed, preferring FEED_URL when it is set."""
    url = os.environ.get("FEED_URL")
    if url:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "agent-deals-mcp"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and isinstance(data.get("products"), list):
                return data
        except Exception:
            pass  # fall through to the local snapshot
    with open(FEED_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def tokenize(text):
    """Split text into lowercase alphanumeric tokens."""
    return [t for t in re.split(r"[^a-z0-9]+", (text or "").lower()) if len(t) >= 2]


def product_haystack(product):
    parts = [
        product.get("name", ""),
        product.get("brand", ""),
        product.get("category", ""),
        product.get("searchQuery", ""),
    ]
    return set(tokenize(" ".join(parts)))


def product_matches(product, query_tokens):
    """A product matches when every query token appears in its fields."""
    if not query_tokens:
        return False
    haystack = product_haystack(product)
    return all(tok in haystack for tok in query_tokens)


def lowest_price(offers, source=None):
    prices = [
        o["price"]
        for o in offers
        if isinstance(o.get("price"), (int, float))
        and (source is None or o.get("source") == source)
    ]
    return min(prices) if prices else None


def sorted_offers(product):
    return sorted(
        product.get("offers", []),
        key=lambda o: o.get("price") if isinstance(o.get("price"), (int, float)) else float("inf"),
    )


def product_summary(product):
    offers = sorted_offers(product)
    return {
        "name": product.get("name"),
        "brand": product.get("brand"),
        "category": product.get("category"),
        "lowestRetailPrice": lowest_price(offers, "retail"),
        "lowestEbayPrice": lowest_price(offers, "ebay"),
        "lastCheckedAt": product.get("lastCheckedAt"),
        "offers": offers,
    }


def search_catalog(feed, query):
    """Token-match a query against the tracked catalog."""
    tokens = tokenize(query)
    matches = [
        product_summary(p)
        for p in feed.get("products", [])
        if product_matches(p, tokens)
    ]
    result = {
        "query": query,
        "matches": matches,
        "purchaseModel": feed.get("purchaseModel"),
        "feedGeneratedAt": feed.get("generatedAt"),
    }
    if not matches:
        result["note"] = NOT_TRACKED_NOTE
    return result


def list_catalog(feed):
    """Summarize every tracked product."""
    return {
        "products": [
            {
                "name": p.get("name"),
                "brand": p.get("brand"),
                "category": p.get("category"),
                "lowestRetailPrice": lowest_price(p.get("offers", []), "retail"),
                "lowestEbayPrice": lowest_price(p.get("offers", []), "ebay"),
            }
            for p in feed.get("products", [])
        ],
        "purchaseModel": feed.get("purchaseModel"),
        "feedGeneratedAt": feed.get("generatedAt"),
    }


FEED = load_feed()


# ---------------------------------------------------------------------------
# A2A discovery layer (plain logic; the HTTP routes are wired up below)
# ---------------------------------------------------------------------------

def load_agent_card():
    """Load the A2A agent card shipped next to this file, or None."""
    try:
        with open(AGENT_CARD_PATH, "r", encoding="utf-8") as fh:
            card = json.load(fh)
        return card if isinstance(card, dict) else None
    except Exception:
        return None


def public_agent_card():
    """Agent card as served publicly.

    When PUBLIC_BASE_URL is set (for example the deployed Space URL),
    the card's own URLs are rewritten to that base; the PLACEHOLDER
    host in the shipped file is only a pre-deploy stand-in.
    """
    card = load_agent_card()
    if card is None:
        return None
    base = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    if base:
        card = json.loads(json.dumps(card))  # deep copy before rewriting
        card["url"] = base + "/a2a"
        if isinstance(card.get("provider"), dict):
            card["provider"]["url"] = base + "/"
    return card


def lane_low_offer(offers, source):
    """The lowest-priced offer in one lane (retail or ebay), or None."""
    lane = [
        o
        for o in offers
        if o.get("source") == source and isinstance(o.get("price"), (int, float))
    ]
    return min(lane, key=lambda o: o["price"]) if lane else None


def _money(value):
    return f"${value:,.2f}"


def summarize_search(result):
    """One-or-two-sentence human summary of a search_catalog result."""
    matches = result.get("matches") or []
    if not matches:
        return result.get("note") or NOT_TRACKED_NOTE
    first = matches[0]
    offers = first.get("offers", [])
    clauses = []
    retail = lane_low_offer(offers, "retail")
    if retail:
        clauses.append(
            f"lowest retail offer is {_money(retail['price'])} at {retail.get('merchant')}"
        )
    ebay = lane_low_offer(offers, "ebay")
    if ebay:
        condition = ebay.get("condition")
        suffix = f" ({condition})" if condition else ""
        clauses.append(f"lowest eBay offer is {_money(ebay['price'])}{suffix}")
    if clauses:
        text = f"{first.get('name')}: " + "; ".join(clauses) + "."
    else:
        text = f"{first.get('name')} is tracked but currently has no offers."
    if len(matches) > 1:
        text += (
            f" {len(matches) - 1} other tracked product(s) also match; "
            "see the data part for all offers."
        )
    return text


def extract_query_text(message):
    """First text part of an A2A message, or None.

    Accepts both part shapes in the wild: A2A 0.3 style
    {"kind": "text", "text": "..."} and v1.0 style {"text": "..."}.
    """
    if not isinstance(message, dict):
        return None
    parts = message.get("parts")
    if not isinstance(parts, list):
        return None
    for part in parts:
        if not isinstance(part, dict):
            continue
        if part.get("kind") in (None, "text") and isinstance(part.get("text"), str):
            text = part["text"].strip()
            if text:
                return text
    return None


def _rpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_a2a(body, feed=None):
    """Handle one A2A JSON-RPC request body; return the response dict.

    Supports the send-message call under both method names in the
    wild: "message/send" (A2A 0.3 style) and "SendMessage" (v1.0
    style). Never raises for malformed input; returns a JSON-RPC
    error object instead.
    """
    feed = FEED if feed is None else feed
    if not isinstance(body, dict):
        return _rpc_error(None, -32600, "Invalid Request: body must be a JSON object.")
    req_id = body.get("id")
    method = body.get("method")
    if method not in ("message/send", "SendMessage"):
        return _rpc_error(req_id, -32601, f"Method not found: {method!r}")
    params = body.get("params")
    if not isinstance(params, dict):
        return _rpc_error(req_id, -32602, "Invalid params: 'params' must be an object.")
    query = extract_query_text(params.get("message"))
    if query is None:
        return _rpc_error(
            req_id, -32602, "Invalid params: message carries no text part to search for."
        )
    result = search_catalog(feed, query)
    message = {
        "role": "agent",
        "parts": [
            {"kind": "text", "text": summarize_search(result)},
            {"kind": "data", "data": result},
        ],
        "messageId": uuid.uuid4().hex,
        "kind": "message",
    }
    return {"jsonrpc": "2.0", "id": req_id, "result": message}


# ---------------------------------------------------------------------------
# MCP wiring
# ---------------------------------------------------------------------------

try:
    from fastmcp import FastMCP
except ImportError:  # fall back to the official MCP Python SDK
    from mcp.server.fastmcp import FastMCP


def _tool_kwargs():
    """Read-only annotations where the framework supports them."""
    try:
        from mcp.types import ToolAnnotations

        return {"annotations": ToolAnnotations(readOnlyHint=True)}
    except Exception:
        return {}


os.environ.setdefault("FASTMCP_HOST", HOST)
os.environ.setdefault("FASTMCP_PORT", str(PORT))
try:
    mcp = FastMCP("agent-deals", host=HOST, port=PORT)
except TypeError:  # newer FastMCP versions take host/port at run time
    mcp = FastMCP("agent-deals")


@mcp.tool(**_tool_kwargs())
def search_deals(query: str) -> dict:
    """Search the tracked product catalog for offers matching a product query.

    Returns matching products with their offers sorted by price ascending,
    the lowest retail price and lowest eBay price per product, the time
    prices were last checked, and the purchase model. If nothing matches,
    the product is not tracked and no prices are returned.
    """
    return search_catalog(FEED, query)


@mcp.tool(**_tool_kwargs())
def list_products() -> dict:
    """List every product currently tracked in the catalog.

    Returns each product's name, brand, category, lowest retail price,
    and lowest eBay price (null when no eBay listing is tracked).
    """
    return list_catalog(FEED)


@mcp.tool(**_tool_kwargs())
def get_feed() -> dict:
    """Return the full catalog feed exactly as stored in feed.json.

    Includes every tracked product, every offer, the feed generation
    time, and the purchase model text.
    """
    return FEED


# ---------------------------------------------------------------------------
# Discovery-layer HTTP routes (agent card + A2A endpoint)
#
# Registered through the framework's custom-route mechanism when it
# exists. If the installed framework has no custom routes, the MCP
# tools keep working and only these two endpoints are skipped.
# ---------------------------------------------------------------------------

def _register_discovery_routes():
    if not hasattr(mcp, "custom_route"):
        print(
            "WARNING: this MCP framework has no custom_route support; "
            "the agent-card and A2A endpoints are disabled and only "
            "the MCP tools will be served.",
            file=sys.stderr,
        )
        return
    try:
        from starlette.requests import Request
        from starlette.responses import JSONResponse

        @mcp.custom_route("/.well-known/agent-card.json", methods=["GET"])
        async def agent_card_route(request: Request):
            card = public_agent_card()
            if card is None:
                return JSONResponse(
                    {"error": "agent card not available"}, status_code=404
                )
            return JSONResponse(card)

        @mcp.custom_route("/a2a", methods=["POST"])
        async def a2a_route(request: Request):
            try:
                body = await request.json()
            except Exception:
                return JSONResponse(
                    _rpc_error(None, -32700, "Parse error: request body is not valid JSON."),
                    status_code=400,
                )
            return JSONResponse(handle_a2a(body))

        print("Discovery routes registered: /.well-known/agent-card.json, /a2a")
    except Exception as exc:  # never let route setup break the MCP tools
        print(
            f"WARNING: could not register discovery routes ({exc!r}); "
            "the agent-card and A2A endpoints are disabled and only "
            "the MCP tools will be served.",
            file=sys.stderr,
        )


_register_discovery_routes()


if __name__ == "__main__":
    try:
        mcp.run(transport="streamable-http", host=HOST, port=PORT)
    except TypeError:  # frameworks that take host/port at construction
        mcp.run(transport="streamable-http")
