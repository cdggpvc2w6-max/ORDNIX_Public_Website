// Browser test of the built site: serves this folder, drives headless Chrome (or Edge) over the DevTools protocol,
// clicks through every interactive function and saves full-page renders to tools/_out/. Run from anywhere:
//
//     node tools/browser_test.mjs          (Node 22+; exit code 1 on any FAIL or console error)
//
// Reddit hosts are blocked at the network layer, so the consent/pixel test proves the CSP allows the pixel
// without sending anything to Reddit. The browser uses a throwaway profile and renders offscreen.
import { spawn } from "node:child_process";
import { writeFileSync, mkdirSync, existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const SITE = fileURLToPath(new URL("..", import.meta.url));
const OUT = join(SITE, "tools", "_out");
mkdirSync(OUT, { recursive: true });
const CHROME = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"].find((p) => existsSync(p));
if (!CHROME) { console.error("no Chrome or Edge found"); process.exit(2); }
const BASE = "http://127.0.0.1:8765";
const PORT = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const server = spawn(process.platform === "win32" ? "python" : "python3", ["-m", "http.server", "8765", "--bind", "127.0.0.1"], { cwd: SITE, stdio: "ignore" });
for (let i = 0; i < 40; i++) { try { await (await fetch(BASE + "/")).arrayBuffer(); break; } catch { await sleep(250); } }  // read the body: an unread HTTP/1.0 reply trips undici
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio", "--no-first-run",
  "--no-default-browser-check", `--remote-debugging-port=${PORT}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), "ordnix-site-test-"))}`,
  "--window-size=1440,900", "--autoplay-policy=no-user-gesture-required", "about:blank"], { stdio: "ignore" });

let list;
for (let i = 0; i < 60; i++) { try { list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); break; } catch { await sleep(250); } }
const target = list.find((t) => t.type === "page");
const ws = new WebSocket(target.webSocketDebuggerUrl);
let seq = 0; const pending = new Map(); const logs = []; let loaded = false;
ws.onmessage = (m) => {
  const d = JSON.parse(m.data);
  if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); return; }
  if (d.method === "Page.loadEventFired") loaded = true;
  if (d.method === "Runtime.exceptionThrown") logs.push("EXCEPTION " + JSON.stringify(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text));
  if (d.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(d.params.type)) logs.push("CONSOLE." + d.params.type + " " + d.params.args.map((a) => a.value ?? a.description).join(" "));
  if (d.method === "Log.entryAdded" && ["error", "warning"].includes(d.params.entry.level)) logs.push("LOG." + d.params.entry.level + " " + d.params.entry.text + " " + (d.params.entry.url || ""));
};
await new Promise((r) => (ws.onopen = r));
const send = (method, params = {}) => new Promise((res, rej) => {
  const i = ++seq; pending.set(i, (d) => (d.error ? rej(new Error(method + ": " + JSON.stringify(d.error))) : res(d.result)));
  ws.send(JSON.stringify({ id: i, method, params }));
});
await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable"); await send("Network.enable");
await send("Network.setBlockedURLs", { urls: ["*reddit.com*", "*redditstatic.com*"] });

const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error("eval failed: " + expr + " :: " + JSON.stringify(r.exceptionDetails.exception?.description));
  return r.result.value;
};
const viewport = (w, h, mobile = false) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile });
async function go(path, settle = 1800) {
  loaded = false; logs.push("--- " + path);
  await send("Page.navigate", { url: BASE + path });
  for (let i = 0; i < 80 && !loaded; i++) await sleep(100);
  await sleep(settle);
}
async function shot(name, full = false) {
  if (full) {
    await ev(`document.getElementById('boot')?.remove(); document.querySelectorAll('.reveal').forEach(e=>e.classList.add('in')); document.querySelectorAll('img[loading="lazy"]').forEach(i=>i.loading='eager'); Promise.all([...document.images].map(i=>i.complete?1:new Promise(r=>{i.addEventListener('load',r,{once:true});i.addEventListener('error',r,{once:true});setTimeout(r,3000)})))`);
    await sleep(600);
  }
  const params = { format: "jpeg", quality: 72 };
  if (full) {
    const m = await ev(`({w: document.documentElement.clientWidth, h: document.documentElement.scrollHeight})`);
    Object.assign(params, { captureBeyondViewport: true, clip: { x: 0, y: 0, width: m.w, height: m.h, scale: 1 } });
  }
  const r = await send("Page.captureScreenshot", params);
  writeFileSync(`${OUT}/${name}.jpg`, Buffer.from(r.data, "base64"));
}
const results = [];
const check = (name, ok, detail = "") => { results.push(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? "  (" + detail + ")" : ""}`); };

// ---------------------------------------------------------------- desktop
await viewport(1440, 900);
await go("/", 2200);
check("no blocking boot overlay", await ev(`!document.getElementById('boot')`));
check("crisp 3.5K tiled super-res hero loaded", await ev(`(()=>{const i=document.querySelector('.hero-art img');return !!i && i.complete && i.naturalWidth>=3528})()`),
  String(await ev(`document.querySelector('.hero-art img')?.naturalWidth||0`)));
check("architectural spec strip visible", await ev(`!!document.querySelector('.spec-strip') && [...document.querySelectorAll('.spec-cell')].filter(c=>!c.hidden).length===5`));
check("hero shows promotional key art tag and 1-line subhead", await ev(`!!document.querySelector('.hero-art-tag') && document.querySelector('.hero-art-tag').textContent.toLowerCase().includes('promotional') && !!document.querySelector('.hero-sub')`));
check("zero broken images on home page", await ev(`[...document.images].filter(i=>i.complete && i.naturalWidth===0).length===0`),
  JSON.stringify(await ev(`[...document.images].filter(i=>i.complete && i.naturalWidth===0).map(i=>i.getAttribute('src'))`)));
check("floating glass pill navbar with 4 clean links", await ev(`parseFloat(getComputedStyle(document.querySelector('.site-header')).borderTopLeftRadius) >= 40 && document.querySelectorAll('.site-header .menu > li').length === 4`));
check("hero white CTA pill with crimson 75% OFF badge", await ev(`getComputedStyle(document.querySelector('.hero a[data-steam=hero]')).backgroundColor==='rgb(255, 255, 255)' && document.querySelector('[data-sale-badge-float]').textContent.includes('75% OFF')`));
const heroHref = await ev(`document.querySelector('a[data-steam=hero]').href`);
check("hero Steam link carries site UTM", heroHref.includes("utm_source=ordnix_site") && heroHref.includes("utm_content=hero"), heroHref);
check("Steam links open in a new tab", await ev(`[...document.querySelectorAll('a[data-steam]')].every(a=>a.target==='_blank'&&a.rel.includes('noopener'))`));
check("Reddit links visible when configured", await ev(`[...document.querySelectorAll('a[data-link=reddit]')].some(a=>a.offsetParent!==null && a.href.includes('/user/ORDNIX/'))`));
check("Discord links visible when configured", await ev(`[...document.querySelectorAll('a[data-link=discord]')].some(a=>a.offsetParent!==null && a.href.includes('discord.gg/'))`));
check("live sale countdown populated", await ev(`(()=>{const t=document.querySelector('[data-countdown]')?.textContent||'';return /\\d+[dhms]|ENDS SOON/.test(t)})()`), await ev(`document.querySelector('[data-countdown]')?.textContent||''`));
check("consent banner hidden with no pixel id", await ev(`!document.getElementById('consent').classList.contains('show')`));
check("privacy-choices button hidden with no pixel id", await ev(`document.querySelector('[data-privacy-choices]').hidden`));
await shot("d_home_hero");
// floating spatial glass hero dock switching -> live 1080p60 in-engine video + reset
await ev(`document.querySelector('[data-hero-tile="urban"]').click(); 1`); await sleep(1100);
check("hero dock switches to Urban CQB 1080p60 loop", await ev(`document.querySelector('[data-hero-tile="urban"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-dock-ind="urban"]').classList.contains('on') && document.querySelector('.hero-live-video').classList.contains('on') && document.querySelector('.hero-live-video').src.endsWith('loop_downtown.mp4') && !document.querySelector('[data-hero-reset]').hidden`));
await ev(`document.querySelector('[data-hero-tile="airnaval"]').click(); 1`); await sleep(900);
check("hero dock switches to Air & Naval 1080p60 loop", await ev(`document.querySelector('[data-hero-tile="airnaval"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-dock-ind="airnaval"]').classList.contains('on') && document.querySelector('.hero-live-video').src.endsWith('loop_air_naval.mp4')`));
await ev(`document.querySelector('[data-hero-reset]').click(); 1`); await sleep(350);
check("hero reset returns cleanly to 4K key art", await ev(`!document.querySelector('.hero-live-video').classList.contains('on') && document.querySelector('[data-hero-reset]').hidden`));
// dropdown
await ev(`document.querySelector('[aria-controls=dd-support]').click(); 1`); await sleep(300);
check("Support dropdown opens on click", await ev(`document.getElementById('dd-support').classList.contains('open')`));
await shot("d_home_dropdown");
await ev(`document.body.click(); 1`); await sleep(250);
check("dropdown closes on outside click", await ev(`!document.getElementById('dd-support').classList.contains('open')`));
// trailer modal
await ev(`document.querySelector('.hero [data-trailer="1"]').click(); 1`); await sleep(2500);
check("trailer dialog opens", await ev(`document.getElementById('trailer-dialog').open`));
check("trailer 1 loads (metadata)", await ev(`(()=>{const v=document.querySelector('#trailer-dialog video');return v.src.endsWith('ordnix_trailer1_1080p.mp4') && v.readyState>=1 && Math.round(v.duration)===46})()`),
  await ev(`(()=>{const v=document.querySelector('#trailer-dialog video');return v.src.split('/').pop()+' rs='+v.readyState+' dur='+v.duration})()`));
await shot("d_trailer_modal");
await ev(`document.querySelector('#trailer-dialog [data-tab="2"]').click(); 1`); await sleep(2000);
check("trailer tab 2 switches inside the dialog", await ev(`(()=>{const v=document.querySelector('#trailer-dialog video');return v.src.endsWith('ordnix_trailer2_1080p.mp4') && Math.round(v.duration)===39})()`));
await ev(`document.querySelector('#trailer-dialog .close-btn').click(); 1`); await sleep(300);
check("trailer dialog closes and pauses", await ev(`!document.getElementById('trailer-dialog').open && document.querySelector('#trailer-dialog video').paused`));
// lightbox (true 4K UHD 3840x2160)
await ev(`document.querySelector('.gallery .shot').click(); 1`); await sleep(1400);
check("lightbox opens true 4K UHD screenshot", await ev(`document.getElementById('lightbox').open && document.querySelector('#lightbox img').naturalWidth===3840`),
  String(await ev(`document.querySelector('#lightbox img').naturalWidth`)));
await ev(`document.getElementById('lightbox').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true})); 1`); await sleep(500);
check("lightbox arrow key advances", (await ev(`document.querySelector('#lightbox [data-count]').textContent`)) === "02 / 06");
await shot("d_lightbox");
await ev(`document.getElementById('lightbox').close(); 1`);
// interactive domain switcher (6 domains)
await ev(`document.querySelector('[data-domain-deck]').scrollIntoView({block:'center'}); document.querySelector('[data-domain="air"]').click(); 1`); await sleep(800);
check("domain deck switches video and active tab", await ev(`document.querySelector('[data-domain="air"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-domain-deck] video').src.endsWith('loop_air.mp4') && document.querySelector('[data-domain-tag]').textContent==='AIR & STEALTH'`));
await ev(`document.querySelector('[data-domain="nuke"]').click(); 1`); await sleep(600);
check("domain deck switches to nuke loop and telemetry", await ev(`document.querySelector('[data-domain="nuke"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-domain-deck] video').src.endsWith('loop_nuke.mp4') && document.querySelector('[data-d-key]').textContent==='HQ UPLINK'`));
await ev(`document.querySelector('[data-domain="rts"]').click(); 1`); await sleep(400);
// bento audit shot + native 4K check
await ev(`document.getElementById('features').scrollIntoView({block:'start'}); 1`); await sleep(1000);
check("bento cards load crisp 1280px WebP thumbs", await ev(`document.querySelector('.bento-bg')?.naturalWidth===1280`),
  String(await ev(`document.querySelector('.bento-bg')?.naturalWidth||0`)));
await shot("d_home_bento");
// battle scale explorer
await ev(`document.querySelector('[data-scale-sim]').scrollIntoView({block:'center'}); document.querySelector('[data-scale="1v1"]').click(); 1`); await sleep(400);
check("battle scale explorer switches to 1v1", await ev(`document.querySelector('[data-scale="1v1"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-scale-badge]').textContent==='1v1 DUEL'`));
await ev(`document.querySelector('[data-scale="100v100"]').click(); 1`); await sleep(300);
// 3D armoury subsystem inspector
await ev(`document.querySelector('[data-armoury-deck]').scrollIntoView({block:'center'}); document.querySelector('[data-armoury-tab="skins"]').click(); 1`); await sleep(400);
check("armoury inspector switches to finishes tab", await ev(`document.querySelector('[data-armoury-tab="skins"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-armoury-tag]').textContent.includes('768')`));
// 8-nation interactive dossier
await ev(`document.querySelector('[data-nation-deck]').scrollIntoView({block:'center'}); document.querySelector('[data-nation-btn="RU"]').click(); 1`); await sleep(500);
check("nation dossier switches to Russia", await ev(`document.querySelector('[data-nation-btn="RU"]').getAttribute('aria-selected')==='true' && document.querySelector('[data-nation-name]').textContent==='Russia' && document.querySelector('[data-nation-wm]').textContent==='RU'`));
await shot("d_home_nations");
// sticky conversion bar visible mid-page
check("sticky CTA bar appears after scrolling hero", await ev(`document.getElementById('sticky-cta').classList.contains('show')`));
// console
await ev(`document.dispatchEvent(new KeyboardEvent('keydown',{key:'\`',bubbles:true})); 1`); await sleep(300);
check("console opens on backtick", await ev(`document.getElementById('console').open`));
for (const cmd of ["help", "sitrep", "armoury", "ranked", "bogus"]) {
  await ev(`(()=>{const i=document.querySelector('.console-in input'); i.value=${JSON.stringify(cmd)}; i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); return 1})()`);
}
const conText = await ev(`document.querySelector('.console-out').textContent`);
check("console runs commands", conText.includes("COMMANDS") && conText.includes("BUILD 6.6.11") && conText.includes("6,400+") && conText.includes("Unknown command: bogus"));
await shot("d_console");
await ev(`document.getElementById('console').close(); 1`);
await ev(`document.querySelector('.gallery.small').scrollIntoView(); 1`); await sleep(1600);
check("lazy retina 720p thumbnails load", await ev(`[...document.querySelectorAll('.gallery.small .shot img')].every(i=>i.complete && i.naturalWidth===1280)`));
await ev(`document.querySelector('.site-footer').scrollIntoView(); 1`); await sleep(400);
check("footer primary pill text is obsidian on pure white", (await ev(`(()=>{const b=document.querySelector('.site-footer .btn-primary'),s=getComputedStyle(b);return s.color+' / '+s.backgroundColor})()`)) === "rgb(8, 11, 16) / rgb(255, 255, 255)");
await ev(`window.scrollTo(0,0); 1`); await sleep(400);
await shot("d_home_full", true);

await go("/game/"); await shot("d_game_full", true);
await go("/media/"); await sleep(800);
check("inline player loads trailer 1", await ev(`(()=>{const v=document.querySelector('[data-player] video');return v.src.endsWith('ordnix_trailer1_1080p.mp4')})()`));
check("media gallery has 16 shots", (await ev(`document.querySelectorAll('.gallery .shot').length`)) === 16);
await ev(`document.querySelector('[data-shot-filter="naval"]').click(); 1`); await sleep(200);
check("media gallery filters naval shots", await ev(`(()=>{const v=[...document.querySelectorAll('.gallery .shot')].filter(s=>!s.hidden); return v.length===4 && v.every(s=>s.dataset.cat==='naval')})()`));
await ev(`document.querySelector('[data-shot-filter="all"]').click(); 1`); await sleep(200);
check("media gallery resets to all 16 shots", (await ev(`[...document.querySelectorAll('.gallery .shot')].filter(s=>!s.hidden).length`)) === 16);
await shot("d_media_full", true);

await go("/support/");
await ev(`(()=>{const i=document.getElementById('faq-search'); i.value='deck'; i.dispatchEvent(new Event('input')); return 1})()`); await sleep(200);
const vis = await ev(`[...document.querySelectorAll('.faq details')].filter(d=>!d.hidden && d.closest('#faq')).map(d=>d.id)`);
check("FAQ search filters", vis.includes("q-controller") && !vis.includes("q-price"), vis.join(","));
await ev(`(()=>{const i=document.getElementById('faq-search'); i.value=''; i.dispatchEvent(new Event('input')); document.querySelector('[data-cat-filter=ranked]').click(); return 1})()`); await sleep(200);
const vis2 = await ev(`[...document.querySelectorAll('#faq .faq details')].filter(d=>!d.hidden).map(d=>d.dataset.cat)`);
check("FAQ category filter", vis2.length > 0 && vis2.every((c) => c === "ranked"), vis2.length + " ranked");
await ev(`document.querySelector('[data-cat-filter=all]').click(); 1`);
await ev(`document.querySelectorAll('.checker input[data-req]').forEach(b=>{b.checked=true;b.dispatchEvent(new Event('change'))}); 1`); await sleep(200);
check("bold words inside checker help stay inline", await ev(`getComputedStyle(document.querySelector('.check small b')).display === 'inline'`));
check("eligibility checker clears", (await ev(`document.querySelector('.verdict .state').textContent`)) === "RANKED: CLEARED");
await ev(`(()=>{const b=document.querySelector('.checker input[data-req=tpm]'); b.checked=false; b.dispatchEvent(new Event('change')); return 1})()`);
check("eligibility checker names the missing check", (await ev(`document.querySelector('.verdict .detail').textContent`)).includes("TPM"));
await shot("d_support_full", true);
await go("/support/");
check("checker state persisted across reload", (await ev(`document.querySelector('.verdict .state').textContent`)) === "RANKED: 1 CHECK OPEN");
await go("/support/?q=family");
check("?q= prefill filters the FAQ", await ev(`document.getElementById('faq-search').value==='family' && !document.getElementById('q-family-sharing').hidden && document.getElementById('q-price').hidden`));
await go("/support/#q-armoury", 1200);
check("FAQ deep link opens its answer", await ev(`document.getElementById('q-armoury').open`));

await go("/press/"); await shot("d_press_full", true);
await go("/play/?utm_source=reddit&utm_medium=paid_social&utm_campaign=cs_wishlist_2609&utm_content=navy_launch&utm_term=strat");
const playHref = await ev(`document.querySelector('a[data-steam=landing-hero]').href`);
check("landing passes the Reddit ad's UTM to Steam", playHref.includes("utm_source=reddit") && playHref.includes("utm_content=navy_launch") && playHref.includes("utm_term=strat") && !playHref.includes("ordnix_site"), playHref);
check("landing is noindex", await ev(`document.querySelector('meta[name=robots]')?.content==='noindex, follow'`));
await shot("d_play_full", true);
await go("/game/");
check("UTM survives navigation within the session", (await ev(`document.querySelector('a[data-steam=nav]').href`)).includes("utm_campaign=cs_wishlist_2609"));
await go("/legal/"); await shot("d_legal_full", true);
await go("/legal/eula/");
check("legal breadcrumbs clear floating navbar", await ev(`document.querySelector('.crumbs').getBoundingClientRect().top > document.querySelector('.site-header').getBoundingClientRect().bottom + 12`));
await ev(`window.scrollTo(0, document.body.scrollHeight*0.5); 1`); await sleep(500);
check("legal TOC scrollspy marks a section", await ev(`!!document.querySelector('.toc a.on')`));
check("reading progress bar moves", await ev(`parseFloat(document.querySelector('.progress').style.width)>10`));
await ev(`window.scrollTo(0, 0); 1`); await sleep(300);
await shot("d_eula_view");
await go("/404.html"); await shot("d_404");
check("404 uses root-absolute assets", await ev(`getComputedStyle(document.body).backgroundColor==='rgb(8, 11, 16)' && document.querySelector('.brand img').naturalWidth>0`));

// consent + pixel under the CSP (Reddit hosts blocked at the network: nothing leaves this machine)
await send("Page.addScriptToEvaluateOnNewDocument", { source: `Object.defineProperty(window,'ORDNIX_CONFIG',{configurable:true,set(v){v.redditPixelId='a2_cdptest';v.redditUrl='https://www.reddit.com/user/example/';this.__c=v},get(){return this.__c}})` });
await go("/");
check("consent banner shows when a pixel id is set", await ev(`document.getElementById('consent').classList.contains('show')`));
check("Reddit links appear once configured", await ev(`[...document.querySelectorAll('a[data-link=reddit]')].some(a=>a.offsetParent!==null && a.href.includes('/user/example/'))`));
await shot("d_consent");
const before = logs.length;
await ev(`document.querySelector('[data-consent=allow]').click(); 1`); await sleep(1500);
check("Allow loads the pixel queue", await ev(`typeof window.rdt==='function'`));
const cspHits = logs.slice(before).filter((l) => /Content Security Policy|Refused/.test(l));
check("CSP does not block the pixel script", cspHits.length === 0, cspHits.join(" | "));
check("consent remembered", await ev(`localStorage.getItem('ordnix_consent')==='granted'`));
await go("/?ordnix_ignore=1");
check("?ordnix_ignore=1 permanently disables telemetry", await ev(`localStorage.getItem('ordnix_ignore')==='1'`));
await ev(`localStorage.removeItem('ordnix_ignore'); 1`);

// ---------------------------------------------------------------- tablet (768px)
await send("Page.removeScriptToEvaluateOnNewDocument", { identifier: "1" }).catch(() => {});
await viewport(768, 1024, false);
for (const [p, nm] of [["/", "home"], ["/game/", "game"], ["/media/", "media"], ["/press/", "press"], ["/support/", "support"]]) {
  await go(p, 900);
  check(`no horizontal overflow on tablet (${nm})`, await ev(`document.documentElement.scrollWidth<=768`), String(await ev(`document.documentElement.scrollWidth`)));
}

// ---------------------------------------------------------------- phone (390px)
await viewport(390, 844, true);
await go("/", 2200); await ev(`localStorage.clear(); 1`);
await shot("m_home_hero");
await ev(`document.querySelector('.nav-toggle').click(); 1`); await sleep(400);
check("mobile menu opens", await ev(`document.querySelector('.mobile-menu').classList.contains('open')`));
check("mobile menu floats cleanly below pill header", await ev(`(()=>{const r=document.querySelector('.mobile-menu').getBoundingClientRect(); return r.top>=70 && r.height>=700})()`),
  JSON.stringify(await ev(`(()=>{const r=document.querySelector('.mobile-menu').getBoundingClientRect(); return [r.top, r.height]})()`)));
await shot("m_menu");
await ev(`document.querySelector('.nav-toggle').click(); 1`); await sleep(300);
check("no horizontal overflow on phone (home)", await ev(`document.documentElement.scrollWidth<=390`), String(await ev(`document.documentElement.scrollWidth`)));
await shot("m_home_full", true);
await go("/support/#eligibility", 1500); await shot("m_checker");
await go("/support/"); check("no horizontal overflow on phone (support)", await ev(`document.documentElement.scrollWidth<=390`)); await shot("m_support_full", true);
await go("/legal/eula/"); check("no horizontal overflow on phone (eula)", await ev(`document.documentElement.scrollWidth<=390`));
await go("/play/"); check("no horizontal overflow on phone (play)", await ev(`document.documentElement.scrollWidth<=390`)); await shot("m_play_full", true);
await go("/game/"); check("no horizontal overflow on phone (game)", await ev(`document.documentElement.scrollWidth<=390`));
await go("/media/"); check("no horizontal overflow on phone (media)", await ev(`document.documentElement.scrollWidth<=390`));
await go("/press/"); check("no horizontal overflow on phone (press)", await ev(`document.documentElement.scrollWidth<=390`), String(await ev(`document.documentElement.scrollWidth`)));

writeFileSync(`${OUT}/results.txt`, results.join("\n") + "\n\nLOGS:\n" + logs.join("\n") + "\n");
console.log(results.join("\n"));
console.log("\nerrors/warnings logged:", logs.filter((l) => !l.startsWith("---")).length);
console.log(logs.filter((l) => !l.startsWith("---")).slice(0, 30).join("\n"));
ws.close(); chrome.kill(); server.kill();
process.exit(results.some((r) => r.startsWith("FAIL")) || logs.some((l) => !l.startsWith("---")) ? 1 : 0);
