// Runs in their Chrome on facebook.com/ads/library. Reads US video ads that run now, saves one list file (ads2.json) to Downloads.
window.__top = { n: 0, log: [], done: false };
(async () => {
  const Q = __QUERIES__;
  const all = new Map();
  const base = "/ads/library/?active_status=active&ad_type=all&country=US&media_type=video&sort_data[mode]=total_impressions&sort_data[direction]=desc", norm = (x) => String(x || "").toLowerCase().replace(/[^a-z0-9]/g, "");
  const words = (w) => base + "&search_type=keyword_unordered&q=" + encodeURIComponent(w), ofPage = (id) => base + "&search_type=page&view_all_page_id=" + id;
  // "page:<id>|<name>" = every ad of one advertiser; without an id its name is searched first to find the id
  const todo = Q.map((q) => { const m = /^page:(\d*)\|(.+)$/.exec(q); return m ? (m[1] ? { q, u: ofPage(m[1]) } : { q, u: words(m[2]), find: m[2] }) : { q, u: words(q) }; });
  for (const job of todo) {
    const q = job.q; let found = "", near = "";
    try {
      const u = job.u;
      const r = await fetch(u, { credentials: "include" }), h = await r.text(), d = new DOMParser().parseFromString(h, "text/html");
      const t = [...d.scripts].map((x) => x.textContent).find((x) => x.includes("ad_archive_id")); let rank = 0;
      if (!t) { window.__top.log.push(q + ": nothing, stopped"); if (/captcha|checkpoint/i.test(h)) break; continue; }
      const walk = (o) => { if (!o || typeof o !== "object") return;
        if (o.ad_archive_id && o.snapshot) { const s = o.snapshot, pid = String(o.page_id || s.page_id || ""); if (job.find) { if (!found && norm(o.page_name || s.page_name) === norm(job.find) && /^\d+$/.test(pid)) found = pid; else if (!near && norm(o.page_name || s.page_name).startsWith(norm(job.find)) && norm(job.find).length > 3 && /^\d+$/.test(pid)) near = pid; return; } const v = (s.videos || [])[0] || (s.cards || []).find((c) => c.video_sd_url || c.video_hd_url); rank++;
          if (v && (v.video_sd_url || v.video_hd_url)) { const body = (s.body && s.body.text) || v.body || "", key = (o.page_name || "") + body.slice(0, 80), was = all.get(key);
            const a = { id: String(o.ad_archive_id), page: o.page_name || s.page_name || "", page_id: pid, start: o.start_date || 0, copies: o.collation_count || 1, rank, query: q, text: body.slice(0, 1500), title: s.title || v.title || "", cta: s.cta_text || v.cta_text || "", site: s.caption || "", sd: v.video_sd_url || "", hd: v.video_hd_url || "" };
            if (!was) all.set(key, a); else { was.copies = Math.max(was.copies, a.copies); was.seen = (was.seen || 1) + 1; } } return; }
        for (const k in o) walk(o[k]); };
      walk(JSON.parse(t)); if (job.find) { found = found || near; if (found) todo.push({ q, u: ofPage(found) }); window.__top.log.push(q + (found ? ": page found" : ": no such page")); } else window.__top.log.push(q + ": " + rank);
    } catch (e) { window.__top.log.push(q + ": " + e.message); }
    window.__top.n = all.size; await new Promise((z) => setTimeout(z, 3000 + Math.random() * 2000));
  }
  const b = new Blob([JSON.stringify({ at: Date.now(), country: "US", ads: [...all.values()] })], { type: "application/json" }), l = document.createElement("a");
  l.href = URL.createObjectURL(b); l.download = "topads_raw.json"; document.body.append(l); l.click(); l.remove(); window.__top.done = true;
})();
"started"
