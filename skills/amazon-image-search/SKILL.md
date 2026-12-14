---
name: amazon-image-search
description: Find a product on Amazon from an image when keywords fail (odd industrial parts, louvre panels, fittings), for an international ship-to such as Israel, with the free-international-shipping filter on. Amazon Lens is not on desktop web, so this identifies the item from the image first, then runs a filtered Amazon search, or hands Lens to the user's phone. Use on "search Amazon by image", "Amazon Lens this", "find this on Amazon with free shipping to Israel".
---

# Amazon image search (international ship-to)

## What exists, checked 2026-12-14

- **Amazon Lens is app-only.** On amazon.com desktop web (signed in, the agent browser
  at `mcp__agent-browser__*`, deliver-to Jerusalem) the search bar has no camera, Lens
  or visual-search control, the page has no `input[type=file]`, and the page HTML
  holds no Lens or visual-search markup. There is nothing to upload to.
- **Claude-in-Chrome cannot open amazon.com** ("Claude cannot access this site",
  2026-12-14). Use the agent browser or the other routes in `amazon-fetch-route`.
- **Free shipping to the deliver-to country:** with deliver-to set to Israel, the
  results sidebar shows **"Eligible for Free Shipping"**. Its refinement is
  `rh=p_n_is_free_shipping:10236242011`. This is different from the US-session
  `p_76:1249137011` ("Free Shipping by Amazon", see `profiles/amazon-us.json`).
  Read the label in the sidebar on each run: Amazon renames refinements, and an id
  that no longer matches silently returns unfiltered results.

## Method

1. **Confirm the ship-to.** Read `#glow-ingress-line2`; it must name the destination
   (for example "Jerusalem"). If not, run `amazon-deliver-to` first. Every
   free-shipping answer is only true for the address it was rendered for.
2. **Turn the image into words.** Use `procurement-tools` `reverse-image-search`
   (Google Lens, Bing Visual Search) on the image, or the manufacturer page the image
   came from, to get the product class in the trade's vocabulary and any model
   number. A louvre-panel photo gives "louvered panel", "louvered bin rack" and
   "wall-mount louvered panel 18 x 36".
3. **Search Amazon with the filter.** For each term:
   `https://www.amazon.com/s?k=<term>&rh=p_n_is_free_shipping:10236242011`.
   Then check that the sidebar shows the free-shipping refinement as selected and the
   result count dropped. If it did not, the id has changed: click the refinement by
   its label and record the new id here.
4. **Match against the image.** Keep only cards whose image is the same kind of
   object, and check the defining dimension on the listing (`amazon-listing-check`).
   Free shipping to Israel usually needs an order total above a threshold that
   Amazon shows at checkout. Report it as "eligible" and not "free" until a cart
   total confirms it.
5. **Lens on the phone (optional).** When words fail entirely, ask the user to run
   Lens in the Amazon app on the same image and send back the result links; continue
   from step 4 with those.

## Output

```
Ship-to: <rendered address line>   Filter: Eligible for Free Shipping (p_n_is_free_shipping:10236242011) verified selected
Terms tried: <from the image>
1. <title>  <price>  ASIN <asin>  matches image: yes/partial  defining spec: <value>
Lens: not available on desktop; <used phone route: yes/no>
```

## Hands off to

- `amazon-listing-check` for price, stock and seller on the listing itself.
- `amazon-cart` once the user picks one.
