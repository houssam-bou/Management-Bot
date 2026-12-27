"""Generate the animated banner used in the Call of Coding panel embed.

Run with: python scripts/generate_banner.py
Requires Pillow (listed in requirements.txt).
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


WIDTH, HEIGHT = 900, 220
FRAMES = 20
OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "call_of_coding_banner.gif"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = FONT_DIR / name
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def base_gradient() -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            t = x / WIDTH
            wave = 0.5 + 0.5 * math.sin((x / WIDTH) * math.pi * 1.4)
            r = int(14 + 18 * wave + 12 * t)
            g = int(18 + 14 * (1 - wave) + 10 * t)
            b = int(38 + 46 * wave + 22 * (1 - t))
            pixels[x, y] = (r, g, b)
    return image


def frame_image(index: int, title_font, sub_font, mono_font) -> Image.Image:
    phase = 2 * math.pi * index / FRAMES
    image = base_gradient().convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Sweeping neon beam across the banner
    beam_x = int((index / FRAMES) * (WIDTH + 420)) - 210
    for offset in range(-160, 161, 8):
        distance = abs(offset)
        alpha = max(0, int(46 * (1 - distance / 160)))
        x = beam_x + offset
        if 0 <= x < WIDTH:
            draw.line([(x, 0), (x, HEIGHT)], fill=(46, 204, 113, alpha), width=8)

    # Accent pulse line at the bottom
    pulse = 0.5 + 0.5 * math.sin(phase)
    draw.rectangle([(0, HEIGHT - 5), (WIDTH, HEIGHT)], fill=(46, 204, 113, 90))
    draw.rectangle(
        [(0, HEIGHT - 6), (int(WIDTH * (0.35 + 0.65 * pulse)), HEIGHT - 5)],
        fill=(241, 196, 15, 220),
    )

    # Floating code chips
    chips = [
        ("</>", 70, 40, 1.0),
        ("{ }", 780, 36, 1.3),
        ("git push", 92, 165, 0.8),
        ("#veille", 735, 165, 1.1),
    ]
    for text, x0, y0, speed in chips:
        y = int(y0 + 5 * math.sin(phase * speed + x0))
        alpha = int(90 + 60 * (0.5 + 0.5 * math.sin(phase * speed)))
        draw.rounded_rectangle(
            [(x0 - 10, y - 6), (x0 + len(text) * 10 + 10, y + 24)],
            radius=8,
            fill=(255, 255, 255, 22),
            outline=(46, 204, 113, alpha),
            width=1,
        )
        draw.text((x0, y), text, font=mono_font, fill=(190, 240, 210, alpha + 70))

    # Title with subtle glow
    title = "CALL OF CODING"
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    tx = (WIDTH - tw) // 2
    ty = 56
    for radius in (6, 3):
        draw.text(
            (tx, ty),
            title,
            font=title_font,
            fill=(46, 204, 113, 30 if radius == 6 else 55),
            stroke_width=radius,
            stroke_fill=(46, 204, 113, 30 if radius == 6 else 55),
        )
    draw.text((tx, ty), title, font=title_font, fill=(255, 255, 255, 255))

    # Pulsing separator dots
    dot_y = 126
    for i in range(3):
        dot_alpha = int(80 + 175 * (0.5 + 0.5 * math.sin(phase - i * 0.7)))
        cx = WIDTH // 2 + (i - 1) * 18
        draw.ellipse(
            [(cx - 4, dot_y - 4), (cx + 4, dot_y + 4)],
            fill=(241, 196, 15, dot_alpha),
        )

    subtitle = "BEST LIVE CODING   •   BEST VEILLE OF THE WEEK"
    bbox = draw.textbbox((0, 0), subtitle, font=sub_font)
    sw = bbox[2] - bbox[0]
    draw.text(((WIDTH - sw) // 2, 150), subtitle, font=sub_font, fill=(210, 225, 240, 235))

    image = Image.alpha_composite(image, overlay).convert("RGB")
    return image.quantize(colors=32, method=Image.Quantize.MEDIANCUT)


def main() -> None:
    title_font = load_font("DejaVuSans-Bold.ttf", 46)
    sub_font = load_font("DejaVuSans-Bold.ttf", 16)
    mono_font = load_font("DejaVuSansMono.ttf", 14)

    frames = [frame_image(i, title_font, sub_font, mono_font) for i in range(FRAMES)]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        OUTPUT,
        save_all=True,
        append_images=frames[1:],
        duration=110,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes, {FRAMES} frames)")


if __name__ == "__main__":
    main()
