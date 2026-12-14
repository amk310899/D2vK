"""Painted (90s pre-rendered CG style) Atreides supreme-commander portrait, set in the game's briefing frame.

usage: python commander_portrait.py <photoBD7EFE84.png> <UI_GFX dir> <out_dir>
Face geometry comes from the photo (likeness); skin, hair, uniform, backdrop and frame are repainted/drawn.
Polygons are hand-picked for that photo, in crop coordinates (crop = CROP box of the 1280x1600 photo).
"""
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance, ImageFont, ImageOps

CROP = (-50, 60, 1210, 1160)          # padded: room for wide shoulders and the chest
W, H = 1260, 1100
DX = 200
DY = 20                               # polygons were measured on a crop starting 20px lower


def sh(pts):
    return [(x + DX, y + DY) for x, y in pts]


HEAD = sh([(400, 65), (330, 80), (270, 120), (230, 160), (212, 210), (218, 280), (225, 345), (220, 372), (228, 420),
           (245, 465), (272, 482), (280, 540), (298, 600), (306, 640), (300, 720), (590, 720), (584, 640),
           (582, 590), (596, 520), (602, 462), (614, 440), (624, 400), (620, 340), (621, 260), (608, 200),
           (580, 150), (540, 105), (470, 75)])
HAIRLINE = sh([(244, 330), (250, 215), (300, 180), (380, 168), (470, 152), (545, 168), (592, 222), (600, 330)])
EYES = sh([(362, 343), (520, 334)])
SKIN = [(0, (24, 8, 10)), (50, (84, 34, 22)), (105, (160, 84, 48)), (160, (220, 146, 92)),
        (215, (248, 204, 150)), (255, (255, 238, 208))]
STEEL = [(0, (20, 22, 34)), (90, (92, 98, 116)), (170, (176, 182, 196)), (255, (246, 248, 255))]
NAVY, GOLD, GOLD_HI, GOLD_LO = (14, 24, 66), (204, 156, 54), (255, 228, 130), (104, 64, 16)


def ramp(stops):
    lut = []
    for ch in range(3):
        for v in range(256):
            for (a, ca), (b, cb) in zip(stops, stops[1:]):
                if a <= v <= b:
                    lut.append(int(ca[ch] + (cb[ch] - ca[ch]) * (v - a) / (b - a)))
                    break
    return lut


def gmap(lum, stops):
    return Image.merge('RGB', (lum, lum, lum)).point(ramp(stops))


def pmask(pts, blur=0):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m


def backdrop(gfx):
    """Blue nebula + Atreides hawk taken from the game's own house-select art, out of focus."""
    art = Image.open(os.path.join(gfx, 'HOUSE_SE.TGA')).convert('RGB').crop((0, 95, 215, 293))
    bg = art.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    bg = ImageEnhance.Brightness(bg).enhance(0.8)
    random.seed(50)
    d = ImageDraw.Draw(bg)
    for _ in range(90):  # stars
        x, y, v = random.randrange(W), random.randrange(H), random.randrange(120, 255)
        d.point((x, y), fill=(v, v, 255))
    return bg


def head(photo):
    src = photo.convert('RGB').crop(CROP)
    soft = src
    for _ in range(3):                      # paint out pores/noise, keep the features
        soft = soft.filter(ImageFilter.MedianFilter(9))
    soft = Image.blend(soft, src.filter(ImageFilter.GaussianBlur(1.2)), 0.35)   # bring back eyes/brows/mouth lines
    lum = ImageOps.autocontrast(soft.convert('L'), cutoff=1)
    face = gmap(lum, SKIN)
    hair = gmap(ImageOps.autocontrast(lum.point(lambda v: min(255, int(v * 1.1)))), STEEL)
    out = Image.composite(hair, face, ImageChops.subtract(pmask(HEAD), pmask(HAIRLINE + [(800, 760), (444, 760)])).filter(ImageFilter.GaussianBlur(10)))
    # keep the real (blue) eye colour
    em = Image.new('L', (W, H), 0)
    for x, y in EYES:
        ImageDraw.Draw(em).ellipse((x - 15, y - 6, x + 15, y + 6), fill=230)
    out = Image.composite(ImageEnhance.Brightness(ImageEnhance.Color(src.filter(ImageFilter.GaussianBlur(1))).enhance(1.2)).enhance(1.15), out, em.filter(ImageFilter.GaussianBlur(4)))
    # cold rim light on the shadow side: classic pre-rendered CG two-light setup
    hm = pmask(HEAD)
    rim = ImageChops.subtract(hm, ImageChops.offset(hm, -22, 4)).filter(ImageFilter.GaussianBlur(9))
    out = Image.composite(Image.new('RGB', (W, H), (70, 130, 255)), out, rim.point(lambda v: int(v * .75)))
    return out, pmask(HEAD, 1.5)


def uniform(gfx):
    """High-collar Atreides dress tunic, drawn from scratch. Returns (image, mask)."""
    body = [(506, 668), (784, 668), (960, 705), (1130, 760), (1200, 860), (1240, 1100), (20, 1100), (60, 860), (130, 760), (330, 705)]
    m = pmask(body)
    img = Image.new('RGB', (W, H), NAVY)
    # cloth shading: warm key from the left falling off to the right, chest highlight, dark sides
    shade = Image.linear_gradient('L').rotate(90).resize((W, H)).point(lambda v: 30 + v // 2)
    img = Image.composite(Image.new('RGB', (W, H), (38, 62, 140)), img, shade)
    hl = Image.new('L', (W, H), 0)
    ImageDraw.Draw(hl).ellipse((260, 740, 620, 1020), fill=130)
    img = Image.composite(Image.new('RGB', (W, H), (84, 116, 204)), img, hl.filter(ImageFilter.GaussianBlur(60)))
    side = Image.new('L', (W, H), 0)
    sd = ImageDraw.Draw(side); sd.rectangle((0, 0, 150, H), fill=170); sd.rectangle((1080, 0, W, H), fill=200)
    img = Image.composite(Image.new('RGB', (W, H), (4, 6, 20)), img, side.filter(ImageFilter.GaussianBlur(50)))
    d = ImageDraw.Draw(img)
    # sleeve seams
    d.line([(330, 760), (300, 1100)], fill=(8, 12, 36), width=5)
    d.line([(960, 760), (990, 1100)], fill=(6, 10, 30), width=5)
    # front placket + double row of buttons
    d.polygon([(612, 710), (678, 710), (690, 1100), (600, 1100)], fill=(10, 16, 46))
    d.line([(612, 710), (600, 1100)], fill=GOLD, width=3); d.line([(678, 710), (690, 1100)], fill=GOLD, width=3)
    for y in range(780, 1100, 80):
        for x in (560, 730):
            d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=GOLD, outline=GOLD_LO, width=3)
            d.ellipse((x - 8, y - 9, x, y - 1), fill=GOLD_HI)
    # collar: tall band wrapped round the neck, gold piping top and bottom
    collar = [(496, 640), (545, 660), (645, 668), (745, 660), (794, 640), (804, 708), (745, 726), (645, 732), (545, 726), (486, 708)]
    d.polygon(collar, fill=(18, 30, 80))
    d.line(collar[:5], fill=GOLD_HI, width=6, joint='curve')
    d.line(collar[5:], fill=GOLD, width=5, joint='curve')
    d.line([(645, 668), (645, 732)], fill=(6, 10, 30), width=4)
    for x in (560, 730):                       # collar stars
        d.regular_polygon((x, 694, 13), 5, fill=GOLD_HI, outline=GOLD_LO)
    cm = pmask(collar)
    extra = Image.new('L', (W, H), 0)
    ed = ImageDraw.Draw(extra)
    # epaulettes: braided gold boards with fringe
    for sx, pts in ((1, [(120, 770), (350, 700), (366, 740), (140, 816)]), (-1, [(1140, 770), (910, 700), (894, 740), (1120, 816)])):
        d.polygon(pts, fill=GOLD, outline=GOLD_LO)
        ed.polygon([pts[0], pts[1], pts[2], (pts[3][0] - 30 * sx, pts[3][1] + 60), (pts[0][0] - 40 * sx, pts[0][1] + 50)], fill=255)
        (x0, y0), (x1, y1) = pts[0], pts[1]
        for i in range(1, 16):
            t = i / 16
            ax, ay = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            d.line((ax, ay + 3, ax + 16 * sx, ay + 42), fill=GOLD_HI if i % 2 else GOLD_LO, width=4)
        for i in range(0, 10):                  # fringe at the shoulder end
            t = i / 9
            fx, fy = pts[0][0] + (pts[3][0] - pts[0][0]) * t - 4 * sx, pts[0][1] + (pts[3][1] - pts[0][1]) * t
            d.line((fx, fy, fx - 22 * sx, fy + 50), fill=GOLD_HI if i % 2 else GOLD, width=5)
    # aiguillette: gold cords from the viewer's-right shoulder to the placket
    for k, col in ((0, GOLD), (14, GOLD_HI), (30, GOLD)):
        d.arc((700, 560 - k, 960, 900 + k), 20, 150, fill=col, width=6)
    # ribbons (viewer's right breast)
    cols = [(52, 104, 220), (210, 48, 44), (236, 206, 70), (44, 160, 84), (240, 240, 244), (136, 70, 190), (230, 120, 40), (60, 190, 200), (200, 60, 120)]
    for i, col in enumerate(cols):
        x, y = 800 + (i % 3) * 46, 900 + (i // 3) * 24
        d.rectangle((x, y, x + 44, y + 22), fill=col, outline=(8, 10, 24), width=2)
        d.line((x + 22, y + 2, x + 22, y + 20), fill=tuple(min(255, c + 60) for c in col), width=4)
    # golden Atreides hawk as the commander's badge (viewer's left breast)
    hawk = Image.open(os.path.join(gfx, 'ATLOGO.BMP')).convert('RGB')
    hl2 = ImageOps.autocontrast(hawk.convert('L'))
    gold = gmap(hl2, [(0, GOLD_LO), (128, GOLD), (255, GOLD_HI)]).resize((170, 180), Image.LANCZOS)
    img.paste(gold, (330, 850), hl2.resize((170, 180)).point(lambda v: 255 if v > 40 else 0))
    return img, ImageChops.lighter(ImageChops.lighter(m, cm), extra).filter(ImageFilter.GaussianBlur(1.5))


def window_box(frame):
    """Find the dark picture window of INGBRIEF.BMP."""
    g = frame.convert('L').point(lambda v: 255 if v < 40 else 0)
    x0, y0, x1, y1 = g.crop((10, 30, 290, 285)).getbbox()
    return x0 + 10, y0 + 30, x1 + 10, y1 + 30


def build(photo_path, gfx, out_dir):
    hd, hmask = head(Image.open(photo_path))
    un, umask = uniform(gfx)
    comp = backdrop(gfx)
    comp = Image.composite(hd, comp, hmask)
    # contact shadow of the chin on the collar, then the tunic on top of the neck
    comp = Image.composite(un, comp, umask)
    comp = ImageEnhance.Contrast(comp).enhance(1.08).crop((31, 0, 1229, 1100))
    frame = Image.open(os.path.join(gfx, 'INGBRIEF.BMP')).convert('RGB')
    x0, y0, x1, y1 = window_box(frame)
    pic = comp.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    pic = ImageOps.posterize(pic, 5)                       # 15-bit colour, like the game's R16 art
    frame.paste(pic, (x0, y0))
    big = frame.resize((frame.width * 2, frame.height * 2), Image.NEAREST)
    d = ImageDraw.Draw(big)
    f = ImageFont.truetype('arialbd.ttf', 19)
    txt = 'М. А. КУКИН'
    d.text((300 - d.textlength(txt, font=f) / 2, 614), txt, font=f, fill=(236, 200, 110))
    os.makedirs(out_dir, exist_ok=True)
    assert big.size == (600, 700)
    big.save(os.path.join(out_dir, 'commander_framed.png'))
    comp.save(os.path.join(out_dir, 'commander_painting.png'))


if __name__ == '__main__':
    build(*sys.argv[1:4])
