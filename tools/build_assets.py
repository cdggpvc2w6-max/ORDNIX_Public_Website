#!/usr/bin/env python3
"""Build the ordnix.ca static assets from the game's own media (re-runnable).

    python tools/build_assets.py            # images, fonts, legal fragments, press kit
    python tools/build_assets.py --video    # also the web trailers + hero loop (ffmpeg, slower)

Sources (all local, all the developer's own):
  C:/Projects/ORDNIX_MEDIA_20260925   screenshots (2560x1440 PNG), capsules, 1440p trailer masters
  C:/Projects/rts_wargame/store/brand the official ORDNIX lockup
  C:/Projects/rts_wargame/assets/legal the six in-game legal documents (version 4)
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

from PIL import Image

SITE = Path(__file__).resolve().parents[1]
MEDIA = Path(r"C:\Projects\ORDNIX_MEDIA_20260925")
GAME = Path(r"C:\Projects\rts_wargame")
# ffmpeg from PATH, else the WinGet (Gyan.FFmpeg) install under this user's LOCALAPPDATA
FF = Path(shutil.which("ffmpeg") or next(iter(sorted(
    (Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"))), "ffmpeg"))

SHOTS = [  # file stem in MEDIA/screenshots, caption
    ("ss02_gameplay_hud_armor_column", "Command view: an armored column, the deploy tray and the minimap."),
    ("ss03_f35_detonation_behind", "A tactical release blooms behind the egressing jet."),
    ("ss04_fleet_battle", "A fleet action: missiles, point defense and water columns."),
    ("ss05_gameplay_hud_carrier_air_tasking", "Carrier group at dawn with the air-tasking panel."),
    ("ss06_burning_destroyer_dusk", "A destroyer burns at dusk."),
    ("ss07_torpedo_hit", "Periscope depth: the torpedo finds its destroyer."),
    ("ss08_f35_climb_dawn", "Off the deck and climbing into the dawn."),
    ("ss09_armor_column_storm", "Armor fires through the dawn storm."),
    ("ss10_abrams_duel_rain", "A tank duel in the rain."),
    ("ss11_f35_over_storm_deck", "Above the storm deck, the sun."),
    ("ss12_carrier_group_dawn", "The carrier group at dawn."),
    ("ss13_zumwalt_fleet", "A destroyer leads the fleet."),
    ("ss14_arrested_landing", "The arrested recovery: touchdown, the wire, the stop."),
    ("ss15_ranked_game_found", "Ranked 6 vs 6: game found."),
]


def log(*a):
    print(*a, flush=True)


def images():
    out = SITE / "assets/img/shots"
    manifest = []
    for i, (stem, cap) in enumerate(SHOTS, 1):
        src = MEDIA / "screenshots" / f"{stem}_2560x1440.png"
        im = Image.open(src).convert("RGB")
        big = im.resize((1920, 1080), Image.LANCZOS)
        name = f"shot{i:02d}"
        big.save(out / f"{name}.webp", "WEBP", quality=84, method=6)
        big.save(out / f"{name}.jpg", "JPEG", quality=86, optimize=True, progressive=True)  # fallback + OG
        big.resize((640, 360), Image.LANCZOS).save(out / f"{name}_thumb.webp", "WEBP", quality=78, method=6)
        manifest.append({"id": name, "caption": cap, "w": 1920, "h": 1080})
    (SITE / "assets/js/shots.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    log("shots:", len(manifest))

    brand = SITE / "assets/img/brand"
    lock = Image.open(GAME / "store/brand/ordnix_lockup_master_4x.png").convert("RGBA")
    for w in (1400, 700):
        h = round(lock.height * w / lock.width)
        lock.resize((w, h), Image.LANCZOS).save(brand / f"ordnix_lockup_{w}.png", optimize=True)
        lock.resize((w, h), Image.LANCZOS).save(brand / f"ordnix_lockup_{w}.webp", "WEBP", quality=90, method=6)
    # favicon / app icons: the lockup on the game's near-black, square
    for s in (32, 180, 192, 512):
        c = Image.new("RGBA", (s, s), (8, 11, 11, 255))
        lw = round(s * 0.84)
        lh = round(lock.height * lw / lock.width)
        c.alpha_composite(lock.resize((lw, lh), Image.LANCZOS), ((s - lw) // 2, (s - lh) // 2))
        c.convert("RGB").save(brand / f"icon_{s}.png", optimize=True)
    shutil.copy(brand / "icon_32.png", SITE / "favicon.png")
    Image.open(brand / "icon_32.png").save(SITE / "favicon.ico", sizes=[(32, 32)])
    # social card 1200x630 from the main capsule composition (the F-35 climb + the lockup)
    cap = Image.open(MEDIA / "capsules/main_capsule_1232x706.png").convert("RGB")
    sw = 1200
    sh = round(cap.height * sw / cap.width)
    card = cap.resize((sw, sh), Image.LANCZOS)
    top = max(0, (sh - 630) // 2)
    card.crop((0, top, 1200, top + 630)).save(SITE / "assets/img/og_card.jpg", "JPEG", quality=88, optimize=True)
    hero = Image.open(MEDIA / "capsules/library_hero_3840x1240.png").convert("RGB")
    hero.resize((2400, 775), Image.LANCZOS).save(SITE / "assets/img/hero_panorama.webp", "WEBP", quality=82, method=6)
    hero.resize((2400, 775), Image.LANCZOS).save(SITE / "assets/img/hero_panorama.jpg", "JPEG", quality=84, optimize=True)
    log("brand, icons, og card, panorama")


FONTS = {  # family param -> local file prefix
    "Chakra+Petch:wght@400;500;600;700": "chakra-petch",
    "JetBrains+Mono:wght@400;600": "jetbrains-mono",
}
OFL = {
    "chakra-petch": "https://raw.githubusercontent.com/google/fonts/main/ofl/chakrapetch/OFL.txt",
    "jetbrains-mono": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/OFL.txt",
}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def fonts():
    """Self-hosted (no request to Google from a visitor's browser); latin subset only."""
    out = SITE / "assets/fonts"
    css_out = []
    for fam, prefix in FONTS.items():
        css = fetch(f"https://fonts.googleapis.com/css2?family={fam}&display=swap").decode()
        for block in re.findall(r"/\*\s*latin\s*\*/\s*@font-face\s*\{(.*?)\}", css, re.S):
            weight = re.search(r"font-weight:\s*(\d+)", block).group(1)
            url = re.search(r"url\((https://[^)]+\.woff2)\)", block).group(1)
            name = f"{prefix}-{weight}.woff2"
            (out / name).write_bytes(fetch(url))
            family = "Chakra Petch" if prefix == "chakra-petch" else "JetBrains Mono"
            css_out.append(f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
                           f"font-display:swap;src:url('../fonts/{name}') format('woff2');}}")
        (out / f"{prefix}-OFL.txt").write_bytes(fetch(OFL[prefix]))
    (SITE / "assets/css/fonts.css").write_text("\n".join(css_out) + "\n", encoding="utf-8")
    log("fonts:", len(css_out), "faces")


# ------------------------------------------------------------------ legal: a small markdown subset -> HTML
LEGAL = [  # source, slug, nav title
    ("01_photosensitivity.md", "health-and-safety", "Health and Safety Warning"),
    ("02_eula.md", "eula", "End User License Agreement"),
    ("03_privacy.md", "privacy", "Privacy Policy"),
    ("04_code_of_conduct.md", "code-of-conduct", "Code of Conduct"),
    ("05_content_disclaimer.md", "content-disclaimer", "Content Disclaimer"),
    ("06_licenses.md", "third-party", "Third-Party Software and AI Disclosure"),
]


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def md_to_html(md):
    """Headings (#, ##, ###), paragraphs, '- ' lists with indented continuation lines, '>' quotes."""
    lines = md.replace("\r\n", "\n").split("\n")
    out, toc, para, items, quote = [], [], [], [], []

    def flush_para():
        if para:
            out.append("<p>" + html.escape(" ".join(para)) + "</p>")
            para.clear()

    def flush_list():
        if items:
            out.append("<ul>" + "".join("<li>" + html.escape(" ".join(i)) + "</li>" for i in items) + "</ul>")
            items.clear()

    def flush_quote():
        if quote:
            out.append("<blockquote><p>" + html.escape(" ".join(quote)) + "</p></blockquote>")
            quote.clear()

    title = None
    for ln in lines:
        s = ln.rstrip()
        if not s.strip():
            flush_para(); flush_list(); flush_quote()
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", s)
        if m:
            flush_para(); flush_list(); flush_quote()
            level, text = len(m.group(1)), m.group(2).strip()
            if level == 1 and title is None:
                title = text
                continue
            sid = slugify(text)
            out.append(f'<h{level} id="{sid}"><a class="anchor" href="#{sid}" aria-hidden="true">#</a>{html.escape(text)}</h{level}>')
            if level == 2:
                toc.append((sid, text))
            continue
        if s.startswith(">"):
            flush_para(); flush_list()
            quote.append(s.lstrip(">").strip())
            continue
        if re.match(r"^\s*-\s+", s):
            flush_para(); flush_quote()
            items.append([re.sub(r"^\s*-\s+", "", s)])
            continue
        if items and re.match(r"^\s{2,}\S", s):
            items[-1].append(s.strip())
            continue
        flush_list(); flush_quote()
        para.append(s.strip())
    flush_para(); flush_list(); flush_quote()
    return title, toc, "\n".join(out)


def legal():
    data = []
    for src, slug, nav in LEGAL:
        md = (GAME / "assets/legal" / src).read_text(encoding="utf-8")
        title, toc, body = md_to_html(md)
        data.append({"slug": slug, "nav": nav, "title": title or nav, "toc": toc, "html": body})
    (SITE / "tools/legal_fragments.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    log("legal:", [d["slug"] for d in data])


def presskit():
    z = SITE / "press/ordnix_presskit.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted((MEDIA / "screenshots").glob("*.png")):
            zf.write(p, f"screenshots/{p.name}")
        for p in sorted((MEDIA / "capsules").glob("*.png")):
            zf.write(p, f"capsules/{p.name}")
        zf.write(GAME / "store/brand/ordnix_lockup_master_4x.png", "logo/ordnix_logo_transparent_3475x1330.png")
        zf.write(MEDIA / "capsules/library_logo_1280x720.png", "logo/ordnix_logo_transparent_1280x720.png")
        zf.write(SITE / "tools/factsheet.txt", "ORDNIX_factsheet.txt")
    log("press kit:", round(z.stat().st_size / 1e6, 1), "MB")


def video():
    out = SITE / "assets/video"
    t1 = MEDIA / "masters_1440p/ordnix_trailer1_1440p60_master.mp4"
    t2 = MEDIA / "masters_1440p/ordnix_trailer2_1440p60_master.mp4"
    common = ["-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    # the two trailers for the web: 1080p60 capped around 6 Mbps (each well under GitHub's 100 MB file limit)
    for src, name in ((t1, "ordnix_trailer1"), (t2, "ordnix_trailer2")):
        subprocess.run([str(FF), "-v", "error", "-y", "-i", str(src), "-vf", "scale=1920:1080:flags=lanczos",
                        *common, "-b:v", "6M", "-maxrate", "7M", "-bufsize", "12M", "-c:a", "aac", "-b:a", "160k",
                        str(out / f"{name}_1080p.mp4")], check=True)
        subprocess.run([str(FF), "-v", "error", "-y", "-ss", "3", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=1280:720:flags=lanczos", str(out / f"{name}_poster.jpg")], check=True)
    # hero loop: T2's dawn carrier group and the catapult launch, no audio, 720p
    subprocess.run([str(FF), "-v", "error", "-y", "-ss", "0.6", "-t", "8.8", "-i", str(t2),
                    "-vf", "scale=1280:720:flags=lanczos,fps=30", "-an", *common, "-crf", "27",
                    str(out / "hero_loop_720p.mp4")], check=True)
    subprocess.run([str(FF), "-v", "error", "-y", "-ss", "0.7", "-i", str(t2), "-frames:v", "1",
                    "-vf", "scale=1280:720:flags=lanczos", str(out / "hero_poster.jpg")], check=True)
    for p in sorted(out.iterdir()):
        log(f"  {p.name} {round(p.stat().st_size / 1e6, 1)} MB")


if __name__ == "__main__":
    images()
    fonts()
    legal()
    presskit()
    if "--video" in sys.argv:
        video()
