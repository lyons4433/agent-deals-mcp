/*
 * Agent Deals Portal — WebMCP registration snippet.
 *
 * Paste this script into the portal's public web page (see WEBMCP.md).
 * It offers the page's deal search to browser AI agents as a callable
 * tool named "search_deals", using whichever WebMCP API the browser
 * provides:
 *
 *   1. window.toolManager.registerTool      (current W3C draft API)
 *   2. document.modelContext.registerTool   (Chrome / Edge origin trial)
 *   3. navigator.modelContext.registerTool  (older name, removed in
 *                                            Chrome 152; kept for
 *                                            older builds)
 *
 * If none of these exists, the script exits silently and the page
 * behaves exactly as before. Registration failures are swallowed for
 * the same reason: this is a progressive enhancement, never a
 * dependency.
 *
 * The tool reads the portal's exported catalog feed (feed.json) and
 * runs the same token-match search the MCP server runs. Purchase
 * model is recommendation only: the agent surfaces offers to a human,
 * the human clicks the offer link and buys on the merchant's own
 * site. Nothing here clicks links or completes a checkout.
 */
(function () {
  "use strict";

  // Configure: URL of the catalog feed exported from the Agent Deals
  // Portal. Relative to the page by default; point it at a hosted
  // copy of feed.json if the feed lives elsewhere.
  var FEED_URL = "./feed.json";

  var NOT_TRACKED_NOTE =
    "No tracked product matches this query. The product is not tracked " +
    "yet; new products are added through the Agent Deals Portal, and " +
    "prices are never estimated or invented for untracked products.";

  var TOOL_DESCRIPTION =
    "Search the Agent Deals Portal tracked product catalog for price " +
    "offers. Returns matching products with offers sorted by price, " +
    "the lowest retail price and the lowest eBay price per product, " +
    "the time prices were last checked, and the purchase model " +
    "(recommendation only: a human clicks the offer link and buys on " +
    "the merchant's own site). If the product is not tracked, the " +
    "result says so and contains no prices.";

  var INPUT_SCHEMA = {
    type: "object",
    properties: {
      query: {
        type: "string",
        description: "Product to search for, for example \"Sony WH-1000XM5\"."
      }
    },
    required: ["query"]
  };

  // ------------------------------------------------------------------
  // Catalog search (mirrors the token-match logic in server.py)
  // ------------------------------------------------------------------

  var feedPromise = null;

  function loadFeed() {
    if (!feedPromise) {
      feedPromise = fetch(FEED_URL, { headers: { Accept: "application/json" } })
        .then(function (resp) {
          if (!resp.ok) {
            throw new Error("feed request failed: " + resp.status);
          }
          return resp.json();
        })
        .then(function (data) {
          if (!data || !Array.isArray(data.products)) {
            throw new Error("feed has no products list");
          }
          return data;
        });
    }
    return feedPromise;
  }

  function tokenize(text) {
    return String(text || "")
      .toLowerCase()
      .split(/[^a-z0-9]+/)
      .filter(function (t) {
        return t.length >= 2;
      });
  }

  function productHaystack(product) {
    var set = {};
    tokenize(
      [
        product.name || "",
        product.brand || "",
        product.category || "",
        product.searchQuery || ""
      ].join(" ")
    ).forEach(function (t) {
      set[t] = true;
    });
    return set;
  }

  function productMatches(product, queryTokens) {
    if (!queryTokens.length) {
      return false;
    }
    var haystack = productHaystack(product);
    return queryTokens.every(function (t) {
      return Object.prototype.hasOwnProperty.call(haystack, t);
    });
  }

  function lowestPrice(offers, source) {
    var prices = offers
      .filter(function (o) {
        return (
          typeof o.price === "number" &&
          (source == null || o.source === source)
        );
      })
      .map(function (o) {
        return o.price;
      });
    return prices.length ? Math.min.apply(null, prices) : null;
  }

  function sortedOffers(product) {
    return (product.offers || []).slice().sort(function (a, b) {
      var pa = typeof a.price === "number" ? a.price : Infinity;
      var pb = typeof b.price === "number" ? b.price : Infinity;
      return pa - pb;
    });
  }

  function productSummary(product) {
    var offers = sortedOffers(product);
    return {
      name: product.name,
      brand: product.brand,
      category: product.category,
      lowestRetailPrice: lowestPrice(offers, "retail"),
      lowestEbayPrice: lowestPrice(offers, "ebay"),
      lastCheckedAt: product.lastCheckedAt,
      offers: offers
    };
  }

  function searchCatalog(feed, query) {
    var tokens = tokenize(query);
    var matches = (feed.products || [])
      .filter(function (p) {
        return productMatches(p, tokens);
      })
      .map(productSummary);
    var result = {
      query: query,
      matches: matches,
      purchaseModel: feed.purchaseModel,
      feedGeneratedAt: feed.generatedAt
    };
    if (!matches.length) {
      result.note = NOT_TRACKED_NOTE;
    }
    return result;
  }

  function searchDeals(args) {
    var query = args && typeof args.query === "string" ? args.query : "";
    return loadFeed()
      .then(function (feed) {
        return searchCatalog(feed, query);
      })
      .catch(function () {
        return {
          query: query,
          matches: [],
          note:
            "The deals feed could not be loaded from " +
            FEED_URL +
            ", so no prices can be shown right now. Prices are never " +
            "estimated or invented."
        };
      });
  }

  // ------------------------------------------------------------------
  // Registration: first available WebMCP API wins; all failures are
  // silent no-ops.
  // ------------------------------------------------------------------

  var tool = {
    name: "search_deals",
    description: TOOL_DESCRIPTION,
    inputSchema: INPUT_SCHEMA,
    execute: searchDeals,
    // Shape used by the current W3C draft (window.toolManager).
    naturalLanguageProperties: {
      description: TOOL_DESCRIPTION,
      inputSchema: INPUT_SCHEMA
    }
  };

  function candidateRegistries() {
    var found = [];
    try {
      if (
        typeof window !== "undefined" &&
        window.toolManager &&
        typeof window.toolManager.registerTool === "function"
      ) {
        found.push(window.toolManager);
      }
    } catch (e) {
      /* ignore */
    }
    try {
      if (
        typeof document !== "undefined" &&
        document.modelContext &&
        typeof document.modelContext.registerTool === "function"
      ) {
        found.push(document.modelContext);
      }
    } catch (e) {
      /* ignore */
    }
    try {
      if (
        typeof navigator !== "undefined" &&
        navigator.modelContext &&
        typeof navigator.modelContext.registerTool === "function"
      ) {
        found.push(navigator.modelContext);
      }
    } catch (e) {
      /* ignore */
    }
    return found;
  }

  function register() {
    var registries = candidateRegistries();
    for (var i = 0; i < registries.length; i++) {
      try {
        registries[i].registerTool(tool);
        return true;
      } catch (e) {
        /* try the next API shape */
      }
    }
    return false;
  }

  try {
    register();
  } catch (e) {
    /* WebMCP is unavailable or refused: the page works as before. */
  }
})();
