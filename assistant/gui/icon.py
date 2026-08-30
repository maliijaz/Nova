from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ICO_PATH = ASSETS_DIR / "icon.ico"
PNG_PATH = ASSETS_DIR / "icon.png"

_TOP = (56, 132, 255)      # bright blue
_BOTTOM = (124, 58, 237)   # violet
_FONT_CANDIDATES = [
    "C:/Windows/Fonts/seguisb.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
]


def _find_font(size: int):
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def build_icon(size: int = 512) -> Image.Image:
    base = Image.new("RGB", (size, size))
    for y in range(size):
        t = y / (size - 1)
        r = int(_TOP[0] + (_BOTTOM[0] - _TOP[0]) * t)
        g = int(_TOP[1] + (_BOTTOM[1] - _TOP[1]) * t)
        b = int(_TOP[2] + (_BOTTOM[2] - _TOP[2]) * t)
        ImageDraw.Draw(base).line([(0, y), (size, y)], fill=(r, g, b))

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, size - 1, size - 1), radius=int(size * 0.24), fill=255
    )

    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon.paste(base, (0, 0), mask)

    draw = ImageDraw.Draw(icon)

    font = _find_font(int(size * 0.52))
    text = "N"
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pos = ((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1] - size * 0.02)

    shadow_offset = size * 0.015
    draw.text((pos[0] + shadow_offset, pos[1] + shadow_offset), text, font=font, fill=(0, 0, 0, 70))
    draw.text(pos, text, font=font, fill=(255, 255, 255, 255))

    dot_r = size * 0.05
    cx, cy = size * 0.775, size * 0.235
    draw.ellipse((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r), fill=(255, 255, 255, 235))
    draw.ellipse(
        (cx - dot_r * 0.45, cy - dot_r * 0.45, cx + dot_r * 0.45, cy + dot_r * 0.45),
        fill=(56, 132, 255, 255),
    )

    return icon


def generate_assets() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    base = build_icon(512)
    base.save(PNG_PATH)
    base.save(
        ICO_PATH,
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


if __name__ == "__main__":
    generate_assets()
    print(f"Saved {ICO_PATH} and {PNG_PATH}")
