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

  /* ------------------------------------------------------------ first-party telemetry (cookieless, zero 3rd parties) */
  const qParams = new URLSearchParams(location.search);
  if (qParams.get("ordnix_ignore") === "1") ls.set("ordnix_ignore", "1");
  else if (qParams.get("ordnix_ignore") === "0") ls.del("ordnix_ignore");
  const isSelfOrBot = () =>
    ls.get("ordnix_ignore") === "1" ||
    Boolean(navigator.webdriver) ||
    location.protocol === "file:" ||
    /^(localhost|127\.0\.0\.1|0\.0\.0\.0)$/.test(location.hostname);
  const telUrl = C.telemetryUrl || "";
  const sid = (() => {
    let s = ss.get("ordnix_sid");
    if (!s) { s = Math.random().toString(36).slice(2) + Date.now().toString(36); ss.set("ordnix_sid", s); }
    return s;
  })();
  const emit = (e, l = "", v = 0) => {
    if (!telUrl || isSelfOrBot()) return;
    const payload = JSON.stringify({
      e, l: String(l || "").slice(0, 160), v: Number(v) || 0,
      sid, p: location.pathname || "/", r: document.referrer || "",
      u: incomingUtm() || {}, vp: `${window.innerWidth}x${window.innerHeight}`,
      lg: navigator.language || "", tz: safe(() => Intl.DateTimeFormat().resolvedOptions().timeZone, "") || "",
    });
    const sent = safe(() => navigator.sendBeacon && navigator.sendBeacon(telUrl, new Blob([payload], { type: "text/plain" })), false);
    if (!sent) safe(() => fetch(telUrl, { method: "POST", body: payload, headers: { "Content-Type": "text/plain" }, keepalive: true, mode: "cors" }).catch(() => {}));
  };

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
    a.addEventListener("click", () => { track("AddToWishlist"); emit("steam_click", a.dataset.steam || "site"); });
  });
  emit("pageview", document.title);
  const pageStart = Date.now();
  let maxScrollPct = 0;
  const scrollSent = {};
  const checkScrollTelemetry = () => {
    const h = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    const pct = Math.min(100, Math.round((window.scrollY / h) * 100));
    if (pct > maxScrollPct) maxScrollPct = pct;
    [25, 50, 75, 100].forEach((m) => { if (pct >= m && !scrollSent[m]) { scrollSent[m] = 1; emit("scroll_depth", `${m}%`, m); } });
  };
  window.addEventListener("scroll", checkScrollTelemetry, { passive: true });
  let exited = false;
  const sendExit = () => { if (!exited) { exited = true; emit("page_exit", `${maxScrollPct}%`, Date.now() - pageStart); } };
  window.addEventListener("pagehide", sendExit);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") sendExit(); });
  $$("a[href*='ordnix_presskit.zip']").forEach((a) => a.addEventListener("click", () => emit("presskit_download", "zip")));
  $$("a[data-link]").forEach((a) => a.addEventListener("click", () => emit("social_click", a.dataset.link)));
  $$("[data-press-email]").forEach((el) => {
    if (C.pressEmail) {
      el.hidden = false;
      el.href = "mailto:" + C.pressEmail + "?subject=" + encodeURIComponent("ORDNIX Review Key Request");
      el.addEventListener("click", () => emit("social_click", "press_email"));
    }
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

  // Toggleable & auto-expiring seasonal sale labels, floating crimson micro-badge, live countdown & price anchors
  const sb = C.saleBanner || {};
  const endMs = sb.endIso ? Date.parse(sb.endIso) : 0;
  const isSaleLive = () => Boolean(sb.active) && (!endMs || Date.now() < endMs);
  const applySaleState = () => {
    if (isSaleLive()) {
      if (sb.cta) $$("[data-sale-cta]").forEach((el) => { el.textContent = sb.cta; });
      if (sb.heroCta) $$("[data-sale-hero-cta]").forEach((el) => { el.textContent = sb.heroCta; });
      if (sb.badgeShort) $$("[data-sale-badge-float]").forEach((el) => { el.textContent = sb.badgeShort; el.hidden = false; });
      if (sb.regularPrice) $$("[data-price-regular]").forEach((el) => { el.textContent = sb.regularPrice; });
      if (sb.salePrice) $$("[data-price-sale]").forEach((el) => { el.textContent = sb.salePrice; });
      $$("[data-sale-block], [data-sale-note]").forEach((el) => { el.hidden = false; });
      $$("[data-post-sale]").forEach((el) => { el.hidden = true; });
      return true;
    }
    $$("[data-sale-badge-float], [data-sale-block], [data-sale-note], [data-countdown]").forEach((el) => { el.hidden = true; });
    $$("[data-post-sale]").forEach((el) => { el.hidden = false; });
    $$("[data-sale-hero-cta]").forEach((el) => { el.textContent = "Deploy on Steam"; });
    $$("[data-sale-cta]").forEach((el) => { el.textContent = "Play on Steam"; });
    return false;
  };
  if (applySaleState()) {
    const timers = $$("[data-countdown]");
    if (timers.length && endMs) {
      let timerId = 0;
      const tickSale = () => {
        const diff = endMs - Date.now();
        if (diff <= 0) {
          applySaleState();
          if (timerId) clearInterval(timerId);
          return;
        }
        const d = Math.floor(diff / 86400000);
        const h = Math.floor((diff % 86400000) / 3600000);
        const m = Math.floor((diff % 3600000) / 60000);
        const s = Math.floor((diff % 60000) / 1000);
        const label = d > 0 ? `${d}d ${String(h).padStart(2, "0")}h ${String(m).padStart(2, "0")}m ${String(s).padStart(2, "0")}s`
          : `${String(h).padStart(2, "0")}h ${String(m).padStart(2, "0")}m ${String(s).padStart(2, "0")}s`;
        timers.forEach((el) => { el.textContent = label; el.hidden = false; });
      };
      tickSale();
      timerId = setInterval(tickSale, 1000);
    }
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
  const stickyCta = $("#sticky-cta");
  const siteFooter = $(".site-footer");
  const onScroll = () => {
    const y = window.scrollY;
    header?.classList.toggle("scrolled", y > 8);
    toTop?.classList.toggle("show", y > 900);
    if (stickyCta) {
      const footTop = siteFooter ? siteFooter.getBoundingClientRect().top : Infinity;
      stickyCta.classList.toggle("show", y > 680 && footTop > window.innerHeight - 20);
    }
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
    v.dataset.tid = "trailer" + id;
    v.dataset.tprog = "";
    v.poster = videoRoot + "assets/video/" + t.poster;
    v.src = videoRoot + "assets/video/" + t.src;
    const meta = $("[data-meta]", wrap); if (meta) meta.textContent = t.title + "  //  " + t.len + "  //  1080p60  //  IN-ENGINE";
    $$("[data-tab]", wrap).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === id)));
    if (autoplay) { emit("trailer_play", "trailer" + id); v.play().catch(() => {}); }
    if (!v.dataset.boundProg) {
      v.dataset.boundProg = "1";
      v.addEventListener("timeupdate", () => {
        if (!v.duration) return;
        const pct = Math.round((v.currentTime / v.duration) * 100);
        const sent = new Set((v.dataset.tprog || "").split(",").filter(Boolean));
        [25, 50, 100].forEach((m) => {
          if (pct >= m && !sent.has(String(m))) {
            sent.add(String(m));
            v.dataset.tprog = [...sent].join(",");
            emit("trailer_progress", v.dataset.tid || "trailer", m);
          }
        });
      });
    }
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

  /* ------------------------------------------------------------ screenshot lightbox + media category filters */
  const lb = $("#lightbox");
  const allShots = $$(".shot[data-full]");
  let activeShots = allShots.slice();
  if (lb && allShots.length) {
    const img = $("img", lb), cap = $("[data-cap]", lb), cnt = $("[data-count]", lb), dl = $("[data-dl]", lb);
    let idx = 0;
    const show = (i) => {
      if (!activeShots.length) return;
      idx = (i + activeShots.length) % activeShots.length;
      const s = activeShots[idx];
      img.src = s.dataset.full; img.alt = s.dataset.cap || "";
      cap.textContent = s.dataset.cap || "";
      cnt.textContent = String(idx + 1).padStart(2, "0") + " / " + String(activeShots.length).padStart(2, "0");
      if (dl) dl.href = s.dataset.jpg || s.dataset.full;
    };
    allShots.forEach((s) => s.addEventListener("click", () => {
      activeShots = allShots.filter((x) => !x.hidden);
      const pos = Math.max(0, activeShots.indexOf(s));
      emit("lightbox_open", (s.dataset.cat || "shot") + ":" + (s.dataset.cap || "").slice(0, 40));
      show(pos); lb.showModal();
    }));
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
  const shotFilters = $$("[data-shot-filter]");
  if (shotFilters.length && allShots.length) {
    shotFilters.forEach((btn) => btn.addEventListener("click", () => {
      const cat = btn.dataset.shotFilter;
      shotFilters.forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      allShots.forEach((s) => { s.hidden = cat !== "all" && s.dataset.cat !== cat; });
      activeShots = allShots.filter((x) => !x.hidden);
    }));
  }

  /* ------------------------------------------------------------ interactive combat-domain deck (6 domains) */
  const deck = $("[data-domain-deck]");
  if (deck) {
    const DOMAINS = {
      rts: {
        src: "loop_rts_fp.mp4", poster: "loop_rts_fp_poster.jpg", tag: "RTS ↔ FIRST-PERSON",
        kicker: "Instant direct control", title: "Command the front. Then pull the trigger yourself.",
        desc: "Zoom smoothly from NATO APP-6 theater command over 100v100 formations straight into the turret, cockpit, goggles, or periscope of any individual unit — with zero loading screen.",
        pills: ["Tanks & IFVs", "Infantry CQB", "Apaches & Jets", "FPV Drones", "Subs & Ships"],
        hotkey: "[I] TAKEOVER", optics: "NATO / 1ST-PERSON", scale: "1V1 → 100V100",
      },
      downtown: {
        src: "loop_downtown.mp4", poster: "loop_downtown_poster.jpg", tag: "MULTI-STOREY CQB",
        kicker: "Downtown urban warfare", title: "Clear every floor alongside live armor columns.",
        desc: "Fight block-by-block through sunlit high-rise skyscrapers, HESCO bunkers, dragon's teeth, tank traps, and clear armor lanes across dedicated urban theaters.",
        pills: ["Enterable floors", "15 PBR fort props", "Urban canyons", "Glass & ballistics"],
        hotkey: "[Q / E] LEAN", optics: "IRON / HOLO", scale: "3 URBAN MAPS",
      },
      armor: {
        src: "loop_armor.mp4", poster: "loop_armor_poster.jpg", tag: "ARMOR & FLIR",
        kicker: "Storm duels & ballistics", title: "Exact armor plates, ERA blocks & thermal optics.",
        desc: "Switch between Commander, Gunner, and Loader with laser rangefinder, APFSDS/HE rounds, wet PBR rain reflections, active protection (APS), and White-Hot / Black-Hot FLIR.",
        pills: ["APFSDS & HE", "FLIR White/Black", "ERA & Trophy APS", "Wet PBR storms"],
        hotkey: "[T] THERMAL FLIR", optics: "CITV / FLIR", scale: "21 HERO CLASSES",
      },
      air: {
        src: "loop_air.mp4", poster: "loop_air_poster.jpg", tag: "AIR & STEALTH",
        kicker: "Six generations of air power", title: "Real airframes flying through live SAM envelopes.",
        desc: "Pilot F-35s, F-16C Block 70 Vipers, and AH-64E Apaches with aerodynamic banking, 3D volumetric clouds, manual ordnance selection, and defensive countermeasures.",
        pills: ["F-35 / F-16C", "AH-64E Apache", "Volumetric clouds", "SAM counterplay"],
        hotkey: "[F] FLARES", optics: "HUD / TADS", scale: "6 GEN LADDER",
      },
      nuke: {
        src: "loop_nuke.mp4", poster: "loop_nuke_poster.jpg", tag: "TACTICAL NUKE",
        kicker: "Escalation with counterplay", title: "Authorize a strike — and both sides get warned.",
        desc: "Nuclear release isn't a cutscene button. Scatter armor, intercept the delivery bomber, or break the attacker's command link to scrub impact before permanent craters and EMP hit.",
        pills: ["Launch warning", "Bomber intercept", "Link-scrub kill", "Permanent craters"],
        hotkey: "HQ UPLINK", optics: "RADAR / WARN", scale: "STRATEGIC TIER",
      },
      naval: {
        src: "loop_naval.mp4", poster: "loop_naval_poster.jpg", tag: "NAVAL & SUBMARINES",
        kicker: "Contested seas", title: "Carriers, destroyers and subs on the same front.",
        desc: "Launch jets off carrier decks, carve dynamic swells in guided-missile destroyers, and stalk surface fleets from submarine periscope depth while the land war rages ashore.",
        pills: ["Carrier ops", "Periscope torpedoes", "Fleet air defense", "Sea-lane uplink"],
        hotkey: "[P] PERISCOPE", optics: "SONAR / SCOPE", scale: "BLUE WATER",
      },
    };
    const v = $("video", deck), tag = $("[data-domain-tag]", deck), kicker = $("[data-domain-kicker]", deck);
    const title = $("[data-domain-title]", deck), desc = $("[data-domain-desc]", deck), pills = $("[data-domain-pills]", deck);
    const tk = $("[data-d-key]", deck), to = $("[data-d-optics]", deck), ts = $("[data-d-scale]", deck);
    let domainLoaded = false;
    const selectDomain = (key, autoplay) => {
      const d = DOMAINS[key]; if (!d) return;
      $$("[data-domain]", deck).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.domain === key)));
      if (v) {
        v.poster = videoRoot + "assets/video/loops/" + d.poster;
        if (autoplay || domainLoaded) {
          domainLoaded = true;
          v.src = videoRoot + "assets/video/loops/" + d.src;
          if (!reduced && autoplay) v.play().catch(() => {});
          else if (reduced) { v.removeAttribute("autoplay"); v.pause(); }
        }
      }
      if (tag) tag.textContent = d.tag;
      if (kicker) kicker.textContent = d.kicker;
      if (title) title.textContent = d.title;
      if (desc) desc.textContent = d.desc;
      if (pills) pills.innerHTML = d.pills.map((p) => `<span>${p}</span>`).join("");
      if (tk) tk.textContent = d.hotkey;
      if (to) to.textContent = d.optics;
      if (ts) ts.textContent = d.scale;
    };
    $$("[data-domain]", deck).forEach((b) => b.addEventListener("click", () => { emit("domain_click", b.dataset.domain); selectDomain(b.dataset.domain, true); }));
    selectDomain("rts", false);
    if (v && "IntersectionObserver" in window && !reduced) {
      const dio = new IntersectionObserver((ents) => {
        if (ents[0].isIntersecting) { dio.disconnect(); if (!domainLoaded) selectDomain("rts", true); }
      }, { rootMargin: "200px 0px" });
      dio.observe(deck);
    }
  }

  /* ------------------------------------------------------------ interactive battle scale explorer */
  const scaleSim = $("[data-scale-sim]");
  if (scaleSim) {
    const SCALES = {
      "1v1": {
        img: "shot07_thumb.webp", badge: "1v1 DUEL", title: "Micro precision & instant takeover",
        desc: "Tight tactical duels where every tank hull-down angle, APFSDS shot, lean corner, and FPV drone strike swings the entire match.",
        m: [["Commanders", "1 vs 1"], ["Domains", "Land + FPV"], ["Theater", "Compact"], ["Tempo", "Razor-fast"]],
      },
      "10v10": {
        img: "shot01_thumb.webp", badge: "10v10 SKIRMISH", title: "Combined-arms blocks & urban canyons",
        desc: "Coordinate mechanized columns, multi-storey Downtown infantry squads, AH-64E Apaches, and artillery batteries across contesting sectors.",
        m: [["Commanders", "Up to 20"], ["Domains", "Land + Air"], ["Theater", "Urban / Field"], ["Tempo", "Combined arms"]],
      },
      "30v30": {
        img: "shot12_thumb.webp", badge: "30v30 FRONT", title: "Full air-defense nets & carrier wings",
        desc: "Multi-layered SAM envelopes, EW jamming bubbles, fiber-optic strike drones, carrier catapult launches, and deep armored breakthroughs.",
        m: [["Commanders", "Up to 60"], ["Domains", "Land + Air + Sea"], ["Theater", "Operational"], ["Tempo", "Sustained front"]],
      },
      "100v100": {
        img: "shot16_thumb.webp", badge: "100v100 TOTAL WAR", title: "Theater-scale World War 3",
        desc: "Nine Dynamic World Theaters built on deterministic fixed-point Rust + Bevy simulation — zoom out for NATO map command or dive straight into one rifleman.",
        m: [["Commanders", "200 Active"], ["Domains", "All-Domain"], ["Theater", "Full Dynamic"], ["Tempo", "Total war"]],
      },
    };
    const img = $("img", scaleSim), badge = $("[data-scale-badge]", scaleSim), title = $("[data-scale-title]", scaleSim);
    const desc = $("[data-scale-desc]", scaleSim), metrics = $("[data-scale-metrics]", scaleSim);
    const setScale = (key) => {
      const s = SCALES[key]; if (!s) return;
      $$("[data-scale]", scaleSim).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.scale === key)));
      if (img) img.src = videoRoot + "assets/img/shots/" + s.img;
      if (badge) badge.textContent = s.badge;
      if (title) title.textContent = s.title;
      if (desc) desc.textContent = s.desc;
      if (metrics) metrics.innerHTML = s.m.map(([k, v]) => `<div class="scale-metric"><span>${k}</span><b>${v}</b></div>`).join("");
    };
    $$("[data-scale]", scaleSim).forEach((b) => b.addEventListener("click", () => { emit("scale_click", b.dataset.scale); setScale(b.dataset.scale); }));
    setScale("100v100");
  }

  /* ------------------------------------------------------------ interactive 3D armoury subsystem inspector */
  const armouryDeck = $("[data-armoury-deck]");
  if (armouryDeck) {
    const SUBS = {
      turret: {
        img: "shot08_thumb.webp", tag: "FIREPOWER // RWS & TURRETS",
        title: "Stabilized turrets, RWS & missile pods",
        desc: "Equip remote weapon stations, coaxial upgrades, dual-mode ATGM pods, and main gun enhancements across 21 articulated hero vehicle classes.",
        chips: ["RWS Turrets", "ATGM Pods", "SK-CR (Offline, Zero MTX)", "MP-CR (Online Only)"],
      },
      armor: {
        img: "shot07_thumb.webp", tag: "SURVIVABILITY // ERA & APS",
        title: "Composite skirts, ERA blocks & Trophy APS",
        desc: "Layer reactive armor kits, slat cages, and hard-kill active protection systems that intercept incoming ATGMs and shaped-charge warheads physically.",
        chips: ["Reactive ERA", "Trophy APS", "Side Skirts", "Deterministic Hitboxes"],
      },
      optics: {
        img: "shot09_thumb.webp", tag: "SENSORS // CITV & FLIR",
        title: "Thermal CITV sights, laser rangefinders & NVG",
        desc: "Upgrade commander independent thermal viewers, White-Hot / Black-Hot FLIR, and night-vision modules tuned for Dusk, Fog, Rain, and pitch-black Night maps.",
        chips: ["CITV Thermals", "Laser Rangefinder", "FLIR Optics", "Night Vision"],
      },
      ew: {
        img: "shot10_thumb.webp", tag: "SPECTRUM // EW & SATCOM",
        title: "Electronic warfare masts & SATCOM links",
        desc: "Mount mast-elevated radio jammers, anti-drone emitters, and resilient SATCOM uplinks to counter wireless FPV swarms while keeping command links alive.",
        chips: ["EW Jammers", "SATCOM Masts", "Fiber-Optic Immune", "EMCON Ready"],
      },
      skins: {
        img: "shot05_thumb.webp", tag: "APPEARANCE // 768 FINISHES",
        title: "768 deterministic skins & Carbon-Gold armor",
        desc: "Stand out on the poured satin-epoxy hangar turntable with 768 curated finishes, including Carbon-Gold bevel armor with dark untouched tracks and running gear.",
        chips: ["768 Finishes", "Carbon-Gold Bevel", "Clean Running Gear", "Persistent in MP"],
      },
    };
    const img = $("img", armouryDeck), tag = $("[data-armoury-tag]", armouryDeck), title = $("[data-armoury-title]", armouryDeck);
    const desc = $("[data-armoury-desc]", armouryDeck), chips = $("[data-armoury-chips]", armouryDeck);
    const setSub = (key) => {
      const s = SUBS[key]; if (!s) return;
      $$("[data-armoury-tab]", armouryDeck).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.armouryTab === key)));
      if (img) img.src = videoRoot + "assets/img/shots/" + s.img;
      if (tag) tag.textContent = s.tag;
      if (title) title.textContent = s.title;
      if (desc) desc.textContent = s.desc;
      if (chips) chips.innerHTML = s.chips.map((c) => `<span>${c}</span>`).join("");
    };
    $$("[data-armoury-tab]", armouryDeck).forEach((b) => b.addEventListener("click", () => { emit("armoury_click", b.dataset.armouryTab); setSub(b.dataset.armouryTab); }));
    setSub("turret");
  }

  /* ------------------------------------------------------------ interactive 8-nation dossier */
  const nationDeck = $("[data-nation-deck]");
  if (nationDeck) {
    const ROSTER = {
      US: { name: "United States", role: "All-Domain Expeditionary", desc: "Balanced combined-arms powerhouse pairing networked Abrams armor, dominant 5th-gen stealth air wings, AH-64E Apaches, and Ford-class carrier strike groups.", units: ["M1A2 Abrams SEP v3", "M2A4 Bradley", "M109A7 Paladin", "F-35 / F-16C", "AH-64E Apache"], bars: [["Armor", 92], ["Air Power", 98], ["Artillery", 86], ["Naval & Subs", 96], ["Drones & EW", 90]] },
      UK: { name: "United Kingdom", role: "Armored Precision & Sea Deterrent", desc: "Heavy Challenger protection and elite British infantry paired with a maritime-anchored strategic deterrent — the UK's deterrent rides the boats.", units: ["Challenger Series", "British Mechanized", "Naval Strike Wing", "Long-Range Fires"], bars: [["Armor", 84], ["Air Power", 82], ["Artillery", 74], ["Naval & Subs", 88], ["Drones & EW", 78]] },
      CA: { name: "Canada", role: "Coalition Fire-Support Doctrine", desc: "Real doctrinal gaps: Canada fields no MLRS and leans on disciplined mechanized defense, coalition precision fires, and direct-control infantry micro.", units: ["Mechanized Infantry", "MBT Support", "No MLRS (Real Gap)", "Coalition Fires"], bars: [["Armor", 72], ["Air Power", 74], ["Artillery", 52], ["Naval & Subs", 66], ["Drones & EW", 76]] },
      TR: { name: "Turkey", role: "Regional Armor & Drone Doctrine", desc: "Modern Turkish mechanized doctrine built around mobile armor, aggressive tactical aviation, and fast drone-enabled battlefield coordination.", units: ["Turkish Armor", "Regional Air Power", "Tactical Drones", "Mobile Artillery"], bars: [["Armor", 78], ["Air Power", 80], ["Artillery", 82], ["Naval & Subs", 70], ["Drones & EW", 88]] },
      RU: { name: "Russia", role: "Heavy Fires & Deep Air Defense", desc: "Massed tube and rocket artillery, T-90M armor with reactive protection, BMP-3 infantry fire support, and dense multi-layered radar SAM envelopes.", units: ["T-90M Proryv", "BMP-3", "Heavy MLRS / Tubes", "Layered SAM Net"], bars: [["Armor", 88], ["Air Power", 78], ["Artillery", 96], ["Naval & Subs", 80], ["Drones & EW", 90]] },
      CN: { name: "China", role: "Modern Combined-Arms & Naval Missiles", desc: "Fast-modernizing land, stealth air, carrier aviation, and long-range naval missile forces designed to contest both continental fronts and sea lanes.", units: ["Modern MBT Line", "Carrier Wing", "Naval Missiles", "Integrated EW"], bars: [["Armor", 86], ["Air Power", 90], ["Artillery", 88], ["Naval & Subs", 92], ["Drones & EW", 88]] },
      KR: { name: "South Korea", role: "High-Readiness Mechanized Wall", desc: "Built for intense high-tempo frontal combat with high-readiness armor, rapid-response self-propelled artillery, and disciplined combined arms.", units: ["High-Readiness Armor", "Modern SPH Fires", "Mechanized Brigades", "Air Defense"], bars: [["Armor", 86], ["Air Power", 80], ["Artillery", 92], ["Naval & Subs", 72], ["Drones & EW", 80]] },
      KP: { name: "North Korea", role: "Mass Formations & Strategic Arsenal", desc: "Overwhelming artillery volume, massed infantry and armor waves, entrenched defensive depth, and a strategic nuclear arsenal forcing real counterplay.", units: ["Mass Formations", "Tube / Rocket Volume", "Trench Depth", "Strategic Arsenal"], bars: [["Armor", 66], ["Air Power", 54], ["Artillery", 94], ["Naval & Subs", 52], ["Drones & EW", 62]] },
    };
    const wm = $("[data-nation-wm]", nationDeck), role = $("[data-nation-role]", nationDeck);
    const title = $("[data-nation-name]", nationDeck), desc = $("[data-nation-desc]", nationDeck);
    const units = $("[data-nation-units]", nationDeck), bars = $("[data-nation-bars]", nationDeck);
    const setNation = (code) => {
      const n = ROSTER[code]; if (!n) return;
      $$("[data-nation-btn]", nationDeck).forEach((b) => b.setAttribute("aria-selected", String(b.dataset.nationBtn === code)));
      if (wm) wm.textContent = code;
      if (role) role.textContent = n.role;
      if (title) title.textContent = n.name;
      if (desc) desc.textContent = n.desc;
      if (units) units.innerHTML = n.units.map((u) => `<span>${u}</span>`).join("");
      if (bars) bars.innerHTML = n.bars.map(([k, v]) =>
        `<div class="cap-row"><div class="cap-head"><span>${k}</span><b>${v}</b></div><div class="cap-bar"><i style="width:${v}%"></i></div></div>`
      ).join("");
    };
    $$("[data-nation-btn]", nationDeck).forEach((b) => b.addEventListener("click", () => { emit("nation_click", b.dataset.nationBtn); setNation(b.dataset.nationBtn); }));
    setNation("US");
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
    let faqTimer = 0;
    input?.addEventListener("input", () => {
      apply();
      clearTimeout(faqTimer);
      const val = (input.value || "").trim().slice(0, 60);
      if (val.length >= 2) faqTimer = setTimeout(() => emit("faq_search", val), 650);
    });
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

  /* ------------------------------------------------------------ floating spatial glass hero dock (4K art -> live 1080p60) */
  const heroDock = $("[data-hero-dock]");
  const heroVideo = $(".hero-live-video");
  const heroReset = $("[data-hero-reset]");
  if (heroDock && heroVideo) {
    const DOCK_MEDIA = {
      rts: { src: "loops/loop_rts_fp.mp4", poster: "loops/loop_rts_fp_poster.jpg" },
      urban: { src: "loops/loop_downtown.mp4", poster: "loops/loop_downtown_poster.jpg" },
      airnaval: { src: "loops/loop_air_naval.mp4", poster: "loops/loop_air_naval_poster.jpg" },
    };
    const tiles = $$("[data-hero-tile]", heroDock);
    const inds = $$("[data-dock-ind]", heroDock);
    const setActive = (key) => {
      tiles.forEach((t) => t.setAttribute("aria-selected", String(t.dataset.heroTile === key)));
      inds.forEach((i) => i.classList.toggle("on", i.dataset.dockInd === key));
    };
    const switchHero = (key) => {
      const m = DOCK_MEDIA[key]; if (!m) return;
      setActive(key);
      heroVideo.poster = videoRoot + "assets/video/" + m.poster;
      heroVideo.src = videoRoot + "assets/video/" + m.src;
      heroVideo.classList.add("on");
      if (heroReset) heroReset.hidden = false;
      if (!reduced) heroVideo.play().catch(() => {});
      else { heroVideo.removeAttribute("autoplay"); heroVideo.pause(); }
    };
    tiles.forEach((t) => t.addEventListener("click", () => { emit("dock_click", t.dataset.heroTile); switchHero(t.dataset.heroTile); }));
    heroReset?.addEventListener("click", () => {
      heroVideo.pause();
      heroVideo.classList.remove("on");
      if (heroReset) heroReset.hidden = true;
      setActive("rts");
    });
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
