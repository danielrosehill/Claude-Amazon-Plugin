---
name: amazon-hasdata
description: Search Amazon and read product data (price, image, rating, delivery for a ZIP or country) through HasData's hosted Amazon API instead of scraping. 10 credits a call, free plan ~100 calls a month. The first route for Amazon search and listing data; use when an agent needs Amazon candidates, prices or thumbnails for a shortlist or research run.
allowed-tools: Bash(python3 *), Bash(with-secrets *), Read, Write
---

# Amazon via HasData

HasData fetches the public (signed-out) Amazon page on its side and returns JSON. Nothing is scraped from this machine, so the bot-wall problems in `amazon-fetch-route` don't apply. Docs: https://docs.hasdata.com/apis/amazon/search and `/product`.

Also available as a hosted MCP server (`https://mcp.hasdata.com/mcp?apis=amazon`, header `x-api-key`) if a client prefers tools over the script; same credits.

## Setup

An API key from https://app.hasdata.com (free plan, no card) in `HASDATA_API_KEY`. With a secrets wrapper: `with-secrets python3 ...`.

## Use

```bash
S="${CLAUDE_PLUGIN_ROOT}/scripts/hasdata_amazon.py"
python3 "$S" search "vertical ergonomic mouse" --zip 75206 --out search.json
python3 "$S" product B07FNJB8TT B09J1TB35S --zip 75206 --out products.json
python3 "$S" search "usb headset boom mic" --ship-to IL      # delivery to a country instead of a ZIP
```

- `--zip` (US postcode) or `--ship-to` (country) sets the delivery location the page is rendered for. Always pass one: price, Prime and delivery dates depend on it.
- `--domain www.amazon.co.uk` etc. for other storefronts (resolve with `amazon-marketplace-config`).
- `--other-sellers` adds competing offers (+5 credits).

## Budget

10 credits per search page or ASIN. A typical research run is 1-3 searches plus product reads for a shortlist of 5-10: about 100-130 credits. Shortlist from the search response first; read products only for candidates you will present. Unused credits don't roll over; failed calls are not charged.

## What to trust

- Price, rating, title, image, seller: as returned, for the location passed. Record `seen` (date) and the ZIP/country with every price.
- Delivery promise: it is the signed-out promise. Prime-member dates, coupons and Prime-exclusive prices still need a signed-in browser (`amazon-delivery-check`).
- On `error` in a result: report it, then fall back to `amazon-fetch-route`.
