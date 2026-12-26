#!/usr/bin/env python3
"""Generate every HTML page of ordnix.ca from one layout. Re-run after editing any text here:

    python tools/build_pages.py

Every fact on these pages comes from the live Steam store copy, published Build 6.6.11 patch notes,
the game's legal documents (version 4, 2026-09-13), or the Dec 24, 2026 Steamworks AI disclosure.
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
STEAM_NEWS = "https://store.steampowered.com/news/app/5121840/"
STEAM_EULA = "https://store.steampowered.com/eula/5121840_eula_0"
COMMUNITY = "https://steamcommunity.com/app/5121840/discussions/"
DISCORD = "https://discord.gg/duUnnQDG7"
REDDIT = "https://www.reddit.com/user/ORDNIX/"
esc = html.escape

# The one inline script: flags JS-on before first paint, so no-JS visitors never get hidden (.reveal) content.
JS_FLAG = 'document.documentElement.classList.add("js")'
JS_FLAG_HASH = "sha256-" + base64.b64encode(hashlib.sha256(JS_FLAG.encode()).digest()).decode()
# Static host, no headers: the policy rides in a meta tag. Reddit hosts for consent-gated pixel; t.ordnix.ca for first-party cookieless telemetry.
CSP = ("default-src 'self'; "
       f"script-src 'self' '{JS_FLAG_HASH}' https://www.redditstatic.com; "
       "connect-src 'self' https://t.ordnix.ca https://*.reddit.com https://*.redditstatic.com; "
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
    "discord": ico('<path d="M7 17c-1.8-.6-3.2-1.4-4-2.5.4-4.2 1.8-7.4 3.4-9 1.4-.7 2.8-1 4.1-1l.5 1a10 10 0 0 1 2 0l.5-1c1.3 0 2.7.3 4.1 1 1.6 1.6 3 4.8 3.4 9-.8 1.1-2.2 1.9-4 2.5l-1-1.6c1-.4 1.8-.9 2.4-1.5m-12.8 0c.6.6 1.4 1.1 2.4 1.5l-1 1.6"/><circle cx="9.2" cy="12" r="1.2" fill="currentColor"/><circle cx="14.8" cy="12" r="1.2" fill="currentColor"/>'),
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
    "target": ico('<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>'),
    "city": ico('<path d="M3 21h18M5 21V9l4-2v14M9 21V4h6v17M15 21v-9l4-2v11M11 8h2M11 12h2M11 16h2"/>'),
    "wrench": ico('<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17l3 3 5.3-5.3a4 4 0 0 0 5.4-5.4l-2.3 2.3-2-2z"/>'),
    "globe": ico('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>'),
}

# ------------------------------------------------------------------ data
NAV = [
    ("game", "Game", "game/", [
        ("Overview", "game/"), ("Direct control & features", "game/#features"),
        ("The 3D Armoury", "game/#armoury"), ("Air power & the nuke", "game/#air"),
        ("Naval war", "game/#naval"), ("Nations", "game/#nations"),
        ("Modes & Multiplayer Beta", "game/#modes"), ("Ranked roadmap", "game/#ranked"),
        ("Early Access", "game/#early-access")]),
    ("media", "Media", "media/", [
        ("Trailers", "media/#trailers"), ("Screenshots (16)", "media/#screenshots"), ("Press & creator kit", "press/")]),
    ("support", "Support", "support/", [
        ("Support home", "support/"), ("FAQ", "support/#faq"), ("Getting started", "support/#start"),
        ("Multiplayer Beta guide", "support/#multiplayer"), ("Ranked eligibility", "support/#eligibility"),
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
    ("US", "United States", "M1A2 Abrams SEP v3, M2A4 Bradley, M109A7 Paladin, F-16C Block 70, F-35, AH-64E."),
    ("UK", "United Kingdom", "Distinct Challenger & British roster — the UK's deterrent rides the boats."),
    ("CA", "Canada", "Real doctrinal gaps: Canada fields no MLRS and leans on coalition fires."),
    ("TR", "Turkey", "Turkish armor, air power, and modern regional doctrine."),
    ("RU", "Russia", "T-90M Proryv, BMP-3, heavy tube & rocket artillery, deep air defenses."),
    ("CN", "China", "Modern combined-arms land, air, carrier, and naval missile forces."),
    ("KR", "South Korea", "High-readiness mechanized armor and modern artillery."),
    ("KP", "North Korea", "North Korea brings mass formations and the strategic arsenal."),
]

FEATURES = [
    ("target", "Instant first-person takeover", "Command from theater altitude, then press a key to jump straight into the turret, cockpit, goggles, or periscope of any tank, infantryman, Apache, jet, FPV drone, ship, or submarine."),
    ("city", "Multi-storey Downtown war", "Fight block-by-block through sunlit urban skyscrapers, mid-block cover, HESCO bunkers, dragon's teeth, tank traps, and clear armor lanes."),
    ("wrench", "The live 3D Armoury", "Unlock 6,400+ deterministic hardware upgrades across 10 subsystems and 768 skins on a live poured-concrete hangar deck. Separate SK-CR and MP-CR economies."),
    ("globe", "9 Dynamic World Theaters", "Single-size dynamic theaters scaling cleanly from 1v1 duels up to 100v100 combined-arms wars across 8 nations, 21 hero vehicle classes, and 1:1 armor/radios."),
    ("drone", "FPV & fiber-optic drones", "Fly FPV strike drones onto armor by hand. Electronic warfare jammers cut wireless birds; fiber-optic drones ride straight through."),
    ("jet", "Air power & nukes", "Real airframes across six generations, including F-35s, F-16C Vipers, and AH-64E Apaches, through live SAM networks. Tactical nuclear release carries real counterplay."),
    ("ship", "Carriers, fleets & subs", "Launch and recover jets off carriers, fight destroyers in dynamic ocean swells, and fire torpedoes from periscope depth while the land war rages ashore."),
    ("shield", "Deterministic Rust + Bevy", "Fixed-point integer simulation with zero dice rolls: every shell, sensor, radar, and radio link is simulated identically across Windows and native Linux."),
]

MODES = [
    ("front", "LIVE", "ok", "Offline Skirmish vs AI", "Solo offline battles (no always-online DRM) from 1v1 duels to 100v100 wars across 8 nations, 9 Dynamic World Theaters, Downtown cities, and weather conditions."),
    ("shield", "LIVE", "ok", "Duel Practice", "Solo practice on a ranked theater map against AI commanders — dial in armor micro, FPV runs, and direct unit control at your own pace."),
    ("net", "BETA", "beta", "Multiplayer Beta", "Online play live across a 6-region global relay mesh with Windows and native Linux cross-play, redesigned Multiplayer Hub, and friend invites."),
    ("replay", "LIVE", "ok", "Battle Archive", "Every battle records itself. Re-fight any war shell-for-shell at up to x1000, from either side's fog of war."),
    ("trophy", "LOCKED · BETA", "locked", "Ranked 6v6", "Twelve human commanders, seven tiers (IRON to WARLORD), and eight-week seasons. Locked while Multiplayer Beta stabilizes."),
    ("users", "LOCKED · BETA", "locked", "Zombies & AI Model", "Additional modes displayed on the main menu remain locked while core Beta systems and voice lines finish."),
]

TIERS = [("IRON", "< 900", "#8d8f93", 18), ("BRONZE", "900", "#b07b4a", 26), ("SILVER", "1000", "#c3ccd4", 34),
         ("GOLD", "1100", "#e8c25b", 44), ("PLATINUM", "1200", "#7fd6d0", 54), ("DIAMOND", "1350", "#8fb8ff", 66),
         ("WARLORD", "1500", "#e8a33d", 80)]

REQ = [
    ("OS", "Windows 10 64-bit (1909+) or Native Linux 64-bit (GLIBC 2.39+)", "Windows 10/11 64-bit or Native Linux 64-bit"),
    ("Processor", "Quad-core ~3 GHz (Intel Core i5-4460 / AMD Ryzen 3 1200)", "6-core (AMD Ryzen 5 3600 / Intel Core i5-10400)"),
    ("Memory", "8 GB RAM", "16 GB RAM"),
    ("Graphics", "Vulkan 1.2 or DirectX 12 GPU with 2 GB VRAM (GeForce GTX 960 / Radeon RX 470)", "GeForce GTX 1660 / Radeon RX 5600 XT (6 GB VRAM) or better"),
    ("Network", "Optional for offline Skirmish & Battle Archive; broadband for Multiplayer Beta", "Broadband Internet connection for Multiplayer Beta"),
    ("Storage", "1 GB available space", "1 GB available space"),
    ("Notes", "SSD recommended", "SSD recommended"),
]

AI_PROPS = ("Additionally, 15 static battlefield fortification props were generated offline using local open-weight "
            "3D-generation models, then decimated to LOD chains, PBR-packed, bounds-validated, and curated before shipping.")
AI_TEXT = ("ORDNIX was made with AI coding tools and selected offline pre-generated artwork: AI coding assistants wrote "
           "the game's program code, its parameter files and its written text under the developer's direction, and selected "
           "static 2D menu backgrounds, skippable intro briefing plates, Multiplayer Hub imagery, and Armoury mechanical "
           "part illustrations were pre-generated offline using local open-weight image-generation models, then curated, "
           "edited, sliced, and provenance-tracked by the developer before shipping. "
           + AI_PROPS +
           " No live generative AI model runs during gameplay. No machine-learning model generated the game's sound effects "
           "or music: sound effects use conventional signal-processing recipes, and orchestral music and musical event cues "
           "are conventional FluidSynth renders of human-composed public-domain scores using the MuseScore_General "
           "sampled-instrument SoundFont. The score and instrument credits accompany the game.")

FAQ = [  # id, category, question, answer (HTML; {root} is filled in per page)
    ("what-is-ordnix", "general", "What is ORDNIX?", "A theater-scale real-time strategy wargame for Windows and native Linux where you command one front of World War 3 (1v1 to 100v100) and can instantly jump into first-person direct control of any tank, infantryman, Apache, fighter jet, FPV drone, ship, or submarine. Built on a deterministic fixed-point Rust + Bevy simulation."),
    ("release", "buying", "Is ORDNIX out now?", "Yes. ORDNIX is live now in Steam Early Access (launched October 4, 2026) and updated rapidly — currently on <b>Build 6.6.11</b>. <a data-link='steam-news' href='" + STEAM_NEWS + "'>Read the latest patch notes on Steam</a>."),
    ("price", "buying", "How much does it cost?", "Regular Early Access price is <b>$24.99 USD / CDN$ 29.99</b><span data-sale-note> (currently <b>75% off during the Steam Winter Sale through January 4, 2027</b>)</span>. Base price reflects Early Access and is planned to rise as major systems and modes finish."),
    ("refunds", "buying", "What about refunds?", "Purchases, payment and refunds are handled by Steam under the Steam Refund Policy (EULA section 10)."),
    ("early-access", "buying", "What is live vs. still in development in Early Access?", "<b>Live now (Build 6.6.11):</b> solo Skirmish &amp; Duel Practice (1v1 to 100v100), instant first-person direct control, 8 nations &amp; 21 hero vehicle classes, 9 Dynamic World Theaters, multi-storey Downtown cities, the live 3D Armoury (6,400+ upgrades, 768 skins), Battle Archive replays, and a 6-region Windows/Linux Multiplayer Beta. <b>Still coming:</b> unlocking Ranked 6v6, Zombies &amp; AI Model battles, spoken tactical voice lines (currently 0/357), 7 infantry-only controller bindings, and campaigns."),
    ("platforms", "technical", "Which platforms is it on?", "<b>Windows PC (10/11, 64-bit)</b> and <b>native Linux (64-bit, GLIBC 2.39+)</b> through Steam — with cross-OS multiplayer parity on the same protocol and deterministic simulation. Controller and touch input are supported; Steam Deck isn't Verified yet."),
    ("direct-control", "gameplay", "How does first-person direct control work?", "Press the takeover key while selecting any unit on the battlefield to drop straight from NATO theater command into that unit's turret, cockpit, FPV goggles, rifle sight, or submarine periscope — then switch back to theater command instantaneously."),
    ("armoury", "gameplay", "What is The Armoury?", "A live 3D hangar deck (rebuilt with poured satin-epoxy concrete and 2x faster loading) featuring <b>6,400+ deterministic hardware upgrades</b> across 10 subsystems and <b>768 unit finishes/skins</b> (including Carbon-Gold bevel armor with dark untouched running gear). Single-player <code>SK-CR</code> and multiplayer <code>MP-CR</code> economies are strictly isolated."),
    ("single-player", "gameplay", "Can I play alone?", "Yes. <span class='ui'>SKIRMISH</span> puts you against AI commanders at any size from 1v1 to 100v100 across all 8 nations, 9 Dynamic World Theaters, and Downtown cities. <span class='ui'>DUEL PRACTICE</span> puts you alone against AI on a ranked theater map."),
    ("nations", "gameplay", "Which nations are in the game?", "Eight: US, UK, Canada, Turkey, Russia, China, South Korea and North Korea, with real rosters and real gaps — plus 21 complete hero vehicle classes including M1A2 Abrams SEP v3, F-16C Block 70 Viper, T-90M Proryv, M2A4 Bradley, BMP-3, M109A7 Paladin, and AH-64E Apache Guardian."),
    ("victory", "gameplay", "How do you win a battle?", "Five victory conditions: Conquest, Destruction, CTF, King of the Hill and Annihilation, across 9 Dynamic World Theaters and multi-storey Downtown urban maps."),
    ("nukes", "gameplay", "Are there nuclear weapons?", "Tactical nuclear release is in, with real counterplay. Authorize a release and both sides get the launch warning: scatter, intercept the bomber, or break the attacker's command link and scrub it."),
    ("replays", "gameplay", "Are there replays?", "Every battle records itself in the <span class='ui'>BATTLE ARCHIVE</span>. Re-fight any war at up to x1000, from your fog or the enemy's. Replays store the orders and re-simulate the whole battle shell for shell."),
    ("multiplayer-modes", "multiplayer", "How does multiplayer work right now?", "<b>Multiplayer Beta is live</b> through the redesigned Multiplayer Hub across a <b>6-region global relay mesh</b> (North America, Europe, Asia-Pacific &amp; Oceania) with automatic ping-based routing, friend invites, and Windows–Linux cross-play. Ranked 6v6, Zombies, and Fight Against AI Model remain locked while Beta testing continues."),
    ("servers", "multiplayer", "Are there dedicated servers?", "Multiplayer Beta runs across a 6-region global relay mesh for clean NAT traversal and ping-based routing, while deterministic lockstep keeps bandwidth tiny — only player orders cross the wire, identical across Windows and native Linux."),
    ("friends", "multiplayer", "How do I play with a friend?", "Both players launch ORDNIX (same build, own Steam copy). Open the redesigned <span class='ui'>MULTIPLAYER HUB</span>, invite your friend directly via the Steam friends list / overlay, and jump into a lobby or match together. <a href='{root}support/#multiplayer'>Full multiplayer guide</a>."),
    ("disconnect", "multiplayer", "What happens if I disconnect?", "The war never freezes. The moment a seat goes silent, an AI regent at that commander's rank takes the army and fights on. The seat stays yours for the match, and <span class='ui'>RECONNECT</span> hands it straight back."),
    ("family-sharing", "multiplayer", "Can I play online with a Family Shared copy?", "No. Online play verifies that each player's own Steam account owns the game. Skirmish still works offline."),
    ("ranked-unlock", "ranked", "When does ranked unlock?", "Ranked 6v6 is currently <b>locked during Multiplayer Beta</b>. When opened, it is planned to unlock at 250 lifetime rated XP (or any prior ranked game) on a single 6v6 Conquest ladder."),
    ("ranked-security", "ranked", "Why does ranked ask about Secure Boot and TPM?", "Skirmish and 6-region Multiplayer Beta run natively on Linux today without these checks. When Ranked 6v6 opens, Windows Ranked requires platform security (Secure Boot, TPM, Memory Integrity and Kernel DMA Protection) to protect ladder integrity; Linux/SteamOS Ranked attestation is still being evaluated. <a href='{root}support/#eligibility'>Run the eligibility checker</a>."),
    ("ranked-tiers", "ranked", "How do tiers and seasons work?", "Seven tiers on published MMR floors: IRON, BRONZE (900), SILVER (1000), GOLD (1100), PLATINUM (1200), DIAMOND (1350) and WARLORD (1500). Seasons run eight weeks; your record, all-time peak and earned Armoury cosmetics survive the roll."),
    ("fair-play", "ranked", "How is cheating handled?", "ORDNIX runs on deterministic lockstep. A full simulation-state hash is compared across clients; if clients disagree, the match is void. Only orders cross the wire, never positions, health or outcomes, and you can only match against an identical build."),
    ("requirements", "technical", "What are the system requirements?", "Minimum: Windows 10 64-bit or Native Linux 64-bit (GLIBC 2.39+), quad-core ~3 GHz CPU, 8 GB RAM, and a Vulkan 1.2 or DirectX 12 GPU with 2 GB VRAM (GTX 960 / RX 470). Recommended: 6 cores, 16 GB RAM, GTX 1660 / RX 5600 XT (6 GB) or better. SSD recommended. <a href='{root}support/#requirements'>Full table</a>."),
    ("graphics", "technical", "How are graphics settings chosen?", "A fresh install measures your PC and selects an automatic preset — you can override anytime in <span class='ui'>OPTIONS</span> → <span class='ui'>GRAPHICS QUALITY</span> (Ultra Low through Ultra, plus 1-frame low-latency presentation and FSR 3.1 in outdoor first-person views)."),
    ("controller", "technical", "Does it support controllers and Steam Deck?", "Controller and touch input are supported, though 7 infantry-only shortcuts (lean left/right, fire mode, night vision, flashlight, squad ping, minimap toggle) are not mapped on physical gamepads yet. Steam Deck isn't Verified yet."),
    ("accessibility", "technical", "What accessibility options are there?", "In <span class='ui'>OPTIONS</span>: <span class='ui'>REDUCED FLASH</span> for photosensitivity (on by default), <span class='ui'>UI SCALE</span>, and <span class='ui'>MASTER VOLUME</span> + 4D audio output profiles."),
    ("wont-start", "technical", "The game won't start or crashes. What can I check?", "Builds 6.6.3–6.6.6 resolved Windows overlay/handle-check crashes, thread-suspension hangs, and stalled Vulkan compiles. Make sure Windows isn't in Test Mode, update your GPU driver, and run Steam's <i>Verify integrity of game files</i>. <a href='{root}support/#troubleshooting'>More fixes</a>."),
    ("data", "general", "Does ORDNIX collect my data?", "Crash and hang logs (<code>event=native_exception</code>, <code>event=hang_stall</code>) record only privacy-safe codes/offsets/stage metadata — no personal paths, IDs, or memory dumps. See the <a href='{root}legal/privacy/'>Privacy Policy</a> for full details."),
    ("ai", "content", "Was AI used to make ORDNIX?", AI_TEXT + " On this website, the hero banner and 3 dock thumbnails use AI-assisted promotional key art; all trailers, combat loops, and gallery screenshots are 100% real in-engine captures. The exact same game disclosure is published on the Steam store page."),
    ("footage", "content", "Is the footage real?", "Yes. Every trailer, loop, and screenshot on this site is real in-engine footage captured from ORDNIX."),
    ("age", "content", "Is it suitable for younger players?", "ORDNIX depicts graphic violence and is intended for adults. See the <a href='{root}legal/content-disclaimer/'>Content Disclaimer</a>."),
    ("streaming", "content", "Can I stream it or make videos?", "Yes, including on monetized channels, under section 8 of the EULA. Free review keys for streamers &amp; creators are available via the <a href='{root}press/#creators'>Press &amp; Creator page</a>."),
    ("photosensitivity", "content", "Is there a photosensitivity option?", "Yes. <span class='ui'>REDUCED FLASH</span> is ON by default in <span class='ui'>OPTIONS</span>. Read the <a href='{root}legal/health-and-safety/'>Health and Safety Warning</a> before playing."),
    ("contact", "general", "Where can I report bugs or join the community?", "Join our <a data-link='discord' href='" + DISCORD + "'>Discord server</a>, post in <a data-link='steam-community' href='" + COMMUNITY + "'>Steam Community discussions</a> (the support channel named in the EULA), or follow <a data-link='reddit' href='" + REDDIT + "'>u/ORDNIX on Reddit</a>. Security researchers: see <a href='{root}.well-known/security.txt'>security.txt</a>."),
]
FAQ_CATS = [("all", "All"), ("general", "General"), ("buying", "Buying"), ("gameplay", "Gameplay"), ("multiplayer", "Multiplayer"),
            ("ranked", "Ranked"), ("technical", "Technical"), ("content", "Content")]

T1_CAP = "RTS-to-first-person takeover, Downtown combat, storm armor duel, FPV strike, naval action"
T2_CAP = "Multi-storey Downtown skyline, carrier catapult launch, Apache canyon run, submarine kill"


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
<link rel="preload" href="{root}assets/fonts/barlow-condensed-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/inter-600.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/css/site.css">
{extra}</head>"""


def header(root, active):
    items, mobile = [], []
    nav_labels = {"game": "Overview", "media": "Media", "support": "Support", "press": "Press"}
    for key, label, href, sub in NAV:
        if key == "legal":
            mobile.append(f"<h4>{label}</h4>" + "".join(f'<a href="{root}{h}">{esc(n)}</a>' for n, h in (sub or [])))
            continue
        disp = nav_labels.get(key, label)
        cls = ' class="active"' if key == active else ""
        if sub and key in ("support",):
            links = "".join(f'<li><a href="{root}{h}">{esc(n)}</a></li>' for n, h in sub)
            items.append(f'<li{cls}><button class="dd-toggle" type="button" aria-expanded="false" aria-controls="dd-{key}">'
                         f'{disp}</button><ul class="dropdown" id="dd-{key}">'
                         f'<li class="dd-label" aria-hidden="true">{label}</li>{links}</ul></li>')
        else:
            items.append(f'<li{cls}><a href="{root}{href}">{disp}</a></li>')
        mobile.append(f"<h4>{label}</h4>" + "".join(f'<a href="{root}{h}">{esc(n)}</a>' for n, h in (sub or [(f"{label} kit", href)])))
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="nav">
    <a class="brand" href="{root or './'}" aria-label="ORDNIX home"><img src="{root}assets/img/brand/ordnix_wordmark_white_sm.webp" alt="ORDNIX" width="96" height="22"></a>
    <nav class="nav-center" aria-label="Main"><ul class="menu" role="list">{''.join(items)}</ul></nav>
    <div class="nav-actions">
      <a class="btn btn-primary btn-sm nav-steam" data-steam="nav" href="{STEAM}"><span>Get on Steam</span></a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Menu"><span></span><span></span><span></span></button>
    </div>
  </div>
</header>
<nav class="mobile-menu" id="mobile-menu" aria-label="Site">{''.join(mobile)}
    <h4>Community</h4>
    <a data-link="discord" href="{DISCORD}" hidden>Discord</a>
    <a data-link="reddit" href="{REDDIT}" hidden>Reddit (u/ORDNIX)</a>
    <a data-link="steam-news" href="{STEAM_NEWS}" hidden>Patch Notes</a>
    <a data-link="steam-community" href="{COMMUNITY}">Steam discussions</a>
    <a class="btn btn-primary" data-steam="mobile-menu" href="{STEAM}">{I['play']}<span data-sale-cta>Get on Steam · $6.24</span></a>
</nav>"""


def footer(root):
    def col(title, links):
        lis = "".join(
            f'<li{" hidden" if ("reddit" in a or "discord" in a or "steam-news" in a) else ""}>'
            f'<a href="{h if h.startswith(("http", "#")) else root + h}"{a}>{esc(n)}</a></li>'
            for n, h, a in links
        )
        return f"<div><h4>{title}</h4><ul>{lis}</ul></div>"
    return f"""<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div class="foot-brand"><img src="{root}assets/img/brand/ordnix_lockup_700.webp" alt="ORDNIX" width="89" height="34" loading="lazy">
        <p>Theater-scale World War 3 RTS with instant first-person direct control. Live now on Steam Early Access for Windows &amp; native Linux.</p>
        <div class="cta-row"><a class="btn btn-primary btn-sm" data-steam="footer" href="{STEAM}">{I['play']}<span data-sale-cta>Play on Steam</span></a></div></div>
      {col("Game", [("Overview", "game/", ""), ("Direct control & features", "game/#features", ""), ("The 3D Armoury", "game/#armoury", ""), ("Nations", "game/#nations", ""), ("Modes & MP Beta", "game/#modes", ""), ("Early Access", "game/#early-access", "")])}
      {col("Media & community", [("Trailers", "media/#trailers", ""), ("Screenshots (16)", "media/#screenshots", ""), ("Press & creator kit", "press/", ""), ("Discord", DISCORD, ' data-link="discord"'), ("Reddit (u/ORDNIX)", REDDIT, ' data-link="reddit"'), ("Patch notes", STEAM_NEWS, ' data-link="steam-news"'), ("Steam discussions", COMMUNITY, ' data-link="steam-community"')])}
      {col("Support", [("FAQ", "support/#faq", ""), ("Getting started", "support/#start", ""), ("Multiplayer guide", "support/#multiplayer", ""), ("Ranked eligibility", "support/#eligibility", ""), ("Troubleshooting", "support/#troubleshooting", ""), ("System requirements", "support/#requirements", ""), ("Contact", "support/#contact", "")])}
      {col("Legal", [("EULA", "legal/eula/", ""), ("Privacy Policy", "legal/privacy/", ""), ("Code of Conduct", "legal/code-of-conduct/", ""), ("Content Disclaimer", "legal/content-disclaimer/", ""), ("Health and Safety", "legal/health-and-safety/", ""), ("Third-party & AI disclosure", "legal/third-party/", ""), ("Website privacy", "legal/site-privacy/", "")])}
    </div>
    <div class="foot-bottom">
      <span>© <span data-year>2026</span> Selman Demiray. ORDNIX is in active Early Access (Build 6.6.11). Trailers and gallery screenshots are real in-engine captures; hero uses promotional key art.</span>
      <span class="links"><button type="button" data-privacy-choices>Privacy choices</button><span>Steam is a trademark of Valve Corporation.</span><span>Press <b>`</b> for the console</span></span>
    </div>
  </div>
</footer>"""


def overlays(root, trailer=True, lightbox=False, show_sticky=True):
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
    if show_sticky:
        out.append(f"""<div class="sticky-cta" id="sticky-cta" role="region" aria-label="Quick deploy bar">
  <div class="sc-meta"><span class="sc-brand">ORDNIX</span><span class="sc-price" data-sale-block><s data-price-regular>$24.99</s><strong data-price-sale>$6.24</strong></span><span class="sc-off" data-sale-badge-float>75% OFF</span><span class="sale-timer" data-countdown></span></div>
  <a class="btn btn-primary btn-sm" data-steam="sticky-cta" href="{STEAM}"><span data-sale-cta>Get on Steam · $6.24</span></a>
</div>""")
    if trailer:
        out.append("""<dialog class="modal-video" id="trailer-dialog" aria-label="Trailer"><button class="close-btn" type="button" aria-label="Close">×</button>
  <div class="player"><div class="tabs" style="padding:12px 64px 0 12px" role="tablist"><button class="tab" type="button" role="tab" data-tab="1">Trailer 01 · Theater &amp; FP</button><button class="tab" type="button" role="tab" data-tab="2">Trailer 02 · Fleet &amp; Downtown</button></div>
  <video controls playsinline preload="none"></video><div class="player-meta"><span data-meta></span><span>Sound on</span></div></div></dialog>""")
    if lightbox:
        out.append("""<dialog class="lb" id="lightbox" aria-label="Screenshot viewer"><div class="lb-inner"><button class="close-btn" type="button" aria-label="Close">×</button>
  <div class="lb-img"><img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" alt=""></div><div class="lb-bar"><span data-cap></span><span><span data-count></span> · <a data-dl href="#" download>Download</a></span></div>
  <button class="lb-btn lb-prev" type="button" aria-label="Previous">‹</button><button class="lb-btn lb-next" type="button" aria-label="Next">›</button></div></dialog>""")
    return "\n".join(out)


def page(path, title, desc, active, body, depth, noindex=False, trailer=True, lightbox=False, extra_head="", body_class=""):
    root = "../" * depth
    show_sticky = active not in ("legal", "")
    doc = (head(title, desc, path, root, noindex, extra_head) +
           f'\n<body class="{body_class}" data-page="{active}" data-root="{root}">\n' +
           header(root, active) + f'\n<main id="main">\n{body}\n</main>\n' + footer(root) + "\n" +
           overlays(root, trailer, lightbox, show_sticky=show_sticky) +
           f'\n<script src="{root}assets/js/config.js"></script>\n<script src="{root}assets/js/site.js" defer></script>\n</body>\n</html>\n')
    doc = doc.replace("{root}", root)
    assert "{" + "root}" not in doc
    out = SITE / path if path.endswith(".html") else SITE / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out


# ------------------------------------------------------------------ building blocks
def bg(img, grad="linear-gradient(180deg,rgba(5,8,10,.55),rgba(5,8,10,.92))"):
    return f"background-image:{grad},url('{{root}}{img}')"


SHOT_CATS = {
    "shot01": "urban", "shot02": "command", "shot03": "air", "shot04": "air",
    "shot05": "air", "shot06": "urban", "shot07": "armor", "shot08": "armor",
    "shot09": "urban", "shot10": "armor", "shot11": "naval", "shot12": "command",
    "shot13": "naval", "shot14": "naval", "shot15": "naval", "shot16": "command",
}


def shot_btn(sid, num=True):
    s = SHOT[sid]
    cat = SHOT_CATS.get(sid, "command")
    return (f'<button class="shot" type="button" data-cat="{cat}" data-full="{{root}}assets/img/shots/{sid}.webp" data-jpg="{{root}}assets/img/shots/{sid}.jpg" '
            f'data-cap="{esc(s["caption"])}" aria-label="View screenshot: {esc(s["caption"])}"><img src="{{root}}assets/img/shots/{sid}_thumb.webp" '
            f'alt="" width="1280" height="720" loading="lazy">' + (f'<span class="num">{sid[-2:]}</span>' if num else "") + "</button>")


def frame(sid, tag=""):
    s = SHOT[sid]
    return (f'<figure class="frame reveal" style="margin:0"><picture><source srcset="{{root}}assets/img/shots/{sid}.webp" type="image/webp">'
            f'<img src="{{root}}assets/img/shots/{sid}.jpg" alt="{esc(s["caption"])}" width="3840" height="2160" loading="lazy"></picture>'
            + (f'<span class="hud-tag">{tag}</span>' if tag else "") + f'<figcaption class="cap">{esc(s["caption"])}</figcaption></figure>')


def trailer_card(n, tag, cap):
    return (f'<button class="frame reveal" type="button" data-trailer="{n}" aria-label="Play trailer {n}"><img src="{{root}}assets/video/ordnix_trailer{n}_poster.jpg" '
            f'alt="" width="1920" height="1080" loading="lazy"><span class="hud-tag">{tag}</span><span class="play-badge" aria-hidden="true">{I["play"]}</span>'
            f'<span class="cap">{cap}</span></button>')


def section_head(kicker, title, lead="", center=False):
    return (f'<div class="section-head{" center" if center else ""} reveal"><span class="kicker">{kicker}</span><h2>{title}</h2>'
            + (f'<p class="lead">{lead}</p>' if lead else "") + "</div>")


def faq_items(ids=None):
    by_id = {f[0]: f for f in FAQ}
    chosen = [by_id[i] for i in ids] if ids else FAQ
    return "".join(f'<details id="q-{fid}" data-cat="{cat}"><summary><span class="cat">{cat}</span>{esc(q)}</summary>'
                   f'<div class="ans"><p>{a}</p></div></details>' for fid, cat, q, a in chosen)


def req_table():
    rows = "".join(f"<tr><th scope='row'>{k}</th><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for k, a, b in REQ)
    return (f'<div style="overflow-x:auto"><table class="spec"><thead><tr><th scope="col"><span class="visually-hidden">Component</span></th>'
            f'<th scope="col">Minimum</th><th scope="col">Recommended</th></tr></thead><tbody>{rows}</tbody></table></div>')


def ticker():
    items = ["Instant First-Person Direct Control", "9 Dynamic World Theaters", "6,400+ Armoury Upgrades",
             "21 Hero Vehicle Classes", "Windows & Native Linux Cross-Play", "Build 6.6.11 Live Now",
             "1v1 Duels to 100v100 Wars", "8 Nations · Real Doctrine", "6-Region Multiplayer Beta",
             "Deterministic Rust + Bevy", "All Footage Is Real In-Engine"]
    row = "".join(f"<span>{esc(t)}</span>" for t in items)
    return f'<div class="ticker" aria-hidden="true"><div class="ticker-track">{row}{row}</div></div>'


def price_pill():
    return """<div class="price-pill" data-sale-block>
  <span class="pp-badge" data-sale-badge>WINTER SALE · 75% OFF</span>
  <s data-price-regular>$24.99</s>
  <strong data-price-sale>$6.24</strong>
  <span class="pp-usd">USD · STEAM</span>
  <span class="sale-timer" data-countdown aria-label="Time remaining"></span>
</div>"""


def domain_deck():
    return """<div class="domain-deck reveal" data-domain-deck>
  <div class="domain-tabs" role="tablist" aria-label="Combat domains">
    <button class="domain-tab" type="button" role="tab" data-domain="rts" aria-selected="true"><span class="dt-num">01 // TAKEOVER</span><b>RTS ↔ FP</b></button>
    <button class="domain-tab" type="button" role="tab" data-domain="downtown" aria-selected="false"><span class="dt-num">02 // URBAN</span><b>Downtown CQB</b></button>
    <button class="domain-tab" type="button" role="tab" data-domain="armor" aria-selected="false"><span class="dt-num">03 // GROUND</span><b>Armor &amp; FLIR</b></button>
    <button class="domain-tab" type="button" role="tab" data-domain="air" aria-selected="false"><span class="dt-num">04 // AIR</span><b>F-35 &amp; Stealth</b></button>
    <button class="domain-tab" type="button" role="tab" data-domain="nuke" aria-selected="false"><span class="dt-num">05 // STRATEGIC</span><b>Tactical Nuke</b></button>
    <button class="domain-tab" type="button" role="tab" data-domain="naval" aria-selected="false"><span class="dt-num">06 // SEA</span><b>Fleets &amp; Subs</b></button>
  </div>
  <div class="domain-stage">
    <div class="domain-video">
      <video muted loop playsinline preload="none" poster="{root}assets/video/loops/loop_rts_fp_poster.jpg" aria-label="In-engine combat preview"></video>
      <span class="hud-tag" data-domain-tag>RTS ↔ FIRST-PERSON</span>
      <div class="domain-telemetry">
        <span>KEY <b data-d-key>[I] TAKEOVER</b></span>
        <span>OPTICS <b data-d-optics>NATO / 1ST-PERSON</b></span>
        <span>SCOPE <b data-d-scale>1V1 → 100V100</b></span>
      </div>
    </div>
    <div class="domain-info">
      <span class="kicker" data-domain-kicker>Instant direct control</span>
      <h3 data-domain-title>Command the front. Then pull the trigger yourself.</h3>
      <p data-domain-desc>Zoom smoothly from NATO APP-6 theater command over 100v100 formations straight into the turret, cockpit, goggles, or periscope of any individual unit — with zero loading screen.</p>
      <div class="domain-pills" data-domain-pills><span>Tanks &amp; IFVs</span><span>Infantry CQB</span><span>Apaches &amp; Jets</span><span>FPV Drones</span><span>Subs &amp; Ships</span></div>
    </div>
  </div>
</div>"""


def hero_dock():
    return """<div class="hero-dock" data-hero-dock role="tablist" aria-label="Combat preview modes">
  <div class="hero-dock-grid">
    <button class="hero-tile" type="button" role="tab" data-hero-tile="rts" aria-selected="true">
      <picture><source srcset="{root}assets/img/hero/dock_rts.webp" type="image/webp"><img src="{root}assets/img/hero/dock_rts.jpg" alt="RTS Takeover" width="800" height="450"></picture>
      <span>RTS Takeover</span>
    </button>
    <button class="hero-tile" type="button" role="tab" data-hero-tile="urban" aria-selected="false">
      <picture><source srcset="{root}assets/img/hero/dock_urban.webp" type="image/webp"><img src="{root}assets/img/hero/dock_urban.jpg" alt="Urban CQB" width="800" height="450"></picture>
      <span>Urban CQB</span>
    </button>
    <button class="hero-tile" type="button" role="tab" data-hero-tile="airnaval" aria-selected="false">
      <picture><source srcset="{root}assets/img/hero/dock_airnaval.webp" type="image/webp"><img src="{root}assets/img/hero/dock_airnaval.jpg" alt="Air &amp; Naval" width="800" height="450"></picture>
      <span>Air &amp; Naval</span>
    </button>
  </div>
  <div class="hero-dock-track" aria-hidden="true">
    <i class="on" data-dock-ind="rts"></i>
    <i data-dock-ind="urban"></i>
    <i data-dock-ind="airnaval"></i>
  </div>
</div>"""


def spec_strip():
    return """<div class="spec-strip" aria-label="Build overview">
  <div class="wrap spec-strip-grid">
    <div class="spec-cell"><span>Status</span><b><i class="dot" aria-hidden="true"></i>Build 6.6.11 Live</b></div>
    <div class="spec-cell"><span>Battle Scale</span><b>1v1 → 100v100 + FP</b></div>
    <div class="spec-cell"><span>Order of Battle</span><b>8 Nations · 21 Classes</b></div>
    <div class="spec-cell"><span>Platforms</span><b>Win &amp; Native Linux</b></div>
    <div class="spec-cell sale" data-sale-block><span>Winter Sale · 75% Off</span><b data-countdown>Ends Jan 4</b></div>
    <div class="spec-cell" data-post-sale hidden><span>Early Access</span><b>$24.99 · Offline + MP</b></div>
  </div>
</div>"""


def bento_grid():
    cards = [
        ("span-7", "shot08", "01 // INSTANT TAKEOVER", "Command the theater — press [I] to fight yourself",
         "Jump straight from NATO command view into any tank turret, rifle sight, Apache cockpit, FPV drone headset, or submarine periscope with zero loading screen."),
        ("span-5", "shot01", "02 // MULTI-STOREY URBAN", "Downtown skyscraper warfare",
         "Breach sunlit high-rise canyons, fight around HESCO bunkers, dragon's teeth, and tank traps across clear armor lanes."),
        ("span-5", "shot07", "03 // BALLISTICS & FLIR", "Exact armor plates, ERA & wet PBR storms",
         "Commander, Gunner & Loader seats with laser rangefinder, APFSDS/HE, Trophy APS, and White-Hot / Black-Hot thermal optics."),
        ("span-7", "shot05", "04 // SIX GENERATIONS OF AIR", "F-35 stealth, volumetric clouds & Apaches",
         "Real aerodynamic banking through 3D volumetric clouds and live radar SAM networks — bombs separate off bays and rails on camera."),
        ("span-4", "shot03", "05 // STRATEGIC TIER", "Tactical nukes with real counterplay",
         "Both sides receive the launch warning: scatter armor, intercept the bomber, or sever the command link to scrub impact."),
        ("span-4", "shot10", "06 // DRONE & EW DUEL", "FPV & fiber-optic strike drones",
         "Radio jammers cut wireless drones mid-flight; wired fiber-optic drones ride straight through EW bubbles."),
        ("span-4", "shot11", "07 // CONTESTED SEAS", "Carriers, destroyers & submarines",
         "Launch jets off carrier decks, ride dynamic swells, and fire torpedoes from periscope depth while holding the sea-lane uplink."),
        ("span-6", "shot16", "08 // 9 DYNAMIC THEATERS", "1v1 duels to 100v100 total war",
         "Single-size dynamic theaters scaling cleanly across 8 nations, 21 hero vehicle classes, and full Battle Archive replays."),
        ("span-6", "shot12", "09 // DETERMINISTIC ENGINE", "Rust + Bevy · Windows & native Linux",
         "Fixed-point integer simulation with zero dice rolls — identical lockstep hashes across Windows and native Linux cross-play."),
    ]
    return '<div class="bento">' + "".join(
        f'<article class="bento-card {sp} reveal"><img class="bento-bg" src="{{root}}assets/img/shots/{sid}_thumb.webp" alt="{esc(t)}" width="1280" height="720" loading="lazy">'
        f'<span class="bento-tag">{tag}</span><h3>{esc(t)}</h3><p>{esc(d)}</p></article>'
        for sp, sid, tag, t, d in cards
    ) + '</div>'


def scale_sim():
    return """<div class="scale-sim reveal" data-scale-sim>
  <div class="scale-tabs" role="tablist" aria-label="Battle scale">
    <button class="scale-tab" type="button" role="tab" data-scale="1v1" aria-selected="false"><span class="st-k">TACTICAL</span><b>1v1 Duel</b></button>
    <button class="scale-tab" type="button" role="tab" data-scale="10v10" aria-selected="false"><span class="st-k">COMBINED ARMS</span><b>10v10 Skirmish</b></button>
    <button class="scale-tab" type="button" role="tab" data-scale="30v30" aria-selected="false"><span class="st-k">OPERATIONAL</span><b>30v30 Front</b></button>
    <button class="scale-tab" type="button" role="tab" data-scale="100v100" aria-selected="true"><span class="st-k">TOTAL WAR</span><b>100v100 Theater</b></button>
  </div>
  <div class="scale-stage">
    <div class="scale-img">
      <img src="{root}assets/img/shots/shot16_thumb.webp" alt="ORDNIX battle scale preview" width="1280" height="720" loading="lazy">
      <span class="hud-tag" data-scale-badge>100v100 TOTAL WAR</span>
    </div>
    <div class="scale-info">
      <span class="kicker" style="margin-bottom:2px">9 Dynamic World Theaters</span>
      <h3 data-scale-title>Theater-scale World War 3</h3>
      <p data-scale-desc>Nine Dynamic World Theaters built on deterministic fixed-point Rust + Bevy simulation — zoom out for NATO map command or dive straight into one rifleman.</p>
      <div class="scale-metrics" data-scale-metrics>
        <div class="scale-metric"><span>Commanders</span><b>200 Active</b></div>
        <div class="scale-metric"><span>Domains</span><b>All-Domain</b></div>
        <div class="scale-metric"><span>Theater</span><b>Full Dynamic</b></div>
        <div class="scale-metric"><span>Tempo</span><b>Total war</b></div>
      </div>
    </div>
  </div>
</div>"""


def armoury_deck():
    return f"""<div class="armoury-deck reveal" data-armoury-deck>
  <div class="armoury-tabs" role="tablist" aria-label="Armoury subsystems">
    <button class="armoury-tab" type="button" role="tab" data-armoury-tab="turret" aria-selected="true">Turrets &amp; RWS</button>
    <button class="armoury-tab" type="button" role="tab" data-armoury-tab="armor" aria-selected="false">Armor &amp; APS</button>
    <button class="armoury-tab" type="button" role="tab" data-armoury-tab="optics" aria-selected="false">Optics &amp; FLIR</button>
    <button class="armoury-tab" type="button" role="tab" data-armoury-tab="ew" aria-selected="false">EW &amp; SATCOM</button>
    <button class="armoury-tab" type="button" role="tab" data-armoury-tab="skins" aria-selected="false">768 Finishes</button>
  </div>
  <div class="armoury-stage">
    <div class="armoury-info">
      <span class="kicker" style="margin-bottom:2px">Build 6.6.11 · Live 3D Hangar Deck</span>
      <h3 data-armoury-title>Stabilized turrets, RWS &amp; missile pods</h3>
      <p data-armoury-desc>Equip remote weapon stations, coaxial upgrades, dual-mode ATGM pods, and main gun enhancements across 21 articulated hero vehicle classes.</p>
      <div class="armoury-chips" data-armoury-chips><span>RWS Turrets</span><span>ATGM Pods</span><span>SK-CR (Offline, Zero MTX)</span><span>MP-CR (Online Only)</span></div>
      <div class="cta-row" style="margin-top:12px"><a class="btn btn-sm" data-link="steam-news" href="{STEAM_NEWS}">Build 6.6.11 Notes</a><a class="btn btn-sm btn-primary" data-steam="armoury" href="{STEAM}">{I['play']}<span data-sale-cta>Play on Steam</span></a></div>
    </div>
    <div class="armoury-visual">
      <img src="{{root}}assets/img/shots/shot08_thumb.webp" alt="3D Armoury preview" width="1280" height="720" loading="lazy">
      <span class="hud-tag" data-armoury-tag>FIREPOWER // RWS &amp; TURRETS</span>
    </div>
  </div>
</div>
<div class="armoury-stats reveal">
  <div class="armoury-stat"><b>6,400+</b><span>Hardware upgrades</span></div>
  <div class="armoury-stat"><b>768</b><span>Skins &amp; finishes</span></div>
  <div class="armoury-stat"><b>21</b><span>Hero vehicle classes</span></div>
  <div class="armoury-stat"><b>9</b><span>Dynamic World Theaters</span></div>
</div>"""


def nation_deck():
    short = {"US": "USA", "UK": "U.K.", "CA": "Canada", "TR": "Turkey", "RU": "Russia", "CN": "China", "KR": "S. Korea", "KP": "N. Korea"}
    tabs = "".join(
        f'<button class="nation-tab" type="button" role="tab" data-nation-btn="{c}" aria-selected="{"true" if c == "US" else "false"}">'
        f'<b>{c}</b><span>{esc(short.get(c, n))}</span></button>'
        for c, n, _ in NATIONS
    )
    return f"""<div class="nation-deck reveal" data-nation-deck>
  <div class="nation-tabs" role="tablist" aria-label="Playable nations">{tabs}</div>
  <div class="nation-dossier">
    <div class="nation-watermark" data-nation-wm aria-hidden="true">US</div>
    <div class="nation-main">
      <span class="kicker" data-nation-role style="margin-bottom:6px">All-Domain Expeditionary</span>
      <h3 data-nation-name>United States</h3>
      <p data-nation-desc>Balanced combined-arms powerhouse pairing networked Abrams armor, dominant 5th-gen stealth air wings, AH-64E Apaches, and Ford-class carrier strike groups.</p>
      <div class="nation-units" data-nation-units><span>M1A2 Abrams SEP v3</span><span>M2A4 Bradley</span><span>M109A7 Paladin</span><span>F-35 / F-16C</span><span>AH-64E Apache</span></div>
    </div>
    <div class="nation-bars" data-nation-bars>
      <div class="cap-row"><div class="cap-head"><span>Armor</span><b>92</b></div><div class="cap-bar"><i style="width:92%"></i></div></div>
      <div class="cap-row"><div class="cap-head"><span>Air Power</span><b>98</b></div><div class="cap-bar"><i style="width:98%"></i></div></div>
      <div class="cap-row"><div class="cap-head"><span>Artillery</span><b>86</b></div><div class="cap-bar"><i style="width:86%"></i></div></div>
      <div class="cap-row"><div class="cap-head"><span>Naval &amp; Subs</span><b>96</b></div><div class="cap-bar"><i style="width:96%"></i></div></div>
      <div class="cap-row"><div class="cap-head"><span>Drones &amp; EW</span><b>90</b></div><div class="cap-bar"><i style="width:90%"></i></div></div>
    </div>
  </div>
</div>"""


def velocity_timeline():
    return """<div class="timeline reveal">
  <article class="tl-card">
    <div class="tl-head"><span>Build 6.6.3</span><span>Shipped</span></div>
    <h3>Far-view FPS roughly doubled</h3>
    <ul>
      <li>Massive rendering optimization across full 100v100 vistas.</li>
      <li>Eliminated third-party Windows overlay/handle-check crashes.</li>
      <li>Lock-free guard-page handling for rock-solid launches.</li>
    </ul>
  </article>
  <article class="tl-card">
    <div class="tl-head"><span>Builds 6.6.4 – 6.6.6</span><span>Shipped</span></div>
    <h3>Zero stalls &amp; cross-OS parity</h3>
    <ul>
      <li>Removed blocking main-thread pauses during intense combat.</li>
      <li>Deferred Vulkan pipeline cache writes out of firefights.</li>
      <li>Redesigned Multiplayer Hub across 6 global relay regions.</li>
    </ul>
  </article>
  <article class="tl-card live">
    <div class="tl-head"><span>Build 6.6.11</span><span>Live Now</span></div>
    <h3>3D Armoury &amp; 9 Dynamic Theaters</h3>
    <ul>
      <li>6,400+ deterministic upgrades &amp; 768 Carbon-Gold skins.</li>
      <li>21 articulated hero vehicle classes across 8 nations.</li>
      <li>Windows &amp; Native Linux cross-play Multiplayer Beta live.</li>
    </ul>
  </article>
</div>"""


def cta_band(title="The front won't hold itself.", lead="Live now on Steam Early Access for Windows &amp; native Linux — jump into Build 6.6.11 today.", tag="cta"):
    return f"""<section class="cta-band" style="{bg('assets/img/shots/shot11.webp')}"><div class="wrap reveal">
  <span class="kicker">Build 6.6.11 · Live on Steam Early Access</span><h2>{title}</h2><p class="lead">{lead}</p>
  <div class="cta-row"><a class="btn btn-primary btn-lg" data-steam="{tag}" href="{STEAM}">{I['play']}<span data-sale-cta>Play on Steam</span></a>
  <a class="btn btn-lg" data-link="discord" href="{DISCORD}" hidden>{I['discord']}<span>Join Discord</span></a>
  <a class="btn btn-lg" data-link="reddit" href="{REDDIT}" hidden>{I['reddit']}<span>u/ORDNIX</span></a></div></div></section>"""


def page_hero(crumb, kicker, title, lead, img):
    grad = "linear-gradient(90deg,rgba(5,8,10,.94) 0%,rgba(5,8,10,.62) 55%,rgba(5,8,10,.35) 100%),linear-gradient(180deg,rgba(5,8,10,.1) 55%,#05080a 100%)"
    return f"""<section class="page-hero" style="{bg(img, grad)}"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{{root}}">ORDNIX</a><span aria-hidden="true">/</span><span>{crumb}</span></nav>
  <span class="kicker">{kicker}</span><h1>{title}</h1><p class="lead">{lead}</p></div></section>"""


def features_grid():
    return "".join(f'<article class="panel hover reveal"><span class="feature-num">0{i}</span><div class="icon">{I[ic]}</div>'
                   f'<h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for i, (ic, t, d) in enumerate(FEATURES, 1))


def nations_grid():
    return "".join(f'<div class="panel nation reveal"><div class="code">{c}</div><div class="name">{n}</div><p>{esc(d)}</p></div>'
                   for c, n, d in NATIONS)


def modes_grid():
    return "".join(f'<article class="panel hover reveal"><span class="status-pill {pc}">{esc(badge)}</span><div class="icon">{I[ic]}</div><h3>{esc(t)}</h3><p>{esc(d)}</p></article>'
                   for ic, badge, pc, t, d in MODES)


def tiers_row():
    bars = "".join(f'<div class="tier reveal" role="listitem"><div class="bar" style="--h:{h}px;--c:{c}"></div><b style="color:{c}">{n}</b><span>{m}</span></div>'
                   for n, m, c, h in TIERS)
    return f'<div class="tiers" role="list" aria-label="Ranked tiers">{bars}</div>'


# ------------------------------------------------------------------ pages
def home():
    strip = "".join(shot_btn(s) for s in ("shot01", "shot05", "shot06", "shot08", "shot11", "shot16"))
    ld = json.dumps({"@context": "https://schema.org", "@type": "VideoGame", "name": "ORDNIX", "url": DOMAIN + "/",
                     "description": "Command World War 3 at theater scale (1v1 to 100v100), then jump straight into first-person direct control of any tank, jet, Apache, FPV drone, ship, submarine, or soldier.",
                     "genre": ["Real-time strategy", "Wargame", "First-person shooter"], "gamePlatform": "PC",
                     "operatingSystem": ["Windows", "Linux"],
                     "applicationCategory": "Game", "image": DOMAIN + "/assets/img/og_card.jpg",
                     "offers": {"@type": "Offer", "price": "24.99", "priceCurrency": "USD", "url": STEAM},
                     "author": {"@type": "Person", "name": "Selman Demiray"}, "publisher": {"@type": "Person", "name": "Selman Demiray"},
                     "sameAs": [STEAM, DISCORD, REDDIT]})
    body = f"""<section class="hero" aria-label="ORDNIX">
  <div class="hero-media">
    <picture class="hero-art">
      <source media="(max-width: 640px)" srcset="{{root}}assets/img/hero/hero_keyart_mobile.webp" type="image/webp">
      <source media="(max-width: 640px)" srcset="{{root}}assets/img/hero/hero_keyart_mobile.jpg" type="image/jpeg">
      <source srcset="{{root}}assets/img/hero/hero_keyart_4k.webp" type="image/webp">
      <img src="{{root}}assets/img/hero/hero_keyart_4k.jpg" alt="ORDNIX coastal combined-arms battlefield with F-35, Abrams tanks, and carrier strike group" width="3528" height="1984" fetchpriority="high">
    </picture>
    <video class="hero-live-video" muted loop playsinline preload="none" aria-hidden="true"></video>
  </div>
  <span class="hero-art-tag">Promotional key art</span>
  <button class="hero-live-pill" type="button" data-hero-reset hidden><i class="dot" aria-hidden="true"></i>Live in-engine · Back ×</button>
  <span class="hero-tick tl" aria-hidden="true"></span><span class="hero-tick tr" aria-hidden="true"></span>
  <span class="hero-tick bl" aria-hidden="true"></span><span class="hero-tick br" aria-hidden="true"></span>
  <div class="hero-body">
    <div class="hero-copy">
      <h1 class="hero-h1">Command the front.<br>Pull the trigger.</h1>
      <p class="hero-sub">1v1 to 100v100 WW3 RTS + instant first-person takeover · Windows &amp; native Linux</p>
      <div class="hero-cta-row">
        <span class="btn-sale-wrap">
          <a class="btn btn-primary btn-lg" data-steam="hero" href="{STEAM}"><span data-sale-hero-cta>Deploy on Steam · $6.24</span></a>
          <span class="sale-badge-float" data-sale-badge-float>75% OFF</span>
        </span>
        <button class="btn btn-lg btn-trailer" type="button" data-trailer="1">{I['play']}<span>Watch Trailer</span></button>
      </div>
      <p class="hero-trust" data-sale-block><s data-price-regular>$24.99</s> <b data-price-sale>$6.24</b> · Steam Winter Sale ends Jan 4 · Steam 2-hr refund eligible</p>
      <p class="hero-trust" data-post-sale hidden>Offline Skirmish &amp; 6-Region Multiplayer Beta · Steam 2-hr refund eligible</p>
    </div>
    {hero_dock()}
  </div>
</section>
{spec_strip()}
<section class="section band band-gunmetal" id="features"><div class="wrap">
  {section_head("All-domain warfare", "Every arm of a modern war", "Nine pillars fused into one deterministic fixed-point Rust + Bevy simulation — every frame captured directly in-engine at 4K UHD.")}
  {bento_grid()}
</div></section>
<section class="section band band-photo" id="showcase" style="background-image:url('{{root}}assets/img/shots/shot01_thumb.webp')"><div class="wrap">
  {section_head("Live 1080p60 showcase", "Command ↔ Direct Control", "Switch combat domains below to watch real 8K-supersampled 1080p60 in-engine loops across land, urban canyons, storms, stealth air, nuclear release, and sea.")}
  {domain_deck()}
  <div class="stats reveal" style="margin-top:30px"><div class="stat"><b>8</b><span>Nations</span></div><div class="stat"><b>21</b><span>Hero vehicle classes</span></div><div class="stat"><b>100v100</b><span>Largest battles</span></div><div class="stat"><b>9</b><span>Dynamic World Theaters</span></div></div>
</div></section>
<section class="section band band-titanium" id="scale"><div class="wrap">
  {section_head("Battle scale explorer", "From 1v1 duels to 100v100 wars", "Click any scale tier to see how the same deterministic front expands across 9 Dynamic World Theaters.")}
  {scale_sim()}
  <div style="margin-top:clamp(48px,6vw,78px)" id="armoury">
    {section_head("Build 6.6.11 // Live hangar", "The 3D Armoury", "Inspect the five core upgrade pillars powering 6,400+ deterministic parts and 768 finishes on a live satin-epoxy turntable.")}
    {armoury_deck()}
  </div>
</div></section>
<section class="section band band-maritime" id="nations" style="background-image:url('{{root}}assets/img/hero_panorama.webp')"><div class="wrap">
  {section_head("Order of battle", "Eight nations, real doctrine", "Select any nation to inspect its verified doctrinal profile, signature units, and real roster gaps.")}
  {nation_deck()}
</div></section>
<section class="section tight band band-cinema" id="media"><div class="wrap">
  {section_head("Intel // Media", "Watch both Dec 2026 trailers", "1080p60 real in-engine gameplay mastered from 8K captures — zero paint-overs, zero CGI.")}
  <div class="grid g2">{trailer_card(1, "Trailer 01 · Theater & FP · 0:46", T1_CAP)}{trailer_card(2, "Trailer 02 · Fleet & Downtown · 0:39", T2_CAP)}</div>
  <div class="gallery small" style="margin-top:14px">{strip}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn" href="{{root}}media/">Filter all 16 4K screenshots</a><a class="btn" href="{{root}}press/">Press &amp; creator kit</a></div>
</div></section>
<section class="section band band-ops" id="modes"><div class="wrap">
  {section_head("Operations", "Live now vs. locked during Beta", "Transparent status on every mode in Build 6.6.11.")}
  <div class="grid g3">{modes_grid()}</div>
  <div class="note reveal" style="margin-top:22px"><b>Ranked 6v6 Roadmap:</b> Seven tiers (IRON to WARLORD), eight-week seasons, deterministic hash arbitration, and Windows platform security checks unlock once Multiplayer Beta completes. <a href="{{root}}game/#ranked">Full Ranked roadmap</a> · <a href="{{root}}support/#eligibility">Check PC eligibility</a>.</div>
  <div style="margin-top:clamp(44px,6vw,72px)" id="updates">
    {section_head("Rapid Early Access velocity", "Shipped in the Build 6.6 cycle", "Frequent public patch notes tied to every Steam BuildID across Windows and native Linux.")}
    {velocity_timeline()}
    <div class="cta-row" style="margin-top:22px"><a class="btn" data-link="steam-news" href="{STEAM_NEWS}">Read patch notes on Steam</a><a class="btn" href="{{root}}legal/third-party/">AI &amp; third-party disclosure</a></div>
  </div>
</div></section>
<section class="section tight band band-intel" id="requirements"><div class="wrap">
  <div class="intel-grid">
    <div>
      {section_head("Hardware", "System requirements")}
      <div class="panel reveal" style="padding:10px 16px">{req_table()}</div>
    </div>
    <div id="faq">
      {section_head("Field manual", "Questions, answered")}
      <div class="faq reveal">{faq_items(["what-is-ordnix", "price", "direct-control", "multiplayer-modes", "platforms", "ai"])}</div>
      <div class="cta-row" style="margin-top:18px"><a class="btn" href="{{root}}support/#faq">All answers</a><a class="btn" href="{{root}}support/">Support</a></div>
    </div>
  </div>
</div></section>
{cta_band()}"""
    return page("", "ORDNIX — Command World War 3 & Jump Into Any Unit", "Theater-scale WW3 RTS + instant first-person direct control of tanks, jets, Apaches, FPV drones, ships, subs & infantry. Live on Steam Early Access for Windows & native Linux.",
                "home", body, 0, lightbox=True, extra_head=(
                    '<link rel="preload" as="image" media="(max-width: 640px)" href="{root}assets/img/hero/hero_keyart_mobile.webp" type="image/webp" fetchpriority="high">\n'
                    '<link rel="preload" as="image" media="(min-width: 641px)" href="{root}assets/img/hero/hero_keyart_4k.webp" type="image/webp" fetchpriority="high">\n'
                    f'<script type="application/ld+json">{ld}</script>\n'
                ))


def game():
    body = f"""{page_hero("Game", "The game // Build 6.6.11", "Command the theater. Fight in the seat.", "1v1 duels to 100v100 combined-arms wars with instant first-person takeover, multi-storey Downtown cities, a live 3D Armoury, and Windows &amp; native Linux cross-play.", "assets/img/shots/shot01.webp")}
<section class="section" id="overview"><div class="wrap"><div class="split">
  <div class="reveal"><span class="kicker">Overview</span><h2>Two games fused into one simulation</h2>
    <p class="lead">Run the entire front with NATO symbology — then press a key to step straight into any tank turret, rifle sight, Apache cockpit, FPV drone goggles, or submarine periscope.</p>
    <p class="prose">Built on a deterministic fixed-point <b>Rust + vendored Bevy</b> simulation, every shell, armor plate, optical sensor, radar signature, and radio link is calculated in real time. Solo players get <b>Skirmish</b> (1v1 to 100v100) and <b>Duel Practice</b>; online players get the live <b>6-region Multiplayer Beta</b> with Windows and native Linux cross-play.</p></div>
  {frame("shot08", "First-person direct control")}</div></div></section>
<section class="section tight" id="features"><div class="wrap">{section_head("Capabilities", "Every arm of a modern war")}<div class="grid g4">{features_grid()}</div></div></section>
<section class="section" id="armoury"><div class="wrap">{section_head("Build 6.6.11 // Live hangar", "The 3D Armoury")}{armoury_deck()}</div></section>
<section class="section" id="air"><div class="wrap"><div class="split flip">{frame("shot03", "Strategic tier")}
  <div class="reveal"><span class="kicker">Ordnance, not effects</span><h2>Air power &amp; nukes with counterplay</h2>
    <p class="lead">Airstrikes fly on real airframes off a six-generation ladder, through live SAM envelopes that shoot them down, payload and all.</p>
    <ul class="bullets"><li><b>Authorize a tactical nuclear release</b> and both sides receive the launch warning.</li><li><b>Scatter, intercept the bomber,</b> or break the attacker's command link to scrub it.</li><li><b>Live 3D volumetric clouds</b> and F-35 / F-16C / AH-64E first-person cockpits.</li></ul></div></div></div></section>
<section class="section" id="naval"><div class="wrap">
  {section_head("The naval war", "Fleets, submarines and carriers", "Carriers launch and recover jets, destroyers fight in dynamic swells, and submarines stalk surface fleets from periscope depth.")}
  <div class="grid g3">{frame("shot11", "Carrier dawn ops")}{frame("shot14", "Periscope torpedo")}{frame("shot13", "Destroyer swell")}</div>
</div></section>
<section class="section" id="nations"><div class="wrap">{section_head("Order of battle", "Eight nations, real doctrine", "Real rosters with real gaps, plus 21 complete hero vehicle classes.")}{nation_deck()}</div></section>
<section class="section tight" id="modes"><div class="wrap">{section_head("Operations", "Live now vs. locked during Beta")}<div class="grid g3">{modes_grid()}</div></div></section>
<section class="section" id="ranked"><div class="wrap">
  {section_head("Ranked roadmap", "Locked while Multiplayer Beta runs", "When Ranked 6v6 unlocks, twelve human commanders compete on one deterministic Conquest ladder.")}
  <div style="margin-bottom:28px">{tiers_row()}</div>
  <div class="grid g2">
    <article class="panel reveal"><h3>One ladder, six a side</h3><p>A single 6v6 Conquest queue of twelve human commanders across curated theaters with civilian-casualty VP rules.</p></article>
    <article class="panel reveal"><h3>No AI fills a ranked seat at launch</h3><p>Twelve humans take the field or the match does not start. AI only replaces a dropped player at their rank.</p></article>
    <article class="panel reveal"><h3>Deterministic verification</h3><p>Full simulation-state hashes are compared across clients. Desyncs void the match instead of moving rating.</p></article>
    <article class="panel reveal"><h3>Eight-week seasons</h3><p>Soft rating drift at season roll; wins, peak rank, and earned Armoury cosmetics survive permanently.</p></article>
  </div>
  <div class="note reveal" style="margin-top:18px"><b>Platform security:</b> when Ranked opens, it requires Secure Boot, TPM, Memory Integrity and Kernel DMA Protection on Windows. <a href="{{root}}support/#eligibility">Check your PC</a>.</div>
</div></section>
<section class="section" id="early-access"><div class="wrap"><div class="split">
  <div class="reveal"><span class="kicker">Early Access, stated plainly</span><h2>What's live &amp; what's next</h2>
    <p class="lead">Build 6.6.11 is live now across Windows and native Linux, backed by frequent versioned patch notes tied to every Steam BuildID.</p>
    <ul class="bullets"><li><b>Live now:</b> Skirmish (1v1–100v100), instant first-person control, 9 Dynamic World Theaters, Downtown urban warfare, 3D Armoury, replays, and 6-region MP Beta.</li><li><b>Coming next:</b> Ranked 6v6, Zombies, Fight Against AI Model, spoken tactical voice lines (0/357), and 7 infantry-only controller bindings.</li></ul></div>
  {frame("shot05", "In-engine ultra capture")}</div></div></section>
{cta_band(tag="game-cta")}"""
    return page("game", "The game: ORDNIX (Build 6.6.11)", "Instant first-person takeover, 9 Dynamic World Theaters, live 3D Armoury, 8 nations, Multiplayer Beta, and Windows/Linux details for ORDNIX.", "game", body, 1)


def media():
    gal = "".join(shot_btn(s["id"]) for s in SHOTS)
    filters = "".join(
        f'<button class="chip" type="button" data-shot-filter="{k}" aria-pressed="{"true" if k == "all" else "false"}">{label}</button>'
        for k, label in [("all", "All (16)"), ("urban", "Downtown & CQB"), ("armor", "Armor & Ground"),
                         ("air", "Air & Nukes"), ("naval", "Naval & Subs"), ("command", "Theater Command")]
    )
    body = f"""{page_hero("Media", "Media // Dec 2026 8K Masters", "Trailers & screenshots", "Every video and screenshot is real in-engine footage from ORDNIX, mastered from 8K captures.", "assets/img/shots/shot06.webp")}
<section class="section" id="trailers"><div class="wrap">
  {section_head("Trailers", "Watch the war")}
  <div class="player reveal" data-player="1">
    <div class="tabs" style="padding:12px 12px 0" role="tablist"><button class="tab" type="button" role="tab" data-tab="1">Trailer 01 · Theater &amp; FP</button><button class="tab" type="button" role="tab" data-tab="2">Trailer 02 · Fleet &amp; Downtown</button></div>
    <video controls playsinline preload="none"></video>
    <div class="player-meta"><span data-meta></span><span><a href="{{root}}assets/video/ordnix_trailer1_1080p.mp4" download>{I['dl']} Trailer 01</a> · <a href="{{root}}assets/video/ordnix_trailer2_1080p.mp4" download>{I['dl']} Trailer 02</a></span></div>
  </div>
  <div class="grid g2" style="margin-top:18px">
    <div class="panel reveal"><span class="tag">Trailer 01 · Theater &amp; First-Person · 0:46</span><p>Command view zooming straight into first-person unit takeover, Downtown urban warfare, storm armor duel, FPV drone strike, and naval combat.</p></div>
    <div class="panel reveal"><span class="tag">Trailer 02 · Fleet &amp; Downtown · 0:39</span><p>Sunlit Downtown skyline, carrier catapult launch, AH-64E Apache canyon run, destroyer action, and submarine torpedo kill.</p></div>
  </div>
</div></section>
<section class="section tight" id="screenshots"><div class="wrap">
  {section_head("Screenshots", "16 frames across every domain", "Filter by combat domain or select any frame to inspect full-size. Arrow keys and swipe navigate.")}
  <div class="gallery-filters" role="group" aria-label="Filter screenshots">{filters}</div>
  <div class="gallery">{gal}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn btn-primary" href="{{root}}press/ordnix_presskit.zip" download>{I['dl']}<span>Download Press Kit (ZIP)</span></a><a class="btn" href="{{root}}press/">Press &amp; creator info</a></div>
</div></section>
{cta_band(tag="media-cta")}"""
    return page("media", "Media: ORDNIX trailers and 16 screenshots", "Watch both Dec 2026 trailers and browse 16 8K-mastered in-engine screenshots from ORDNIX: Downtown cities, first-person combat, F-35s, Apaches, armor, fleets, and submarines.", "media", body, 1, lightbox=True)


def support():
    cats = "".join(f'<button class="chip" type="button" data-cat-filter="{k}" aria-pressed="{"true" if k == "all" else "false"}">{n}</button>' for k, n in FAQ_CATS)
    cards = [("faq", "FAQ", "Answers to the questions players ask most."), ("start", "Getting started", "From first launch to your first battle."),
             ("multiplayer", "Multiplayer Beta", "6-region relay mesh & friend invites."), ("eligibility", "Ranked eligibility", "Interactive PC readiness checker."),
             ("troubleshooting", "Troubleshooting", "Startup, performance, online fixes."), ("requirements", "System requirements", "Windows & native Linux specs."),
             ("controls", "Controls & accessibility", "Controller, Steam Deck and options."), ("contact", "Contact", "Discord, Steam discussions & Reddit.")]
    nav = "".join(f'<a class="panel hover reveal" href="#{i}"><h3>{t}</h3><p>{d}</p></a>' for i, t, d in cards)
    checks = [("secureboot", "Secure Boot", "On", "Press Win+R and run <span class='ui'>msinfo32</span>: <i>Secure Boot State</i> must read <b>On</b>. Enabled in your PC's UEFI/BIOS settings."),
              ("tpm", "TPM", "Ready", "Press Win+R and run <span class='ui'>tpm.msc</span>: the status must read <i>The TPM is ready for use</i>."),
              ("hvci", "Memory Integrity", "On", "Windows Security → Device security → Core isolation details → <b>Memory integrity</b> on."),
              ("dma", "Kernel DMA Protection", "On", "In <span class='ui'>msinfo32</span>, <i>Kernel DMA Protection</i> must read <b>On</b> (depends on hardware and firmware)."),
              ("clean", "No Test Mode or kernel debugger", "Clean", "ORDNIX won't start in Windows Test Mode or with a kernel debugger attached."),
              ("xp", "250 rated XP or prior ranked game", "Planned", "Applies once Ranked 6v6 unlocks after Multiplayer Beta.")]
    check_html = "".join(f'<label class="check"><input type="checkbox" data-req="{k}" data-label="{esc(t)}"><span><b>{t} · <span class="mono" style="color:var(--phos);font-size:.8em">{s}</span></b><small>{d}</small></span></label>' for k, t, s, d in checks)
    trouble = [
        ("t-start", "The game won't start or exits silently", "Builds 6.6.3–6.6.6 disabled strict handle-check crashes against third-party overlays and switched guard-page handling to lock-free code. Ensure Windows isn't in Test Mode, update your GPU driver (Vulkan 1.2 / DX12), and run Steam → ORDNIX → Properties → Installed Files → <i>Verify integrity of game files</i>."),
        ("t-legal", "A legal screen appears on launch", "That's <span class='ui'>ORDNIX — BEFORE YOU PLAY</span>. Press <span class='ui'>ACCEPT ALL &amp; CONTINUE</span> once and your acceptance persists until documents change."),
        ("t-perf", "Low frame rate or stalls", "Build 6.6.3 roughly doubled far-view FPS, and Builds 6.6.4–6.6.6 removed blocking main-thread stalls and deferred Vulkan pipeline cache writes out of combat. Pick a lower preset in <span class='ui'>OPTIONS</span> → <span class='ui'>GRAPHICS QUALITY</span> or enable FSR 3.1 / low-latency mode."),
        ("t-join", "My friend can't join in Multiplayer Beta", "Both players need Steam running, their own copy of ORDNIX, and the same build (let Steam update both Windows &amp; Linux clients). Invite directly from the redesigned <span class='ui'>MULTIPLAYER HUB</span> / Steam overlay."),
        ("t-family", "Family Shared copy refused online", "Online play verifies each Steam account owns the game. Skirmish still works offline."),
        ("t-ranked", "Ranked 6v6 is locked", "Ranked 6v6 (along with Zombies and AI Model battles) stays locked while Multiplayer Beta stabilizes."),
        ("t-linux", "Linux &amp; Vulkan checklist (GLIBC 2.39+)", "Native Linux builds require 64-bit GLIBC 2.39+ (e.g. Ubuntu 24.04+, Arch, Fedora 40+) and a Vulkan 1.2 driver (Mesa RADV/ANV or proprietary NVIDIA). If you encounter window/compositor quirks under Wayland, test launching with <code>WINIT_UNIX_BACKEND=x11 %command%</code> in Steam launch options. Offline Skirmish &amp; 6-region Multiplayer Beta both work natively on Linux today."),
        ("t-report", "Reporting a bug", "Share what happened on <a data-link='discord' href='" + DISCORD + "'>Discord</a> or the Steam Community discussions. Privacy-safe logs in <code>diagnostics/incident-*.log</code> contain only codes/offsets (no personal paths)."),
    ]
    trouble_html = "".join(f'<details id="{i}"><summary>{t}</summary><div class="ans"><p>{a}</p></div></details>' for i, t, a in trouble)
    body = f"""{page_hero("Support", "Support // Field manual", "How can we help?", "Updated for Build 6.6.11 (Windows &amp; native Linux). Search the FAQ, check Ranked readiness, or report a bug.", "assets/img/shots/shot12.webp")}
<section class="section tight"><div class="wrap"><div class="support-nav">{nav}</div></div></section>
<section class="section" id="faq"><div class="wrap">
  {section_head("FAQ", "Frequently asked questions")}
  <div class="faq-tools"><div class="search">{I['search']}<input id="faq-search" type="search" placeholder="Search the FAQ: Linux, Armoury, price, Multiplayer Beta…" aria-label="Search the FAQ"></div><div class="cta-row" role="group" aria-label="Categories">{cats}</div></div>
  <div class="faq">{faq_items()}</div><p class="faq-empty">No answers match that search. Try fewer words, or ask on <a data-link="discord" href="{DISCORD}">Discord</a> or <a data-link="steam-community" href="{COMMUNITY}">Steam discussions</a>.</p>
</div></section>
<section class="section" id="start"><div class="wrap">
  {section_head("Getting started", "From first launch to first battle")}
  <ol class="steps reveal">
    <li><b>Install from Steam.</b> Available now on Windows 10/11 64-bit and native Linux 64-bit (Early Access, Build 6.6.11).</li>
    <li><b>First launch.</b> Read and accept <span class="ui">ORDNIX — BEFORE YOU PLAY</span>.</li>
    <li><b>Jump into battle:</b> start <span class="ui">SKIRMISH</span> (1v1 to 100v100) or <span class="ui">DUEL PRACTICE</span>, and press the takeover key on any unit for instant first-person control.</li>
    <li><b>Customize in The Armoury:</b> spend match-earned <code>SK-CR</code> or <code>MP-CR</code> across 6,400+ upgrades and 768 skins.</li>
    <li><b>Graphics &amp; audio:</b> adjust presets, 1-frame low latency, FSR 3.1, and 4D audio device profiles inside <span class="ui">OPTIONS</span>.</li>
    <li><b>Photosensitivity:</b> <span class="ui">REDUCED FLASH</span> is ON by default. Read the <a href="{{root}}legal/health-and-safety/">Health and Safety Warning</a>.</li>
  </ol>
</div></section>
<section class="section" id="multiplayer"><div class="wrap">
  {section_head("Multiplayer Beta", "Play across Windows & Linux", "Live across a 6-region global relay mesh (North America, Europe, Asia-Pacific & Oceania) with ping-based routing and cross-OS determinism.")}
  <div class="grid g2">
    <div class="reveal"><h3 style="margin-bottom:14px">Getting into a match</h3><ol class="steps">
      <li><b>Same build &amp; own copy:</b> let Steam update both players (Windows and native Linux play together seamlessly).</li>
      <li><b>Open <span class="ui">MULTIPLAYER HUB</span>:</b> choose your region (automatic ping-based routing) and invite friends via Steam overlay.</li>
      <li><b>Fight &amp; earn <span class="ui">MP-CR</span>:</b> Multiplayer credits feed your isolated MP Armoury loadout.</li>
    </ol></div>
    <div class="reveal"><h3 style="margin-bottom:14px">Beta status</h3><ol class="steps">
      <li><b>Active now:</b> 6-region relay mesh, friend invites, Windows–Linux cross-play, and reconnect handling.</li>
      <li><b>Locked during Beta:</b> Ranked 6v6, Zombies, and Fight Against AI Model remain locked until Beta milestones clear.</li>
      <li><b>Follow updates:</b> check <a data-link="steam-news" href="{STEAM_NEWS}">Steam Patch Notes</a> or <a data-link="discord" href="{DISCORD}">Discord</a> for match tests.</li>
    </ol></div>
  </div>
</div></section>
<section class="section" id="eligibility"><div class="wrap">
  {section_head("Ranked eligibility", "Is your PC ready for Ranked 6v6?", "Ranked is locked during Multiplayer Beta. Tick each item to preview PC readiness — nothing leaves your browser.")}
  <div class="checker"><div class="reveal">{check_html}</div>
    <aside class="panel verdict reveal" aria-live="polite"><span class="kicker" style="margin:0">Status</span><div class="state no">Ranked: checking</div><div class="meter"><i></i></div><p class="detail" style="color:var(--dim);font-family:var(--body)"></p>
      <p class="mono" style="color:var(--faint);font-size:.72rem;letter-spacing:.08em;margin-top:14px">Skirmish and 6-region Multiplayer Beta need none of these checks on Windows or native Linux. Linux/SteamOS Ranked attestation is still being evaluated.</p></aside></div>
</div></section>
<section class="section" id="troubleshooting"><div class="wrap">{section_head("Troubleshooting", "Common problems and fixes")}<div class="faq reveal">{trouble_html}</div></div></section>
<section class="section tight" id="requirements"><div class="wrap">{section_head("Hardware", "System requirements (Windows & Linux)")}<div class="panel reveal" style="padding:10px 16px">{req_table()}</div></div></section>
<section class="section tight" id="controls"><div class="wrap">
  {section_head("Controls & accessibility", "Play your way")}
  <div class="grid g3">
    <div class="panel reveal"><div class="icon">{I['gamepad']}</div><h3>Controller and touch</h3><p>Controller and touch input are supported. Note: 7 infantry-only shortcuts (lean, fire mode, NVG, flashlight, ping, minimap) are still pending gamepad mapping.</p></div>
    <div class="panel reveal"><div class="icon">{I['deck']}</div><h3>Linux &amp; Steam Deck</h3><p>Native Linux 64-bit depot ships directly on Steam with Win–Linux cross-play. Steam Deck isn't Verified yet.</p></div>
    <div class="panel reveal" id="accessibility"><div class="icon">{I['eye']}</div><h3>Accessibility</h3><p>In <span class="ui">OPTIONS</span>: <span class="ui">REDUCED FLASH</span> (on by default), <span class="ui">UI SCALE</span>, and <span class="ui">MASTER VOLUME</span>.</p></div>
  </div>
</div></section>
<section class="section" id="contact"><div class="wrap">
  {section_head("Contact", "Talk to the front")}
  <div class="grid g3">
    <a class="panel hover reveal" data-link="discord" href="{DISCORD}" hidden><div class="icon">{I['discord']}</div><h3>Discord</h3><p>Live bug reports, Multiplayer Beta testing, and direct developer chat.</p></a>
    <a class="panel hover reveal" data-link="steam-community" href="{COMMUNITY}"><div class="icon">{I['chat']}</div><h3>Steam discussions</h3><p>Bug reports, feedback, and questions — the support channel named in the EULA.</p></a>
    <a class="panel hover reveal" data-link="reddit" href="{REDDIT}" hidden><div class="icon">{I['reddit']}</div><h3>Reddit (u/ORDNIX)</h3><p>Devlogs, updates, and Build 6.6.x technical breakdowns.</p></a>
  </div>
  <p class="reveal" data-support-email hidden style="margin-top:18px;color:var(--dim)">Email: <a href="#"></a></p>
</div></section>"""
    return page("support", "Support: ORDNIX (Build 6.6.11)", "ORDNIX support: updated Build 6.6.11 FAQ, Windows & native Linux specs, 6-region Multiplayer Beta guide, troubleshooting, and contact.", "support", body, 1)


def press():
    def mb(rel):
        p = SITE / rel
        return f"{p.stat().st_size / (1024 * 1024):.1f} MB" if p.exists() else ""
    ai_short = AI_TEXT.split(" No live generative AI")[0]
    zip_sz = mb("press/ordnix_presskit.zip")
    t1_sz = mb("assets/video/ordnix_trailer1_1080p.mp4")
    t2_sz = mb("assets/video/ordnix_trailer2_1080p.mp4")
    logo_sz = f"{(SITE / 'assets/img/brand/ordnix_lockup_1400.png').stat().st_size // 1024} KB"
    body = f"""{page_hero("Press", "Press & Creators", "Press kit", "Everything you need to cover or stream ORDNIX: facts, Dec 2026 trailers, 16 screenshots, logos, and free review keys.", "assets/img/shots/shot11_thumb.webp")}
<section class="section"><div class="wrap"><div class="split" style="align-items:start">
  <div class="reveal"><span class="kicker">Fact sheet</span><h2>ORDNIX at a glance</h2>
    <div class="panel" id="factsheet" style="padding:6px 16px"><div style="overflow-x:auto"><table class="spec"><tbody>
      <tr><th scope="row">Title</th><td>ORDNIX</td></tr><tr><th scope="row">Developer</th><td>Selman Demiray (independent)</td></tr><tr><th scope="row">Publisher</th><td>Selman Demiray</td></tr>
      <tr><th scope="row">Steam App ID</th><td>5121840</td></tr>
      <tr><th scope="row">Release</th><td>Live now — Steam Early Access (Build 6.6.11)</td></tr><tr><th scope="row">Platforms</th><td>Windows PC &amp; Native Linux (Steam)</td></tr><tr><th scope="row">Disk size</th><td>1 GB available space</td></tr><tr><th scope="row">Price</th><td>$24.99 USD / CDN$ 29.99<span data-sale-note> (75% off Winter Sale through Jan 4)</span></td></tr>
      <tr><th scope="row">Genre</th><td>Real-time strategy / wargame / first-person direct control</td></tr>
      <tr><th scope="row">Players</th><td>Offline Solo vs AI (1v1 to 100v100); 6-region online Multiplayer Beta</td></tr>
      <tr><th scope="row">Website</th><td>https://ordnix.ca</td></tr><tr><th scope="row">Steam</th><td>{STEAM}</td></tr></tbody></table></div></div>
    <div class="cta-row" style="margin-top:14px"><button class="btn btn-sm" type="button" data-copy="#factsheet">Copy fact sheet</button><a class="btn btn-sm btn-primary" href="{{root}}press/ordnix_presskit.zip" download>{I['dl']}<span>Press kit ZIP ({zip_sz})</span></a></div></div>
  <div class="reveal"><span class="kicker">Description</span><h2>In one paragraph</h2>
    <div class="panel" id="shortdesc"><p style="color:var(--text)">Command World War 3 at theater scale from 1v1 duels to 100v100 wars — then jump seamlessly into first-person direct control of any tank, jet, Apache, FPV drone, warship, submarine, or soldier. Built on a deterministic Rust + Bevy simulation for Windows and native Linux, with 9 Dynamic World Theaters, multi-storey Downtown cities, a live 3D Armoury (6,400+ upgrades, 768 skins), real ballistics, trenches, and tactical nukes.</p></div>
    <div class="cta-row" style="margin-top:14px"><button class="btn btn-sm" type="button" data-copy="#shortdesc">Copy description</button></div>
    <ul class="bullets" style="margin-top:22px"><li><b>8 nations, 21 hero vehicle classes</b> — real rosters with real gaps.</li><li><b>9 Dynamic World Theaters</b> + multi-storey Downtown cities.</li><li><b>Live 3D Armoury:</b> 6,400+ upgrades and 768 skins.</li><li><b>6-region Multiplayer Beta</b> with Windows &amp; native Linux cross-play.</li><li><b>Monetized streaming welcome</b> under section 8 of the EULA (public-domain FluidSynth music).</li></ul></div>
</div></div></section>
<section class="section tight" id="creators"><div class="wrap">
  <div class="panel creator-box reveal">
    <span class="kicker">Streamers &amp; YouTubers</span>
    <h2>Request 2 free Steam keys</h2>
    <p class="lead">Covering RTS, wargames, sims, Linux gaming, or Rust/Bevy? Email, DM on Discord, or post on Steam Discussions with your channel link for 2 free Steam keys (solo Skirmish + Win/Linux Multiplayer Beta) — zero obligations, zero scripts, honest coverage welcome.</p>
    <div class="cta-row" style="margin-top:18px">
      <a class="btn btn-primary" data-press-email href="#" hidden>{I['chat']}<span>Request via Email</span></a>
      <a class="btn" data-link="discord" href="{DISCORD}" hidden>{I['discord']}<span>Request via Discord</span></a>
      <a class="btn" data-link="steam-community" href="{COMMUNITY}">{I['chat']}<span>Steam Discussions</span></a>
      <a class="btn" href="{{root}}press/ordnix_presskit.zip" download>{I['dl']}<span>Download Press Kit ({zip_sz})</span></a>
    </div>
  </div>
</div></section>
<section class="section tight"><div class="wrap">{section_head("Downloads", "Assets")}
  <div class="grid g3">
    <a class="panel hover reveal" href="{{root}}press/ordnix_presskit.zip" download><div class="icon">{I['dl']}</div><h3>Press kit ({zip_sz})</h3><p>16 screenshots (1080p JPG), Dec 14 Steam capsules, transparent logo, and updated Build 6.6.11 fact sheet.</p></a>
    <a class="panel hover reveal" href="{{root}}assets/video/ordnix_trailer1_1080p.mp4" download><div class="icon">{I['play']}</div><h3>Trailer 01 ({t1_sz})</h3><p>Theater &amp; FP — 1920x1080 at 60 fps, MP4, 0:46.</p></a>
    <a class="panel hover reveal" href="{{root}}assets/video/ordnix_trailer2_1080p.mp4" download><div class="icon">{I['play']}</div><h3>Trailer 02 ({t2_sz})</h3><p>Fleet &amp; Downtown — 1920x1080 at 60 fps, MP4, 0:39.</p></a>
    <a class="panel hover reveal" href="{{root}}assets/img/brand/ordnix_lockup_1400.png" download><div class="icon">{I['dl']}</div><h3>Logo ({logo_sz})</h3><p>PNG on transparency, 1400 px wide.</p></a>
    <a class="panel hover reveal" href="{{root}}media/#screenshots"><div class="icon">{I['ext']}</div><h3>4K Screenshot gallery</h3><p>Browse and download all 16 4K frames from the gallery.</p></a>
    <a class="panel hover reveal" href="{STEAM}" data-steam="press"><div class="icon">{I['play']}</div><h3>Steam page</h3><p>Store page, reviews, patch notes &amp; system requirements.</p></a>
  </div></div></section>
<section class="section tight"><div class="wrap"><div class="grid g2">
  <div class="panel reveal"><h3>Streaming, VODs &amp; music safety</h3><p>Welcome, including on monetized channels, under section 8 of the EULA. All music uses conventional FluidSynth renders of human-composed public-domain scores and signal-processed SFX — safe from commercial Content-ID/DMCA claims.</p></div>
  <div class="panel reveal"><h3>Transparent AI disclosure</h3><p>{esc(ai_short)} <a href="{{root}}legal/third-party/">Full disclosure</a>.</p></div>
</div></div></section>"""
    return page("press", "Press & Creator Kit: ORDNIX", "ORDNIX press kit (Build 6.6.11): fact sheet, trailers, 16 screenshots, logos, capsules, and free creator keys.", "press", body, 1)


def play():
    strip = "".join(shot_btn(s, num=False) for s in ("shot01", "shot06", "shot08", "shot09", "shot10", "shot16"))
    body = f"""<section class="hero" aria-label="ORDNIX">
  <div class="hero-media">
    <picture class="hero-art">
      <source media="(max-width: 640px)" srcset="{{root}}assets/img/hero/hero_keyart_mobile.webp" type="image/webp">
      <source media="(max-width: 640px)" srcset="{{root}}assets/img/hero/hero_keyart_mobile.jpg" type="image/jpeg">
      <source srcset="{{root}}assets/img/hero/hero_keyart_4k.webp" type="image/webp">
      <img src="{{root}}assets/img/hero/hero_keyart_4k.jpg" alt="ORDNIX coastal combined-arms battlefield with F-35, Abrams tanks, and carrier strike group" width="3528" height="1984" fetchpriority="high">
    </picture>
    <video class="hero-live-video" muted loop playsinline preload="none" aria-hidden="true"></video>
  </div>
  <span class="hero-art-tag">Promotional key art</span>
  <button class="hero-live-pill" type="button" data-hero-reset hidden><i class="dot" aria-hidden="true"></i>Live in-engine · Back ×</button>
  <span class="hero-tick tl" aria-hidden="true"></span><span class="hero-tick tr" aria-hidden="true"></span>
  <span class="hero-tick bl" aria-hidden="true"></span><span class="hero-tick br" aria-hidden="true"></span>
  <div class="hero-body">
    <div class="hero-copy">
      <h1 class="hero-h1">Command the front.<br>Pull the trigger.</h1>
      <p class="hero-sub">1v1 to 100v100 WW3 RTS + instant first-person takeover · Windows &amp; native Linux</p>
      <div class="hero-cta-row">
        <span class="btn-sale-wrap">
          <a class="btn btn-primary btn-lg" data-steam="landing-hero" href="{STEAM}"><span data-sale-hero-cta>Deploy on Steam · $6.24</span></a>
          <span class="sale-badge-float" data-sale-badge-float>75% OFF</span>
        </span>
        <button class="btn btn-lg btn-trailer" type="button" data-trailer="1">{I['play']}<span>Watch Trailer</span></button>
      </div>
      <p class="hero-trust" data-sale-block><s data-price-regular>$24.99</s> <b data-price-sale>$6.24</b> · Steam Winter Sale ends Jan 4 · Steam 2-hr refund eligible</p>
      <p class="hero-trust" data-post-sale hidden>Offline Skirmish &amp; 6-Region Multiplayer Beta · Steam 2-hr refund eligible</p>
    </div>
    {hero_dock()}
  </div>
</section>
<section class="section tight"><div class="wrap">
  <div class="proof">
    <article class="panel reveal"><div class="icon">{I['target']}</div><h3>Instant direct control</h3><p>Switch from theater command straight into any tank turret, rifle sight, Apache, jet, FPV drone, or submarine.</p></article>
    <article class="panel reveal"><div class="icon">{I['wrench']}</div><h3>3D Armoury &amp; 9 theaters</h3><p>6,400+ hardware upgrades, 768 skins, 21 hero vehicle classes, multi-storey Downtown cities, and 9 Dynamic World Theaters.</p></article>
    <article class="panel reveal"><div class="icon">{I['shield']}</div><h3>Offline + Win/Linux Beta</h3><p>Play offline Skirmish vs AI (zero DRM) or 6-region Multiplayer Beta cross-play on Windows &amp; native Linux.</p></article>
  </div>
  <p class="note reveal" style="margin-top:14px"><b>Early Access (Build 6.6.11):</b> Skirmish (1v1–100v100), Duel Practice, Battle Archive replays, and 6-region Multiplayer Beta are <b>LIVE</b>. Ranked 6v6, Zombies, and AI Model battles remain locked while Beta stabilizes. <a href="{{root}}">Full breakdown</a>.</p>
  <div class="grid g2" style="margin-top:14px">{trailer_card(1, "Trailer 01 · Theater & FP · 0:46", T1_CAP)}{trailer_card(2, "Trailer 02 · Fleet & Downtown · 0:39", T2_CAP)}</div>
  <div class="gallery small" style="margin-top:14px">{strip}</div>
</div></section>
<section class="section tight"><div class="wrap">
  <div class="faq reveal">{faq_items(["price", "direct-control", "single-player", "multiplayer-modes", "ai"])}</div>
  <div class="cta-row" style="margin-top:22px"><a class="btn" href="{{root}}game/">Explore the game</a><a class="btn" href="{{root}}support/#faq">All answers</a></div>
</div></section>
{cta_band(tag="landing-cta")}"""
    return page("play", "ORDNIX — Command WW3 & Jump Into Any Unit", "Live now on Steam Early Access (Build 6.6.11, Windows & native Linux): 100v100 RTS + instant first-person direct control.",
                "play", body, 1, noindex=True, lightbox=True, body_class="landing", extra_head=(
                    '<link rel="preload" as="image" media="(max-width: 640px)" href="{root}assets/img/hero/hero_keyart_mobile.webp" type="image/webp" fetchpriority="high">\n'
                    '<link rel="preload" as="image" media="(min-width: 641px)" href="{root}assets/img/hero/hero_keyart_4k.webp" type="image/webp" fetchpriority="high">\n'
                ))


def legal():
    frags = json.loads((SITE / "tools/legal_fragments.json").read_text(encoding="utf-8"))
    cards = "".join(f'<a class="panel hover reveal" href="{{root}}legal/{d["slug"]}/"><span class="tag">Version 4 · 2026-09-13</span><h3>{esc(d["nav"])}</h3><p>Read the full text.</p></a>' for d in frags)
    cards += '<a class="panel hover reveal" href="{root}legal/site-privacy/"><span class="tag">This website</span><h3>Website privacy</h3><p>What ordnix.ca stores (almost nothing) and your choices.</p></a>'
    body = f"""{page_hero("Legal", "Legal", "Legal notices", "The six documents the game shows before you play (version 4, 2026-09-13), the updated Dec 24, 2026 Steam AI disclosure, and this website's privacy notice.", "assets/img/hero_panorama.jpg")}
<section class="section"><div class="wrap"><div class="grid g3 legal-cards">{cards}</div>
<p class="note reveal" style="margin-top:22px">The game asks you to accept these documents on first launch (<span class="ui">ORDNIX — BEFORE YOU PLAY</span>). Steam also publishes them as ORDNIX's third-party EULA: <a href="{STEAM_EULA}" target="_blank" rel="noopener">store.steampowered.com/eula/5121840_eula_0</a>. If any copy here differs from the text shown in the game, the text in the game controls.</p>
</div></section>"""
    page("legal", "Legal: ORDNIX", "ORDNIX legal documents: EULA, Privacy Policy, Code of Conduct, Content Disclaimer, Health and Safety Warning and third-party/AI disclosure.", "legal", body, 1, trailer=False)
    for d in frags:
        toc = "".join(f'<li><a href="#{sid}">{esc(t)}</a></li>' for sid, t in d["toc"])
        extra = ""
        if d["slug"] == "eula":
            extra = f'<p class="note" style="margin:0 0 24px">Also published on Steam: <a href="{STEAM_EULA}" target="_blank" rel="noopener">the ORDNIX EULA on Steam</a>.</p>'
        elif d["slug"] == "third-party":
            extra = (f'<div class="note" style="margin:0 0 28px"><b>Current Steam Store AI Disclosure (Updated December 24, 2026 — Controls):</b><br>'
                     f'{esc(AI_TEXT)}<br><br><b>Website promotional art:</b> The ordnix.ca hero banner and 3 dock thumbnails use AI-assisted promotional key art. All trailers, combat loops, and gallery screenshots are 100% real in-engine captures.</div>'
                     f'<p style="color:var(--faint);font-size:.9rem;margin-bottom:20px"><b>ARCHIVED / SUPERSEDED — Version 4 (2026-09-13):</b> The older pre-AI-asset document below is kept verbatim only for historical reference while the in-game copy syncs to the December 24, 2026 disclosure above.</p>')
        toc_nav = f'<nav class="toc" aria-label="Contents"><h4>Contents</h4><ol>{toc}</ol></nav>' if d["toc"] else "<div></div>"
        body = f"""<div class="progress" aria-hidden="true"></div>
<section class="section tight doc-section"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{{root}}">ORDNIX</a><span aria-hidden="true">/</span><a href="{{root}}legal/">Legal</a><span aria-hidden="true">/</span><span>{esc(d["nav"])}</span></nav>
  <span class="kicker">Legal · Version 4 · 2026-09-13</span><h1 style="font-size:clamp(1.9rem,4vw,3rem);text-transform:uppercase">{esc(d["title"])}</h1>
  <div class="doc-meta"><span class="chip">Version 4</span><span class="chip">2026-09-13</span>{'<span class="chip">AI Disclosure Synced 2026-12-24</span>' if d["slug"] == "third-party" else ''}<a class="chip" href="{{root}}legal/">All documents</a></div>
  <div class="doc-layout">{toc_nav}
  <article class="doc">{extra}{d["html"]}</article></div>
</div></section>"""
        page(f"legal/{d['slug']}", f"{d['nav']}: ORDNIX", f"The ORDNIX {d['nav']} (version 4, 2026-09-13).", "legal", body, 2, trailer=False)
    body = """<div class="progress" aria-hidden="true"></div>
<section class="section tight doc-section"><div class="wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="{root}">ORDNIX</a><span aria-hidden="true">/</span><a href="{root}legal/">Legal</a><span aria-hidden="true">/</span><span>Website privacy</span></nav>
  <span class="kicker">Legal · This website</span><h1 style="font-size:clamp(1.9rem,4vw,3rem);text-transform:uppercase">Website privacy</h1>
  <div class="doc-meta"><span class="chip">ordnix.ca</span><span class="chip">Updated 2026-12-25</span><a class="chip" href="{root}legal/">All documents</a></div>
  <div class="doc-layout"><nav class="toc" aria-label="Contents"><h4>Contents</h4><ol><li><a href="#scope">Scope</a></li><li><a href="#hosting">Hosting</a></li><li><a href="#storage">What this site stores</a></li><li><a href="#pixel">The Reddit Pixel</a></li><li><a href="#links">Links to other sites</a></li><li><a href="#contact">Contact</a></li></ol></nav>
  <article class="doc">
    <h2 id="scope">Scope</h2><p>This notice covers the ordnix.ca website only. The game's own <a href="{root}legal/privacy/">Privacy Policy</a> covers the game and its online features.</p>
    <h2 id="hosting">Hosting</h2><p>This site is a static website hosted on GitHub Pages. GitHub may log technical data such as visitors' IP addresses to operate and secure its service, as described in GitHub's privacy statement. This site has no accounts, no forms and no server of its own. Its fonts, images and videos are served from this site, not from third parties.</p>
    <h2 id="storage">What this site stores</h2><p>No tracking cookies are set. A few preferences stay in your own browser storage: your measurement choice (if you were asked), the <code>?ordnix_ignore=1</code> self-exclusion flag, the ranked-eligibility checklist you ticked, and campaign tags (<code>utm_*</code>) from the link that brought you here so later Steam links preserve them.</p>
    <h2 id="pixel">First-party telemetry &amp; Reddit Pixel</h2><p>To measure traffic, referrers, and which buttons or trailers players actually use, this site sends lightweight cookieless first-party events to <b>t.ordnix.ca</b> (self-hosted on our own server, zero third-party ad networks). Your IP address is used only in memory for coarse country/city lookup, self-exclusion, and a daily rotating salted hash — <b>raw IP addresses are never stored</b>. You can opt out permanently in your browser by visiting <code>https://ordnix.ca/?ordnix_ignore=1</code>. If the optional Reddit Pixel is ever enabled, you are asked first and it loads only if you choose <b>Allow</b>.</p>
    <h2 id="links">Links to other sites</h2><p>Steam, Discord, Reddit and GitHub pages you open from here are run by their own operators under their own privacy policies. Steam buttons carry campaign tags (utm_*) so the store can count visits from this site; they carry no personal data.</p>
    <h2 id="contact">Contact</h2><p>Questions about this site can be asked on <a data-link="discord" href="https://discord.gg/duUnnQDG7">Discord</a> or in the ORDNIX <a data-link="steam-community" href="https://steamcommunity.com/app/5121840/discussions/">Steam Community discussions</a>.</p>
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
