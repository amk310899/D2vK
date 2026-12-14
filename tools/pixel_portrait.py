"""Photo -> Dune 2000 style pixel portrait.

usage: python pixel_portrait.py <photo> <out.png> <cx> <cy> <half> [grid] [colors] [palette.bin]
  cx, cy, half - square crop centre and half-size in source pixels
  grid         - pixel-art resolution (default 80)
  colors       - adaptive palette size (default 24); 0 = use game palette.bin
"""
import sys
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

OUT = 400


def game_palette(path):
    raw = open(path, 'rb').read()[:768]
    scale = 4 if max(raw) < 64 else 1  # VGA palettes store 6-bit values
    pal = Image.new('P', (1, 1))
    pal.putpalette([min(255, v * scale) for v in raw])
    return pal


def portrait(src, cx, cy, half, grid=80, colors=24, palbin=None, dither=False):
    im = Image.open(src).convert('RGB').crop((cx - half, cy - half, cx + half, cy + half))
    im = im.resize((grid * 4, grid * 4), Image.LANCZOS)
    # warm Arrakis grade + darker edges so the face reads like the game's FMV mentats
    im = ImageEnhance.Contrast(im).enhance(1.25)
    im = ImageEnhance.Color(im).enhance(0.85)
    r, g, b = im.split()
    im = Image.merge('RGB', (r.point(lambda v: min(255, v * 1.06)), g, b.point(lambda v: v * 0.88)))
    vign = Image.new('L', im.size, 0)
    ImageDraw.Draw(vign).ellipse((-im.width * .15, -im.height * .05, im.width * 1.15, im.height * 1.25), fill=255)
    im = Image.composite(im, Image.new('RGB', im.size, (24, 14, 8)), vign.filter(ImageFilter.GaussianBlur(im.width / 8)))
    small = im.resize((grid, grid), Image.BOX)
    d = Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE
    if colors:
        q = small.quantize(colors, method=Image.Quantize.MEDIANCUT, dither=d)
    else:
        q = small.quantize(palette=game_palette(palbin), dither=d)
    return q.convert('RGB').resize((OUT, OUT), Image.NEAREST)


if __name__ == '__main__':
    a = sys.argv
    out = portrait(a[1], int(a[3]), int(a[4]), int(a[5]),
                   int(a[6]) if len(a) > 6 else 80, int(a[7]) if len(a) > 7 else 24,
                   a[8] if len(a) > 8 else None)
    assert out.size == (OUT, OUT)
    out.save(a[2])
