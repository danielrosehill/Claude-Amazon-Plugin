#!/usr/bin/env python3
"""Amazon search and product data through HasData's hosted API, as JSON.

HasData (https://docs.hasdata.com/apis/amazon/) fetches public Amazon pages on
its side and returns structured JSON, so there is no scraping on this machine
and no bot wall to work around. 10 credits per call (product + otherSellers: 15);
the free plan is 1,000 credits a month, i.e. about 100 calls.

Key: HASDATA_API_KEY in the environment (e.g. `with-secrets python3 ...`).

  hasdata_amazon.py search "vertical mouse" [--zip 75206] [--ship-to IL] [--domain www.amazon.com] [--page 2] [--sort-by ...]
  hasdata_amazon.py product B07FNJB8TT [B0... ...] [--zip 75206] [--other-sellers]

Writes the raw response to stdout as JSON ({"query": ..., "credits": n,
"results": [...raw responses...]}). --out FILE saves it as well.
--compact prints one flat record per product instead (asin, title, url, price,
list_price, discount, currency, prime, delivery, prime_delivery, seller, rating,
reviews, image, customers_say), the shape a shortlist or candidates.json wants.
Stdlib only.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.hasdata.com/scrape/amazon/"


def call(endpoint: str, params: dict) -> dict:
    key = os.environ.get("HASDATA_API_KEY")
    if not key:
        sys.exit("HASDATA_API_KEY is not set (run under with-secrets, or export it)")
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "", False)})
    req = urllib.request.Request(BASE + endpoint + "?" + q,
                                 headers={"x-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}", "body": e.read().decode(errors="replace")[:2000]}


CUR = {"$": "USD", "£": "GBP", "€": "EUR", "₪": "ILS", "C$": "CAD", "A$": "AUD"}


def compact_product(p: dict) -> dict:
    price, rev, badges = p.get("price") or {}, p.get("reviewsInfo") or {}, p.get("badges") or {}
    return {
        "asin": p.get("asin"), "title": p.get("title"), "brand": p.get("brand"), "url": p.get("url"),
        "price": price.get("currentPrice"), "list_price": price.get("beforePrice"), "discount": price.get("discount"),
        "currency": CUR.get(price.get("symbol"), price.get("symbol")), "condition": p.get("condition"),
        "available": p.get("isAvailable"), "prime": badges.get("amazonPrime"),
        "deal": badges.get("limitedTimeDeal"),
        "delivery": p.get("deliveryRawDate"), "prime_delivery": p.get("primeMemberDeliveryRawDate"),
        "seller": p.get("seller"), "shipper": p.get("shipper"),
        "rating": rev.get("rating"), "reviews": rev.get("totalReviews"),
        "customers_say": rev.get("customersSay"), "image": p.get("primaryImage"),
    }


def compact_search(r: dict) -> list:
    out = []
    for x in r.get("productResults") or []:
        price, rev = x.get("price") or {}, x.get("reviews") or {}
        dl, badges = x.get("deliveryInfo") or {}, x.get("badges") or {}
        out.append({"asin": x.get("asin"), "title": x.get("title"), "url": x.get("url"),
                    "price": price.get("currentPrice"), "list_price": price.get("beforePrice"),
                    "currency": CUR.get(price.get("symbol"), price.get("symbol")),
                    "rating": rev.get("rating"), "reviews": rev.get("totalReviews"),
                    "prime": badges.get("amazonPrime"), "sponsored": x.get("isSponsored"),
                    "delivery": dl.get("freeDelivery"), "prime_delivery": dl.get("primeFreeDelivery"),
                    "bought_past_month": x.get("boughtInPastMonth"), "image": x.get("image")})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["search", "product"])
    ap.add_argument("args", nargs="+", help="search terms, or one or more ASINs")
    ap.add_argument("--zip", dest="deliveryZip")
    ap.add_argument("--ship-to", dest="shippingLocation", help="two-letter country of the delivery address")
    ap.add_argument("--domain", default=None, help="default www.amazon.com")
    ap.add_argument("--language")
    ap.add_argument("--page")
    ap.add_argument("--sort-by", dest="sortBy")
    ap.add_argument("--other-sellers", action="store_true", help="product only; +5 credits")
    ap.add_argument("--out")
    ap.add_argument("--compact", action="store_true", help="flat record per product (raw still goes to --out)")
    a = ap.parse_args()
    common = {"deliveryZip": a.deliveryZip, "shippingLocation": a.shippingLocation,
              "domain": a.domain, "language": a.language}
    results, credits = [], 0
    if a.mode == "search":
        results.append(call("search", {"q": " ".join(a.args), "page": a.page, "sortBy": a.sortBy, **common}))
        credits = 10
    else:
        for asin in a.args:
            results.append(call("product", {"asin": asin, "otherSellers": "true" if a.other_sellers else None, **common}))
            credits += 15 if a.other_sellers else 10
    ok = sum(1 for r in results if "error" not in r)
    out = {"mode": a.mode, "query": a.args, "params": {k: v for k, v in common.items() if v},
           "credits_if_all_ok": credits, "ok": ok, "results": results}
    text = json.dumps(out, indent=2, ensure_ascii=False)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    if a.compact:
        rows = []
        for r in results:
            if "error" in r:
                rows.append(r)
            elif a.mode == "product":
                rows.append(compact_product(r.get("product") or r))
            else:
                rows.extend(compact_search(r))
        text = json.dumps(rows, indent=2, ensure_ascii=False)
    print(text)


if __name__ == "__main__":
    main()
