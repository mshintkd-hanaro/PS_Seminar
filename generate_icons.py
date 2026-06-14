"""
generate_icons.py
Generates all required Store icon sizes from a single source image.
Run: python generate_icons.py  (requires Pillow: pip install Pillow)

If you have a high-res logo (1024×1024 PNG), place it as:
    assets/source_icon.png
Then run this script to produce all required sizes.

If you don't have a logo yet, this script generates a placeholder.
"""

import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Installing Pillow...")
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'Pillow'])
    from PIL import Image, ImageDraw, ImageFont

ASSETS = os.path.join(os.path.dirname(__file__), 'assets')
os.makedirs(ASSETS, exist_ok=True)

SOURCE = os.path.join(ASSETS, 'source_icon.png')

# ── Required MSIX icon sizes ──
SIZES = {
    'icon_44.png':          (44,   44),
    'icon_71.png':          (71,   71),
    'icon_150.png':         (150,  150),
    'icon_310.png':         (310,  310),
    'icon_310x150.png':     (310,  150),
    'icon_StoreLogo.png':   (50,   50),
    'splashscreen.png':     (620,  300),
}

ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def make_placeholder(size=(1024, 1024)):
    """Create a placeholder icon if no source exists."""
    w, h = size
    img = Image.new('RGBA', (w, h), (26, 25, 22, 255))   # #1a1916
    draw = ImageDraw.Draw(img)

    # Gold background circle
    margin = int(w * 0.08)
    draw.ellipse([margin, margin, w-margin, h-margin],
                 fill=(245, 200, 66, 255))  # gold

    # Dark inner circle
    inner = int(w * 0.18)
    draw.ellipse([inner, inner, w-inner, h-inner],
                 fill=(26, 25, 22, 255))

    # "H" letter
    try:
        font = ImageFont.truetype('arialbd.ttf', int(w * 0.45))
    except:
        font = ImageFont.load_default()
    text = 'H'
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text(((w-tw)//2 - bbox[0], (h-th)//2 - bbox[1]),
              text, fill=(245, 200, 66, 255), font=font)
    return img


def make_wide(source, size):
    """For wide tiles, pad with dark background."""
    w, h = size
    img = Image.new('RGBA', (w, h), (26, 25, 22, 255))
    sq = min(w, h)
    thumb = source.resize((sq, sq), Image.LANCZOS)
    img.paste(thumb, ((w-sq)//2, (h-sq)//2), thumb if thumb.mode == 'RGBA' else None)
    return img


# Load or generate source
if os.path.exists(SOURCE):
    print(f"Using source: {SOURCE}")
    source = Image.open(SOURCE).convert('RGBA')
    source = source.resize((1024, 1024), Image.LANCZOS)
else:
    print("No source_icon.png found — generating placeholder")
    source = make_placeholder()
    source.save(SOURCE)
    print(f"Saved placeholder: {SOURCE}")

# Generate all sizes
for filename, size in SIZES.items():
    w, h = size
    path = os.path.join(ASSETS, filename)
    if w != h:
        img = make_wide(source, size)
    else:
        img = source.resize(size, Image.LANCZOS)
    img.save(path)
    print(f"  OK {filename:30s} {w}x{h}")

# Generate .ico (multi-size)
ico_imgs = [source.resize((s, s), Image.LANCZOS).convert('RGBA')
            for s in ICO_SIZES]
ico_path = os.path.join(ASSETS, 'icon.ico')
ico_imgs[0].save(ico_path, format='ICO',
                 sizes=[(s, s) for s in ICO_SIZES],
                 append_images=ico_imgs[1:])
print(f"  OK {'icon.ico':30s} multi-size ({','.join(str(s) for s in ICO_SIZES)})")

print("\nDone. All icons saved to assets/")
print("\nNext step: replace assets/source_icon.png with your actual logo")
print("           then re-run this script.")
