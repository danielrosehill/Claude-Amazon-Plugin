---
name: deal-harvesting
description: Cross-reference a shopping list against a live Amazon sales event (Cyber Monday, Black Friday, Prime Day, Prime Big Deal Days) before it ends. Finds which wanted items, or acceptable alternatives, carry an event deal right now, by reading the event page's own deal feed and the deal countdown on search cards. Use on "check the Cyber Monday deals for my list", "is any of this on sale for Prime Day", "anything on my priorities in the Black Friday deals", or with an event-page URL.
allowed-tools: Read, Bash(python3 *), Bash(curl *), mcp__claude-in-chrome__tabs_context_mcp, mcp__claude-in-chrome__tabs_create_mcp, mcp__claude-in-chrome__navigate, mcp__claude-in-chrome__javascript_tool, mcp__claude-in-chrome__browser_batch, mcp__claude-in-chrome__computer, mcp__claude-in-chrome__tabs_close_mcp, mcp__agent-browser__browser_navigate, mcp__agent-browser__browser_evaluate, mcp__playwright__browser_navigate, mcp__playwright__browser_evaluate
---

# Deal harvesting (Amazon events)

> **Browser:** a signed-in amazon.com session, either the agent browser or the user's
> Chrome (see [`reference/browser-route.md`](../../reference/browser-route.md)). All
> requests are same-origin `fetch` from an amazon.com tab, so prices and the deal set
> are for that session's Deliver-to address. Confirm it in the header before you start.

Event deals expire, so speed matters more than a polished report. Read the countdown on
the event page first and tell the user how long is left.

## How the event page works (verified 2026-12-01, `/cybermonday`)

- The deal grid is a server-rendered widget (`widgetType: "discount-asin-grid"`,
  `pageType: "Events"`). Its config and first page of products are inline JSON in a
  `<script>`, starting at `{"marketplaceId"` and containing `productSearchResponse`.
  No XHR is involved: scrolling just reloads the page with
  `promotionsSearchStartIndex` / `promotionsSearchPageSize` (up to 90).
- The backend filter is `symphonyConfig.filterInfo`:
  `promotionTypes: [TOP_DEAL, LIGHTNING_DEAL, BEST_DEAL]`, excluded tags
  `CUSTOM, restrictedcontent, huntingrestrict, duplicatedeal`, ranking `ESPEON_RANKING`.
- Each product carries `asin, title, price.priceToPay / basisPrice, dealDetails {type,
  state, id}, dealBadge` (label like `$61 off`, and a countdown with `targetTime` in UTC),
  `customerReviews` (rating and count), `meta.departmentIds`, `meta.brandId`.
- Filters live in one URL param, `discounts-widget`, holding a JSON **string** that is
  itself JSON-encoded:
  `{"state":{"refinementFilters":{"departments":["493964"]},"rangeRefinementFilters":{"price":{"min":10,"max":20}}},"version":1}`.
  Working keys: `refinementFilters.departments` (single id), `refinementFilters.brands`
  (`"id|Name"`), `rangeRefinementFilters.price {min,max}`. Also offered by the UI:
  `reviewRating`, `percentOff` (range), `accessType` (Prime Exclusive) — keys untested.
- **There is no keyword filter.** `keywords`, `keyword`, `searchTerm`, `query`,
  `searchKeywords` and `refinementFilters.keywords` were all ignored (tested 2026-12-01).
- The set is large: a single department and $5 price band held more than 680 deals in
  Electronics; a 10-department x 17-band sweep collected 52,256 distinct ASINs in about
  4 minutes and still hit the page cap in most bands.
- The Chrome tool's output filter blocks results that look like cookies or query strings.
  Strip URLs and tokens before returning anything, and return short text, not raw JSON.

Department ids seen 2026-12-01: Electronics 493964, Tools & Home Improvement 468240,
Automotive 15690151, Health & Household 3760931, Musical Instruments 11965861,
Industrial & Scientific 16310161, Office Products 1084128, Home & Kitchen 1063498,
Cell Phones 2335753011, Amazon Devices 16333373011, Appliances 2619526011, Baby
165797011, Sports & Outdoors 3375301, Toys 165795011. Read the full list from
`productSearchResponse.refinements` (id `departments`) on the day; they can change.

## Two routes, use both

The helpers are in [`scripts/deal_harvesting.js`](../../scripts/deal_harvesting.js). Paste the
file into `javascript_tool` once per tab; it defines the functions on `window`.

1. **Keyword route (main).** Ordinary search cards for a live deal carry the same
   countdown (`Ends in HH:MM:SS`) or a `Cyber Monday Deal` / `Limited time deal` badge.
   So search each item's terms and keep the flagged cards:
   `window.__searchDeals({"spec-slug": ["query 1", "query 2"]})`, then poll
   `window.__SH.running` and read `window.__S`. Search is relevance-ranked, which the
   event feed is not, so this is the route that finds the wanted item.
2. **Feed route (cross-check and discovery).**
   `window.__harvest("cybermonday", {Electronics: "493964"}, [[0,25],[25,50],[50,100],[100,40000]])`,
   poll `window.__H`, then match `window.__D` titles with a regex per item. A hit here
   is a deal confirmed by the event feed itself. A miss proves nothing while
   `window.__H.capped` is non-empty: narrow the price bands, or filter by brand.
3. **Known candidates.** For ASINs already shortlisted, check `window.__D[asin]` and
   the flagged search cards. If neither has it, open the listing
   (`amazon-listing-check`) before saying it is not on a deal.

Don't wrap a long run in `await`: the browser tool times out after 45 s. Start the job,
then poll it in a later call with a wait of about 30 s.

## Steal or marketing? (learned 2026-12-01)

A deal badge doesn't make a price good. Most "% off" figures are measured against a
seller-supplied list price. Screen in three steps:

1. **Basis label.** The struck-through price is labelled `Typical:` (Amazon's own recent
   price) or `List:` (seller RRP, often inflated). Of 37k Cyber Monday 2026 feed deals,
   about 21k were measured against `List:`. Only trust a discount measured against `Typical:`, and even
   that can be gamed. Example: hearing aids at $129 "typical $639".
2. **Amazon's own low badges.** `30-day low`, `90-day low` and `365-day low` on search cards
   are better evidence than the percentage.
3. **Price history.** camelcamelcamel `https://camelcamelcamel.com/product/<ASIN>`
   gives Amazon and third-party lowest, highest, current and average. Load the pages one
   at a time in the tab and wait about 6 s each. Parallel `fetch` got HTTP 429 and a
   Cloudflare interstitial, which cleared on its own after a wait. Never try to solve
   a challenge. Read the rows from the rendered page:
   `[...document.querySelectorAll('tr')].slice(1,3)`.
   It's a steal if the deal price is at or near the all-time low and well under the
   average. Price equal to the average is marketing. Example: Kindle Paperwhite Signature
   at $179.99 "28% off", where the camel average was $182.34.

Keep event-page data in its own tab. Navigating that tab away from amazon.com loses
`window.__D` and `window.__S`.

## Reading a hit

- A countdown or event badge means a deal. `90-day low price` or a struck-through
  `List:` alone does not.
- Sponsored cards can carry deals too; label them, don't drop them.
- Check each hit against the item's spec. Most hits from a broad query are near-misses:
  the right category but the wrong product. Only report the ones that meet the spec.
- Before recommending one, read the listing with `amazon-listing-check`: the search card
  doesn't show variant, seller or stock.
- Never add to cart or order. A deal is a reason to ask, nothing more.

## Output

For each list item, one line: the deal (ASIN, deal price / list price, ends, rating and
count), whether it meets the spec, and how it compares with the current pick. If nothing
qualifies, say "no deal found", naming the route and its coverage. Then list the near-misses
worth a look. Lead with the time left.

## Not covered yet

- **Other US retailers.** Best Buy, Walmart and Target run the same events, with free
  ship-to-store. This skill has not reverse-engineered their deal feeds. Today, check
  them per item with an ordinary site search.
- **Hosted APIs.** `amazon-hasdata` returns search and listing data. Whether it shows
  event-deal badges is untested, so don't rely on it for deal status.
