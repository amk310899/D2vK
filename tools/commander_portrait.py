"""Compose the Atreides supreme-commander portrait from photo 150.jpeg and pixelize it.

usage: python commander_portrait.py <photo150.png> <ATLOGO.BMP> <out_dir> [grid] [colors]
Coordinates below are hand-picked for that specific photo (293x287).
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance, ImageFont

C = 512          # composition canvas
K = 1.35         # photo -> canvas scale
OX, OY = 256 - int(152 * K), 330 - int(190 * K)  # photo origin on canvas: collar at y=330, above the name plate

# silhouette of head + shoulders in photo coords
FIGURE = [(140, 24), (120, 26), (100, 40), (88, 60), (85, 80), (86, 100), (88, 112), (92, 135), (100, 145),
          (103, 165), (104, 195), (60, 215), (20, 228), (0, 238), (0, 287), (293, 287), (293, 232), (255, 215),
          (210, 200), (201, 190), (203, 160), (208, 140), (214, 128), (216, 110), (218, 90), (212, 60),
          (200, 42), (180, 30), (160, 25)]
SHIRT = [(104, 196), (201, 192), (214, 400), (96, 400)]   # white shirt between lapels -> tunic front
NAVY, NAVY_HI = (12, 20, 56), (52, 76, 140)
GOLD, GOLD_HI, GOLD_LO = (196, 150, 52), (250, 220, 120), (110, 70, 20)


def P(x, y):
    return OX + x * K, OY + y * K


def poly(pts):
    return [P(*p) for p in pts]


def background(logo):
    bg = Image.new('RGB', (C, C))
    d = ImageDraw.Draw(bg)
    for y in range(C):  # dark navy wall
        t = y / C
        d.line((0, y, C, y), fill=(int(14 - 8 * t), int(20 - 10 * t), int(44 - 26 * t)))
    for x in range(-16, C, 64):  # metal wall panels
        d.rectangle((x + 2, 0, x + 60, C), outline=(30, 42, 80))
        d.line((x + 3, 0, x + 3, C), fill=(40, 58, 104))
    # Atreides hawk on the wall behind the head, with a cold glow
    hawk = ImageEnhance.Brightness(logo.convert('RGB')).enhance(1.4).resize((int(logo.width * 3.0), int(logo.height * 3.0)), Image.LANCZOS)
    hx, hy = (C - hawk.width) // 2, 14
    glow = Image.new('L', (C, C), 0)
    ImageDraw.Draw(glow).ellipse((hx - 30, hy - 10, hx + hawk.width + 30, hy + hawk.height + 20), fill=120)
    bg = Image.composite(Image.new('RGB', (C, C), (40, 70, 150)), bg, glow.filter(ImageFilter.GaussianBlur(60)))
    mask = hawk.convert('L').point(lambda v: 0 if v < 12 else min(255, int(v * 1.2)))
    layer = Image.new('RGB', (C, C)); layer.paste(hawk, (hx, hy))
    m = Image.new('L', (C, C), 0); m.paste(mask, (hx, hy))
    bg = Image.composite(layer, bg, m.point(lambda v: int(v * .45)))
    # holographic tactical map glowing from below
    holo = Image.new('RGB', (C, C)); hd = ImageDraw.Draw(holo)
    for i in range(14):
        y = C - 6 - i * i * 1.4
        hd.line((0, y, C, y), fill=(30, 160, 200))
    for x in range(-400, C + 400, 48):
        hd.line((C / 2 + (x - C / 2) * .25, C - 120, x, C), fill=(30, 160, 200))
    hm = Image.new('L', (C, C), 0)
    ImageDraw.Draw(hm).rectangle((0, C - 120, C, C), fill=110)
    bg = Image.composite(holo, bg, hm.filter(ImageFilter.GaussianBlur(20)))
    return bg


def figure(photo):
    src = photo.convert('RGB')
    src = src.resize((int(src.width * K), int(src.height * K)), Image.LANCZOS)
    fig = Image.new('RGB', (C, C)); fig.paste(src, (OX, OY))
    # photo ends at the chest: continue the dark jacket down to the canvas edge
    bottom = OY + src.height - 2
    ImageDraw.Draw(fig).rectangle((0, bottom, C, C), fill=(8, 10, 18))
    # jacket -> Atreides navy, keeping folds (dark pixels below the neck only)
    lum = fig.convert('L')
    body = Image.new('L', (C, C), 0)
    ImageDraw.Draw(body).rectangle((0, P(0, 190)[1], C, C), fill=255)
    dark = lum.point(lambda v: 255 if v < 70 else 0)
    navy = Image.merge('RGB', [lum.point(lambda v, a=a, b=b: int(a + (b - a) * min(1, v / 70)))
                              for a, b in zip(NAVY, NAVY_HI)])
    fig = Image.composite(navy, fig, ImageChops.multiply(dark, body))
    d = ImageDraw.Draw(fig)
    # tunic front over the white shirt + high mandarin collar with gold piping
    d.polygon(poly(SHIRT), fill=(22, 36, 88))
    d.polygon(poly([(102, 186), (203, 182), (206, 206), (100, 210)]), fill=NAVY)
    d.line(poly([(102, 186), (203, 182)]), fill=GOLD_HI, width=3)
    d.line(poly([(100, 210), (206, 206)]), fill=GOLD, width=2)
    for y in range(220, 330, 20):  # gold buttons
        cx, cy = P(155, y); d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=GOLD, outline=GOLD_LO)
    d.line(poly([(155, 210), (156, 400)]), fill=(8, 14, 40), width=2)
    # collar hawk tabs
    for x in (115, 190):
        cx, cy = P(x, 197); d.polygon([(cx - 7, cy - 5), (cx + 7, cy - 5), (cx, cy + 7)], fill=GOLD_HI, outline=GOLD_LO)
    # gold epaulettes with fringe, following the shoulder line
    for (x0, y0, x1, y1) in ((10, 233, 75, 212), (225, 212, 290, 233)):
        a, b = P(x0, y0), P(x1, y1)
        d.polygon([(a[0], a[1] - 10), (b[0], b[1] - 10), (b[0], b[1] + 6), (a[0], a[1] + 6)], fill=GOLD, outline=GOLD_LO)
        d.line([(a[0], a[1] - 8), (b[0], b[1] - 8)], fill=GOLD_HI, width=3)
        for t in range(0, 11):
            x = a[0] + (b[0] - a[0]) * t / 10; y = a[1] + (b[1] - a[1]) * t / 10 + 6
            d.line((x, y, x, y + 12), fill=GOLD_HI if t % 2 else GOLD, width=3)
    # medal ribbons on the left breast (viewer's right) + command star
    rib = [(40, 90, 200), (200, 40, 40), (230, 200, 60), (40, 150, 70), (240, 240, 240), (120, 60, 180)]
    for i, col in enumerate(rib):
        x, y = P(222 + (i % 3) * 14, 246 + (i // 3) * 8)
        d.rectangle((x, y, x + 20, y + 10), fill=col, outline=(10, 10, 20))
    cx, cy = P(243, 272)
    d.regular_polygon((cx, cy, 14), 8, fill=GOLD, outline=GOLD_LO)
    d.regular_polygon((cx, cy, 7), 4, rotation=45, fill=(90, 150, 255))
    # light: cold rim light from the hologram (left/below), slight warm key
    fig = ImageEnhance.Contrast(fig).enhance(1.15)
    rim = Image.new('L', (C, C), 0)
    ImageDraw.Draw(rim).polygon([(0, C), (0, C * .35), (C * .42, C)], fill=70)
    fig = Image.composite(Image.new('RGB', (C, C), (60, 170, 230)), fig, rim.filter(ImageFilter.GaussianBlur(50)))
    mask = Image.new('L', (C, C), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(poly(FIGURE), fill=255)
    md.rectangle((P(0, 0)[0], P(0, 280)[1], P(293, 0)[0], C), fill=255)
    return fig, mask


def frame(img):
    """Dune-2000-like steel frame, drawn in pixel units."""
    d = ImageDraw.Draw(img)
    w = img.width
    d.rectangle((0, 0, w - 1, w - 1), outline=(10, 12, 22))
    d.rectangle((1, 1, w - 2, w - 2), outline=(120, 140, 180))
    d.rectangle((2, 2, w - 3, w - 3), outline=(60, 72, 110))
    for x, y in ((3, 3), (w - 6, 3), (3, w - 6), (w - 6, w - 6)):
        d.rectangle((x, y, x + 2, y + 2), fill=(170, 180, 210))
    return img


def plate(img, name, title):
    d = ImageDraw.Draw(img)
    w = img.width
    f1 = ImageFont.truetype('arialbd.ttf', 30)
    f2 = ImageFont.truetype('arialbd.ttf', 15)
    d.rectangle((24, w - 84, w - 25, w - 22), fill=(8, 12, 30), outline=(150, 120, 50), width=3)
    for txt, f, y, col in ((name, f1, w - 80, (240, 210, 120)), (title, f2, w - 44, (150, 190, 240))):
        tw = d.textlength(txt, font=f)
        d.text(((w - tw) / 2, y), txt, font=f, fill=col)
    return img


def pixelize(img, grid, colors):
    small = img.resize((grid, grid), Image.LANCZOS)
    return small.quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).convert('RGB')


def build(photo_path, logo_path, out_dir, grid=128, colors=56):
    fig, mask = figure(Image.open(photo_path))
    comp = Image.composite(fig, background(Image.open(logo_path)), mask.filter(ImageFilter.GaussianBlur(1.5)))
    vign = Image.new('L', (C, C), 0)
    ImageDraw.Draw(vign).ellipse((-C * .25, -C * .2, C * 1.25, C * 1.3), fill=255)
    comp = Image.composite(comp, Image.new('RGB', (C, C), (2, 3, 8)), vign.filter(ImageFilter.GaussianBlur(70)))
    px = pixelize(comp, grid, colors)
    # 1px dark outline around the figure, like the game's sprites
    m = mask.resize((grid, grid), Image.BOX).point(lambda v: 255 if v > 127 else 0)
    edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m)
    px.paste((6, 8, 20), mask=edge)
    os.makedirs(out_dir, exist_ok=True)
    up = 512 // grid
    plain = frame(px).resize((grid * up, grid * up), Image.NEAREST)
    out = {'commander': plain,
           'commander_named': plate(plain.copy(), 'М. А. КУКИН', 'ВЕРХОВНЫЙ ГЛАВНОКОМАНДУЮЩИЙ ДОМА АТРЕЙДЕС')}
    for n, big in out.items():
        assert big.size == (512, 512)
        big.save(os.path.join(out_dir, f'{n}_{grid}.png'))
    comp.save(os.path.join(out_dir, 'commander_hires.png'))


if __name__ == '__main__':
    a = sys.argv
    build(a[1], a[2], a[3], int(a[4]) if len(a) > 4 else 128, int(a[5]) if len(a) > 5 else 56)
