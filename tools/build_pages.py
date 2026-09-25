#!/usr/bin/env python3
"""Generate every HTML page of ordnix.ca from one layout. Re-run after editing any text here:

    python tools/build_pages.py

Every fact on these pages comes from the Steam store copy (store/COPY.md in the game repository), the game's
legal documents (version 4, 2026-09-13) or the game's own UI labels. Nothing here promises a date, a price or a
feature that is not already public.
"""
import base64
import hashlib
import html
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
DOMAIN = "https://ordnix.ca"
STEAM = "https://store.steampowered.com/app/5121840/ORDNIX/"
STEAM_EULA = "https://store.steampowered.com/eula/5121840_eula_0"
COMMUNITY = "https://steamcommunity.com/app/5121840/discussions/"
REDDIT = "https://www.reddit.com/"  # placeholder href; site.js swaps in config.js redditUrl, or hides the link
esc = html.escape

# The one inline script: flags JS-on before first paint, so no-JS visitors never get hidden (.reveal) content.
JS_FLAG = 'document.documentElement.classList.add("js")'
JS_FLAG_HASH = "sha256-" + base64.b64encode(hashlib.sha256(JS_FLAG.encode()).digest()).decode()
# Static host, no headers: the policy rides in a meta tag. Reddit hosts are allowed for the consent-gated pixel only.
CSP = ("default-src 'self'; "
       f"script-src 'self' '{JS_FLAG_HASH}' https://www.redditstatic.com; "
       "connect-src 'self' https://*.reddit.com https://*.redditstatic.com; "
       "img-src 'self' data: https://*.reddit.com https://*.redditstatic.com; "
       "style-src 'self' 'unsafe-inline'; font-src 'self'; media-src 'self'; frame-src 'none'; "
       "object-src 'none'; base-uri 'self'; form-action 'none'")


# ------------------------------------------------------------------ icons (24x24, stroke)
def ico(paths):
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


I = {
    "wish": ico('<path d="M6 3h12v18l-6-4-6 4z"/><path d="M12 7v6M9 10h6"/>'),
    "play": ico('<path d="M8 5l11 7-11 7z" fill="currentColor"/>'),
    "reddit": ico('<path d="M4 12a8 6 0 1 0 16 0a8 6 0 1 0-16 0"/><circle cx="9" cy="12" r="1" fill="currentColor"/><circle cx="15" cy="12" r="1" fill="currentColor"/><path d="M9 15c1.8 1.2 4.2 1.2 6 0M16 5l2 1M12 6l1-3 3 1"/>'),
    "chat": ico('<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>'),
    "dl": ico('<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>'),
    "ext": ico('<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>'),
    "search": ico('<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>'),
    "up": ico('<path d="M12 19V5M6 11l6-6 6 6"/>'),
    "tank": ico('<path d="M3 16h18l-2 3H5z"/><path d="M5 16l1-4h11l2 4"/><path d="M9 12V9h6v3M15 10h6"/>'),
    "drone": ico('<circle cx="5" cy="6" r="2.5"/><circle cx="19" cy="6" r="2.5"/><circle cx="5" cy="18" r="2.5"/><circle cx="19" cy="18" r="2.5"/><path d="M7 8l3 3M17 8l-3 3M7 16l3-3M17 16l-3-3"/><rect x="10" y="10" width="4" height="4"/>'),
    "jet": ico('<path d="M12 2l2 7 7 4v2l-7-2-1 5 3 2v2l-4-1-4 1v-2l3-2-1-5-7 2v-2l7-4z"/>'),
    "ship": ico('<path d="M2 16h20l-3 4H5z"/><path d="M6 16V11h9l3 5M9 11V7h4v4M11 7V4"/>'),
    "trench": ico('<path d="M2 14l4-4 4 4 4-4 4 4 4-4"/><path d="M2 19l4-4 4 4 4-4 4 4 4-4"/>'),
    "replay": ico('<path d="M4 12a8 8 0 1 0 3-6.2"/><path d="M4 4v5h5"/><path d="M11 9l4 3-4 3z"/>'),
    "net": ico('<circle cx="12" cy="5" r="2"/><circle cx="5" cy="18" r="2"/><circle cx="19" cy="18" r="2"/><path d="M12 7v5M12 12l-6 4.5M12 12l6 4.5"/>'),
    "front": ico('<path d="M3 20V4M3 5h13l-2 3 2 3H3"/>'),
    "army": ico('<circle cx="8" cy="7" r="2.5"/><circle cx="16" cy="7" r="2.5"/><path d="M4 20v-4a4 4 0 0 1 8 0v4M12 20v-4a4 4 0 0 1 8 0v4"/>'),
    "ground": ico('<path d="M2 18c4-3 6-3 10 0s6 3 10 0"/><circle cx="8" cy="11" r="2.5"/><path d="M14 8l5 5M19 8l-5 5"/>'),
    "shield": ico('<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>'),
    "trophy": ico('<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3M12 14v4M8 21h8"/>'),
    "users": ico('<circle cx="9" cy="8" r="3"/><path d="M3 20v-1a6 6 0 0 1 12 0v1"/><path d="M16 5a3 3 0 0 1 0 6M21 20v-1a6 6 0 0 0-4-5.6"/>'),
    "bolt": ico('<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>'),
    "gamepad": ico('<path d="M6 8h12a4 4 0 0 1 4 4v1a4 4 0 0 1-7 2.6L14 14h-4l-1 1.6A4 4 0 0 1 2 13v-1a4 4 0 0 1 4-4z"/><path d="M7 11v3M5.5 12.5h3"/><circle cx="16" cy="11.5" r=".8" fill="currentColor"/><circle cx="18" cy="13.5" r=".8" fill="currentColor"/>'),
    "deck": ico('<rect x="2" y="7" width="20" height="10" rx="3"/><rect x="7" y="9" width="10" height="6"/><circle cx="4.5" cy="12" r="1"/><circle cx="19.5" cy="12" r="1"/>'),
    "eye": ico('<path d="M2 12s3.6-6 10-6 10 6 10 6-3.6 6-10 6S2 12 2 12z"/><circle cx="12" cy="12" r="2.6"/>'),
}

# ------------------------------------------------------------------ data
NAV = [
    ("game", "Game", "game/", [
        ("Overview", "game/"), ("Features", "game/#features"), ("Air power & the nuke", "game/#air"),
        ("Naval war", "game/#naval"), ("Nations", "game/#nations"), ("Modes", "game/#modes"),
        ("Ranked", "game/#ranked"), ("Early Access", "game/#early-access")]),
    ("media", "Media", "media/", [
        ("Trailers", "media/#trailers"), ("Screenshots", "media/#screenshots"), ("Press kit", "press/")]),
    ("support", "Support", "support/", [
        ("Support home", "support/"), ("FAQ", "support/#faq"), ("Getting started", "support/#start"),
        ("Multiplayer guide", "support/#multiplayer"), ("Ranked eligibility", "support/#eligibility"),
        ("Troubleshooting", "support/#troubleshooting"), ("System requirements", "support/#requirements"),
        ("Controls & accessibility", "support/#controls"), ("Contact", "support/#contact")]),
    ("press", "Press", "press/", None),
    ("legal", "Legal", "legal/", [
        ("All legal notices", "legal/"), ("EULA", "legal/eula/"), ("Privacy Policy", "legal/privacy/"),
        ("Code of Conduct", "legal/code-of-conduct/"), ("Content Disclaimer", "legal/content-disclaimer/"),
        ("Health and Safety", "legal/health-and-safety/"), ("Third-party & AI disclosure", "legal/third-party/"),
        ("Website privacy", "legal/site-privacy/")]),
]

SHOTS = json.loads((SITE / "assets/js/shots.json").read_text(encoding="utf-8"))
SHOT = {s["id"]: s for s in SHOTS}

NATIONS = [
    ("US", "United States", ""),
    ("UK", "United Kingdom", "The UK's deterrent rides the boats."),
    ("CA", "Canada", "Canada fields no MLRS."),
    ("TR", "Turkey", ""),
    ("RU", "Russia", ""),
    ("CN", "China", ""),
    ("KR", "South Korea", ""),
    ("KP", "North Korea", "North Korea brings mass and the arsenal."),
]

FEATURES = [
    ("front", "Wars, not skirmishes", "1v1 duels on tight 2.7 km fronts. 100v100 wars on 6+ km theaters, with allied AI filling every seat you can't. Zoom from a rifleman's fire step to the whole war; NATO symbology keeps it readable at every altitude."),
    ("tank", "The front is yours", "Select, order, advance. Requisition flows every second and reinforcements arrive as formations through your map-edge gates. Five victory conditions across a 15-map, 4-biome pool."),
    ("army", "An army that is alive", "Riders dismount under fire. Wheels roll, treads march, turrets lay on the targets they are actually shooting. Squads dive prone under suppression and crawl when pinned."),
    ("trench", "Dig in", "Engineers dig real zig-zag trench lines carved into the terrain. Each squad that files in extends the line and mans its own fire step. Garrisons die only the hard way."),
    ("drone", "The drone war is personal", "Fly FPV strike drones onto armor by hand. Jammers cut the wireless birds; fiber-optic ones ride through. Recon UAVs cue the guns and EW receivers hunt emitters."),
    ("jet", "Ordnance, not effects", "Airstrikes are flown by real airframes off a six-generation ladder, through real air defenses that shoot them down, payload and all. Stealth is physics."),
    ("ship", "The naval war", "Destroyers in the swell, submarines at periscope depth, carriers launching and recovering jets, naval drones and amphibious assaults under fire."),
    ("ground", "A battlefield that remembers", "Craters move earth, trenches cut below grade, wrecks burn, tracks accumulate. At the end of a war you can read the whole story off the ground."),
]

MODES = [
    ("front", "Skirmish", "You against AI commanders at any size from a duel to 100v100, with every map, nation, victory condition and weather the game has."),
    ("shield", "Duel Practice", "A ranked map, Conquest, you alone against the machine. It pays field XP, your skirmish record and medals, never ladder points."),
    ("bolt", "Quick Match", "The unranked door: choose your team size and face other commanders, earning XP without risking rating."),
    ("trophy", "Ranked 6v6", "One Conquest ladder, twelve human commanders, seven tiers and eight-week seasons."),
    ("users", "Custom lobbies", "Whoever you invite, by lobby code. AI commanders fight any empty side."),
    ("replay", "Battle Archive", "Every battle records itself. Re-fight any war at up to x1000, from your fog or the enemy's."),
]

TIERS = [("IRON", "< 900", "#8d8f93", 18), ("BRONZE", "900", "#b07b4a", 26), ("SILVER", "1000", "#c3ccd4", 34),
         ("GOLD", "1100", "#e8c25b", 44), ("PLATINUM", "1200", "#7fd6d0", 54), ("DIAMOND", "1350", "#8fb8ff", 66),
         ("WARLORD", "1500", "#e8a33d", 80)]

REQ = [
    ("OS", "Windows 10 64-bit (1909 or later)", "Windows 10/11 64-bit"),
    ("Processor", "Quad-core ~3 GHz (Intel Core i5-4460 / AMD Ryzen 3 1200)", "6-core (AMD Ryzen 5 3600 / Intel Core i5-10400)"),
    ("Memory", "8 GB RAM", "16 GB RAM"),
    ("Graphics", "Vulkan 1.2 or DirectX 12 GPU with 2 GB VRAM (GeForce GTX 960 / Radeon RX 470)", "GeForce GTX 1660 / Radeon RX 5600 XT (6 GB VRAM) or better"),
    ("Network", "Broadband Internet connection", "Broadband Internet connection"),
    ("Storage", "1 GB available space", "1 GB available space"),
    ("Notes", "SSD recommended", "SSD recommended"),
]

AI_TEXT = ("ORDNIX was made with AI coding tools: AI coding assistants wrote the game's program code, its parameter files and its "
           "written text under the developer's direction, and the developer reviewed, tested and decided what shipped. The game "
           "contains no AI-generated media: no machine-learning model generated any image, sound or music; every image is rendered "
           "by the game's own procedural code and every sound is synthesized by the game's own code.")

FAQ = [  # id, category, question, answer (HTML; {root} is filled in per page)
    ("what-is-ordnix", "general", "What is ORDNIX?", "A theater-scale real-time strategy wargame: you command one front of World War 3, from a 1v1 duel on a 2.7 km front to a 100v100 war on a 6+ km theater. It runs on a deterministic simulation where every shell, radio link and soldier is simulated, so what you see is what happened."),
    ("release", "buying", "When does it release?", "No date has been announced. ORDNIX is coming to Steam in Early Access. Wishlisting it on Steam is the easiest way to hear the moment it's out."),
    ("price", "buying", "How much will it cost?", "The price hasn't been announced yet."),
    ("refunds", "buying", "What about refunds?", "Purchases, payment and refunds are handled by Steam under the Steam Refund Policy (EULA section 10)."),
    ("early-access", "buying", "What does Early Access mean here?", "The core is playable: the deterministic simulation, ranked lockstep multiplayer, replays, seasons, eight nations and theater battles up to 100v100. Early Access is where the war grows: more maps, audio and music, campaigns and Steam leaderboards. Your after-action reports shape what gets built next."),
    ("platforms", "technical", "Which platforms is it on?", "Windows PC through Steam (Windows 10 or 11, 64-bit). Controller and touch input are supported, but the game isn't Steam Deck Verified yet."),
    ("single-player", "gameplay", "Can I play alone?", "Yes. <span class='ui'>SKIRMISH</span> puts you against AI commanders at any size from a duel to 100v100, on every map, with every nation, victory condition and weather. <span class='ui'>DUEL PRACTICE</span> is a ranked map, alone against the machine. Campaigns are planned during Early Access."),
    ("nations", "gameplay", "Which nations are in the game?", "Eight: US, UK, Canada, Turkey, Russia, China, South Korea and North Korea, with real rosters and real gaps. Canada fields no MLRS, the UK's deterrent rides the boats, North Korea brings mass and the arsenal. Each nation has 56 unit types across land, sea, air, drones and the strategic tier."),
    ("victory", "gameplay", "How do you win a battle?", "Five victory conditions: Conquest, Destruction, CTF, King of the Hill and Annihilation, across a 15-map, 4-biome pool."),
    ("nukes", "gameplay", "Are there nuclear weapons?", "Tactical nuclear release is in, with real counterplay. Authorize a release and both sides get the launch warning: scatter, intercept the bomber, or break the attacker's command link and scrub it."),
    ("replays", "gameplay", "Are there replays?", "Every battle records itself in the <span class='ui'>BATTLE ARCHIVE</span>. Re-fight any war at up to x1000, from your fog or the enemy's. A replay stores the orders and re-fights the whole battle shell for shell: it is the match, not a recording of it."),
    ("multiplayer-modes", "multiplayer", "How does multiplayer work?", "Quick Match pairs you with other commanders at the team size you choose. The ranked ladder is one 6v6 Conquest queue of twelve human commanders. Custom lobbies are whoever you invite, and AI commanders fight any empty side."),
    ("servers", "multiplayer", "Are there dedicated servers?", "No. One player hosts and the others join through Steam: no middleman and no shutdown date. Everyone runs the same deterministic simulation and only orders cross the wire."),
    ("friends", "multiplayer", "How do I play with a friend?", "The host opens <span class='ui'>MULTIPLAYER</span> and presses <span class='ui'>HOST FOR FRIENDS</span> under <span class='ui'>WAR ROOM HOSTING</span>. The friend, with ORDNIX already running, picks the host in the Steam friends list and chooses <span class='ui'>Join Game</span>. Then create a custom lobby and share its code, or queue a 1v1 Quick Match together. <a href='{root}support/#multiplayer'>Full multiplayer guide</a>."),
    ("disconnect", "multiplayer", "What happens if I disconnect?", "The war never freezes. The moment a seat goes silent, an AI regent at that commander's own rank takes the army and fights on. The seat stays yours for the whole match, and <span class='ui'>RECONNECT</span> hands it straight back."),
    ("family-sharing", "multiplayer", "Can I play online with a Family Shared copy?", "No. Online play checks that each player's own Steam account owns the game. A shared copy is refused with <i>“Steam could not verify this account and game ownership.”</i> Skirmish still works."),
    ("ranked-unlock", "ranked", "When does ranked unlock?", "At 250 lifetime rated XP. The first Quick win of any day pays exactly that. Any account with a prior ranked game is always through."),
    ("ranked-security", "ranked", "Why does ranked ask about Secure Boot and TPM?", "To keep the ladder fair, ranked requires every member's Windows platform security to be on: Secure Boot, TPM, Memory Integrity and Kernel DMA Protection. Quick Match and custom lobbies don't need them. SteamOS/Proton may not report these checks, so ranked may be unavailable there. <a href='{root}support/#eligibility'>Run the eligibility checker</a>."),
    ("ranked-tiers", "ranked", "How do tiers and seasons work?", "Seven tiers on published MMR floors: IRON, BRONZE (900), SILVER (1000), GOLD (1100), PLATINUM (1200), DIAMOND (1350) and WARLORD (1500). Your first ten rated games move at double weight. Seasons run eight weeks; at the roll your rating drifts halfway back toward 1000, while your record, all-time peak and every cosmetic you earned survive."),
    ("fair-play", "ranked", "How is cheating handled?", "Ranked runs on deterministic lockstep. A full simulation-state hash from every client is compared every two seconds; if clients disagree, the match is void and no rating moves. Only orders cross the wire, never positions, health or outcomes, and you can only be matched against an identical build."),
    ("requirements", "technical", "What are the system requirements?", "Minimum: Windows 10 64-bit, a quad-core ~3 GHz CPU, 8 GB RAM and a Vulkan 1.2 or DirectX 12 GPU with 2 GB VRAM (GTX 960 / RX 470). Recommended: 6 cores, 16 GB RAM and a GTX 1660 / RX 5600 XT or better. An SSD is recommended. <a href='{root}support/#requirements'>Full table</a>."),
    ("graphics", "technical", "How are graphics settings chosen?", "A fresh install measures your PC during its first battle and picks the graphics tier from the next battle on, spending any headroom: supersampling on strong hardware, reconstructing up on weaker hardware. A choice you make yourself always wins: <span class='ui'>OPTIONS</span> → <span class='ui'>GRAPHICS QUALITY</span>."),
    ("controller", "technical", "Does it support controllers and Steam Deck?", "Controller and touch input are supported. The game isn't Steam Deck Verified yet, and ranked may be unavailable on SteamOS because its Windows security checks may not be reported there."),
    ("accessibility", "technical", "What accessibility options are there?", "In <span class='ui'>OPTIONS</span>: <span class='ui'>REDUCED FLASH</span> for photosensitivity (on by default), <span class='ui'>UI SCALE</span> for the size of the interface, and <span class='ui'>MASTER VOLUME</span>."),
    ("wont-start", "technical", "The game won't start. What can I check?", "ORDNIX refuses to start while Windows is in Test Mode (test-signing) or a kernel debugger is attached. Also update your graphics driver (Vulkan 1.2 / DirectX 12) and use Steam's <i>Verify integrity of game files</i>. <a href='{root}support/#troubleshooting'>More fixes</a>."),
    ("data", "general", "Does ORDNIX collect my data?", "In the Privacy Policy's own words: the game has no developer server, no account database, no advertising, no analytics and no sale of data; online play sends a small set of game records to the player who hosts your match, and offline play sends nothing anywhere. <a href='{root}legal/privacy/'>Privacy Policy</a>."),
    ("ai", "content", "Was AI used to make ORDNIX?", AI_TEXT + " The same disclosure is on the Steam page."),
    ("footage", "content", "Is the footage real?", "Yes. All footage and screenshots are real in-engine captures from the game."),
    ("age", "content", "Is it suitable for younger players?", "ORDNIX depicts graphic violence and is intended for adults. See the <a href='{root}legal/content-disclaimer/'>Content Disclaimer</a>."),
    ("streaming", "content", "Can I stream it or make videos?", "Yes, including on monetized channels, as long as you don't present your content as endorsed by the developer, don't sell the game's assets on their own, and don't use it to promote cheating or harass others (EULA section 8)."),
    ("photosensitivity", "content", "Is there a photosensitivity option?", "Yes. <span class='ui'>REDUCED FLASH</span> is ON by default in <span class='ui'>OPTIONS</span>. Please read the <a href='{root}legal/health-and-safety/'>Health and Safety Warning</a> before playing."),
    ("contact", "general", "How do I report a bug or get help?", "Post in the ORDNIX <a data-link='steam-community' href='" + COMMUNITY + "'>Steam Community discussions</a>, the support channel named in the game's EULA. Security researchers: see <a href='{root}.well-known/security.txt'>security.txt</a>."),
]
FAQ_CATS = [("all", "All"), ("general", "General"), ("buying", "Buying"), ("gameplay", "Gameplay"), ("multiplayer", "Multiplayer"),
            ("ranked", "Ranked"), ("technical", "Technical"), ("content", "Content")]


# ------------------------------------------------------------------ layout
def head(title, desc, path, root, noindex=False, extra=""):
    url = DOMAIN + "/" + (path + "/" if path and not path.endswith((".html", "/")) else path)
    t = esc(title)
    canon = "" if path.endswith(".html") else f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<script>{JS_FLAG}</script>
<title>{t}</title>
<meta name="description" content="{esc(desc)}">
{canon}{'<meta name="robots" content="noindex, follow">' + chr(10) if noindex else ''}<meta name="theme-color" content="#05080a">
<meta property="og:type" content="website">
<meta property="og:site_name" content="ORDNIX">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{DOMAIN}/assets/img/og_card.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{DOMAIN}/assets/img/og_card.jpg">
<link rel="icon" href="{root}favicon.png" type="image/png">
<link rel="apple-touch-icon" href="{root}assets/img/brand/icon_180.png">
<link rel="manifest" href="{root}site.webmanifest">
<link rel="preload" href="{root}assets/fonts/chakra-petch-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/chakra-petch-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/css/site.css">
{extra}</head>"""


def header(root, active):
    items, mobile = [], []
    for key, label, href, sub in NAV:
        cls = ' class="active"' if key == active else ""
        if sub:
            links = "".join(f'<li><a href="{root}{h}">{esc(n)}</a></li>' for n, h in sub)
            items.append(f'<li{cls}><button class="dd-toggle" type="button" aria-expanded="false" aria-controls="dd-{key}">'
                         f'{label} <i class="caret" aria-hidden="true"></i></button><ul class="dropdown" id="dd-{key}">'
                         f'<li class="dd-label" aria-hidden="true">{label}</li>{links}</ul></li>')
        else:
            items.append(f'<li{cls}><a href="{root}{href}">{label}</a></li>')
        mobile.append(f"<h4>{label}</h4>" + "".join(f'<a href="{root}{h}">{esc(n)}</a>' for n, h in (sub or [(f"{label} kit", href)])))
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap nav">
    <a class="brand" href="{root or './'}" aria-label="ORDNIX home"><img src="{root}assets/img/brand/ordnix_lockup_700.webp" alt="ORDNIX" width="78" height="30"><span class="ver">EARLY ACCESS · COMING SOON</span></a>
    <nav aria-label="Main" style="margin-left:auto"><ul class="menu" role="list">{''.join(items)}</ul></nav>
    <div class="nav-actions">
      <a class="icon-link" data-link="reddit" href="{REDDIT}" hidden aria-label="ORDNIX on Reddit" title="Reddit">{I['reddit']}</a>
      <a class="icon-link" data-link="steam-community" href="{COMMUNITY}" aria-label="Steam Community discussions" title="Steam discussions">{I['chat']}</a>
      <button class="cmd-btn" type="button" aria-label="Open the command console" title="Command console ( ` )">CMD</button>
      <a class="btn btn-primary btn-sm" data-steam="nav" href="{STEAM}">{I['wish']}<span>Wishlist</span></a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Menu"><span></span><span></span><span></span></button>
    </div>
  </div>
</header>
<nav class="mobile-menu" id="mobile-menu" aria-label="Site">{''.join(mobile)}
    <h4>Community</h4><a data-link="reddit" href="{REDDIT}" hidden>Reddit</a><a data-link="steam-community" href="{COMMUNITY}">Steam discussions</a>
    <a class="btn btn-primary" data-steam="mobile-menu" href="{STEAM}">{I['wish']}<span>Wishlist on Steam</span></a>
</nav>"""


def footer(root):
    def col(title, links):
        lis = "".join(f'<li{" hidden" if "reddit" in a else ""}><a href="{h if h.startswith(("http", "#")) else root + h}"{a}>{esc(n)}</a></li>'
                      for n, h, a in links)
        return f"<div><h4>{title}</h4><ul>{lis}</ul></div>"
    return f"""<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div class="foot-brand"><img src="{root}assets/img/brand/ordnix_lockup_700.webp" alt="ORDNIX" width="89" height="34" loading="lazy">
        <p>Command one front of World War 3. A theater-scale RTS wargame, coming to Steam in Early Access.</p>
        <div class="cta-row"><a class="btn btn-primary btn-sm" data-steam="footer" href="{STEAM}">{I['wish']}<span>Wishlist on Steam</span></a></div></div>
      {col("Game", [("Overview", "game/", ""), ("Features", "game/#features", ""), ("Nations", "game/#nations", ""), ("Modes", "game/#modes", ""), ("Ranked", "game/#ranked", ""), ("Early Access", "game/#early-access", "")])}
      {col("Media & community", [("Trailers", "media/#trailers", ""), ("Screenshots", "media/#screenshots", ""), ("Press kit", "press/", ""), ("Reddit", REDDIT, ' data-link="reddit"'), ("Steam discussions", COMMUNITY, ' data-link="steam-community"')])}
      {col("Support", [("FAQ", "support/#faq", ""), ("Getting started", "support/#start", ""), ("Multiplayer guide", "support/#multiplayer", ""), ("Ranked eligibility", "support/#eligibility", ""), ("Troubleshooting", "support/#troubleshooting", ""), ("System requirements", "support/#requirements", ""), ("Contact", "support/#contact", "")])}
      {col("Legal", [("EULA", "legal/eula/", ""), ("Privacy Policy", "legal/privacy/", ""), ("Code of Conduct", "legal/code-of-conduct/", ""), ("Content Disclaimer", "legal/content-disclaimer/", ""), ("Health and Safety", "legal/health-and-safety/", ""), ("Third-party & AI disclosure", "legal/third-party/", ""), ("Website privacy", "legal/site-privacy/", "")])}
    </div>
    <div class="foot-bottom">
      <span>© <span data-year>2026</span> Selman Demiray. ORDNIX is in development; details may change. All footage and screenshots are real in-engine captures.</span>
      <span class="links"><button type="button" data-privacy-choices>Privacy choices</button><span>Steam is a trademark of Valve Corporation.</span><span>Press <b>`</b> for the console</span></span>
    </div>
  </div>
</footer>"""


def overlays(root, trailer=True, lightbox=False):
    out = [f"""<div class="consent" id="consent" role="dialog" aria-live="polite" aria-label="Measurement choice">
  <h4>Measurement</h4>
  <p>May we use the Reddit Pixel to measure which Reddit ads bring visitors here? Nothing else tracks you on this site. <a href="{root}legal/site-privacy/">Details</a></p>
  <div class="cta-row"><button class="btn btn-primary btn-sm" type="button" data-consent="allow">Allow</button><button class="btn btn-sm" type="button" data-consent="deny">No thanks</button></div>
</div>
<button class="to-top" type="button" aria-label="Back to top">{I['up']}</button>
<dialog class="console" id="console" aria-label="Command console"><div class="console-inner">
  <div class="console-top"><span>ORDNIX // COMMAND NETWORK</span><button class="close-btn" type="button" aria-label="Close" style="position:static;width:32px;height:32px">×</button></div>
  <div class="console-out" role="log" aria-live="polite"></div>
  <div class="console-in"><span>&gt;</span><input type="text" aria-label="Command" autocomplete="off" spellcheck="false" placeholder="type help"></div>
</div></dialog>"""]
    if trailer:
        out.append("""<dialog class="modal-video" id="trailer-dialog" aria-label="Trailer"><button class="close-btn" type="button" aria-label="Close">×</button>
  <div class="player"><div class="tabs" style="padding:12px 64px 0 12px" role="tablist"><button class="tab" type="button" role="tab" data-tab="1">Trailer 01 · The front</button><button class="tab" type="button" role="tab" data-tab="2">Trailer 02 · The fleet</button></div>
  <video controls playsinline preload="none"></video><div class="player-meta"><span data-meta></span><span>Sound on</span></div></div></dialog>""")
    if lightbox:
        out.append("""<dialog class="lb" id="lightbox" aria-label="Screenshot viewer"><div class="lb-inner"><button class="close-btn" type="button" aria-label="Close">×</button>
  <div class="lb-img"><img alt=""></div><div class="lb-bar"><span data-cap></span><span><span data-count></span> · <a data-dl href="#" download>Download</a></span></div>
  <button class="lb-btn lb-prev" type="button" aria-label="Previous">‹</button><button class="lb-btn lb-next" type="button" aria-label="Next">›</button></div></dialog>""")
    return "\n".join(out)


def page(path, title, desc, active, body, depth, noindex=False, trailer=True, lightbox=False, extra_head="", body_class=""):
    root = "../" * depth
    doc = (head(title, desc, path, root, noindex, extra_head) +
           f'\n<body class="{body_class}" data-page="{active}" data-root="{root}">\n' +
           header(root, active) + f'\n<main id="main">\n{body}\n</main>\n' + footer(root) + "\n" +
           overlays(root, trailer, lightbox) +
           f'\n<script src="{root}assets/js/config.js"></script>\n<script src="{root}assets/js/site.js" defer></script>\n</body>\n</html>\n')
    doc = doc.replace("{root}", root)
    assert "{" + "root}" not in doc
    out = SITE / path if path.endswith(".html") else SITE / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out


# ------------------------------------------------------------------ building blocks
def bg(img, grad="linear-gradient(180deg,rgba(5,8,10,.55),rgba(5,8,10,.92))"):
    # inline so the relative url() resolves against the page, never against the stylesheet
    return f"background-image:{grad},url('{{root}}{img}')"


def shot_btn(sid, num=True):
    s = SHOT[sid]
    return (f'<button class="shot" type="button" data-full="{{root}}assets/img/shots/{sid}.webp" data-jpg="{{root}}assets/img/shots/{sid}.jpg" '
            f'data-cap="{esc(s["caption"])}" aria-label="View screenshot: {esc(s["caption"])}"><img src="{{root}}assets/img/shots/{sid}_thumb.webp" '
            f'alt="" width="640" height="360" loading="lazy">' + (f'<span class="num">{sid[-2:]}</span>' if num else "") + "</button>")


def frame(sid, tag=""):
    s = SHOT[sid]
    return (f'<figure class="frame reveal" style="margin:0"><picture><source srcset="{{root}}assets/img/shots/{sid}.webp" type="image/webp">'
            f'<img src="{{root}}assets/img/shots/{sid}.jpg" alt="{esc(s["caption"])}" width="1920" height="1080" loading="lazy"></picture>'
            + (f'<span class="hud-tag">{tag}</span>' if tag else "") + f'<figcaption class="cap">{esc(s["caption"])}</figcaption></figure>')


def trailer_card(n, tag, cap):
    return (f'<button class="frame reveal" type="button" data-trailer="{n}" aria-label="Play trailer {n}"><img src="{{root}}assets/video/ordnix_trailer{n}_poster.jpg" '
            f'alt="" width="1280" height="720" loading="lazy"><span class="hud-tag">{tag}</span><span class="play-badge" aria-hidden="true">{I["play"]}</span>'
            f'<span class="cap">{cap}</span></button>')


def section_head(kicker, title, lead="", center=False):
    return (f'<div class="section-head{" center" if center else ""} reveal"><span class="kicker">{kicker}</span><h2>{title}</h2>'
            + (f'<p class="lead">{lead}</p>' if lead else "") + "</div>")


def faq_items(ids=None):
    by_id = {f[0]: f for f in FAQ}
    chosen = [by_id[i] for i in ids] if ids else FAQ
    # "q-" keeps FAQ anchors clear of the section ids on the same page (#requirements, #contact, ...)
    return "".join(f'<details id="q-{fid}" data-cat="{cat}"><summary><span class="cat">{cat}</span>{esc(q)}</summary>'
                   f'<div class="ans"><p>{a}</p></div></details>' for fid, cat, q, a in chosen)


def req_table():
    rows = "".join(f"<tr><th scope='row'>{k}</th><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for k, a, b in REQ)
    return (f'<div style="overflow-x:auto"><table class="spec"><thead><tr><th scope="col"><span class="visually-hidden">Component</span></th>'
            f'<th scope="col">Minimum</th><th scope="col">Recommended</th></tr></thead><tbody>{rows}</tbody></table></div>')


def ticker():
    items = ["8 nations", "56 unit types per nation", "15 maps · 4 biomes", "5 victory conditions", "1v1 duels to 100v100 wars",
             "Ranked 6v6 · 7 tiers · 8-week seasons", "Every shell simulated", "Replays re-fight the battle",
             "No dedicated servers: one of you hosts", "All footage is real in-engine gameplay"]
    row = "".join(f"<span>{esc(t)}</span>" for t in items)
    return f'<div class="ticker" aria-hidden="true"><div class="ticker-track">{row}{row}</div></div>'


def cta_band(title="The front won't hold itself.", lead="ORDNIX is coming to Steam in Early Access. Wishlist it to hear the moment it's out.", tag="cta"):
    return f"""<section class="cta-band" style="{bg('assets/img/hero_panorama.jpg')}"><div class="wrap reveal">
  <span class="kicker">Steam Early Access · Coming soon</span><h2>{title}</h2><p class="lead">{lead}</p>
  <div class="cta-row"><a class="btn btn-primary btn-lg" data-steam="{tag}" href="{STEAM}">{I['wish']}<span>Wishlist on Steam</span></a>
  <a class="btn btn-lg" data-link="reddit" href="{REDDIT}" hidden>{I['reddit']}<span>Follow on Reddit</span></a></div></div></section>"""


def page_hero(crumb, kicker, title, lead, img):
    grad = "linear-gradient(90deg,rgba(5,8,10,.94) 0%,rgba(5,8,10,.62) 55%,rgba(5,8,10,.35) 100%),linear-gradient(180deg,rgba(5,8,10,.1) 55%,#05080a 100%)"
    return f"""<section class="page-hero" style="{bg(img, grad)}"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{{root}}">ORDNIX</a><span aria-hidden="true">/</span><span>{crumb}</span></nav>
  <span class="kicker">{kicker}</span><h1>{title}</h1><p class="lead">{lead}</p></div></section>"""


def features_grid():
    return "".join(f'<article class="panel hover reveal"><span class="feature-num">0{i}</span><div class="icon">{I[ic]}</div>'
                   f'<h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for i, (ic, t, d) in enumerate(FEATURES, 1))


def nations_grid():
    return "".join(f'<div class="panel nation reveal"><div class="code">{c}</div><div class="name">{n}</div>' + (f'<p>{esc(d)}</p>' if d else "") + "</div>"
                   for c, n, d in NATIONS)


def modes_grid():
    return "".join(f'<article class="panel hover reveal"><div class="icon">{I[ic]}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></article>'
                   for ic, t, d in MODES)


def tiers_row():
    bars = "".join(f'<div class="tier reveal" role="listitem"><div class="bar" style="--h:{h}px;--c:{c}"></div><b style="color:{c}">{n}</b><span>{m}</span></div>'
                   for n, m, c, h in TIERS)
    return f'<div class="tiers" role="list" aria-label="Ranked tiers">{bars}</div>'


T1_CAP = "Armor in the dawn storm, an F-35 run, the Abrams duel, an FPV strike, a torpedo attack"
T2_CAP = "The carrier group at dawn, a catapult launch, the submarine, a fleet battle, the arrested landing"


# ------------------------------------------------------------------ pages
def home():
    strip = "".join(shot_btn(s) for s in ("shot01", "shot03", "shot06", "shot09", "shot12", "shot02"))
    ld = json.dumps({"@context": "https://schema.org", "@type": "VideoGame", "name": "ORDNIX", "url": DOMAIN + "/",
                     "description": "Command one front of World War 3: a theater-scale real-time strategy wargame on a deterministic simulation.",
                     "genre": ["Real-time strategy", "Wargame"], "gamePlatform": "PC", "operatingSystem": "Windows",
                     "applicationCategory": "Game", "image": DOMAIN + "/assets/img/og_card.jpg",
                     "author": {"@type": "Person", "name": "Selman Demiray"}, "publisher": {"@type": "Person", "name": "Selman Demiray"},
                     "sameAs": [STEAM]})
    body = f"""<div class="boot" id="boot" aria-hidden="true"><div class="boot-inner"><img src="{{root}}assets/img/brand/ordnix_lockup_700.webp" alt="" width="312" height="120">
  <div data-bootline>&gt; COMMAND NETWORK ............ LINK ESTABLISHED</div><div data-bootline>&gt; THEATER ...................... ONE FRONT OF WORLD WAR 3</div>
  <div data-bootline>&gt; SIMULATION ................... DETERMINISTIC LOCKSTEP</div><div data-bootline>&gt; STATUS ....................... EARLY ACCESS · COMING SOON</div>
  <div class="boot-bar"><i></i></div><div class="boot-skip">CLICK OR PRESS ANY KEY TO SKIP</div></div></div>
<section class="hero" aria-label="ORDNIX">
  <div class="hero-media"><video autoplay muted loop playsinline preload="auto" poster="{{root}}assets/video/hero_poster.jpg" aria-hidden="true"><source src="{{root}}assets/video/hero_loop_720p.mp4" type="video/mp4"></video></div>
  <canvas class="hero-canvas" aria-hidden="true"></canvas>
  <span class="hero-corner tl" aria-hidden="true"></span><span class="hero-corner br" aria-hidden="true"></span>
  <div class="hero-hud" aria-hidden="true">
    <div class="row"><span class="dot"></span><b>Link</b> Command network online</div>
    <div class="row">Zulu <b data-clock>00:00:00Z</b></div>
    <div class="row">Sim <b>Deterministic lockstep</b></div>
    <div class="row">Front <b>1v1 → 100v100</b></div>
    <div class="row">Order of battle <b>8 nations · 56 types</b></div>
  </div>
  <div class="wrap hero-content">
    <span class="kicker">Theater command // World War 3</span>
    <h1><img class="hero-logo" src="{{root}}assets/img/brand/ordnix_lockup_1400.webp" alt="ORDNIX" width="620" height="237"></h1>
    <p class="tagline">Command one front of <em>World War 3.</em></p>
    <p class="lead">Armor columns, FPV drone strikes, trench lines, six generations of air power, fleets and submarines, and a nuclear option with real counterplay. Every shell is simulated. What you see is what happened.</p>
    <div class="cta-row"><a class="btn btn-primary btn-lg" data-steam="hero" href="{STEAM}">{I['wish']}<span>Wishlist on Steam</span></a>
      <button class="btn btn-lg" type="button" data-trailer="1">{I['play']}<span>Watch the trailer</span></button>
      <span class="chip"><span class="dot amber"></span>Steam Early Access · Coming soon</span></div>
  </div>
  <div class="scroll-cue" aria-hidden="true">SCROLL<i></i></div>
</section>
{ticker()}
<section class="section"><div class="wrap">
  <div class="split">
    <div class="reveal"><span class="kicker">The war is yours to run</span><h2>One front. Your call.</h2>
      <p class="lead">Your requisition, your doctrine, your call when it goes nuclear. ORDNIX is a theater-scale RTS wargame on a deterministic battle simulation: every shell, every radio link and every soldier is simulated, and nothing on your screen is a special effect playing over dice rolls.</p>
      <ul class="bullets"><li><b>On your own tonight?</b> Skirmish against AI commanders from a duel to 100v100, on every map.</li><li><b>With others?</b> Quick Match, a 6v6 ranked ladder and custom lobbies with friends.</li><li><b>Every battle records itself.</b> Re-fight any war from the archive, from either side's fog.</li></ul>
      <div class="cta-row"><a class="btn" href="{{root}}game/">Explore the game</a></div></div>
    {frame("shot01", "Command view")}
  </div>
  <div class="stats reveal" style="margin-top:56px"><div class="stat"><b>8</b><span>Nations</span></div><div class="stat"><b>56</b><span>Unit types per nation</span></div><div class="stat"><b>100v100</b><span>Largest battles</span></div><div class="stat"><b>15</b><span>Maps · 4 biomes</span></div></div>
</div></section>
<div class="divider"></div>
<section class="section" id="features"><div class="wrap">
  {section_head("Capabilities", "Every arm of a modern war", "Land, air, sea, drones and the strategic tier, fought on one front at once.")}
  <div class="grid g4">{features_grid()}</div>
</div></section>
<section class="section tight" id="media"><div class="wrap">
  {section_head("Intel // Media", "See it for yourself", "Every frame below is real in-engine gameplay.")}
  <div class="grid g2">{trailer_card(1, "Trailer 01 · The front · 1:04", T1_CAP)}{trailer_card(2, "Trailer 02 · The fleet · 0:53", T2_CAP)}</div>
  <div class="gallery small" style="margin-top:14px">{strip}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn" href="{{root}}media/">All media</a><a class="btn" href="{{root}}press/">Press kit</a></div>
</div></section>
<section class="section" id="nations"><div class="wrap">
  {section_head("Order of battle", "Eight nations, real doctrine", "Real rosters with real gaps: 56 unit types per nation across land, sea, air, drones and the strategic tier.")}
  <div class="nations">{nations_grid()}</div>
</div></section>
<section class="section tight" id="modes"><div class="wrap">
  {section_head("Operations", "Ways to fight")}
  <div class="grid g3">{modes_grid()}</div>
</div></section>
<section class="section" id="ranked"><div class="wrap">
  <div class="split"><div class="reveal"><span class="kicker">The ladder</span><h2>Ranked: one ladder, six a side</h2>
    <p class="lead">RANKED is a single 6v6 Conquest queue: twelve human commanders, each running their own requisition, army and sector of the front.</p>
    <ul class="bullets"><li><b>Arbitrated.</b> A full simulation-state hash is compared every two seconds; if clients disagree, the match is void and no rating moves.</li><li><b>Nobody waits on an empty chair.</b> A dropped seat goes to an AI regent at that commander's rank, and RECONNECT hands it back.</li><li><b>Seasons that respect you.</b> Eight weeks; your peak and every cosmetic survive the roll.</li></ul>
    <div class="cta-row"><a class="btn" href="{{root}}game/#ranked">The climb, explained</a><a class="btn" href="{{root}}support/#eligibility">Check eligibility</a></div></div>
    {frame("shot14", "Ranked 6v6")}</div>
  <div style="margin-top:44px">{tiers_row()}</div>
  <p class="mono tiers-note">SEVEN TIERS ON PUBLISHED MMR FLOORS · EIGHT-WEEK SEASONS</p>
</div></section>
<section class="section tight"><div class="wrap">
  <div class="grid g3">
    <article class="panel reveal"><div class="icon">{I['net']}</div><h3>Your machine is the server</h3><p>No dedicated servers, no middleman, no shutdown date. One player hosts the matchmaker, relay, referee and ladder, and friends join through Steam.</p></article>
    <article class="panel reveal"><div class="icon">{I['shield']}</div><h3>Deterministic lockstep</h3><p>Only orders cross the wire: never positions, never health, never outcomes. You can only be matched against an identical build.</p></article>
    <article class="panel reveal"><div class="icon">{I['replay']}</div><h3>A replay is the match</h3><p>Replays store the orders and re-fight the whole battle shell for shell, at up to x1000, from your fog or the enemy's.</p></article>
  </div>
</div></section>
<section class="section" id="early-access"><div class="wrap">
  <div class="split flip">{frame("shot11", "Early Access")}
    <div class="reveal"><span class="kicker">Early Access, stated plainly</span><h2>Playable core. A growing war.</h2>
      <p class="lead">The core is proven and playable: the deterministic simulation, ranked lockstep multiplayer, replays, seasons, eight nations and theater battles to 100v100.</p>
      <ul class="bullets"><li><b>Coming during Early Access:</b> more maps, audio and music, campaigns and Steam leaderboards.</li><li><b>Your after-action reports</b> shape what gets built next.</li></ul>
      <div class="cta-row"><a class="btn btn-primary" data-steam="early-access" href="{STEAM}">{I['wish']}<span>Wishlist on Steam</span></a></div></div></div>
</div></section>
<section class="section tight" id="requirements"><div class="wrap">
  {section_head("Hardware", "System requirements")}
  <div class="panel reveal" style="padding:10px 16px">{req_table()}</div>
</div></section>
<section class="section tight" id="faq"><div class="wrap">
  {section_head("Field manual", "Questions, answered")}
  <div class="faq reveal">{faq_items(["what-is-ordnix", "release", "single-player", "multiplayer-modes", "ai", "platforms"])}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn" href="{{root}}support/#faq">All answers</a><a class="btn" href="{{root}}support/">Support</a></div>
</div></section>
{cta_band()}"""
    return page("", "ORDNIX: command one front of World War 3", "A theater-scale RTS wargame: armor, FPV drones, trench warfare, six generations of air power, fleets and submarines, and nukes with counterplay, on a deterministic simulation. Coming to Steam in Early Access.",
                "home", body, 0, lightbox=True, extra_head=f'<script type="application/ld+json">{ld}</script>\n')


def game():
    body = f"""{page_hero("Game", "The game", "One front of World War 3", "A theater-scale RTS wargame on a deterministic battle simulation. Every shell, every radio link and every soldier is simulated.", "assets/img/shots/shot08.jpg")}
<section class="section" id="overview"><div class="wrap"><div class="split">
  <div class="reveal"><span class="kicker">Overview</span><h2>The war is yours to run</h2>
    <p class="lead">Your requisition, your doctrine, your call when it goes nuclear. Nothing on your screen is a special effect playing over dice rolls.</p>
    <p class="prose"><b>On your own tonight?</b> Most of ORDNIX needs nobody else online. SKIRMISH fights you against AI commanders at any size from a duel to 100v100, with every map, nation, victory condition and weather the game has. DUEL PRACTICE puts you alone against the machine on a ranked map. <b>The multiplayer is human against human:</b> Quick Match pairs you with other commanders, the ranked ladder fields twelve of them, and a custom lobby is whoever you invite.</p></div>
  {frame("shot09", "Armor")}</div></div></section>
<section class="section tight" id="features"><div class="wrap">{section_head("Capabilities", "Every arm of a modern war")}<div class="grid g4">{features_grid()}</div></div></section>
<section class="section" id="air"><div class="wrap"><div class="split flip">{frame("shot02", "Strategic tier")}
  <div class="reveal"><span class="kicker">Ordnance, not effects</span><h2>The nuke has counterplay</h2>
    <p class="lead">Airstrikes are flown by real airframes off a six-generation ladder, through real air defenses that shoot them down, payload and all. Stealth is physics.</p>
    <ul class="bullets"><li><b>Authorize a tactical nuclear release</b> and both sides get the launch warning.</li><li><b>Scatter, intercept the bomber,</b> or break the attacker's command link and scrub it.</li><li><b>Everything here has counterplay.</b></li></ul></div></div></div></section>
<section class="section" id="naval"><div class="wrap">
  {section_head("The naval war", "Fleets, submarines and carriers", "Destroyers in the swell, submarines at periscope depth, carriers launching and recovering jets, naval drones on the whitecaps and amphibious assaults under fire.")}
  <div class="grid g3">{frame("shot03", "Fleet action")}{frame("shot06", "Periscope depth")}{frame("shot13", "Recovery")}</div>
</div></section>
<section class="section" id="nations"><div class="wrap">{section_head("Order of battle", "Eight nations, real doctrine", "Real rosters with real gaps. 56 unit types per nation across land, sea, air, drones and the strategic tier.")}<div class="nations">{nations_grid()}</div></div></section>
<section class="section tight" id="modes"><div class="wrap">{section_head("Operations", "Ways to fight")}<div class="grid g3">{modes_grid()}</div></div></section>
<section class="section" id="ranked"><div class="wrap">
  {section_head("Ranked", "The climb, explained", "The service that runs the ladder is the sole authority on where you stand: your client never scores itself. That service is whichever machine is hosting, which by default is your own.")}
  <div style="margin-bottom:28px">{tiers_row()}</div>
  <div class="grid g2">
    <article class="panel reveal"><h3>One ladder, six a side</h3><p>A single 6v6 Conquest queue of twelve human commanders. Queue alone and the matchmaker seats you, or bring a party of up to six. The pool is ten curated land theaters across all four biomes. Ranked also runs one rule the casual game does not: civilian dead cost you victory points.</p></article>
    <article class="panel reveal"><h3>No AI fills a ranked seat at the start</h3><p>Twelve humans take the field or the match does not launch. AI only ever stands in for a commander who has gone, and it stands in at their own rank.</p></article>
    <article class="panel reveal"><h3>Unlock and placement</h3><p>Ranked unlocks at 250 lifetime rated XP; the first Quick win of any day pays exactly that. Your first ten rated results move at double weight, then the weight halves and stays there.</p></article>
    <article class="panel reveal"><h3>Seasons</h3><p>Seasons run eight weeks. At the roll your rating drifts halfway back toward 1000 and your win streak ends. Your wins, losses, lifetime XP, best streak, all-time peak and every cosmetic survive it.</p></article>
    <article class="panel reveal"><h3>Arbitrated</h3><p>A full simulation-state hash from every client is compared every two seconds. If clients disagree, the match is void and no rating moves. Both sides must report the same winner before a point changes hands.</p></article>
    <article class="panel reveal"><h3>A drop never freezes the war</h3><p>The second a seat goes silent, an AI regent at that commander's rank takes their army and fights on. The seat stays theirs for the whole match, and RECONNECT hands it straight back.</p></article>
  </div>
  <div class="note reveal" style="margin-top:18px"><b>Platform security:</b> ranked requires Secure Boot, TPM, Memory Integrity and Kernel DMA Protection on every member's PC. <a href="{{root}}support/#eligibility">Check your PC</a>.</div>
</div></section>
<section class="section" id="early-access"><div class="wrap"><div class="split">
  <div class="reveal"><span class="kicker">Early Access, stated plainly</span><h2>Playable core. A growing war.</h2>
    <p class="lead">The deterministic simulation, ranked lockstep multiplayer, replays, seasons, eight nations and theater battles to 100v100 are playable. Everything shown on this site is captured from the real client.</p>
    <ul class="bullets"><li><b>Next:</b> more maps, audio and music, campaigns and Steam leaderboards.</li><li><b>Your reports</b> shape what gets built.</li></ul></div>
  {frame("shot07", "Coming soon")}</div></div></section>
{cta_band(tag="game-cta")}"""
    return page("game", "The game: ORDNIX", "Features, nations, modes, the ranked ladder, the naval war and Early Access plans for ORDNIX, a theater-scale WW3 RTS.", "game", body, 1)


def media():
    gal = "".join(shot_btn(s["id"]) for s in SHOTS)
    body = f"""{page_hero("Media", "Media", "Trailers & screenshots", "Every frame is real in-engine gameplay, captured on the release build.", "assets/img/shots/shot03.jpg")}
<section class="section" id="trailers"><div class="wrap">
  {section_head("Trailers", "Watch the war")}
  <div class="player reveal" data-player="1">
    <div class="tabs" style="padding:12px 12px 0" role="tablist"><button class="tab" type="button" role="tab" data-tab="1">Trailer 01 · The front</button><button class="tab" type="button" role="tab" data-tab="2">Trailer 02 · The fleet</button></div>
    <video controls playsinline preload="none"></video>
    <div class="player-meta"><span data-meta></span><span><a href="{{root}}assets/video/ordnix_trailer1_1080p.mp4" download>{I['dl']} Trailer 01</a> · <a href="{{root}}assets/video/ordnix_trailer2_1080p.mp4" download>Trailer 02</a></span></div>
  </div>
  <div class="grid g2" style="margin-top:18px">
    <div class="panel reveal"><span class="tag">Trailer 01 · The front · 1:04</span><p>The armored column in the dawn storm, an F-35 over the storm with the detonation rising behind it, the Abrams duel in the rain, an FPV strike and the same kill from outside, a periscope torpedo attack, a burning destroyer at dusk, and a ranked 6v6 game found.</p></div>
    <div class="panel reveal"><span class="tag">Trailer 02 · The fleet · 0:53</span><p>The carrier group at dawn, a catapult launch off the bow, a close chase with a Zumwalt, the submarine and its periscope attack, a fleet battle and the arrested recovery: touchdown, the wire, the stop.</p></div>
  </div>
</div></section>
<section class="section tight" id="screenshots"><div class="wrap">
  {section_head("Screenshots", "The front, frame by frame", "Select any image to view it full size. Use the arrow keys or swipe to move through them.")}
  <div class="gallery">{gal}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn" href="{{root}}press/ordnix_presskit.zip" download>{I['dl']}<span>All screenshots (press kit, 42 MB)</span></a><a class="btn" href="{{root}}press/">Press kit</a></div>
</div></section>
{cta_band(tag="media-cta")}"""
    return page("media", "Media: ORDNIX trailers and screenshots", "Watch the ORDNIX trailers and browse in-engine screenshots: armor in the storm, air power, fleets, submarines and carrier operations.", "media", body, 1, lightbox=True)


def support():
    cats = "".join(f'<button class="chip" type="button" data-cat-filter="{k}" aria-pressed="{"true" if k == "all" else "false"}">{n}</button>' for k, n in FAQ_CATS)
    cards = [("faq", "FAQ", "Answers to the questions players ask most."), ("start", "Getting started", "From first launch to your first battle."),
             ("multiplayer", "Multiplayer guide", "Host, join, Quick Match, custom lobbies."), ("eligibility", "Ranked eligibility", "An interactive check of your PC."),
             ("troubleshooting", "Troubleshooting", "Won't start, performance, online issues."), ("requirements", "System requirements", "Minimum and recommended."),
             ("controls", "Controls & accessibility", "Controller, Steam Deck and options."), ("contact", "Contact", "Where to report bugs and get help.")]
    nav = "".join(f'<a class="panel hover reveal" href="#{i}"><h3>{t}</h3><p>{d}</p></a>' for i, t, d in cards)
    checks = [("secureboot", "Secure Boot", "On", "Press Win+R and run <span class='ui'>msinfo32</span>: <i>Secure Boot State</i> must read <b>On</b>. It's turned on in your PC's UEFI/BIOS settings."),
              ("tpm", "TPM", "Ready", "Press Win+R and run <span class='ui'>tpm.msc</span>: the status must read <i>The TPM is ready for use</i>."),
              ("hvci", "Memory Integrity", "On", "Windows Security → Device security → Core isolation details → <b>Memory integrity</b> on (a restart may be needed)."),
              ("dma", "Kernel DMA Protection", "On", "In <span class='ui'>msinfo32</span>, <i>Kernel DMA Protection</i> must read <b>On</b>. It depends on your hardware and firmware."),
              ("clean", "No Test Mode or kernel debugger", "Clean", "ORDNIX won't start at all in Windows Test Mode (a <i>Test Mode</i> watermark at the bottom right) or with a kernel debugger attached."),
              ("xp", "250 rated XP or a prior ranked game", "Unlocked", "Win a Quick Match: the first Quick win of any day pays exactly 250 XP.")]
    check_html = "".join(f'<label class="check"><input type="checkbox" data-req="{k}" data-label="{esc(t)}"><span><b>{t} · <span class="mono" style="color:var(--phos);font-size:.8em">{s}</span></b><small>{d}</small></span></label>' for k, t, s, d in checks)
    trouble = [
        ("t-start", "The game won't start", "Check that Windows isn't in Test Mode and no kernel debugger is attached; ORDNIX refuses to start in either state. Update your graphics driver (the game needs Vulkan 1.2 or DirectX 12), then use Steam → ORDNIX → Properties → Installed Files → <i>Verify integrity of game files</i>."),
        ("t-legal", "A legal screen appears every launch", "That's the <span class='ui'>ORDNIX — BEFORE YOU PLAY</span> summary. Press <span class='ui'>ACCEPT ALL &amp; CONTINUE</span> the first time and <span class='ui'>CONTINUE</span> after that; your acceptance is remembered until the documents change. <span class='ui'>DECLINE &amp; QUIT</span> closes the game."),
        ("t-perf", "Low frame rate", "A fresh install measures your PC in its first battle and picks the tier from the next battle on. If it's still slow, choose a lower tier in <span class='ui'>OPTIONS</span> → <span class='ui'>GRAPHICS QUALITY</span> and close other GPU-heavy apps."),
        ("t-join", "My friend can't join", "Both players need Steam running, their own copy of ORDNIX and the same game build (let Steam update both). Start ORDNIX first, then choose <span class='ui'>Join Game</span> on the host in your Steam friends list. If nothing happens, check that ORDNIX is running and choose <span class='ui'>Join Game</span> again."),
        ("t-family", "“Steam could not verify this account and game ownership”", "Online play needs each player's own Steam account to own the game, so Family Shared copies are refused online. Skirmish still works."),
        ("t-ranked", "I can't queue for ranked", "Ranked needs 250 rated XP (or any prior ranked game), full Windows platform security on your PC (see the <a href='#eligibility'>eligibility checker</a>) and twelve human commanders in the queue."),
        ("t-report", "Reporting a bug", "Post in the Steam Community discussions with what you were doing, what you expected and what happened. Screenshots help."),
    ]
    trouble_html = "".join(f'<details id="{i}"><summary>{t}</summary><div class="ans"><p>{a}</p></div></details>' for i, t, a in trouble)
    body = f"""{page_hero("Support", "Support // Field manual", "How can we help?", "Answers, guides and fixes. Search the FAQ, check your PC for ranked, or find the right place to report a problem.", "assets/img/shots/shot12.jpg")}
<section class="section tight"><div class="wrap"><div class="support-nav">{nav}</div></div></section>
<section class="section" id="faq"><div class="wrap">
  {section_head("FAQ", "Frequently asked questions")}
  <div class="faq-tools"><div class="search">{I['search']}<input id="faq-search" type="search" placeholder="Search the FAQ: ranked, Steam Deck, price, servers…" aria-label="Search the FAQ"></div><div class="cta-row" role="group" aria-label="Categories">{cats}</div></div>
  <div class="faq">{faq_items()}</div><p class="faq-empty">No answers match that search. Try fewer words, or ask in the <a data-link="steam-community" href="{COMMUNITY}">Steam discussions</a>.</p>
</div></section>
<section class="section" id="start"><div class="wrap">
  {section_head("Getting started", "From first launch to first battle")}
  <ol class="steps reveal">
    <li><b>Get it on Steam.</b> ORDNIX is coming to Steam in Early Access; wishlist it to hear when it's out. Keep Steam running for online play.</li>
    <li><b>First launch.</b> A short ORDNIX title card, then <span class="ui">ORDNIX — BEFORE YOU PLAY</span>. Read the notices and press <span class="ui">ACCEPT ALL &amp; CONTINUE</span>.</li>
    <li><b>Your first battle:</b> <span class="ui">SKIRMISH</span> from the main menu, against AI commanders at any size, or <span class="ui">DUEL PRACTICE</span> in <span class="ui">MULTIPLAYER</span>.</li>
    <li><b>Your call sign:</b> set it in <span class="ui">MULTIPLAYER</span> and press <span class="ui">SAVE CALL SIGN</span>.</li>
    <li><b>Graphics are automatic:</b> your first battle measures the PC and the right tier applies from the next. Take over any time in <span class="ui">OPTIONS</span> → <span class="ui">GRAPHICS QUALITY</span>.</li>
    <li><b>Photosensitivity:</b> <span class="ui">REDUCED FLASH</span> is ON by default in <span class="ui">OPTIONS</span>. Please read the <a href="{{root}}legal/health-and-safety/">Health and Safety Warning</a>.</li>
  </ol>
</div></section>
<section class="section" id="multiplayer"><div class="wrap">
  {section_head("Multiplayer guide", "Play with friends", "No dedicated servers: one player hosts and friends join through Steam. Every player needs their own copy, Steam running and the same game build.")}
  <div class="grid g2">
    <div class="reveal"><h3 style="margin-bottom:14px">Host and join</h3><ol class="steps">
      <li><b>Everyone:</b> launch ORDNIX and accept <span class="ui">BEFORE YOU PLAY</span>.</li>
      <li><b>Host:</b> <span class="ui">MULTIPLAYER</span> → in <span class="ui">OPERATIONS</span>, expand <span class="ui">[+] WAR ROOM HOSTING</span> → <span class="ui">HOST FOR FRIENDS</span>.</li>
      <li><b>Guests, with ORDNIX already running:</b> open the Steam friends list, right-click the host and choose <span class="ui">Join Game</span>.</li>
    </ol></div>
    <div class="reveal"><h3 style="margin-bottom:14px">Then pick a fight</h3><ol class="steps">
      <li><b>Custom lobby:</b> the host expands <span class="ui">[+] CUSTOM GAME</span> → <span class="ui">CREATE LOBBY</span> and shares the 5-character <span class="ui">CODE</span>. Guests expand <span class="ui">[+] CUSTOM GAME</span>, enter the code and press <span class="ui">JOIN</span>. The host presses <span class="ui">START OPERATION</span>; AI commanders fight any empty side.</li>
      <li><b>Quick Match:</b> choose your team size (1v1 for two friends), press <span class="ui">QUICK MATCH</span>, then <span class="ui">ACCEPT</span> when the match is found.</li>
      <li><b>Ranked 6v6:</b> twelve human commanders who each pass the <a href="#eligibility">eligibility checks</a>.</li>
    </ol></div>
  </div>
  <div class="note reveal" style="margin-top:18px"><b>Tip:</b> start ORDNIX before you choose <i>Join Game</i>. If nothing happens, check that the game is running and choose <i>Join Game</i> again.</div>
</div></section>
<section class="section" id="eligibility"><div class="wrap">
  {section_head("Ranked eligibility", "Is your PC ready for ranked?", "Tick each item as you confirm it on your PC. Nothing is sent anywhere; your answers stay in this browser.")}
  <div class="checker"><div class="reveal">{check_html}</div>
    <aside class="panel verdict reveal" aria-live="polite"><span class="kicker" style="margin:0">Status</span><div class="state no">Ranked: checking</div><div class="meter"><i></i></div><p class="detail" style="color:var(--dim);font-family:var(--body)"></p>
      <p class="mono" style="color:var(--faint);font-size:.72rem;letter-spacing:.08em;margin-top:14px">Quick Match and custom lobbies need none of these. SteamOS/Proton may not report them, so ranked may be unavailable there.</p></aside></div>
</div></section>
<section class="section" id="troubleshooting"><div class="wrap">{section_head("Troubleshooting", "Common problems and fixes")}<div class="faq reveal">{trouble_html}</div></div></section>
<section class="section tight" id="requirements"><div class="wrap">{section_head("Hardware", "System requirements")}<div class="panel reveal" style="padding:10px 16px">{req_table()}</div></div></section>
<section class="section tight" id="controls"><div class="wrap">
  {section_head("Controls & accessibility", "Play your way")}
  <div class="grid g3">
    <div class="panel reveal"><div class="icon">{I['gamepad']}</div><h3>Controller and touch</h3><p>Controller and touch input are supported alongside mouse and keyboard.</p></div>
    <div class="panel reveal"><div class="icon">{I['deck']}</div><h3>Steam Deck</h3><p>ORDNIX isn't Steam Deck Verified yet. Ranked may be unavailable on SteamOS, because its Windows platform-security checks may not be reported there; Skirmish, Quick Match and custom lobbies don't need them.</p></div>
    <div class="panel reveal" id="accessibility"><div class="icon">{I['eye']}</div><h3>Accessibility</h3><p>In <span class="ui">OPTIONS</span>: <span class="ui">REDUCED FLASH</span> for photosensitivity (on by default), <span class="ui">UI SCALE</span> for the size of the interface, and <span class="ui">MASTER VOLUME</span>.</p></div>
  </div>
</div></section>
<section class="section" id="contact"><div class="wrap">
  {section_head("Contact", "Talk to the front")}
  <div class="grid g3">
    <a class="panel hover reveal" data-link="steam-community" href="{COMMUNITY}"><div class="icon">{I['chat']}</div><h3>Steam discussions</h3><p>Bug reports, questions and feedback. This is the support channel named in the game's EULA.</p></a>
    <a class="panel hover reveal" data-link="reddit" href="{REDDIT}" hidden><div class="icon">{I['reddit']}</div><h3>Reddit</h3><p>News, clips and conversation with other commanders.</p></a>
    <a class="panel hover reveal" href="{{root}}.well-known/security.txt"><div class="icon">{I['shield']}</div><h3>Security</h3><p>Found a vulnerability in the game or its online components? The disclosure contact is in security.txt.</p></a>
  </div>
  <p class="reveal" data-support-email hidden style="margin-top:18px;color:var(--dim)">Email: <a href="#"></a></p>
</div></section>"""
    return page("support", "Support: ORDNIX", "ORDNIX support: FAQ, getting started, multiplayer guide, ranked eligibility checker, troubleshooting, system requirements, controls and contact.", "support", body, 1)


def press():
    body = f"""{page_hero("Press", "Press", "Press kit", "Everything you need to cover ORDNIX: facts, description, trailers, screenshots and logos.", "assets/img/shots/shot05.jpg")}
<section class="section"><div class="wrap"><div class="split" style="align-items:start">
  <div class="reveal"><span class="kicker">Fact sheet</span><h2>ORDNIX at a glance</h2>
    <div class="panel" id="factsheet" style="padding:6px 16px"><table class="spec"><tbody>
      <tr><th scope="row">Title</th><td>ORDNIX</td></tr><tr><th scope="row">Developer</th><td>Selman Demiray</td></tr><tr><th scope="row">Publisher</th><td>Selman Demiray</td></tr>
      <tr><th scope="row">Release</th><td>Coming soon, Steam Early Access</td></tr><tr><th scope="row">Platform</th><td>Windows PC (Steam)</td></tr><tr><th scope="row">Price</th><td>Not announced</td></tr>
      <tr><th scope="row">Genre</th><td>Real-time strategy / wargame, modern warfare</td></tr>
      <tr><th scope="row">Players</th><td>Solo against AI (a duel up to 100v100); online Quick Match, a 6v6 ranked ladder and custom lobbies</td></tr>
      <tr><th scope="row">Website</th><td>https://ordnix.ca</td></tr><tr><th scope="row">Steam</th><td>{STEAM}</td></tr></tbody></table></div>
    <div class="cta-row" style="margin-top:14px"><button class="btn btn-sm" type="button" data-copy="#factsheet">Copy fact sheet</button><a class="btn btn-sm btn-primary" href="{{root}}press/ordnix_presskit.zip" download>{I['dl']}<span>Press kit (ZIP, 42 MB)</span></a></div></div>
  <div class="reveal"><span class="kicker">Description</span><h2>In one paragraph</h2>
    <div class="panel" id="shortdesc"><p style="color:var(--text)">Command one front of World War 3. Armor columns, FPV drone strikes, real trench works, six generations of air power, tactical nukes with real counterplay, on a deterministic sim where every shell is simulated. Ranked seasons, replays, 1v1 duels to 100v100 wars. What you see is what happened.</p></div>
    <div class="cta-row" style="margin-top:14px"><button class="btn btn-sm" type="button" data-copy="#shortdesc">Copy description</button></div>
    <ul class="bullets" style="margin-top:22px"><li><b>Eight nations</b> with real rosters and real gaps; 56 unit types each.</li><li><b>Five victory conditions</b> across a 15-map, 4-biome pool.</li><li><b>Naval war:</b> fleets, submarines, carrier launches and recoveries.</li><li><b>Ranked:</b> one 6v6 ladder, seven tiers, eight-week seasons.</li><li><b>No dedicated servers:</b> one player hosts, friends join through Steam.</li></ul></div>
</div></div></section>
<section class="section tight"><div class="wrap">{section_head("Downloads", "Assets")}
  <div class="grid g3">
    <a class="panel hover reveal" href="{{root}}press/ordnix_presskit.zip" download><div class="icon">{I['dl']}</div><h3>Press kit</h3><p>14 screenshots (2560x1440 PNG), every Steam capsule, the logo on transparency and the fact sheet.</p></a>
    <a class="panel hover reveal" href="{{root}}assets/video/ordnix_trailer1_1080p.mp4" download><div class="icon">{I['play']}</div><h3>Trailer 01 · The front</h3><p>1920x1080 at 60 fps, MP4, 1:04.</p></a>
    <a class="panel hover reveal" href="{{root}}assets/video/ordnix_trailer2_1080p.mp4" download><div class="icon">{I['play']}</div><h3>Trailer 02 · The fleet</h3><p>1920x1080 at 60 fps, MP4, 0:53.</p></a>
    <a class="panel hover reveal" href="{{root}}assets/img/brand/ordnix_lockup_1400.png" download><div class="icon">{I['dl']}</div><h3>Logo</h3><p>PNG on transparency, 1400 px wide.</p></a>
    <a class="panel hover reveal" href="{{root}}media/#screenshots"><div class="icon">{I['ext']}</div><h3>Screenshot gallery</h3><p>Browse before you download.</p></a>
    <a class="panel hover reveal" href="{STEAM}" data-steam="press"><div class="icon">{I['wish']}</div><h3>Steam page</h3><p>The store page, with the full description and system requirements.</p></a>
  </div></div></section>
<section class="section tight"><div class="wrap"><div class="grid g2">
  <div class="panel reveal"><h3>Streaming and videos</h3><p>Welcome, including on monetized channels, as long as content isn't presented as endorsed by the developer, doesn't sell the game's assets on their own, and doesn't promote cheating or harassment (EULA section 8).</p></div>
  <div class="panel reveal"><h3>Made with AI coding tools</h3><p>AI coding assistants wrote the code and text under the developer's direction. The game contains no AI-generated images, sound or music. <a href="{{root}}legal/third-party/">Full disclosure</a>.</p></div>
</div></div></section>"""
    return page("press", "Press kit: ORDNIX", "ORDNIX press kit: fact sheet, description, trailers, screenshots, logos and capsules.", "press", body, 1)


def play():
    strip = "".join(shot_btn(s, num=False) for s in ("shot03", "shot02", "shot06", "shot09", "shot12", "shot01"))
    body = f"""<section class="hero" aria-label="ORDNIX">
  <div class="hero-media"><video autoplay muted loop playsinline preload="auto" poster="{{root}}assets/video/hero_poster.jpg" aria-hidden="true"><source src="{{root}}assets/video/hero_loop_720p.mp4" type="video/mp4"></video></div>
  <canvas class="hero-canvas" aria-hidden="true"></canvas><span class="hero-corner tl" aria-hidden="true"></span><span class="hero-corner br" aria-hidden="true"></span>
  <div class="wrap hero-content">
    <span class="kicker">Theater command // World War 3</span>
    <h1><img class="hero-logo" src="{{root}}assets/img/brand/ordnix_lockup_1400.webp" alt="ORDNIX" width="620" height="237"></h1>
    <p class="tagline">Command one front of <em>World War 3.</em></p>
    <p class="lead">Armor, FPV drones, air power, fleets and submarines on one front, with a nuclear option that has real counterplay. Every shell is simulated.</p>
    <div class="cta-row"><a class="btn btn-primary btn-lg" data-steam="landing-hero" href="{STEAM}">{I['wish']}<span>Wishlist on Steam</span></a>
      <button class="btn btn-lg" type="button" data-trailer="1">{I['play']}<span>Watch the trailer</span></button></div>
    <p class="mono" style="margin-top:18px;color:var(--dim);font-size:.78rem;letter-spacing:.14em">STEAM EARLY ACCESS · COMING SOON · WINDOWS PC</p>
  </div>
</section>
<section class="section tight"><div class="wrap">
  <div class="proof">
    <article class="panel reveal"><div class="icon">{I['shield']}</div><h3>Every shell simulated</h3><p>A deterministic battle simulation: nothing on screen is an effect over dice rolls. Replays re-fight the whole battle from the orders.</p></article>
    <article class="panel reveal"><div class="icon">{I['ship']}</div><h3>Land, air and sea at once</h3><p>Tank columns, trench lines, FPV strikes, six generations of jets, carriers, destroyers and submarines on the same front.</p></article>
    <article class="panel reveal"><div class="icon">{I['trophy']}</div><h3>Solo or ranked</h3><p>Skirmish against AI from a duel to 100v100, or climb one 6v6 ranked ladder with seven tiers and eight-week seasons.</p></article>
  </div>
  <div class="grid g2" style="margin-top:14px">{trailer_card(1, "Trailer 01 · The front · 1:04", T1_CAP)}{trailer_card(2, "Trailer 02 · The fleet · 0:53", T2_CAP)}</div>
  <div class="gallery small" style="margin-top:14px">{strip}</div>
</div></section>
<section class="section tight"><div class="wrap">
  <div class="faq reveal">{faq_items(["release", "price", "single-player", "multiplayer-modes", "ai"])}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn" href="{{root}}game/">More about the game</a><a class="btn" href="{{root}}support/#faq">All answers</a></div>
</div></section>
{cta_band(tag="landing-cta")}"""
    return page("play", "ORDNIX: command one front of World War 3", "Wishlist ORDNIX on Steam: a theater-scale WW3 RTS with armor, drones, air power, fleets and submarines on a deterministic simulation.",
                "play", body, 1, noindex=True, lightbox=True, body_class="landing")


def legal():
    frags = json.loads((SITE / "tools/legal_fragments.json").read_text(encoding="utf-8"))
    cards = "".join(f'<a class="panel hover reveal" href="{{root}}legal/{d["slug"]}/"><span class="tag">Version 4 · 2026-09-13</span><h3>{esc(d["nav"])}</h3><p>Read the full text.</p></a>' for d in frags)
    cards += '<a class="panel hover reveal" href="{root}legal/site-privacy/"><span class="tag">This website</span><h3>Website privacy</h3><p>What ordnix.ca stores (almost nothing) and your choices.</p></a>'
    body = f"""{page_hero("Legal", "Legal", "Legal notices", "The six documents the game shows before you play (version 4, 2026-09-13), plus this website's own privacy notice.", "assets/img/hero_panorama.jpg")}
<section class="section"><div class="wrap"><div class="grid g3 legal-cards">{cards}</div>
<p class="note reveal" style="margin-top:22px">The game asks you to accept these documents on first launch (<span class="ui">ORDNIX — BEFORE YOU PLAY</span>). Steam also publishes them as ORDNIX's third-party EULA: <a href="{STEAM_EULA}" target="_blank" rel="noopener">store.steampowered.com/eula/5121840_eula_0</a>. If any copy here differs from the text shown in the game, the text in the game controls.</p>
</div></section>"""
    page("legal", "Legal: ORDNIX", "ORDNIX legal documents: EULA, Privacy Policy, Code of Conduct, Content Disclaimer, Health and Safety Warning and third-party notices.", "legal", body, 1, trailer=False)
    for d in frags:
        toc = "".join(f'<li><a href="#{sid}">{esc(t)}</a></li>' for sid, t in d["toc"])
        extra = (f'<p class="note" style="margin:0 0 24px">Also published on Steam: <a href="{STEAM_EULA}" target="_blank" rel="noopener">the ORDNIX EULA on Steam</a>.</p>'
                 if d["slug"] == "eula" else "")
        toc_nav = f'<nav class="toc" aria-label="Contents"><h4>Contents</h4><ol>{toc}</ol></nav>' if d["toc"] else "<div></div>"
        body = f"""<div class="progress" aria-hidden="true"></div>
<section class="section tight"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{{root}}">ORDNIX</a><span aria-hidden="true">/</span><a href="{{root}}legal/">Legal</a><span aria-hidden="true">/</span><span>{esc(d["nav"])}</span></nav>
  <span class="kicker">Legal · Version 4 · 2026-09-13</span><h1 style="font-size:clamp(1.9rem,4vw,3rem);text-transform:uppercase">{esc(d["title"])}</h1>
  <div class="doc-meta"><span class="chip">Version 4</span><span class="chip">2026-09-13</span><a class="chip" href="{{root}}legal/">All documents</a></div>
  <div class="doc-layout">{toc_nav}
  <article class="doc">{extra}{d["html"]}</article></div>
</div></section>"""
        page(f"legal/{d['slug']}", f"{d['nav']}: ORDNIX", f"The ORDNIX {d['nav']} (version 4, 2026-09-13).", "legal", body, 2, trailer=False)
    body = """<div class="progress" aria-hidden="true"></div>
<section class="section tight"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{root}">ORDNIX</a><span aria-hidden="true">/</span><a href="{root}legal/">Legal</a><span aria-hidden="true">/</span><span>Website privacy</span></nav>
  <span class="kicker">Legal · This website</span><h1 style="font-size:clamp(1.9rem,4vw,3rem);text-transform:uppercase">Website privacy</h1>
  <div class="doc-meta"><span class="chip">ordnix.ca</span><span class="chip">Updated 2026-09-25</span><a class="chip" href="{root}legal/">All documents</a></div>
  <div class="doc-layout"><nav class="toc" aria-label="Contents"><h4>Contents</h4><ol><li><a href="#scope">Scope</a></li><li><a href="#hosting">Hosting</a></li><li><a href="#storage">What this site stores</a></li><li><a href="#pixel">The Reddit Pixel</a></li><li><a href="#links">Links to other sites</a></li><li><a href="#contact">Contact</a></li></ol></nav>
  <article class="doc">
    <h2 id="scope">Scope</h2><p>This notice covers the ordnix.ca website only. The game's own <a href="{root}legal/privacy/">Privacy Policy</a> covers the game and its online features.</p>
    <h2 id="hosting">Hosting</h2><p>This site is a static website hosted on GitHub Pages. GitHub may log technical data such as visitors' IP addresses to operate and secure its service, as described in GitHub's privacy statement. This site has no accounts, no forms and no server of its own. Its fonts, images and videos are served from this site, not from third parties.</p>
    <h2 id="storage">What this site stores</h2><p>No cookies are set by default. A few preferences are kept in your own browser's storage and never leave it: your measurement choice (if you were asked), whether the short intro animation already played in this session, the ranked-eligibility checklist you ticked, and any campaign tags (utm_*) from the link that brought you here, so that a later Steam link carries the same tags. Clearing your browser's site data removes them.</p>
    <h2 id="pixel">The Reddit Pixel</h2><p>If the Reddit Pixel is ever enabled on this site, you are asked first, and it loads only if you choose <b>Allow</b>. It tells Reddit that a visit happened, and that a Steam button was clicked, so Reddit can measure which ads bring visitors; Reddit may use cookies to do this and processes that data under its own privacy policy. Choosing <b>No thanks</b> loads nothing. You can change your choice at any time with <b>Privacy choices</b> in the footer.</p>
    <h2 id="links">Links to other sites</h2><p>Steam, Reddit and GitHub pages you open from here are run by their own operators under their own privacy policies. Steam buttons carry campaign tags (utm_*) so the store can count visits from this site; they carry no personal data.</p>
    <h2 id="contact">Contact</h2><p>Questions about this site can be asked in the ORDNIX <a data-link="steam-community" href="https://steamcommunity.com/app/5121840/discussions/">Steam Community discussions</a>.</p>
  </article></div>
</div></section>"""
    page("legal/site-privacy", "Website privacy: ORDNIX", "How ordnix.ca handles data: no cookies by default, and an optional, consent-first Reddit Pixel.", "legal", body, 2, trailer=False)


def not_found():
    body = """<section class="lost"><div class="wrap">
  <span class="kicker">Error 404 // Grid reference not found</span><div class="code">404</div>
  <h2 style="margin-top:10px">Signal lost</h2><p class="lead" style="margin:0 auto 26px">That page isn't on the map. It may have moved, or the link is mistyped.</p>
  <div class="cta-row" style="justify-content:center"><a class="btn btn-primary" href="/">Back to base</a><a class="btn" href="/support/">Support</a><a class="btn" href="/media/">Media</a></div>
</div></section>"""
    out = page("404.html", "Not found: ORDNIX", "Page not found.", "", body, 0, noindex=True, trailer=False)
    # GitHub Pages serves 404.html for a missing path at ANY depth, so every local URL in it must be root-absolute
    t = out.read_text(encoding="utf-8").replace('href="./"', 'href="/"').replace('data-root=""', 'data-root="/"')
    t = re.sub(r'(href|src)="(?!https?:|/|#|mailto:|data:)', r'\1="/', t)
    out.write_text(t, encoding="utf-8")


def misc():
    pages = ["", "game/", "media/", "support/", "press/", "legal/", "legal/eula/", "legal/privacy/", "legal/code-of-conduct/",
             "legal/content-disclaimer/", "legal/health-and-safety/", "legal/third-party/", "legal/site-privacy/"]
    sm = "".join(f"\n  <url><loc>{DOMAIN}/{p}</loc></url>" for p in pages)
    (SITE / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}\n</urlset>\n', encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8")
    (SITE / "CNAME").write_text("ordnix.ca\n", encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    (SITE / ".well-known").mkdir(exist_ok=True)
    (SITE / ".well-known/security.txt").write_text(
        "Contact: mailto:canadiandemiray@gmail.com\nExpires: 2027-08-31T00:00:00.000Z\nPreferred-Languages: en\n"
        f"Canonical: {DOMAIN}/.well-known/security.txt\n", encoding="utf-8")
    (SITE / "site.webmanifest").write_text(json.dumps({
        "name": "ORDNIX", "short_name": "ORDNIX", "start_url": "/", "display": "standalone",
        "background_color": "#05080a", "theme_color": "#05080a",
        "icons": [{"src": "/assets/img/brand/icon_192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/assets/img/brand/icon_512.png", "sizes": "512x512", "type": "image/png"}]}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    home(); game(); media(); support(); press(); play(); legal(); not_found(); misc()
    print("pages built")
