#!/usr/bin/env python3
"""Unify isometric circular infographics: darker grass + large high-contrast letter badges.

Reads grass-preprocessed refs from Временные файлы/ref_0N_grass.png
(or regenerates grass darkening from masters) and writes finals to
Выгрузки/Инфографика_ОНП/.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "Временные файлы"
OUT = ROOT / "Выгрузки" / "Инфографика_ОНП"
ASSETS = Path("/opt/cursor/artifacts/assets")


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    rgb_f = rgb.astype(np.float32) / 255.0
    r, g, b = rgb_f[..., 0], rgb_f[..., 1], rgb_f[..., 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    v = maxc
    d = maxc - minc
    s = np.where(maxc == 0, 0, d / np.maximum(maxc, 1e-8))
    h = np.zeros_like(maxc)
    m = d > 1e-8
    rc = (maxc - r) / np.maximum(d, 1e-8)
    gc = (maxc - g) / np.maximum(d, 1e-8)
    bc = (maxc - b) / np.maximum(d, 1e-8)
    h = np.where((maxc == r) & m, (bc - gc) % 6, h)
    h = np.where((maxc == g) & m, 2.0 + rc - bc, h)
    h = np.where((maxc == b) & m, 4.0 + gc - rc, h)
    return np.stack([(h / 6.0) % 1.0, s, v], axis=-1)


def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    i = np.floor(h * 6.0).astype(np.int32)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i = i % 6
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.clip(np.stack([r, g, b], axis=-1) * 255.0, 0, 255).astype(np.uint8)


def darken_grass(rgb: np.ndarray) -> np.ndarray:
    hsv = rgb_to_hsv(rgb)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    size = rgb.shape[0]
    yy, xx = np.mgrid[0:size, 0:size]
    dist = np.sqrt((yy - size / 2) ** 2 + (xx - size / 2) ** 2)
    inside = dist < size * 0.495
    is_green = (
        (h >= 0.16)
        & (h <= 0.48)
        & (s >= 0.10)
        & (v >= 0.12)
        & (v <= 0.95)
        & (rgb[..., 1].astype(float) >= rgb[..., 0] * 0.82)
        & (rgb[..., 1].astype(float) >= rgb[..., 2] * 0.75)
        & inside
    )
    is_green &= ~((h >= 0.48) & (h <= 0.70) & (s > 0.35) & (rgb[..., 2] > rgb[..., 1]))
    out = hsv.copy()
    out[..., 0] = np.where(is_green, np.clip(0.30 + (h - 0.33) * 0.15, 0.26, 0.35), h)
    out[..., 1] = np.where(is_green, np.clip(np.maximum(s, 0.52) * 1.12, 0.52, 0.92), s)
    mapped = np.clip(0.07 + v * 0.36, 0.07, 0.32)
    mapped = np.where(v > 0.34, mapped * 0.72, mapped)
    mapped = np.where(v > 0.48, mapped * 0.65, mapped)
    out[..., 2] = np.where(is_green, mapped, v)
    return hsv_to_rgb(out)


def grass_color(arr: np.ndarray) -> np.ndarray:
    hsv = rgb_to_hsv(arr)
    size = arr.shape[0]
    yy, xx = np.mgrid[0:size, 0:size]
    dist = np.sqrt((yy - size / 2) ** 2 + (xx - size / 2) ** 2)
    mask = (
        (hsv[..., 0] >= 0.25)
        & (hsv[..., 0] <= 0.40)
        & (hsv[..., 1] > 0.45)
        & (hsv[..., 2] < 0.36)
        & (dist > size * 0.18)
        & (dist < size * 0.40)
    )
    if mask.any():
        return np.median(arr[mask], axis=0).astype(np.uint8)
    return np.array([16, 44, 18], dtype=np.uint8)


def wipe_rim(arr: np.ndarray, ang: float, grass: np.ndarray) -> np.ndarray:
    size = arr.shape[0]
    c = size / 2.0
    out = arr.copy()
    yy, xx = np.ogrid[0:size, 0:size]
    for dang in np.linspace(-10, 10, 11):
        a = math.radians(ang + dang)
        for rf in np.linspace(0.39, 0.48, 12):
            x = c + size * rf * math.cos(a)
            y = c + size * rf * math.sin(a)
            rad = 40 if abs(dang) <= 5 else 28
            out[(yy - y) ** 2 + (xx - x) ** 2 <= rad**2] = grass
    return out


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")
    if path.exists():
        return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def draw_badges(img: Image.Image, items: list[tuple[str, int, int]], badge_r: int) -> Image.Image:
    out = img.convert("RGBA")
    overlay = Image.new("RGBA", out.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = load_font(int(badge_r * 1.48))
    for letter, x, y in items:
        draw.ellipse(
            (x - badge_r - 5, y - badge_r - 5, x + badge_r + 5, y + badge_r + 5),
            fill=(0, 0, 0, 160),
        )
        draw.ellipse(
            (x - badge_r, y - badge_r, x + badge_r, y + badge_r),
            fill=(1, 20, 11, 255),
            outline=(255, 255, 255, 255),
            width=max(6, badge_r // 7),
        )
        bbox = draw.textbbox((0, 0), letter, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = x - tw / 2 - bbox[0]
        ty = y - th / 2 - bbox[1] - badge_r * 0.05
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            draw.text((tx + ox, ty + oy), letter, font=font, fill=(0, 5, 2, 240))
        draw.text((tx, ty), letter, font=font, fill=(255, 255, 255, 255))
    return Image.alpha_composite(out, overlay).convert("RGB")


def process(
    ref_name: str,
    out_name: str,
    specs: list[tuple[str, float]],
    *,
    onp: bool = False,
    place_rf: float = 0.405,
) -> None:
    src = TMP / ref_name
    if not src.exists() and ASSETS.exists():
        # fallback: darken grass from generative master if present
        master = ASSETS / ref_name.replace("ref_", "infographic_").replace("_grass", "_dark_grass")
        if master.exists():
            arr = darken_grass(np.array(Image.open(master).convert("RGB")))
            TMP.mkdir(parents=True, exist_ok=True)
            Image.fromarray(arr).save(src)
    arr = darken_grass(np.array(Image.open(src).convert("RGB")))
    grass = grass_color(arr)
    size = arr.shape[0]
    c = size / 2.0
    badge_r = int(size * 0.078)
    items: list[tuple[str, int, int]] = []
    for letter, ang in specs:
        arr = wipe_rim(arr, ang, grass)
        a = math.radians(ang)
        items.append(
            (
                letter,
                int(c + size * place_rf * math.cos(a)),
                int(c + size * place_rf * math.sin(a)),
            )
        )
    arr = darken_grass(arr)
    out = draw_badges(Image.fromarray(arr), items, badge_r)

    if onp:
        arr = np.array(out)
        tcy, tcx = int(size * 0.288), size // 2
        yy, xx = np.mgrid[0:size, 0:size]
        region = ((yy - tcy) ** 2 / (size * 0.055) ** 2 + (xx - tcx) ** 2 / (size * 0.14) ** 2) <= 1
        arr[region] = grass
        out = Image.fromarray(arr).convert("RGBA")
        overlay = Image.new("RGBA", out.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        text = "ОНП"
        font = load_font(int(size * 0.08))
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = tcx - tw / 2 - bbox[0]
        ty = tcy - th / 2 - bbox[1]
        draw.rounded_rectangle(
            (tx + bbox[0] - 22, ty + bbox[1] - 14, tx + bbox[2] + 22, ty + bbox[3] + 14),
            radius=14,
            fill=(1, 20, 11, 255),
            outline=(255, 255, 255, 255),
            width=5,
        )
        draw.text((tx, ty), text, font=font, fill=(255, 255, 255, 255))
        out = Image.alpha_composite(out, overlay).convert("RGB")

    out = ImageEnhance.Contrast(out).enhance(1.05)
    OUT.mkdir(parents=True, exist_ok=True)
    out.save(OUT / out_name, optimize=True)
    print(f"saved {OUT / out_name}")


def main() -> None:
    process("ref_01_grass.png", "01_gdje.png", [("Г", -135), ("Д", -45), ("е", 45), ("Ж", 135)])
    process(
        "ref_02_grass.png",
        "02_abv_onp.png",
        [("а", -145), ("б", 15), ("в", 110)],
        onp=True,
    )
    process(
        "ref_03_grass.png",
        "03_ziklmn.png",
        [("З", -120), ("И", -60), ("К", 0), ("Л", 60), ("М", 120), ("Н", 180)],
    )


if __name__ == "__main__":
    main()
