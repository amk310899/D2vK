"""Дом отца и Kia Sportage в DATA.R16 (номера кадров не меняются).
usage: python gfx.py <DATA.R16 исходный> <Templates.bin> <папка src с распакованными архивами> <out DATA.R16> [preview.png]"""
import math, os, random, struct, sys
from PIL import Image, ImageDraw, ImageFilter
import r16
from templates import Templates, indexes, MB, ME

HOUSE, HOUSE_D, CAR = 3103, 3104, 1934
REF = dict(house=(-1, 28))        # сдвиг спрайта: x от левого края 3 клеток, низ выше нижнего края участка на 28 px (у родной площадки 29)
CAR_AT = (32, 30)                  # точка юнита в кадре 64x64: низ машины на +10 px от неё, как у родной техники
_handle = [0x7D200000]


def rgb555(c): return (c[0] >> 3) << 10 | (c[1] >> 3) << 5 | c[2] >> 3


def to_frames(images, anchors, like):
    """RGBA-картинки (альфа 255 — тело, 115 — тень, 0 — пусто) в кадры с одной общей палитрой на группу."""
    cols = {}
    for im in images:
        for n, c in sorted(im.getcolors(1 << 20)):
            if c[3] > 200: cols.setdefault(rgb555(c), len(cols) + 2)
    assert len(cols) <= 238, len(cols)                       # 240-255 — цвет дома, игра их перекрашивает
    pal = [0] * 256
    for v, i in cols.items(): pal[i] = v
    _handle[0] += 16; h = _handle[0]; out = []
    for k, (im, (ax, ay)) in enumerate(zip(images, anchors)):
        box = im.getchannel('A').getbbox() or (0, 0, 1, 1); c = im.crop(box)
        f = r16.Frame(); f.fmt = 2 if k else 1; f.w, f.h = c.size; f.ox, f.oy = ax - box[0], ay - box[1]
        f.ih, f.ph, f.bpp, f.fh, f.fw, f.al = h + k, h, 8, like.fh, like.fw, 0
        f.data = bytes(cols[rgb555(p)] if p[3] > 200 else 1 if p[3] > 60 else 0 for p in c.get_flattened_data())
        f.pal = None if k else struct.pack('<II256H', h, h, *pal); out.append(f)
    return out


def reduce_colours(images, n=230):
    """Свести группу картинок к общей палитре (для рендеров, не прошедших подгонку)."""
    W = max(i.width for i in images); s = Image.new('RGB', (W, sum(i.height for i in images))); y = 0
    for i in images: s.paste(i.convert('RGB'), (0, y)); y += i.height
    s = s.quantize(n, dither=Image.Dither.NONE).convert('RGB'); y = 0; out = []
    for i in images: c = s.crop((0, y, i.width, y + i.height)).convert('RGBA'); c.putalpha(i.getchannel('A')); out.append(c); y += i.height
    return out


def sand(w, h, seed):
    """Фон значка: небо Арракиса и дюны."""
    r = random.Random(seed); im = Image.new('RGB', (w, h)); p = im.load()
    for x in range(w):
        hor = h * .30 + 2.2 * math.sin(x / 9.) + 1.2 * math.sin(x / 4. + 1)
        for y in range(h):
            g = r.randint(-5, 5)
            if y < hor: t = y / hor; c = (196 + 30 * t, 138 + 40 * t, 84 + 34 * t)
            else: t = (y - hor) / (h - hor); c = (206 - 34 * t, 160 - 34 * t, 102 - 26 * t)
            p[x, y] = tuple(max(0, min(255, int(v + g))) for v in c)
    return im


def icon(fg, like):
    """Значок 60x47 в чёрной рамке, как у игры."""
    bg = sand(60, 47, 5).convert('RGBA'); s = min(58 / fg.width, 43 / fg.height); f = fg.resize((round(fg.width * s), round(fg.height * s)), Image.LANCZOS)
    bg.alpha_composite(f, ((60 - f.width) // 2, 45 - f.height)); p = bg.load()
    for x in range(60):
        for y in range(47):
            if x in (0, 1, 58, 59) or y in (0, 1, 45, 46): p[x, y] = (0, 0, 0, 255)
            else: p[x, y] = p[x, y][:3] + (255,)
    fr, = to_frames(reduce_colours([bg]), [(0, 0)], like); fr.fw, fr.fh, fr.ox, fr.oy = like.fw, like.fh, like.ox, like.oy; return fr


def car_icon_source(src):
    im = Image.open(os.path.join(src, 'car_kia_sportage_A2/preview/big_4views.png')).convert('RGB').crop((282, 24, 452, 172))
    bg = im.getpixel((0, 0)); out = im.convert('RGBA'); p = out.load()
    for x in range(im.width):
        for y in range(im.height):
            c = p[x, y]
            if max(abs(a - b) for a, b in zip(c, bg)) < 6: p[x, y] = (0, 0, 0, 0)
            elif max(abs(c[i] / bg[i] - c[0] / bg[0]) for i in range(3)) < .04: p[x, y] = (0, 0, 0, 115)   # тень
    return out.crop(out.getchannel('A').getbbox())


def grounded(im, k):
    """Тень под днищем: пятно машины на земле (k — направление, 11.25 градуса). Без неё машина кажется летящей."""
    a = math.radians(-k * 11.25); fx, fy = -math.sin(a), -math.cos(a); L, W, R, c = 19.5, 8.4, 5.5, math.cos(math.radians(50))
    q = []                                                        # прямоугольник со скруглёнными углами: острые углы торчали из-под бамперов
    for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for t in range(t0, t0 + 91, 15): q.append((sx * (L - R) + R * math.cos(math.radians(t)), sy * (W - R) + R * math.sin(math.radians(t))))
    q = [((x * fx - y * fy) + 32, (x * fy + y * fx) * c + 36) for x, y in q]
    m = Image.new('L', (im.width * 4, im.height * 4)); ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in q], fill=255)
    m = m.resize(im.size, Image.BOX).point(lambda v: 115 if v > 127 else 0); out = im.copy(); p, s = out.load(), m.load()
    for x in range(im.width):
        for y in range(im.height):
            if p[x, y][3] == 0 and s[x, y]: p[x, y] = (0, 0, 0, 115)
    solid = out.getchannel('A').point(lambda v: 255 if v else 0).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)).load()
    for x in range(im.width):                                     # тонкие усики тени от зеркал
        for y in range(im.height):
            if p[x, y][3] == 115 and not solid[x, y]: p[x, y] = (0, 0, 0, 0)
    return out


def windows(raw, n):
    """Свет в окнах, пока дом строит: стёкла рендера (голубоватые) мягко загораются тёплым."""
    r = raw.convert('RGBA'); out = []
    for k in range(n):
        t = .35 + .65 * math.sin(math.pi * (k + .5) / n); im = Image.new('RGBA', r.size); q, p = im.load(), r.load()
        for x in range(r.width):
            for y in range(r.height):
                c = p[x, y]
                if c[3] > 200 and c[2] > c[0] + 8 and y > 8: q[x, y] = (int(120 + 135 * t), int(90 + 120 * t), int(50 + 50 * t), 255)
        out.append(im)
    return out


if __name__ == '__main__':
    src_r16, tpl, src, dst = sys.argv[1:5]
    F = r16.load(src_r16); t = Templates(tpl); ix = indexes(t); assert ix['end'] == len(F)
    H = [Image.open(os.path.join(src, 'house_G5_3x3/sprite', n)).convert('RGBA') for n in ('house_G5_3x3.png', 'house_G5_3x3_damaged.png')]
    def anchor(im): return (REF['house'][0], im.height + REF['house'][1])
    F[HOUSE], F[HOUSE_D] = to_frames(H, [anchor(i) for i in H], F[HOUSE])
    cars = [Image.open(os.path.join(src, f'car_kia_sportage_A2/sprite/frames/car_{k:02d}.png')).convert('RGBA') for k in range(32)]
    boot = [Image.open(os.path.join(src, f'car_kia_sportage_A2/sprite/unload/unload_{k:02d}.png')).convert('RGBA') for k in range(11)]
    fr = to_frames([grounded(c, k) for k, c in enumerate(cars)] + [grounded(c, 12) for c in boot], [CAR_AT] * 43, F[CAR]); F[CAR:CAR + 32] = fr[:32]
    u = ix['anim_art'][0]; assert t.name('e_names', 0, 50) == 'EX_HARV'          # разгрузка у завода: открывает багажник
    for k in range(11): f = fr[32 + k]; f.fmt, f.pal, f.fw, f.fh = 1, fr[0].pal, F[u + k].fw, F[u + k].fh; F[u + k] = f
    a = ix['bld_anim'][t.get('blds', 0, 'anim')]; n = t.d[t.tail + 86 + 4 * ME + t.get('blds', 0, 'anim')]
    raw = Image.open(os.path.join(src, 'house_G5_3x3/sprite/house_G5_3x3_raw_before_palette.png')); w = windows(raw, n)
    F[a:a + n] = to_frames(w, [anchor(H[0])] * n, F[a])
    F[ix['unit_icon'] + 8] = icon(car_icon_source(src), F[ix['unit_icon'] + 8])
    F[ix['bld_icon']] = icon(H[0], F[ix['bld_icon']])
    r16.save(dst, F); G = r16.load(dst); assert len(G) == len(F)
    if len(sys.argv) > 5:
        P = r16.palettes(G); S = Image.new('RGB', (560, 260), (206, 160, 102)); x = 0
        for i, (px, py) in {HOUSE: (0, 110), HOUSE_D: (110, 110), CAR + 4: (240, 60), CAR + 12: (300, 60), CAR + 20: (360, 60), CAR + 28: (420, 60)}.items():
            im = r16.image(G[i], P); S.paste(im, (px - G[i].ox, py - G[i].oy), im)
        im = r16.image(G[HOUSE], P); S.paste(im, (1, 220 - G[HOUSE].oy), im); im = r16.image(G[a + n // 2], P); S.paste(im, (-G[a + n // 2].ox, 220 - G[a + n // 2].oy), im)
        for k, i in enumerate((ix['unit_icon'] + 8, ix['bld_icon'])): S.paste(r16.image(G[i], P), (150 + 70 * k, 150))
        S.resize((1680, 780), Image.NEAREST).save(sys.argv[5])
    print('ok', len(F), 'кадров')
