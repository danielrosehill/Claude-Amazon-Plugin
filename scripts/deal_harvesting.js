// Amazon event-deal helpers (Cyber Monday, Black Friday, Prime Day, Big Deal Days).
// Paste into javascript_tool on any www.amazon.com tab of a signed-in session.
// Everything runs as same-origin fetch, so it uses the session's Deliver-to address.
// Long jobs: start them without awaiting and poll window.__H / window.__S
// (the Chrome tool's CDP call times out at 45 s).
// Verified on amazon.com 2026-12-01 (Cyber Monday, page /cybermonday).

// 1. Pull the widget config JSON out of an event page's HTML.
window.__extract = function (html) {
  const i = html.indexOf('"productSearchResponse"'); if (i < 0) return null;
  const k0 = html.lastIndexOf('{"marketplaceId"', i); if (k0 < 0) return null;
  let d = 0, inS = false, esc = false;
  for (let m = k0; m < html.length; m++) {
    const ch = html[m];
    if (inS) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') inS = false; continue; }
    if (ch === '"') inS = true; else if (ch === '{') d++;
    else if (ch === '}') { d--; if (d === 0) return JSON.parse(html.slice(k0, m + 1)); }
  }
  return null;
};

// 2. Build an event-page URL. state = {refinementFilters:{departments:[id], brands:["id|Name"]},
//    rangeRefinementFilters:{price:{min,max}}}. The param is a JSON string, JSON-encoded again.
window.__eventUrl = (page, state, start = 0) =>
  `/${page}?discounts-widget=` + encodeURIComponent(JSON.stringify(JSON.stringify({ state, version: 1 }))) +
  `&promotionsSearchStartIndex=${start}&promotionsSearchPageSize=90`;

window.__rec = (p, tag) => ({
  asin: p.asin, tag, title: p.title,
  price: +p.price?.priceToPay?.price, basis: +p.price?.basisPrice?.price,
  basisLabel: p.price?.basisPrice?.label, // 'Typical:' = Amazon's own recent price; 'List:' = seller-supplied RRP
  brand: p.meta?.brandId,
  type: p.dealDetails?.type, state: p.dealDetails?.state,
  badge: (p.dealBadge?.label?.content?.fragments || []).map(f => f.text).join(''),
  ends: (p.dealBadge?.messaging?.content?.fragments || []).map(f => f.text || f.countdownTimer?.targetTime).join(''),
  rating: +p.customerReviews?.rating?.shortDisplayString, n: p.customerReviews?.count?.value,
});

// 3. Harvest the deal set: departments x price bands, 8 concurrent fetches.
//    window.__D = {asin: record}; window.__H = progress.
window.__harvest = function (page, deps, bands, maxPages = 8) {
  window.__D = window.__D || {};
  const jobs = []; for (const [n, d] of Object.entries(deps)) for (const b of bands) jobs.push([n, d, b]);
  window.__H = { done: 0, total: jobs.length, capped: [], errors: 0, running: true };
  const run = async ([name, dep, [mn, mx]]) => {
    const s = { refinementFilters: { departments: [dep] }, rangeRefinementFilters: { price: { min: mn, max: mx } } };
    let start = 0, cnt = 0, pg = 0;
    for (; pg < maxPages; pg++) {
      let j; try { j = window.__extract(await (await fetch(window.__eventUrl(page, s, start))).text()); } catch (e) { window.__H.errors++; break; }
      if (!j) break; const P = j.productSearchResponse;
      P.products.forEach(p => { window.__D[p.asin] = window.__rec(p, name); }); cnt += P.products.length;
      if (!P.products.length || P.nextIndex <= start) break; start = P.nextIndex;
    }
    if (pg === maxPages) window.__H.capped.push(`${name}:${mn}-${mx}:${cnt}`);
    window.__H.done++;
  };
  (async () => { const q = [...jobs]; await Promise.all(Array.from({ length: 8 }, async () => { while (q.length) await run(q.shift()); })); window.__H.running = false; })();
  return 'started ' + jobs.length;
};

// 4. Keyword route: ordinary search, flag cards carrying a deal countdown or badge.
//    Q = {specSlug: ["query", ...]}. Results in window.__S.
window.__searchDeals = function (Q) {
  window.__S = []; window.__SH = { running: true }; const seen = new Set();
  (async () => {
    for (const [spec, qs] of Object.entries(Q)) for (const q of qs) {
      let h; try { h = await (await fetch('/s?k=' + encodeURIComponent(q))).text(); } catch (e) { continue; }
      const d = new DOMParser().parseFromString(h, 'text/html');
      d.querySelectorAll('[data-component-type="s-search-result"]').forEach(c => {
        const t = c.textContent.replace(/\s+/g, ' ');
        const m = t.match(/Ends in \d\d:\d\d|Cyber Monday Deal|Black Friday Deal|Prime Day Deal|Limited time deal|Lightning Deal/);
        if (!m || seen.has(c.dataset.asin)) return; seen.add(c.dataset.asin);
        window.__S.push({
          spec, q, asin: c.dataset.asin,
          price: c.querySelector('.a-price:not(.a-text-price) .a-offscreen')?.textContent,
          list: c.querySelector('.a-text-price .a-offscreen')?.textContent,
          flag: m[0], sponsored: /Sponsored/.test(t.slice(0, 80)),
          rating: (t.match(/([\d.]+) out of 5 stars \(([\d.,K]+)\)/) || []).slice(1).join('/'),
          basisLabel: (t.match(/(List|Typical):/) || [])[1] || '',
          low: (t.match(/\d+-day low|Lowest price in \d+ days/i) || [])[0] || '',
          title: c.querySelector('img.s-image')?.alt || '',
        });
      });
    }
    window.__SH.running = false;
  })();
  return 'started';
};
