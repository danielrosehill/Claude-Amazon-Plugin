---
name: amazon-shortlist
description: Turn a stated need into a short, verified list of Amazon.com candidates — establishing the right product category first, searching with Amazon's filter grammar, then opening each listing before recommending. Use when the user describes what they want rather than naming a product, asks what to buy for a purpose, or wants options compared on Amazon.
allowed-tools: Bash(python3 *), Bash(*/amazon_fetch.py *), Read, WebSearch
---

# Amazon shortlist

From "I need something that does X" to two or three verified candidates and a
recommendation. Not a survey.

## 1. Establish the category before searching

Do not start fetching against the words in the request. Confirm what class of
product actually solves the stated problem first, because a request phrased in
symptoms frequently names the wrong category — and shopping the wrong category
produces a confident, well-priced, useless answer.

Ask what the thing has to *do*, not what it should be called. A request for a
"folding platform truck to carry bags through an airport" is really a request
for a four-caster folding luggage cart; the platform trucks that match the words
are 36 × 24 in steel and weigh 8 kg.

When the requested thing and the needed thing differ, say so plainly in a
sentence, then research the needed thing. Do not silently substitute.

## 2. Search

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/amazon_fetch.py" search "folding luggage cart travel"
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/amazon_fetch.py" search "usb c power bank" --rh p_85:2470955011
```

**International ship-to (Israel):** don't sweep with `amazon_fetch.py`. It has no session,
resolves to a US ZIP, and can't apply the ship-to's free-shipping filter. Set deliver-to
(`amazon-deliver-to`), then search in the agent browser with `amazon-search` and the
`intl_free_shipping` recipe (`rh=p_n_is_free_shipping:10236242011`) on by default. Read
the free threshold from the card ("on $49 of eligible items") and plan the basket to
reach it.

Run **several differently-phrased queries**, not one. Amazon's index is
title-driven and sellers optimise titles differently across the same category —
one query surfaced only two-wheel hand trucks, another only four-caster carts,
and neither result set hinted the other existed.

Filter nodes and their traps are in
[reference/search-filters.md](../../reference/search-filters.md). The two worth
knowing up front: delivery-speed filters are mutually exclusive, and in a
*browser* they are sticky across searches in a way nothing in the results
discloses. `amazon_fetch.py` is stateless and carries no cookies, which is a
reason to prefer it for sweeps.

## 3. Cut the grid down

Grid output is for shortlisting only. Before spending listing fetches:

- Drop `sponsored: true` rows before any judgement — they skew heavily to
  unknown brands buying placement.
- Drop rows whose title describes a different form factor. Read the title
  properly; the distinguishing spec is often only there.
- Keep the highest review counts *and* at least one low-count outlier if it
  looks structurally different. Review count measures age and marketing, not
  quality.

Aim to take **four to seven ASINs** into the next step.

### Established-brand gate (default on)

Shortlist brands that have a real trade history: a manufacturer that sold
through distributors, trade suppliers or its own catalogue before or alongside
Amazon. Do not shortlist marketplace-native brands that exist only as Amazon
sellers. They are not always bad products, but the user cannot judge them, and
Amazon's catalogue is full of them. Sort every brand that reaches this step
into one of three tiers:

| Tier | Test | Action |
|---|---|---|
| **Established** | Off-Amazon history you can verify: trade distributors, a dealer locator, a catalogue predating its Amazon store, category reputation (e.g. hi-vis: Ergodyne, Radians, ML Kishigo, OccuNomix, Portwest) | Shortlist |
| **Amazon-native, grown up** | Started on Amazon but now has its own site, a wholesale programme and other retailers (e.g. JKSafety: "best seller on Amazon since 2016", sells on jksafety.com and Walmart) | Do not recommend first. Name it once as the budget alternative and say what tier it is in |
| **Amazon-only** | Made-up brand name, no site or a storefront-only site, no presence off the marketplace | Drop it. Say how many were dropped in one line |

- **Industrial categories favour B2B brands.** For PPE, workwear, tools,
  fasteners, electrical, storage and shop supplies, the established tier means
  brands sold through industrial distributors (Grainger, Zoro, MSC, Fastenal,
  Global Industrial), and they rank ahead of consumer brands. Being listed on
  one of those distributors' sites is the quickest proof of trade history.
- Start the sweep with **brand-led queries** ("ergodyne women's vest"), not just
  the generic phrase. Generic queries fill with Amazon-only brands, and the
  established makers' new listings often come back with no rating, so they
  never rank high.
- On brand-led queries the grid sets `sponsored: true` on established brands
  as well (Ergodyne, Radians and Kishigo all did on 2026-12-01). Apply the
  sponsored drop to generic queries only.
- On brand-led queries the grid `title` is often just the brand name. The real
  title only appears on the listing fetch, so take the brand's rows to step 4
  instead of judging them from the grid.
- When you cannot place a brand, one web search (`<brand> manufacturer
  distributors`) usually settles it. If it doesn't, call it unverified rather
  than guessing.
- `brand-scrub`'s `brands.json`, if present, is authoritative. Its `allow`
  list is the established tier and its `block` list is Amazon-only.

The user can switch the gate off for a single search ("any brand is fine").

## 4. Verify the listings

Hand off to `amazon-listing-check` — one call, all ASINs. Nothing gets
recommended on grid data.

## 5. Recommend

Give a recommendation, not a ranked table of everything found. One pick, one
sentence of why, and a **mandatory trade-off**: what this choice gives up. A
recommendation with no stated downside has not been thought through.

Then the candidate table, so the user can see what was rejected and on what
grounds.

Where a stated requirement turned out to be unsatisfiable, say so at the top
rather than burying it — that is usually the most valuable output of the whole
exercise, and it is the part that stays true after prices move.

An empty filtered result set is a finding about the category, not a failed
search. Say what the filter cost: the count before and after.

## Report honestly

- Distinguish verified from inferred rather than presenting both in one voice.
- Quote rating **and** review count, and say review authenticity is unverifiable.
- Never invent a price, stock state, delivery date or review score.
- If the user's sales-tax rate or ZIP is known, quote the delivered total
  separately from the sticker price. If not, do not guess one.

## Related

- `amazon-listing-check` — step 4
- `amazon-delivery-check` — when arrival timing decides it
- [reference/verification-traps.md](../../reference/verification-traps.md)
