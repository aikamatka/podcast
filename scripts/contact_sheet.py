#!/usr/bin/env python3
"""One-page overview of every profile image, for review by the hosts.

    python3 scripts/render_assets.py && python3 scripts/contact_sheet.py   # build/aikamatka-kuvat.png
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

import brand as b

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
W, PAD = 2400, 80
LABEL = (60, 60, 60)


def circle(img: Image.Image, size: int) -> Image.Image:
    img = img.convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def main() -> None:
    title_f, head_f, small_f = b.font("Black", 72), b.font("Bold", 40), b.font("Regular", 30)
    banner = Image.open(A / "youtube-banneri.png").convert("RGBA")
    bw = W - 2 * PAD
    banner = banner.resize((bw, round(banner.height * bw / banner.width)), Image.LANCZOS)
    av = circle(Image.open(A / "avatar.png"), 520)
    avw = circle(Image.open(A / "avatar-sana.png"), 520)
    av_small = circle(Image.open(A / "avatar.png"), 110)
    cover = Image.open(A / "kansikuva-3000.jpg").convert("RGBA").resize((1000, 1000), Image.LANCZOS)
    og = Image.open(A / "yleiskuva-1200x630.png").convert("RGBA")
    og = og.resize((1040, round(og.height * 1040 / og.width)), Image.LANCZOS)

    H = 220 + (banner.height + 140) + (520 + 240) + (1000 + 160) + 140
    sheet = Image.new("RGBA", (W, H), (246, 246, 242, 255))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 70), "AIkamatka – somekuvat", font=title_f, fill=(*b.INK, 255))

    y = 220
    d.text((PAD, y), "YouTube-banneri 2560×1440 (näkyvä alue keskellä)", font=head_f, fill=LABEL)
    y += 70
    sheet.alpha_composite(banner, (PAD, y))
    # safe area 1546x423 scaled into the preview
    s = bw / 2560
    sx0, sy0 = PAD + round((2560 - 1546) / 2 * s), y + round((1440 - 423) / 2 * s)
    d.rectangle([sx0, sy0, sx0 + round(1546 * s), sy0 + round(423 * s)], outline=(230, 80, 60, 255), width=3)
    d.text((sx0, sy0 + round(423 * s) + 10), "näkyy kaikilla laitteilla", font=small_f, fill=(230, 80, 60, 255))
    y += banner.height + 70

    d.text((PAD, y), "Profiilikuva: Instagram, TikTok, YouTube, Buffer", font=head_f, fill=LABEL)
    y += 80
    sheet.alpha_composite(av, (PAD, y))
    d.text((PAD, y + 540), "suositus", font=small_f, fill=LABEL)
    sheet.alpha_composite(avw, (PAD + 620, y))
    d.text((PAD + 620, y + 540), "vaihtoehto", font=small_f, fill=LABEL)
    sheet.alpha_composite(av_small, (PAD + 1260, y + 205))
    d.text((PAD + 1400, y + 235), "näin pieni se on syötteessä", font=small_f, fill=LABEL)
    y += 520 + 160

    d.text((PAD, y), "Podcastin kansikuva 3000×3000", font=head_f, fill=LABEL)
    d.text((PAD, y + 1090), "RSS.com, Spotify, Apple Podcasts", font=small_f, fill=LABEL)
    d.text((PAD + 1140, y), "Jakokuva 1200×630", font=head_f, fill=LABEL)
    d.text((PAD + 1140, y + 80 + og.height + 20), "linkkien esikatselu, GitHub", font=small_f, fill=LABEL)
    y += 80
    sheet.alpha_composite(cover, (PAD, y))
    sheet.alpha_composite(og, (PAD + 1140, y))

    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    sheet.convert("RGB").save(out / "aikamatka-kuvat.png", optimize=True)
    print("wrote build/aikamatka-kuvat.png", sheet.size)


if __name__ == "__main__":
    main()
