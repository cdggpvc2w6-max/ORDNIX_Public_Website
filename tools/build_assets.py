#!/usr/bin/env python3
"""Build the ordnix.ca static assets from the game's own media (re-runnable).

    python tools/build_assets.py            # images, fonts, legal fragments, press kit
    python tools/build_assets.py --video    # also the web trailers + hero loop (ffmpeg, slower)

Sources (all local, read-only, all the developer's own):
  S:/Projects/ORDNIX_MEDIA_20261214_8K  8K-mastered screenshots, capsules, trailers & combat loops
  S:/Projects/rts_wargame/store/brand   the official ORDNIX lockup
  S:/Projects/rts_wargame/assets/legal  the six in-game legal documents (version 4)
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
MEDIA = Path(r"S:\Projects\ORDNIX_MEDIA_20261214_8K")
GAME = Path(r"S:\Projects\rts_wargame")
# ffmpeg from PATH, else the WinGet (Gyan.FFmpeg) install under this user's LOCALAPPDATA
FF = Path(shutil.which("ffmpeg") or next(iter(sorted(
    (Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages").glob("Gyan.FFmpeg*/ffmpeg-*/bin/ffmpeg.exe"))), "ffmpeg"))

SHOTS = [  # file name in MEDIA/screenshots_steam, caption
    ("ss01_downtown_skyline_8k.jpg", "Sunlit multi-storey Downtown skyline and coastal warfare theater."),
    ("ss02_downtown_strategic_hud_8k.jpg", "Theater command view over Downtown with NATO symbology and deploy HUD."),
    ("ss03_nuke_fireball_8k.jpg", "Tactical nuclear release: initial fireball and shockwave across the front."),
    ("ss04_nuke_mushroom_8k.jpg", "Aftermath of a tactical nuclear strike rising over the battlefield."),
    ("ss05_f35_volumetric_clouds_8k.jpg", "5th-generation F-35 stealth fighter banking through 3D volumetric clouds."),
    ("ss06_apache_downtown_canyon_8k.jpg", "AH-64E Apache Guardian threading multi-storey Downtown canyons."),
    ("ss07_armor_storm_duel_8k.jpg", "M1A2 Abrams storm duel in heavy rain with wet PBR reflections."),
    ("ss08_tank_column_first_person_8k.jpg", "First-person direct control: leading an armored column from the turret."),
    ("ss09_downtown_infantry_fp_8k.jpg", "First-person infantry fighting alongside armor on a Downtown boulevard."),
    ("ss10_fpv_fiber_drone_8k.jpg", "First-person fiber-optic FPV strike drone diving through EW jamming."),
    ("ss11_carrier_dawn_flightops_8k.jpg", "Carrier strike group dawn flight operations and air deck launch."),
    ("ss12_carrier_command_hud_8k.jpg", "Naval command view with carrier strike group and air-tasking HUD."),
    ("ss13_destroyer_ocean_wake_8k.jpg", "Guided-missile destroyer carving through dynamic ocean swells."),
    ("ss14_submarine_torpedo_hit_8k.jpg", "Virginia-class submarine torpedo track finding an enemy destroyer."),
    ("ss15_coastal_ocean_horizon_8k.jpg", "Coastal ocean horizon combining land, air, and naval theaters."),
    ("ss16_warfare_100v100_8k.jpg", "Full 100v100 combined-arms battle across a Dynamic World Theater."),
]

DOMAIN_LOOPS = [  # output stem, clip in MEDIA/clips_mezz (native 8K 60fps), start, duration
    ("loop_rts_fp", "c06_rts_to_fp.mp4", "0.3", "4.0"),
    ("loop_downtown", "c07_dt_cqb_inf.mp4", "0.3", "4.0"),
    ("loop_armor", "c05_armor_duel.mp4", "0.3", "4.0"),
    ("loop_air", "c03_f35_clouds.mp4", "0.2", "4.2"),
    ("loop_nuke", "c02_nuke_blast.mp4", "4.8", "4.5"),
    ("loop_naval", "c11_sub_torp.mp4", "0.3", "4.0"),
]


def log(*a):
    print(*a, flush=True)


def images():
    out = SITE / "assets/img/shots"
    out.mkdir(parents=True, exist_ok=True)
    # Remove any stale shot files outside the new 16-shot manifest
    for old in out.glob("shot*"):
        old.unlink()
    manifest = []
    for i, (fname, cap) in enumerate(SHOTS, 1):
        src = MEDIA / "screenshots_steam" / fname
        im = Image.open(src).convert("RGB")
        uhd = im if im.size == (3840, 2160) else im.resize((3840, 2160), Image.LANCZOS)
        qhd = im.resize((2560, 1440), Image.LANCZOS)
        thumb = im.resize((1280, 720), Image.LANCZOS)
        name = f"shot{i:02d}"
        uhd.save(out / f"{name}.webp", "WEBP", quality=85, method=6)
        qhd.save(out / f"{name}.jpg", "JPEG", quality=86, optimize=True, progressive=True)  # fallback + press kit
        thumb.save(out / f"{name}_thumb.webp", "WEBP", quality=84, method=6)
        manifest.append({"id": name, "caption": cap, "w": 3840, "h": 2160})
    (SITE / "assets/js/shots.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    log("shots:", len(manifest), "(4K 3840x2160 webp, QHD jpg, HD 1280x720 thumbs)")

    brand = SITE / "assets/img/brand"
    brand.mkdir(parents=True, exist_ok=True)
    lock_src = GAME / "store/brand/ordnix_lockup_master_4x.png"
    if lock_src.exists():
        lock = Image.open(lock_src).convert("RGBA")
        for w in (1400, 700):
            h = round(lock.height * w / lock.width)
            lock.resize((w, h), Image.LANCZOS).save(brand / f"ordnix_lockup_{w}.png", optimize=True)
            lock.resize((w, h), Image.LANCZOS).save(brand / f"ordnix_lockup_{w}.webp", "WEBP", quality=90, method=6)
        for s in (32, 180, 192, 512):
            c = Image.new("RGBA", (s, s), (8, 11, 11, 255))
            lw = round(s * 0.84)
            lh = round(lock.height * lw / lock.width)
            c.alpha_composite(lock.resize((lw, lh), Image.LANCZOS), ((s - lw) // 2, (s - lh) // 2))
            c.convert("RGB").save(brand / f"icon_{s}.png", optimize=True)
        shutil.copy(brand / "icon_32.png", SITE / "favicon.png")
        Image.open(brand / "icon_32.png").save(SITE / "favicon.ico", sizes=[(32, 32)])
        # Pure-white navbar wordmark (top 78% crop removes orange rule, keeps official stencil shapes)
        crop_box = (0, 0, lock.width, round(lock.height * 0.78))
        wm = lock.crop(crop_box)
        bbox = wm.getbbox()
        if bbox:
            wm = wm.crop(bbox)
        # Convert all opaque/semi-opaque pixels to crisp pure white preserving alpha
        _, _, _, a = wm.split()
        white = Image.new("RGBA", wm.size, (255, 255, 255, 255))
        white.putalpha(a)
        for h_px, suffix in ((96, ""), (48, "_sm")):
            w_px = round(white.width * h_px / white.height)
            res = white.resize((w_px, h_px), Image.LANCZOS)
            res.save(brand / f"ordnix_wordmark_white{suffix}.png", optimize=True)
            res.save(brand / f"ordnix_wordmark_white{suffix}.webp", "WEBP", quality=92, method=6)
    # social card 1200x630 from the Dec 14 8K-mastered main capsule
    cap = Image.open(MEDIA / "capsules/main_capsule_1232x706.png").convert("RGB")
    sw = 1200
    sh = round(cap.height * sw / cap.width)
    card = cap.resize((sw, sh), Image.LANCZOS)
    top = max(0, (sh - 630) // 2)
    card.crop((0, top, 1200, top + 630)).save(SITE / "assets/img/og_card.jpg", "JPEG", quality=88, optimize=True)
    hero = Image.open(MEDIA / "capsules/library_hero_3840x1240.png").convert("RGB")
    hero.save(SITE / "assets/img/hero_panorama.webp", "WEBP", quality=84, method=6)
    hero.resize((2560, 827), Image.LANCZOS).save(SITE / "assets/img/hero_panorama.jpg", "JPEG", quality=86, optimize=True)
    # 4K sunlit F-35 hero poster (matches Hybrid D luminous daylight tone)
    f35 = Image.open(MEDIA / "screenshots_steam/ss05_f35_volumetric_clouds_8k.jpg").convert("RGB")
    vid_dir = SITE / "assets/video"
    vid_dir.mkdir(parents=True, exist_ok=True)
    (f35 if f35.size == (3840, 2160) else f35.resize((3840, 2160), Image.LANCZOS)).save(vid_dir / "hero_poster.webp", "WEBP", quality=84, method=6)
    f35.resize((1920, 1080), Image.LANCZOS).save(vid_dir / "hero_poster.jpg", "JPEG", quality=88, optimize=True, progressive=True)
    log("brand, icons, og card, 4K panorama, 4K hero poster")


FONTS = {  # family param -> local file prefix
    "Barlow+Condensed:wght@600;700;800": "barlow-condensed",
    "Inter:wght@400;500;600;700": "inter",
    "JetBrains+Mono:wght@400;600": "jetbrains-mono",
}
OFL = {
    "barlow-condensed": "https://raw.githubusercontent.com/google/fonts/main/ofl/barlowcondensed/OFL.txt",
    "inter": "https://raw.githubusercontent.com/google/fonts/main/ofl/inter/OFL.txt",
    "jetbrains-mono": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/OFL.txt",
}
FAMILY_MAP = {
    "barlow-condensed": "Barlow Condensed",
    "inter": "Inter",
    "jetbrains-mono": "JetBrains Mono",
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
            family = FAMILY_MAP[prefix]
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
    z.parent.mkdir(parents=True, exist_ok=True)
    shot_dir = SITE / "assets/img/shots"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(shot_dir.glob("shot??.jpg")):
            zf.write(p, f"screenshots/{p.name}")
        for name in ("header_capsule_920x430.png", "main_capsule_1232x706.png",
                     "vertical_capsule_748x896.png", "library_capsule_600x900.png",
                     "library_logo_1280x720.png"):
            cp = MEDIA / "capsules" / name
            if cp.exists():
                zf.write(cp, f"capsules/{name}")
        lock_big = SITE / "assets/img/brand/ordnix_lockup_1400.png"
        if lock_big.exists():
            zf.write(lock_big, "logo/ordnix_logo_transparent_1400w.png")
        zf.write(SITE / "tools/factsheet.txt", "ORDNIX_factsheet.txt")
    log("press kit:", round(z.stat().st_size / 1e6, 1), "MB")


def video(loops_only=False, maxres=False):
    out = SITE / "assets/video"
    loops_out = out / "loops"
    out.mkdir(parents=True, exist_ok=True)
    loops_out.mkdir(parents=True, exist_ok=True)
    t1 = MEDIA / "trailers_steam/ordnix_trailer1_1080p60_steam.mp4"
    t2 = MEDIA / "trailers_steam/ordnix_trailer2_1080p60_steam.mp4"
    common = ["-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if not loops_only and not maxres:
        for src, name in ((t1, "ordnix_trailer1"), (t2, "ordnix_trailer2")):
            subprocess.run([str(FF), "-v", "error", "-y", "-i", str(src), "-vf", "scale=1920:1080:flags=lanczos",
                            *common, "-b:v", "5M", "-maxrate", "6M", "-bufsize", "10M", "-c:a", "aac", "-b:a", "160k",
                            str(out / f"{name}_1080p.mp4")], check=True)
    # Full 1920x1080 crisp trailer posters
    for src, name, poster_ss in ((t1, "ordnix_trailer1", "4"), (t2, "ordnix_trailer2", "3")):
        subprocess.run([str(FF), "-v", "error", "-y", "-ss", poster_ss, "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=1920:1080:flags=lanczos", "-q:v", "2",
                        str(out / f"{name}_poster.jpg")], check=True)
    # Remove legacy 720p hero loop
    old_hero = out / "hero_loop_720p.mp4"
    if old_hero.exists():
        old_hero.unlink()
    # 8K-supersampled 1080p60 4-beat hero montage (4% crop to eliminate tiny edge HUD bars)
    hero_beats = [
        (MEDIA / "clips_mezz/c03_f35_clouds.mp4", "0.2", "3.8"),
        (MEDIA / "clips_mezz/c01_dt_skyline.mp4", "0.0", "3.6"),
        (MEDIA / "clips_mezz/c05_armor_duel.mp4", "0.4", "3.2"),
        (MEDIA / "clips_mezz/c09_cv_dawn.mp4", "0.2", "3.4"),
    ]
    cmd = [str(FF), "-v", "error", "-y"]
    for src, ss, dur in hero_beats:
        cmd += ["-ss", ss, "-t", dur, "-i", str(src)]
    fc = ("".join(f"[{i}:v]scale=2000:1125:flags=lanczos,crop=1920:1080,fps=60,setsar=1[v{i}];" for i in range(len(hero_beats)))
          + "".join(f"[v{i}]" for i in range(len(hero_beats)))
          + f"concat=n={len(hero_beats)}:v=1:a=0[vout]")
    subprocess.run([*cmd, "-filter_complex", fc, "-map", "[vout]", "-an", *common,
                    "-crf", "22", "-maxrate", "9M", "-bufsize", "16M",
                    str(out / "hero_loop_1080p.mp4")], check=True)
    # 6 interactive domain loops — native 8K -> 1080p60
    for stem, src_name, ss, dur in DOMAIN_LOOPS:
        src = MEDIA / "clips_mezz" / src_name
        subprocess.run([str(FF), "-v", "error", "-y", "-ss", ss, "-t", dur, "-i", str(src),
                        "-vf", "scale=1920:1080:flags=lanczos,fps=60,setsar=1", "-an", *common,
                        "-crf", "22", "-maxrate", "8M", "-bufsize", "14M",
                        str(loops_out / f"{stem}.mp4")], check=True)
        subprocess.run([str(FF), "-v", "error", "-y", "-ss", "0.3", "-i", str(loops_out / f"{stem}.mp4"),
                        "-frames:v", "1", "-q:v", "2",
                        str(loops_out / f"{stem}_poster.jpg")], check=True)
    # Dock Tile 3 loop: Air & Naval (F-35 clouds + carrier dawn ops, 4% HUD-clean crop, 1080p60)
    an_beats = [
        (MEDIA / "clips_mezz/c03_f35_clouds.mp4", "0.2", "3.8"),
        (MEDIA / "clips_mezz/c09_cv_dawn.mp4", "0.2", "3.6"),
    ]
    cmd = [str(FF), "-v", "error", "-y"]
    for src, ss, dur in an_beats:
        cmd += ["-ss", ss, "-t", dur, "-i", str(src)]
    fc = ("".join(f"[{i}:v]scale=2000:1125:flags=lanczos,crop=1920:1080,fps=60,setsar=1[v{i}];" for i in range(len(an_beats)))
          + "[v0][v1]concat=n=2:v=1:a=0[vout]")
    subprocess.run([*cmd, "-filter_complex", fc, "-map", "[vout]", "-an", *common,
                    "-crf", "22", "-maxrate", "8M", "-bufsize", "14M",
                    str(loops_out / "loop_air_naval.mp4")], check=True)
    subprocess.run([str(FF), "-v", "error", "-y", "-ss", "0.4", "-i", str(loops_out / "loop_air_naval.mp4"),
                    "-frames:v", "1", "-q:v", "2",
                    str(loops_out / "loop_air_naval_poster.jpg")], check=True)
    for p in sorted(out.rglob("*")):
        if p.is_file():
            log(f"  {p.relative_to(out)} {round(p.stat().st_size / 1e6, 2)} MB")


if __name__ == "__main__":
    if "--maxres" in sys.argv:
        images()
        presskit()
        video(maxres=True)
    elif "--loops" in sys.argv:
        video(loops_only=True)
    else:
        images()
        if not (SITE / "assets/css/fonts.css").exists() or "--fonts" in sys.argv:
            fonts()
        if "--legal" in sys.argv or not (SITE / "tools/legal_fragments.json").exists():
            legal()
        presskit()
        if "--video" in sys.argv:
            video()
