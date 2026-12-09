#!/usr/bin/env python3
"""Make seasonal colour variants of the site illustrations.

Blue tones in each illustration are moved to the theme's hue; other colours
(fire, grey, white) stay as they are. Some themes also move the greens.
Results go to assets/themes/<theme>/<file>. build.py uses them when that
theme is selected in content.yml (theme: ...).

Run again after adding or replacing an illustration:
    python scripts/make_theme_images.py
Requires: pip install pillow numpy
"""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets'
OUT = ASSETS / 'themes'

# Illustrations that follow the theme. Photos are never recoloured.
IMAGES = [
    'hero-illustration.webp',
    'research-uq.webp', 'research-hazards.webp', 'research-wind.webp',
    'research-structural.webp', 'research-resilience.webp',
    'research-detail-hazards.webp', 'research-detail-resilience.webp',
]

# blue_to: target hue (degrees) for blue tones; sat: saturation factor for them.
# val: brightness factor for blue tones (below 1 = deeper).
# green_to / green_sat: optional change for green tones (trees, hills).
THEMES = {
    'spring':       {'blue_to': 335, 'sat': 0.85},
    'summer':       {'blue_to': 186, 'sat': 1.05},
    'autumn':       {'blue_to': 24,  'sat': 0.90, 'green_to': 38, 'green_sat': 1.0},
    'winter':       {'blue_to': 228, 'sat': 0.80, 'green_sat': 0.35},
    'new-semester': {'blue_to': 112, 'sat': 0.75},
    'christmas':    {'blue_to': 158, 'sat': 1.0, 'val': 0.78, 'red_boost': 1.2},
    'seollal':      {'blue_to': 290, 'sat': 0.75, 'red_boost': 1.1},
    'chuseok':      {'blue_to': 40,  'sat': 0.85, 'green_sat': 0.9},
}

BLUE = (170.0, 260.0)    # hue range treated as blue
GREEN = (75.0, 165.0)    # hue range treated as green


def band_weight(h, lo, hi, soft=15.0):
    """1 inside [lo, hi], fading to 0 over `soft` degrees outside."""
    w = np.clip((h - (lo - soft)) / soft, 0, 1) * np.clip(((hi + soft) - h) / soft, 0, 1)
    return w


def shift_hue(h, w, centre, target):
    new = (target + (h - centre) * 0.5) % 360.0
    d = ((new - h + 180.0) % 360.0) - 180.0      # shortest way round
    return (h + w * d) % 360.0


def recolour(img, t):
    rgba = np.asarray(img.convert('RGBA')).astype(np.float32) / 255.0
    rgb, a = rgba[..., :3], rgba[..., 3:]
    hsv = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).convert('HSV')).astype(np.float32)
    h, s, v = hsv[..., 0] * 360.0 / 255.0, hsv[..., 1], hsv[..., 2]

    wb = band_weight(h, *BLUE)
    h2 = shift_hue(h, wb, 215.0, t['blue_to'])
    s2 = s * (1 + wb * (t.get('sat', 1.0) - 1))
    v2 = v * (1 + wb * np.clip(s / 160.0, 0, 1) * (t.get('val', 1.0) - 1))  # pale backgrounds keep their brightness

    if 'green_to' in t or 'green_sat' in t:
        wg = band_weight(h, *GREEN)
        if 'green_to' in t:
            h2 = shift_hue(h2, wg, 120.0, t['green_to'])
        s2 = s2 * (1 + wg * (t.get('green_sat', 1.0) - 1))
    if 'red_boost' in t:
        wr = np.maximum(band_weight(h, 345, 360, 10), band_weight(h, 0, 15, 10))
        s2 = s2 * (1 + wr * (t['red_boost'] - 1))

    out = np.stack([h2 * 255.0 / 360.0, np.clip(s2, 0, 255), np.clip(v2, 0, 255)], -1).astype(np.uint8)
    rgb_out = np.asarray(Image.fromarray(out, 'HSV').convert('RGB')).astype(np.float32) / 255.0
    res = np.concatenate([rgb_out, a], -1)
    mode = 'RGBA' if img.mode in ('RGBA', 'LA') else 'RGB'
    return Image.fromarray((res * 255).astype(np.uint8), 'RGBA').convert(mode)


def main():
    for name, t in THEMES.items():
        (OUT / name).mkdir(parents=True, exist_ok=True)
        for f in IMAGES:
            src = ASSETS / f
            if not src.exists():
                continue
            recolour(Image.open(src), t).save(OUT / name / f, 'WEBP', quality=85, method=6)
        print('theme images:', name)


if __name__ == '__main__':
    main()
