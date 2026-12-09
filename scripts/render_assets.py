#!/usr/bin/env python3
"""Render every profile image from scripts/brand.py and podcast.yaml.

    python3 scripts/render_assets.py          # assets/*.png|jpg + build/preview-*.png

assets/avatar.png             1080x1080  Instagram, TikTok, YouTube, Buffer (circle-safe)
assets/avatar-sana.png        1080x1080  alternative avatar: the full wordmark
assets/kansikuva-3000.jpg     3000x3000  podcast cover (Spotify, Apple, RSS), RGB JPEG
assets/youtube-banneri.png    2560x1440  YouTube banner, everything inside the 1546x423 safe area
assets/yleiskuva-1200x630.png 1200x630   link preview (Open Graph) for a website or the repo
assets/linkedin-kansi.png     4512x764   LinkedIn page cover (1128x191 at 4x); logo = avatar.png

build/ gets previews with the circle crop and the YouTube safe areas drawn on (not committed).
"""

from __future__ import annotations

from pathlib import Path

import yaml
from PIL import Image, ImageDraw

import brand as b

ROOT = Path(__file__).resolve().parent.parent
ASSETS, BUILD = ROOT / "assets", ROOT / "build"


def tagline() -> str:
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    return show["johdetut"]["tunnuslause"]["teksti"]


def avatar(size: int = 1080) -> Image.Image:
    img = b.background(size, size, grid=False)
    # circle crop keeps a centred square of side size/sqrt(2); stay well inside it
    mark = b.fit(b.block(size), int(size * 0.50), int(size * 0.36))
    word = b.fit(b.text("kamatka", "Black", size), int(size * 0.56), int(size * 0.13))
    gap = int(size * 0.035)
    total = mark.height + gap + word.height
    y0 = (size - total) // 2
    b.place(img, mark, size // 2, y0 + mark.height // 2)
    b.place(img, word, size // 2, y0 + mark.height + gap + word.height // 2)
    return img


def avatar_word(size: int = 1080) -> Image.Image:
    img = b.background(size, size, grid=False)
    b.place(img, b.fit(b.logo(size, names=None), int(size * 0.68), int(size * 0.3)), size // 2, size // 2)
    return img


def cover(size: int = 3000) -> Image.Image:
    img = b.background(size, size)
    lg = b.fit(b.logo(size // 4), int(size * 0.80), int(size * 0.40))
    b.place(img, lg, size // 2, int(size * 0.47))
    tl = b.fit(b.text(tagline(), "Bold", size // 20, alpha=210), int(size * 0.80), size // 12)
    b.place(img, tl, size // 2, int(size * 0.80))
    d = ImageDraw.Draw(img)
    lw = int(size * 0.08)
    d.rounded_rectangle([size // 2 - lw, int(size * 0.735), size // 2 + lw, int(size * 0.735) + size // 300],
                        radius=size // 600, fill=(*b.SAMMAL_LIGHT, 255))
    return img


def banner() -> Image.Image:
    W, H, SW, SH = 2560, 1440, 1546, 423
    img = b.background(W, H)
    sx0, sy0 = (W - SW) // 2, (H - SH) // 2
    pad = 40
    lg = b.fit(b.logo(300, names=None), SW // 2 - 2 * pad, SH - 2 * pad)
    b.place(img, lg, sx0 + SW // 4 + pad // 2, H // 2)
    # right half: names over tagline, separated from the logo by a thin accent line
    d = ImageDraw.Draw(img)
    lx = sx0 + SW // 2 + pad
    d.rectangle([lx, sy0 + 90, lx + 4, sy0 + SH - 90], fill=(*b.SAMMAL_LIGHT, 255))
    names = b.fit(b.text(b.NAMES, "Regular", 64), SW // 2 - 4 * pad, 90)
    tl = b.fit(b.text(tagline(), "Bold", 52, alpha=215), SW // 2 - 4 * pad, 80)
    tx = lx + 2 * pad
    img.alpha_composite(names, (tx, H // 2 - names.height - 14))
    img.alpha_composite(tl, (tx, H // 2 + 18))
    return img


def linkedin_banner() -> Image.Image:
    """LinkedIn page cover, 1128x191 at 4x. The page logo covers the lower-left corner,
    so everything sits right of the first quarter and inside a vertical margin."""
    W, H = 4512, 764
    img = b.background(W, H)
    x0, pad = int(W * 0.27), 70
    lg = b.fit(b.logo(300, names=None), int(W * 0.30), H - 2 * 150)
    b.place(img, lg, x0 + lg.width // 2, H // 2)
    d = ImageDraw.Draw(img)
    lx = x0 + lg.width + 2 * pad
    d.rectangle([lx, 200, lx + 8, H - 200], fill=(*b.SAMMAL_LIGHT, 255))
    room = W - lx - 3 * pad - 380   # right margin: mobile crops the sides a little
    names = b.fit(b.text(b.NAMES, "Regular", 120), room, 150)
    tl = b.fit(b.text(tagline(), "Bold", 100, alpha=215), room, 130)
    tx = lx + 3 * pad
    img.alpha_composite(names, (tx, H // 2 - names.height - 24))
    img.alpha_composite(tl, (tx, H // 2 + 30))
    return img


def preview_linkedin(img: Image.Image) -> Image.Image:
    """Mark roughly where the page logo lands on desktop (lower left)."""
    out = img.copy()
    s = out.width / 1128
    d = ImageDraw.Draw(out)
    d.rectangle([int(24 * s), int(110 * s), int(24 * s + 160 * s), out.height], outline=(255, 60, 60, 255), width=8)
    return out


def og() -> Image.Image:
    W, H = 1200, 630
    img = b.background(W, H)
    b.place(img, b.fit(b.logo(220), int(W * 0.78), int(H * 0.55)), W // 2, int(H * 0.45))
    b.place(img, b.fit(b.text(tagline(), "Bold", 40, alpha=210), int(W * 0.8), 60), W // 2, int(H * 0.82))
    return img


def preview_circle(img: Image.Image) -> Image.Image:
    s = img.width
    out = Image.new("RGBA", (s, s), (255, 255, 255, 255))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, s - 1, s - 1], fill=255)
    out.paste(img, (0, 0), mask)
    return out


def preview_banner(img: Image.Image) -> Image.Image:
    out = img.copy()
    d = ImageDraw.Draw(out)
    W, H = out.size
    for (w, h), col in (((1546, 423), (255, 60, 60, 255)), ((2560, 423), (60, 160, 255, 255)), ((1855, 423), (255, 200, 0, 255))):
        d.rectangle([(W - w) // 2, (H - h) // 2, (W + w) // 2, (H + h) // 2], outline=col, width=4)
    return out


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    av = avatar()
    av.convert("RGB").save(ASSETS / "avatar.png", optimize=True)
    aw = avatar_word()
    aw.convert("RGB").save(ASSETS / "avatar-sana.png", optimize=True)
    cover().convert("RGB").save(ASSETS / "kansikuva-3000.jpg", "JPEG", quality=92)
    bn = banner()
    bn.convert("RGB").save(ASSETS / "youtube-banneri.png", optimize=True)
    og().convert("RGB").save(ASSETS / "yleiskuva-1200x630.png", optimize=True)
    li = linkedin_banner()
    li.convert("RGB").save(ASSETS / "linkedin-kansi.png", optimize=True)
    preview_linkedin(li).convert("RGB").save(BUILD / "preview-linkedin-logo-alue.png")
    preview_circle(av).convert("RGB").save(BUILD / "preview-avatar-ympyra.png")
    preview_circle(aw).convert("RGB").save(BUILD / "preview-avatar-sana-ympyra.png")
    preview_banner(bn).convert("RGB").save(BUILD / "preview-banneri-turva-alueet.png")
    for p in sorted(ASSETS.iterdir()):
        print(f"{p.relative_to(ROOT)}  {Image.open(p).size}  {p.stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
