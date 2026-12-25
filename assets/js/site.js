/* ordnix.ca - site behaviour. Vanilla JS, no dependencies; every feature degrades quietly if its markup is absent. */
(() => {
  "use strict";
  const C = window.ORDNIX_CONFIG || {};
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const safe = (fn, fallback) => { try { return fn(); } catch (e) { return fallback; } };
  const ls = {
    get: (k) => safe(() => localStorage.getItem(k), null),
    set: (k, v) => safe(() => localStorage.setItem(k, v)),
    del: (k) => safe(() => localStorage.removeItem(k)),
  };
  const ss = {
    get: (k) => safe(() => sessionStorage.getItem(k), null),
    set: (k, v) => safe(() => sessionStorage.setItem(k, v)),
  };
  const page = document.body.dataset.page || "";

  /* ------------------------------------------------------------ attribution: UTM capture + Steam links */
  const UTM_KEYS = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"];
  (() => {
    const q = new URLSearchParams(location.search);
    const got = {};
    UTM_KEYS.forEach((k) => { if (q.get(k)) got[k] = q.get(k).slice(0, 120); });
    if (got.utm_source || got.utm_campaign) ss.set("ordnix_utm", JSON.stringify(got));
  })();
  const incomingUtm = () => safe(() => JSON.parse(ss.get("ordnix_utm") || "null"), null);
  function steamHref(content) {
    const base = C.steamUrl || "https://store.steampowered.com/app/5121840/ORDNIX/";
    const u = new URL(base);
    const inc = incomingUtm();
    const tags = inc ? Object.assign({}, inc) : Object.assign({}, C.siteUtm || {}, { utm_content: content || "site" });
    if (inc && !tags.utm_content && content) tags.utm_content = content;
    Object.entries(tags).forEach(([k, v]) => v && u.searchParams.set(k, v));
    return u.toString();
  }
  $$("a[data-steam]").forEach((a) => {
    a.href = steamHref(a.dataset.steam);
    a.target = "_blank";
    a.rel = "noopener";
    a.addEventListener("click", () => track("AddToWishlist"));
  });
  // Community links ship hidden unless configured in config.js (never a guessed account)
  const linkMap = {
    reddit: C.redditUrl,
    discord: C.discordUrl,
    "steam-news": C.steamNewsUrl,
  };
  Object.entries(linkMap).forEach(([key, url]) => {
    if (!url) return;
    $$(`a[data-link="${key}"]`).forEach((a) => {
      a.href = url; a.target = "_blank"; a.rel = "noopener"; a.hidden = false;
      const li = a.closest("li"); if (li) li.hidden = false;
    });
  });
  $$('a[data-link="steam-community"]').forEach((a) => { if (C.steamCommunityUrl) a.href = C.steamCommunityUrl; a.target = "_blank"; a.rel = "noopener"; });

  // Toggleable seasonal sale ribbon & dynamic CTA labels
  const sb = C.saleBanner || {};
  const saleBar = $("#sale-bar");
  if (sb.active && saleBar) {
    const badgeEl = $("[data-sale-badge]", saleBar);
    const textEl = $("[data-sale-text]", saleBar);
    const ctaEl = $("[data-sale-link]", saleBar);
    if (badgeEl && sb.badge) badgeEl.textContent = sb.badge;
    if (textEl && sb.text) textEl.textContent = sb.text;
    if (ctaEl && sb.cta) ctaEl.textContent = sb.cta;
    saleBar.hidden = false;
    if (sb.cta) $$("[data-sale-cta]").forEach((el) => { el.textContent = sb.cta; });
  } else {
    if (saleBar) saleBar.hidden = true;
    $$("[data-sale-chip]").forEach((el) => { el.hidden = true; });
  }
  $$("[data-support-email]").forEach((el) => {
    if (C.supportEmail) {
      el.hidden = false;
      const a = $("a", el);
      if (a) { a.href = "mailto:" + C.supportEmail; a.textContent = C.supportEmail; }
    }
  });
  $$("[data-year]").forEach((el) => { el.textContent = new Date().getFullYear(); });

  /* ------------------------------------------------------------ measurement (Reddit Pixel, consent first) */
  let pixelOn = false;
  function loadPixel() {
    if (pixelOn || !C.redditPixelId) return;
    pixelOn = true;
    !function (w, d) {
      if (!w.rdt) {
        const p = w.rdt = function () { p.sendEvent ? p.sendEvent.apply(p, arguments) : p.callQueue.push(arguments); };
        p.callQueue = [];
        const t = d.createElement("script");
        t.src = "https://www.redditstatic.com/ads/pixel.js"; t.async = true;
        const s = d.getElementsByTagName("script")[0]; s.parentNode.insertBefore(t, s);
      }
    }(window, document);
    window.rdt("init", C.redditPixelId);
    window.rdt("track", "PageVisit");
  }
  function track(ev) { if (pixelOn && window.rdt) window.rdt("track", ev); }
  const consent = $("#consent");
  const choice = ls.get("ordnix_consent");
  if (C.redditPixelId) {
    if (choice === "granted") loadPixel();
    else if (choice !== "denied" && consent) consent.classList.add("show");
  } else {
    $$("[data-privacy-choices]").forEach((b) => b.hidden = true);
  }
  if (consent) {
    $("[data-consent='allow']", consent)?.addEventListener("click", () => { ls.set("ordnix_consent", "granted"); consent.classList.remove("show"); loadPixel(); });
    $("[data-consent='deny']", consent)?.addEventListener("click", () => { ls.set("ordnix_consent", "denied"); consent.classList.remove("show"); });
  }
  $$("[data-privacy-choices]").forEach((b) => b.addEventListener("click", () => {
    ls.del("ordnix_consent");
    if (consent) consent.classList.add("show");
    if (pixelOn) { /* a loaded pixel cannot be unloaded mid-page; honour the new choice on the next page */ }
  }));

  /* ------------------------------------------------------------ header, dropdowns, mobile menu */
  const header = $(".site-header");
  const toTop = $(".to-top");
  const onScroll = () => {
    const y = window.scrollY;
    header?.classList.toggle("scrolled", y > 8);
    toTop?.classList.toggle("show", y > 900);
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
  toTop?.addEventListener("click", () => window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" }));

  const dds = $$(".dd-toggle");
  const closeAll = (except) => dds.forEach((b) => {
    if (b === except) return;
    b.setAttribute("aria-expanded", "false");
    document.getElementById(b.getAttribute("aria-controls"))?.classList.remove("open");
  });
  dds.forEach((b) => {
    const menu = document.getElementById(b.getAttribute("aria-controls"));
    const open = (v) => { b.setAttribute("aria-expanded", String(v)); menu?.classList.toggle("open", v); };
    b.addEventListener("click", (e) => { e.stopPropagation(); const v = b.getAttribute("aria-expanded") !== "true"; closeAll(b); open(v); });
    b.addEventListener("keydown", (e) => { if (e.key === "ArrowDown") { e.preventDefault(); closeAll(b); open(true); $("a", menu)?.focus(); } });
    const li = b.parentElement;
    let t;
    if (window.matchMedia("(hover: hover)").matches) {
      li.addEventListener("mouseenter", () => { clearTimeout(t); closeAll(b); open(true); });
      li.addEventListener("mouseleave", () => { t = setTimeout(() => open(false), 140); });
    }
    menu?.addEventListener("keydown", (e) => {
      const links = $$("a", menu); const i = links.indexOf(document.activeElement);
      if (e.key === "ArrowDown") { e.preventDefault(); links[(i + 1) % links.length]?.focus(); }
      if (e.key === "ArrowUp") { e.preventDefault(); links[(i - 1 + links.length) % links.length]?.focus(); }
    });
  });
  document.addEventListener("click", () => closeAll());

  const toggle = $(".nav-toggle");
  const mobile = $(".mobile-menu");
  const setMobile = (v) => {
    toggle?.setAttribute("aria-expanded", String(v));
    mobile?.classList.toggle("open", v);
    document.body.style.overflow = v ? "hidden" : "";
  };
  toggle?.addEventListener("click", () => setMobile(toggle.getAttribute("aria-expanded") !== "true"));
  $$("a", mobile || document.createElement("div")).forEach((a) => a.addEventListener("click", () => setMobile(false)));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeAll(); setMobile(false); } });

  /* ------------------------------------------------------------ reveal on scroll */
  const reveals = $$(".reveal");
  if (reduced || !("IntersectionObserver" in window)) reveals.forEach((el) => el.classList.add("in"));
  else {
    const io = new IntersectionObserver((ents) => ents.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
    }), { rootMargin: "0px 0px -8% 0px", threshold: .08 });
    reveals.forEach((el) => io.observe(el));
  }

  /* ------------------------------------------------------------ HUD clock */
  const clocks = $$("[data-clock]");
  if (clocks.length) {
    const tick = () => {
      const d = new Date();
      const s = d.toISOString().slice(11, 19) + "Z";
      clocks.forEach((c) => c.textContent = s);
    };
    tick(); setInterval(tick, 1000);
  }

  /* ------------------------------------------------------------ hero radar */
  const cv = $(".hero-canvas");
  if (cv && cv.getContext) {
    const ctx = cv.getContext("2d");
    let w = 0, h = 0, dpr = 1, ang = 0, raf = 0, visible = true, last = 0;
    const blips = [];
    const size = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = cv.clientWidth; h = cv.clientHeight;
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    const draw = (t) => {
      const cx = w * 0.74, cy = h * 0.42, R = Math.max(w, h) * 0.46;
      ctx.clearRect(0, 0, w, h);
      ctx.lineWidth = 1;
      for (let i = 1; i <= 5; i++) {
        ctx.strokeStyle = `rgba(92,242,178,${0.05 + i * 0.012})`;
        ctx.beginPath(); ctx.arc(cx, cy, (R / 5) * i, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.strokeStyle = "rgba(92,242,178,.08)";
      ctx.beginPath(); ctx.moveTo(cx - R, cy); ctx.lineTo(cx + R, cy); ctx.moveTo(cx, cy - R); ctx.lineTo(cx, cy + R); ctx.stroke();
      ctx.fillStyle = "rgba(92,242,178,.35)"; ctx.font = "10px 'JetBrains Mono', monospace";
      for (let b = 0; b < 360; b += 30) {
        const a = (b - 90) * Math.PI / 180;
        ctx.fillText(String(b).padStart(3, "0"), cx + Math.cos(a) * (R + 12) - 9, cy + Math.sin(a) * (R + 12) + 3);
      }
      // sweep with trail
      const trail = 0.9;
      const g = ctx.createConicGradient ? ctx.createConicGradient(ang - trail, cx, cy) : null;
      if (g) {
        g.addColorStop(0, "rgba(92,242,178,0)");
        g.addColorStop(trail / (Math.PI * 2), "rgba(92,242,178,.28)");
        g.addColorStop(trail / (Math.PI * 2) + 0.001, "rgba(92,242,178,0)");
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, R, ang - trail, ang); ctx.closePath(); ctx.fill();
      }
      ctx.strokeStyle = "rgba(160,255,215,.7)";
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(ang) * R, cy + Math.sin(ang) * R); ctx.stroke();
      // contacts: appear when the sweep passes, fade out
      if (Math.random() < 0.05 && blips.length < 14) {
        const r = R * (0.2 + Math.random() * 0.78);
        blips.push({ a: ang + (Math.random() - 0.5) * 0.2, r, life: 1, hostile: Math.random() < 0.3 });
      }
      for (let i = blips.length - 1; i >= 0; i--) {
        const b = blips[i];
        b.life -= 0.006;
        if (b.life <= 0) { blips.splice(i, 1); continue; }
        const x = cx + Math.cos(b.a) * b.r, y = cy + Math.sin(b.a) * b.r;
        ctx.fillStyle = b.hostile ? `rgba(255,90,74,${b.life})` : `rgba(232,163,61,${b.life})`;
        ctx.fillRect(x - 3, y - 3, 6, 6);
        ctx.strokeStyle = b.hostile ? `rgba(255,90,74,${b.life * .6})` : `rgba(232,163,61,${b.life * .6})`;
        ctx.strokeRect(x - 7, y - 7, 14, 14);
      }
    };
    const loop = (t) => {
      raf = requestAnimationFrame(loop);
      if (!visible || document.hidden) return;
      if (t - last < 33) return; // ~30 fps is plenty
      last = t;
      ang = (ang + 0.028) % (Math.PI * 2);
      draw(t);
    };
    size();
    window.addEventListener("resize", size);
    if (reduced) { ang = 1.1; draw(0); }
    else {
      if ("IntersectionObserver" in window) new IntersectionObserver((e) => { visible = e[0].isIntersecting; }).observe(cv);
      raf = requestAnimationFrame(loop);
    }
  }

  /* ------------------------------------------------------------ trailers: modal + inline player */
  const TRAILERS = {
    "1": { src: "ordnix_trailer1_1080p.mp4", poster: "ordnix_trailer1_poster.jpg", title: "TRAILER 01 // THEATER & FIRST-PERSON", len: "0:46" },
    "2": { src: "ordnix_trailer2_1080p.mp4", poster: "ordnix_trailer2_poster.jpg", title: "TRAILER 02 // FLEET & DOWNTOWN", len: "0:39" },
  };
  const videoRoot = document.body.dataset.root || "";
  const setPlayer = (wrap, id, autoplay) => {
    const t = TRAILERS[id]; if (!t || !wrap) return;
    const v = $("video", wrap);
    v.poster = videoRoot + "assets/video/" + t.poster;
    v.src = videoRoot + "assets/video/" + t.src;
    const meta = $("[data-meta]", wrap); if (meta) meta.textContent = t.title + "  //  " + t.len + "  //  1080p60  //  IN-ENGINE";
    $$("[data-tab]", wrap).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === id)));
    if (autoplay) v.play().catch(() => {});
  };
  $$("[data-player]").forEach((wrap) => {
    setPlayer(wrap, wrap.dataset.player || "1", false);
    $$("[data-tab]", wrap).forEach((b) => b.addEventListener("click", () => setPlayer(wrap, b.dataset.tab, true)));
  });
  const tdlg = $("#trailer-dialog");
  $$("[data-trailer]").forEach((b) => b.addEventListener("click", (e) => {
    e.preventDefault();
    if (!tdlg) return;
    setPlayer(tdlg, b.dataset.trailer, true);
    tdlg.showModal();
  }));
  if (tdlg) $$("[data-tab]", tdlg).forEach((b) => b.addEventListener("click", () => setPlayer(tdlg, b.dataset.tab, true)));
  tdlg?.addEventListener("close", () => { const v = $("video", tdlg); v.pause(); });
  // the hero loop is decoration: hold it on its poster when the visitor asked for less motion
  if (reduced) $$(".hero-media video").forEach((v) => { v.removeAttribute("autoplay"); v.pause(); });
  $$("dialog .close-btn").forEach((b) => b.addEventListener("click", () => b.closest("dialog").close()));
  $$("dialog").forEach((d) => d.addEventListener("click", (e) => { if (e.target === d) d.close(); }));

  /* ------------------------------------------------------------ screenshot lightbox */
  const lb = $("#lightbox");
  const shots = $$(".shot[data-full]");
  if (lb && shots.length) {
    const img = $("img", lb), cap = $("[data-cap]", lb), cnt = $("[data-count]", lb), dl = $("[data-dl]", lb);
    let idx = 0;
    const show = (i) => {
      idx = (i + shots.length) % shots.length;
      const s = shots[idx];
      img.src = s.dataset.full; img.alt = s.dataset.cap || "";
      cap.textContent = s.dataset.cap || "";
      cnt.textContent = String(idx + 1).padStart(2, "0") + " / " + String(shots.length).padStart(2, "0");
      if (dl) dl.href = s.dataset.jpg || s.dataset.full;
    };
    shots.forEach((s, i) => s.addEventListener("click", () => { show(i); lb.showModal(); }));
    $(".lb-prev", lb).addEventListener("click", () => show(idx - 1));
    $(".lb-next", lb).addEventListener("click", () => show(idx + 1));
    lb.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") show(idx - 1);
      if (e.key === "ArrowRight") show(idx + 1);
    });
    let x0 = null;
    lb.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener("touchend", (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 50) show(idx + (dx < 0 ? 1 : -1));
      x0 = null;
    });
  }

  /* ------------------------------------------------------------ interactive combat-domain deck */
  const deck = $("[data-domain-deck]");
  if (deck) {
    const DOMAINS = {
      rts: {
        src: "loop_rts_fp.mp4", poster: "loop_rts_fp_poster.jpg", tag: "RTS ↔ FIRST-PERSON",
        kicker: "Instant direct control", title: "Command the front. Then pull the trigger yourself.",
        desc: "Zoom smoothly from NATO theater command over 100v100 formations straight into the turret, cockpit, goggles, or periscope of any individual unit — with zero loading screen.",
        pills: ["Tanks & IFVs", "Infantry CQB", "Apaches & Jets", "FPV Drones", "Subs & Ships"],
      },
      downtown: {
        src: "loop_downtown.mp4", poster: "loop_downtown_poster.jpg", tag: "MULTI-STOREY URBAN",
        kicker: "Downtown warfare", title: "Fight through skyscrapers, streets and fortifications.",
        desc: "Multi-storey urban districts with mid-block cover, HESCO bunkers, dragon's teeth, tank traps, and armor lanes that force real combined-arms clearing.",
        pills: ["Multi-storey cover", "15 PBR fort props", "Urban canyons", "Dynamic trenches"],
      },
      air: {
        src: "loop_air.mp4", poster: "loop_air_poster.jpg", tag: "AIR & STEALTH",
        kicker: "Six generations of air power", title: "Real airframes, real physics, real air defense.",
        desc: "Pilot AH-64E Apaches between skyscrapers or task 5th-gen F-35s and F-16C Block 70 Vipers through volumetric cloud decks and live SAM envelopes. Tactical nuclear release carries real counterplay.",
        pills: ["AH-64E Apache", "F-35 / F-16C", "Volumetric clouds", "EW & counterplay"],
      },
      naval: {
        src: "loop_naval.mp4", poster: "loop_naval_poster.jpg", tag: "NAVAL & SUBMARINES",
        kicker: "Blue-water theater", title: "Carriers, destroyers and submarines on the same front.",
        desc: "Launch jets off carrier catapults, track surface fleets in dynamic ocean swells, and fire torpedoes from periscope depth while the land war rages ashore.",
        pills: ["Carrier ops", "Periscope torpedoes", "Fleet air defense", "Cross-domain war"],
      },
    };
    const v = $("video", deck), tag = $("[data-domain-tag]", deck), kicker = $("[data-domain-kicker]", deck);
    const title = $("[data-domain-title]", deck), desc = $("[data-domain-desc]", deck), pills = $("[data-domain-pills]", deck);
    const selectDomain = (key, autoplay) => {
      const d = DOMAINS[key]; if (!d) return;
      $$("[data-domain]", deck).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.domain === key)));
      if (v) {
        v.poster = videoRoot + "assets/video/loops/" + d.poster;
        v.src = videoRoot + "assets/video/loops/" + d.src;
        if (!reduced && autoplay) v.play().catch(() => {});
        else if (reduced) { v.removeAttribute("autoplay"); v.pause(); }
      }
      if (tag) tag.textContent = d.tag;
      if (kicker) kicker.textContent = d.kicker;
      if (title) title.textContent = d.title;
      if (desc) desc.textContent = d.desc;
      if (pills) pills.innerHTML = d.pills.map((p) => `<span>${p}</span>`).join("");
    };
    $$("[data-domain]", deck).forEach((b) => b.addEventListener("click", () => selectDomain(b.dataset.domain, true)));
    selectDomain("rts", !reduced);
  }

  /* ------------------------------------------------------------ FAQ: search + categories + deep links */
  const faq = $(".faq");
  if (faq) {
    const items = $$("details", faq);
    const input = $("#faq-search");
    const empty = $(".faq-empty");
    let cat = "all";
    const apply = () => {
      const q = (input?.value || "").trim().toLowerCase();
      let n = 0;
      items.forEach((d) => {
        const hit = (cat === "all" || d.dataset.cat === cat) && (!q || d.textContent.toLowerCase().includes(q));
        d.hidden = !hit; if (hit) n++;
        if (q && hit) d.open = true;
      });
      if (empty) empty.style.display = n ? "none" : "block";
    };
    input?.addEventListener("input", apply);
    $$("[data-cat-filter]").forEach((b) => b.addEventListener("click", () => {
      cat = b.dataset.catFilter;
      $$("[data-cat-filter]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      apply();
    }));
    const q = new URLSearchParams(location.search).get("q");
    if (q && input) { input.value = q; apply(); }
    const openHash = () => {
      const d = location.hash && document.getElementById(location.hash.slice(1));
      if (d && d.tagName === "DETAILS") { d.open = true; d.scrollIntoView({ block: "center" }); }
    };
    openHash(); window.addEventListener("hashchange", openHash);
  }

  /* ------------------------------------------------------------ ranked eligibility checker */
  const checker = $(".checker");
  if (checker) {
    const boxes = $$("input[data-req]", checker);
    const meter = $(".meter i", checker), state = $(".verdict .state", checker), detail = $(".verdict .detail", checker);
    const saved = safe(() => JSON.parse(ls.get("ordnix_checker") || "{}"), {});
    boxes.forEach((b) => { if (saved[b.dataset.req]) b.checked = true; });
    const run = () => {
      const done = boxes.filter((b) => b.checked).length;
      meter.parentElement.style.setProperty("--p", Math.round(done / boxes.length * 100) + "%");
      meter.style.width = Math.round(done / boxes.length * 100) + "%";
      const ok = done === boxes.length;
      state.textContent = ok ? "RANKED: CLEARED" : "RANKED: " + (boxes.length - done) + " CHECK" + (boxes.length - done === 1 ? "" : "S") + " OPEN";
      state.className = "state " + (ok ? "ok" : "no");
      const missing = boxes.filter((b) => !b.checked).map((b) => b.dataset.label);
      detail.textContent = ok ? "Queue RANKED from COMMAND NETWORK. Twelve commanders launch the match."
        : "Still to do: " + missing.join(", ") + ".";
      const o = {}; boxes.forEach((b) => o[b.dataset.req] = b.checked); ls.set("ordnix_checker", JSON.stringify(o));
    };
    boxes.forEach((b) => b.addEventListener("change", run));
    run();
  }

  /* ------------------------------------------------------------ copy buttons */
  $$("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    const t = $(b.dataset.copy); if (!t) return;
    const txt = t.innerText.trim();
    const ok = await safe(() => navigator.clipboard.writeText(txt).then(() => true), Promise.resolve(false));
    const old = b.textContent; b.textContent = ok ? "COPIED" : "SELECT + COPY";
    setTimeout(() => b.textContent = old, 1600);
  }));

  /* ------------------------------------------------------------ legal: TOC scrollspy + reading progress */
  const doc = $(".doc");
  if (doc) {
    const bar = $(".progress");
    const links = $$(".toc a");
    const heads = links.map((a) => document.getElementById(a.hash.slice(1))).filter(Boolean);
    const onDoc = () => {
      const r = doc.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, (window.innerHeight - r.top) / (r.height + window.innerHeight * 0.4)));
      if (bar) bar.style.width = (p * 100).toFixed(1) + "%";
      let cur = heads[0];
      const line = Math.min(280, window.innerHeight * 0.32);
      heads.forEach((h) => { if (h.getBoundingClientRect().top < line) cur = h; });
      links.forEach((a) => a.classList.toggle("on", cur && a.hash === "#" + cur.id));
    };
    window.addEventListener("scroll", onDoc, { passive: true }); onDoc();
  }

  /* ------------------------------------------------------------ boot sequence (home, once per session) */
  const boot = $("#boot");
  if (boot) {
    if (reduced || ss.get("ordnix_booted")) boot.remove();
    else {
      ss.set("ordnix_booted", "1");
      const end = () => { boot.classList.add("done"); setTimeout(() => boot.remove(), 500); };
      const lines = $$("[data-bootline]", boot);
      lines.forEach((l, i) => { l.style.opacity = "0"; setTimeout(() => l.style.opacity = "1", 120 + i * 190); });
      setTimeout(end, 1350);
      boot.addEventListener("click", end);
      window.addEventListener("keydown", end, { once: true });
    }
  }

  /* ------------------------------------------------------------ command console (` or Ctrl+K) */
  const con = $("#console");
  if (con) {
    const out = $(".console-out", con), inp = $(".console-in input", con);
    const root = document.body.dataset.root || "";
    const hist = []; let hi = -1;
    const print = (html, cls) => { const d = document.createElement("div"); if (cls) d.className = cls; d.innerHTML = html; out.appendChild(d); out.scrollTop = out.scrollHeight; };
    const go = (p) => { location.href = root + p; };
    const CMDS = {
      help: () => print([
        "<span class='hi'>COMMANDS</span>",
        "  sitrep            build 6.6.11 live status",
        "  play | wishlist   open ORDNIX on Steam (75% off Winter Sale)",
        "  trailer [1|2]     play a trailer",
        "  armoury           3D hangar upgrades & skins",
        "  nations | modes   the order of battle",
        "  ranked            ranked beta & ladder rules",
        "  specs             Windows & Linux requirements",
        "  updates           latest Steam patch notes",
        "  faq &lt;words&gt;       search the support FAQ",
        "  game | media | support | press | legal | home",
        "  discord | reddit | steam   community channels",
        "  clear | exit",
      ].join("\n")),
      sitrep: () => print("ORDNIX // BUILD 6.6.11 · LIVE ON STEAM EARLY ACCESS (WIN & NATIVE LINUX)\n8 nations · 21 hero vehicle classes · 9 Dynamic World Theaters · 1v1 to 100v100\nInstant First-Person direct control · Live 3D Armoury (6,400+ upgrades, 768 skins)\n6-region Multiplayer Beta live (Win–Linux cross-play) · Deterministic Rust + Bevy\nSTATUS: LIVE NOW — 75% OFF STEAM WINTER SALE THROUGH JAN 4"),
      play: () => { print("Opening Steam…"); window.open(steamHref("console"), "_blank", "noopener"); track("AddToWishlist"); },
      wishlist: () => { print("Opening Steam…"); window.open(steamHref("console"), "_blank", "noopener"); track("AddToWishlist"); },
      armoury: () => print("THE 3D ARMOURY (LIVE)\n6,400+ deterministic hardware upgrades across 10 subsystems & 768 skins.\nSeparate SK-CR (Skirmish) and MP-CR (Multiplayer) economies on a live 3D hangar deck."),
      updates: () => window.open(C.steamNewsUrl || "https://store.steampowered.com/news/app/5121840/", "_blank", "noopener"),
      trailer: (a) => { const id = a[0] === "2" ? "2" : "1"; if (tdlg) { con.close(); setPlayer(tdlg, id, true); tdlg.showModal(); } else go("media/#trailers"); },
      nations: () => print("US · UK · CANADA · TURKEY · RUSSIA · CHINA · SOUTH KOREA · NORTH KOREA\nReal rosters with real gaps, plus 21 complete hero vehicle classes."),
      modes: () => print("SKIRMISH vs AI (1v1 to 100v100) · DUEL PRACTICE · MULTIPLAYER BETA (6-region mesh, Win/Linux)\nRANKED 6v6, ZOMBIES & AI MODEL BATTLES: locked during Beta · BATTLE ARCHIVE replays"),
      ranked: () => print("RANKED 6v6 CONQUEST — twelve human commanders (currently locked during Multiplayer Beta).\nPlanned unlock at 250 rated XP, seven tiers IRON to WARLORD, eight-week seasons.\nWindows platform security: Secure Boot, TPM, Memory Integrity, Kernel DMA Protection.\nRun the checker: <a href='" + root + "support/#eligibility'>support/#eligibility</a>"),
      specs: () => print("OS   Windows 10/11 64-bit OR Native Linux (64-bit, GLIBC 2.39+)\nMIN  Quad-core ~3 GHz · 8 GB RAM · Vulkan 1.2 / DX12 GPU with 2 GB (GTX 960 / RX 470)\nREC  6-core · 16 GB RAM · GTX 1660 / RX 5600 XT (6 GB) or better\nSSD recommended · 1 GB storage · broadband for online play"),
      faq: (a) => go("support/?q=" + encodeURIComponent(a.join(" ")) + "#faq"),
      game: () => go("game/"), media: () => go("media/"), support: () => go("support/"), press: () => go("press/"),
      legal: () => go("legal/"), home: () => go(""),
      discord: () => C.discordUrl ? window.open(C.discordUrl, "_blank", "noopener") : print("Discord link not configured.", "sys"),
      reddit: () => C.redditUrl ? window.open(C.redditUrl, "_blank", "noopener") : print("The Reddit channel is being set up. Type <span class='hi'>steam</span> for the community hub.", "sys"),
      steam: () => window.open(C.steamCommunityUrl, "_blank", "noopener"),
      launch: () => print("<span class='hi'>AUTHENTICATION REQUIRED.</span> Nuclear release is a decision with a cost:\nboth sides get the warning — scatter, intercept the bomber, or break the command link."),
      whoami: () => print("COMMANDER. Call sign pending. Report to the front."),
      clear: () => { out.innerHTML = ""; },
      exit: () => con.close(),
    };
    const run = (line) => {
      print("<span class='hi'>&gt;</span> " + line.replace(/</g, "&lt;"));
      const [cmd, ...args] = line.trim().split(/\s+/);
      const f = CMDS[(cmd || "").toLowerCase()];
      if (f) f(args); else if (cmd) print("Unknown command: " + cmd.replace(/</g, "&lt;") + ". Type <span class='hi'>help</span>.", "sys");
    };
    const openCon = () => {
      if (con.open) return;
      if (!out.childElementCount) print("ORDNIX COMMAND NETWORK — secure terminal\nType <span class='hi'>help</span> for commands.", "sys");
      con.showModal(); setTimeout(() => inp.focus(), 30);
    };
    $$(".cmd-btn, [data-open-console]").forEach((b) => b.addEventListener("click", openCon));
    document.addEventListener("keydown", (e) => {
      const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || "");
      if ((e.key === "`" && !typing) || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) { e.preventDefault(); con.open ? con.close() : openCon(); }
    });
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { const v = inp.value; if (v.trim()) { hist.unshift(v); hi = -1; run(v); } inp.value = ""; }
      if (e.key === "ArrowUp") { e.preventDefault(); if (hist[hi + 1] !== undefined) inp.value = hist[++hi]; }
      if (e.key === "ArrowDown") { e.preventDefault(); if (hi > 0) inp.value = hist[--hi]; else { hi = -1; inp.value = ""; } }
    });
  }
})();
