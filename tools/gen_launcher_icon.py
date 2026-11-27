from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

base = Path(r"c:\Projects\CN_lottery\app\android\app\src\main\res")
sizes = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}


def make(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1, size // 16)
    d.ellipse([pad, pad, size - pad - 1, size - pad - 1], fill=(230, 0, 18, 255))
    hi = max(2, size // 8)
    d.ellipse([pad + hi, pad + hi, size // 2, size // 2], fill=(255, 255, 255, 45))
    text = "开"
    font = None
    for fp in [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]:
        try:
            font = ImageFont.truetype(fp, size=int(size * 0.52))
            break
        except Exception:
            pass
    if font is None:
        font = ImageFont.load_default()
        text = "KJ"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) / 2 - bbox[0]
    y = (size - th) / 2 - bbox[1] - size * 0.03
    d.text((x, y), text, font=font, fill=(255, 255, 255, 255))
    return img


for folder, size in sizes.items():
    out = base / folder / "ic_launcher.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    make(size).save(out, "PNG")
    print("wrote", out, size)

def make_splash(size: int = 192) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1, size // 16)
    d.ellipse([pad, pad, size - pad - 1, size - pad - 1], fill=(255, 255, 255, 255))
    text = "开"
    font = None
    for fp in [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]:
        try:
            font = ImageFont.truetype(fp, size=int(size * 0.52))
            break
        except Exception:
            pass
    if font is None:
        font = ImageFont.load_default()
        text = "KJ"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) / 2 - bbox[0]
    y = (size - th) / 2 - bbox[1] - size * 0.03
    d.text((x, y), text, font=font, fill=(230, 0, 18, 255))
    return img


mark_path = base / "drawable" / "splash_mark.png"
make_splash(192).save(mark_path, "PNG")
print("wrote", mark_path)
