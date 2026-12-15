"""Новая заставка главного меню из готовой картинки 16:10.

Положение рамки, логотипа и глаз берётся из data/UI_DATA/MainMenu.uil:
  ANIMATION duneLogo 211,0 220x100 | l_eye 437,43 160x70 | r_eye 38,40 160x70
  BUTTON credits (WWLOGO) 12,364 148x31 | GROUPBOX gb 220,150 200x185 (кнопки 250,170..340)
Рамку меню вставляем родную из Title.tga, потому что кнопки рисуются по фиксированным
координатам. Кадры анимаций заполняем одним и тем же куском нового фона,
поэтому анимации становятся неподвижными.

usage: python menu_title.py <new_image> <UI_GFX dir> <out_dir> [frame_bottom]
       python menu_title.py <new_image> <UI_GFX dir> <out_dir> <x0 y0 x1 y1>  # меню в рамку с картинки
       python menu_title.py <new_image> <UI_GFX dir> <out_dir> cover=<y>     # меню как в оригинале
"""
import struct, sys, os
from PIL import Image, ImageFilter

FRAME = (220, 150, 420, 335)        # деревянная рамка в Title.tga = GROUPBOX gb 220,150 200x185
ANIMS = {'LOGOANIM.TGA': (211, 0, 220, 100), 'L_EYE.TGA': (437, 43, 160, 70),
         'R_EYE.TGA': (38, 40, 160, 70)}
WWLOGO = (12, 364, 148, 31)


def write_tga16(im, path):
    """16-битный TGA (A1R5G5B5, снизу вверх), как в оригинальных файлах игры."""
    im = im.convert('RGB'); w, h = im.size
    hdr = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 16, 1)
    px = im.transpose(Image.FLIP_TOP_BOTTOM).get_flattened_data()
    data = struct.pack('<%dH' % (w * h), *[0x8000 | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3 for r, g, b in px])
    open(path, 'wb').write(hdr + data + b'\0' * 8 + b'TRUEVISION-XFILE.\0')


MENU_BUTTONS = ['startCampaignGame 0', 'loadMission 0', 'startSelectedGame 0', 'startMultiplayer 0',
                'replayIntro 0', 'options 0', 'exit 0']  # сверху вниз, как в оригинале


def read_uil(path):
    d = open(path, 'rb').read(); p = 4; L = []
    while p < len(d):
        n = struct.unpack('<H', d[p:p + 2])[0]; L.append(d[p + 2:p + 2 + n]); p += 2 + n
    return d[:4], L


def write_uil(path, head, L):
    open(path, 'wb').write(head + b''.join(struct.pack('<H', len(s)) + s for s in L))


def move_menu(uil_src, uil_out, inner):
    """Переносит окно меню и 7 кнопок в прямоугольник inner=(x0,y0,x1,y1) (тёмная часть рамки
    на картинке). Кнопки 140 в ширину по центру, равномерно по высоте."""
    head, L = read_uil(uil_src)
    x0, y0, x1, y1 = inner; n = len(MENU_BUTTONS)
    bh = min(20, (y1 - y0) // n - 1); pitch = (y1 - y0 - bh) // (n - 1)
    bx = (x0 + x1) // 2 - 70
    top = y0 + (y1 - y0 - (pitch * (n - 1) + bh)) // 2
    def s(v): return v.encode() + b'\0'
    for i, e in enumerate(L):
        t = e.rstrip(b'\0').decode('latin1')
        if t == 'GROUPBOX gb':
            L[i + 1], L[i + 2] = s(f'{x0} {y0}'), s(f'{x1 - x0} {y1 - y0}')
        elif t.startswith('BUTTON ') and t[7:] in MENU_BUTTONS:
            k = MENU_BUTTONS.index(t[7:])
            L[i + 1], L[i + 2] = s(f'{bx}, {top + k * pitch}'), s(f'140, {bh}')
    write_uil(uil_out, head, L)


def build(src, gfx, out, frame_bottom=FRAME[3], native_frame=True, cover_to=0):
    """native_frame=False: рамку не трогаем, берём нарисованную на картинке (меню переносим move_menu).
    frame_bottom: если сгенерированная рамка ниже родной, родная растягивается вниз
    (углы с заклёпками не искажаются), чтобы её закрыть."""
    os.makedirs(out, exist_ok=True)
    bg = Image.open(src).convert('RGB').resize((640, 400), Image.LANCZOS)
    fr = Image.open(os.path.join(gfx, 'Title.tga')).convert('RGB').crop(FRAME)
    if native_frame and frame_bottom > FRAME[3]:
        w, h, c = fr.size[0], fr.size[1], 30
        new_h = frame_bottom - FRAME[1]
        tall = Image.new('RGB', (w, new_h))
        tall.paste(fr.crop((0, 0, w, c)), (0, 0))
        tall.paste(fr.crop((0, c, w, h - c)).resize((w, new_h - 2 * c), Image.BICUBIC), (0, c))
        tall.paste(fr.crop((0, h - c, w, h)), (0, new_h - c))
        fr = tall
    if native_frame:
        bg.paste(fr, FRAME[:2])
    if cover_to:  # закрыть низ нарисованной рамки под родной: зеркалим полосу песка снизу
        e = 10  # ширина мягкого края
        x0, y0, x1 = FRAME[0] - e, FRAME[3], FRAME[2] + e
        h = cover_to - y0; src_h = min(h, 14)  # ниже 14 строк начинается надпись Copyright
        donor = bg.crop((x0, cover_to, x1, cover_to + src_h)).transpose(Image.FLIP_TOP_BOTTOM)
        donor = donor.resize((x1 - x0, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
        mask = Image.new('L', donor.size, 255)  # мягкие боковые края
        for i in range(e):
            for y in range(h): mask.putpixel((i, y), 255 * i // e); mask.putpixel((x1 - x0 - 1 - i, y), 255 * i // e)
        bg.paste(donor, (x0, y0), mask)
    write_tga16(bg, os.path.join(out, 'Title.tga'))
    bg.save(os.path.join(out, 'Title_preview.png'))
    for name, (x, y, w, h) in ANIMS.items():
        n = Image.open(os.path.join(gfx, name)).size[0] // w
        tile = bg.crop((x, y, x + w, y + h)); strip = Image.new('RGB', (w * n, h))
        for i in range(n): strip.paste(tile, (i * w, 0))
        write_tga16(strip, os.path.join(out, name))
    x, y, w, h = WWLOGO
    write_tga16(bg.crop((x, y, x + w, y + h)), os.path.join(out, 'WWLOGO.TGA'))
    return bg


if __name__ == '__main__':
    a = sys.argv
    if len(a) > 7:  # <x0 y0 x1 y1> внутренней части нарисованной рамки: меню переносим туда
        inner = tuple(int(v) for v in a[4:8])
        build(a[1], a[2], a[3], native_frame=False)
        uil = os.path.join(a[2], '..', 'UI_DATA', 'MainMenu.uil')
        move_menu(uil, os.path.join(a[3], 'MainMenu.uil'), inner)
        h0, L0 = read_uil(uil); h1, L1 = read_uil(os.path.join(a[3], 'MainMenu.uil'))
        assert h0 == h1 and len(L0) == len(L1), 'структура UIL изменилась'
    elif len(a) > 4 and a[4].startswith('cover='):  # родная рамка как в оригинале, низ нарисованной закрыть
        build(a[1], a[2], a[3], cover_to=int(a[4][6:]))
    else:
        build(a[1], a[2], a[3], *(int(v) for v in a[4:5]))
    # self-check: записанный TGA читается и совпадает по размеру с оригиналом
    for n in ['Title.tga', *ANIMS, 'WWLOGO.TGA']:
        o = Image.open(os.path.join(a[2], n)); m = Image.open(os.path.join(a[3], n))
        assert o.size == m.size, (n, o.size, m.size)
    print('ok')
