"""AIkamatka visual identity, shared by every rendered asset.

Logo (approved by both hosts 2026-12-02): "AI" in white inside a rounded Sammal
(#5A5E00) block with no outline, followed by "kamatka" in white, both Red Hat Display
Black. The hosts' names go under it in Red Hat Display Regular, Santeri first. The
background is dark INK. The same drawing lives in the Video-editori podcast module
(title cards, captions); keep the two in step.

Fonts: Red Hat Display, SIL OFL 1.1. ``scripts/fetch-fonts.sh`` puts them in ``fonts/``;
``AIKAMATKA_FONTS`` overrides the folder.
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = Path(os.environ.get("AIKAMATKA_FONTS", ROOT / "fonts"))
SAMMAL = (0x5A, 0x5E, 0x00)
SAMMAL_LIGHT = (0xB5, 0xBC, 0x2A)  # accent for thin lines on INK only, never for text blocks
INK = (16, 20, 24)
WHITE = (255, 255, 255)
NAMES = "Santeri Leinonen & Lauri Lavanti"


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_DIR / f"RedHatDisplay-{weight}.ttf"
    if not path.exists():
        raise SystemExit(f"missing {path}: run scripts/fetch-fonts.sh")
    return ImageFont.truetype(str(path), size)


def block(fs: int) -> Image.Image:
    """The Sammal "AI" block alone (avatar mark)."""
    black = font("Black", fs)
    l, t, r, b = black.getbbox("AI")
    px, pt, pb = round(0.16 * fs), round(0.12 * fs), round(0.14 * fs)
    bw, bh = (r - l) + 2 * px, (b - t) + pt + pb
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=round(0.14 * fs), fill=(*SAMMAL, 255))
    d.text((px - l, pt - t), "AI", font=black, fill=(*WHITE, 255))
    return img


def logo(fs: int, names: str | None = NAMES) -> Image.Image:
    """The full logo: block + "kamatka", optionally the names line centred below."""
    black = font("Black", fs)
    blk = block(fs)
    pt = round(0.12 * fs)
    _, t, _, _ = black.getbbox("AI")
    l2, _, r2, _ = black.getbbox("kamatka")
    word = Image.new("RGBA", (r2 - l2 + 4, blk.height), (0, 0, 0, 0))
    ImageDraw.Draw(word).text((-l2, pt - t), "kamatka", font=black, fill=(*WHITE, 255))
    gap = round(0.15 * fs)

    nm = None
    if names:
        reg = font("Regular", round(fs * 0.3))
        l3, t3, r3, b3 = reg.getbbox(names)
        nm = Image.new("RGBA", (r3 - l3 + 4, b3 - t3 + 6), (0, 0, 0, 0))
        ImageDraw.Draw(nm).text((-l3, -t3 + 2), names, font=reg, fill=(*WHITE, 235))

    w = max(blk.width + gap + word.width, nm.width if nm else 0)
    ng = round(fs * 0.28)
    h = blk.height + (ng + nm.height if nm else 0)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x0 = (w - (blk.width + gap + word.width)) // 2
    img.alpha_composite(blk, (x0, 0))
    img.alpha_composite(word, (x0 + blk.width + gap, 0))
    if nm:
        img.alpha_composite(nm, ((w - nm.width) // 2, blk.height + ng))
    return img


def text(s: str, weight: str, size: int, alpha: int = 255) -> Image.Image:
    f = font(weight, size)
    l, t, r, b = f.getbbox(s)
    img = Image.new("RGBA", (r - l + 4, b - t + 6), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((-l, -t + 2), s, font=f, fill=(*WHITE, alpha))
    return img


def background(w: int, h: int, grid: bool = True) -> Image.Image:
    """INK with a faint Sammal glow from the lower right and a sparse dot grid:
    the one 'futuristic' texture, kept quiet so the logo carries the image."""
    img = Image.new("RGBA", (w, h), (*INK, 255))
    glow = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(glow)
    cx, cy, rad = int(w * 0.85), int(h * 1.05), int(max(w, h) * 0.75)
    steps = 60
    for i in range(steps):
        r = rad * (1 - i / steps)
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(70 * (i / steps) ** 1.6))
    img.paste(Image.new("RGBA", (w, h), (*SAMMAL, 255)), (0, 0), glow)
    if grid:
        # draw on a separate layer: ImageDraw writes RGBA verbatim instead of blending
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        step = max(24, round(min(w, h) / 28))
        dot = max(1, round(step / 22))
        for y in range(step // 2, h, step):
            for x in range(step // 2, w, step):
                d.ellipse([x - dot, y - dot, x + dot, y + dot], fill=(255, 255, 255, 22))
        img.alpha_composite(layer)
    return img


def place(canvas: Image.Image, layer: Image.Image, cx: int, cy: int) -> None:
    canvas.alpha_composite(layer, (cx - layer.width // 2, cy - layer.height // 2))


def fit(layer: Image.Image, max_w: int, max_h: int) -> Image.Image:
    s = min(max_w / layer.width, max_h / layer.height, 1.0)
    if s == 1.0:
        return layer
    return layer.resize((round(layer.width * s), round(layer.height * s)), Image.LANCZOS)
