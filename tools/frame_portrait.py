"""Fit a finished character portrait into Dune 2000: briefing frame + Mission Launcher Intel images.

usage: python frame_portrait.py <portrait> <UI_GFX dir> <out_dir> <id> <name plate text> [top]
  top - y of the crop start in the portrait (crop keeps full width, aspect of the briefing window)
Outputs: <id>_framed.png (600x700, game frame), <id>_intel.jpg (square), <id>_intel_wide.jpg (4:3)
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance


def game_look(im):
    # the game's art is 16-bit (5 bits per channel) with slightly crushed blacks
    im = ImageEnhance.Contrast(im).enhance(1.05)
    return ImageOps.posterize(im, 5)


def window_box(frame):
    g = frame.convert('L').point(lambda v: 255 if v < 40 else 0)
    x0, y0, x1, y1 = g.crop((10, 30, 290, 285)).getbbox()
    return x0 + 10, y0 + 30, x1 + 10, y1 + 30


def crop_aspect(im, aspect, top):
    w = im.width
    h = min(im.height - top, round(w / aspect))
    w = round(h * aspect)
    x = (im.width - w) // 2
    return im.crop((x, top, x + w, top + h))


def build(src, gfx, out, ident, plate, top=0):
    im = Image.open(src).convert('RGB')
    os.makedirs(out, exist_ok=True)
    frame = Image.open(os.path.join(gfx, 'INGBRIEF.BMP')).convert('RGB')
    x0, y0, x1, y1 = window_box(frame)
    big = frame.resize((frame.width * 2, frame.height * 2), Image.NEAREST)
    win = (x0 * 2, y0 * 2, x1 * 2, y1 * 2)
    pic = crop_aspect(im, (win[2] - win[0]) / (win[3] - win[1]), top)
    big.paste(game_look(pic.resize((win[2] - win[0], win[3] - win[1]), Image.LANCZOS)), win[:2])
    d = ImageDraw.Draw(big)
    f = ImageFont.truetype('arialbd.ttf', 19)
    d.text((300 - d.textlength(plate, font=f) / 2, 614), plate, font=f, fill=(236, 200, 110))
    assert big.size == (600, 700)
    big.save(os.path.join(out, f'{ident}_framed.png'))
    game_look(crop_aspect(im, 1, top).resize((400, 400), Image.LANCZOS)).save(
        os.path.join(out, f'{ident}_intel.jpg'), quality=92)
    game_look(crop_aspect(im, 4 / 3, top).resize((640, 480), Image.LANCZOS)).save(
        os.path.join(out, f'{ident}_intel_wide.jpg'), quality=92)


if __name__ == '__main__':
    a = sys.argv
    build(a[1], a[2], a[3], a[4], a[5], int(a[6]) if len(a) > 6 else 0)
