"""Главное меню на весь экран 1280x720 (16:9): фон, рамка с крупными кнопками, строка издания.
Фон подложен как рамка меню (GROUPBOX): её можно поставить в любое место. На других экранах так делать нельзя — лишний элемент
портит экран (крестик в углу, пропавшие кнопки), в главном меню число элементов не меняется.
Координаты в MainMenu.uil игра отсчитывает от угла 640x400 по центру экрана, поэтому они сдвинуты на (-320, -160).
usage: python title_full.py <картинка 1586x992> <UI_GFX с родными файлами> <UI_DATA с родными файлами> <папка data игры> [preview.png]"""
import os, random, struct, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, OX, OY = 1280, 720, 320, 160
FRAME = (446, 397, 834, 682)                         # рамка меню на экране
BTN_W, BTN_H, PITCH = 270, 28, 34
ANIMS = {'LOGOANIM.TGA': (211, 0, 220, 100), 'L_EYE.TGA': (437, 43, 160, 70), 'R_EYE.TGA': (38, 40, 160, 70)}
LOGO = (30, 655, 148, 31)                            # надпись Westwood (кнопка «титры»), координаты экрана
MENU = ['startCampaignGame 0', 'loadMission 0', 'startSelectedGame 0', 'startMultiplayer 0', 'replayIntro 0', 'options 0', 'exit 0']


def tga(im, path):
    im = im.convert('RGB'); w, h = im.size
    px = im.transpose(Image.FLIP_TOP_BOTTOM).get_flattened_data()
    open(path, 'wb').write(struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 16, 1) +
                           struct.pack('<%dH' % (w * h), *[0x8000 | r >> 3 << 10 | g >> 3 << 5 | b >> 3 for r, g, b in px]) + b'\0' * 8 + b'TRUEVISION-XFILE.\0')


def paste_soft(base, piece, xy, r=10):
    m = Image.new('L', piece.size, 0); ImageDraw.Draw(m).rectangle((r, r, piece.width - 1 - r, piece.height - 1 + r), fill=255)
    base.paste(piece, xy, m.filter(ImageFilter.GaussianBlur(r / 2)))


def picture(art):
    k = W / art.width; s = art.resize((W, round(art.height * k)), Image.LANCZOS); im = s.crop((0, 0, W, H))
    box = lambda *b: tuple(round(v * k) for v in b)
    paste_soft(im, s.crop((FRAME[0] - 30, 726, FRAME[2] + 30, 756)), (FRAME[0] - 30, H - 44), 6); paste_soft(im, s.crop((FRAME[0] - 30, 726, FRAME[2] + 30, 756)), (FRAME[0] - 30, H - 30), 6)             # песок под рамкой
    fr = art.crop((553, 497, 1034, 899)).resize((FRAME[2] - FRAME[0], FRAME[3] - FRAME[1]), Image.LANCZOS); im.paste(fr, FRAME[:2])
    lg = s.crop(box(0, 850, 440, 992)); paste_soft(im, lg, (0, H - lg.height), 14)                           # надпись Westwood поднята в кадр
    d = ImageDraw.Draw(im); f = ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf', 19); t = 'Издание к 50-летию Михаила Александровича'
    x = W // 2 - d.textlength(t, font=f) / 2
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 2)): d.text((x + dx, H - 26 + dy), t, font=f, fill=(34, 14, 6))
    d.text((x, H - 26), t, font=f, fill=(255, 214, 140))
    return grain(im)


def grain(im):
    """лёгкий шум против ступенек в 16 битах"""
    r = random.Random(50); p = im.load()
    for y in range(im.height):
        for x in range(im.width): n = r.randint(0, 7); p[x, y] = tuple(min(255, v + n) for v in p[x, y])
    return im


def uil(path):
    d = open(path, 'rb').read(); L, p = [], 4
    while p < len(d): n = struct.unpack_from('<H', d, p)[0]; L.append(d[p + 2:p + 2 + n]); p += 2 + n
    return d[:4], L


def save_uil(path, head, L): open(path, 'wb').write(head + b''.join(struct.pack('<H', len(e)) + e for e in L))
def s_(v): return v.encode() + b'\0'
def txt(e): return e.rstrip(b'\0').decode('latin1').strip()
def box(name, x, y, w, h, gfx): return [s_(v) for v in ('GROUPBOX ' + name, f'{x}, {y}', f'{w}, {h}', 'Black', 'Black', gfx, 'END_GROUPBOX')]


def menu(src, dst):
    head, L = uil(src); done = 0
    x = W // 2 - BTN_W // 2 - OX; y0 = (FRAME[1] + FRAME[3]) // 2 - (PITCH * 6 + BTN_H) // 2 - OY
    g = next(i for i, e in enumerate(L) if txt(e) == 'GROUPBOX gb'); e = next(i for i in range(g, len(L)) if txt(L[i]) == 'END_GROUPBOX'); del L[g:e + 1]
    i = next(i for i, e in enumerate(L) if txt(e) == 'END_BACKGROUND'); L[i + 1:i + 1] = box('gb', -OX, -OY, W, H, 'mkmenu')      # фон во весь экран, под кнопками
    for i, e in enumerate(L):
        t = txt(e)
        if t.startswith('BUTTON ') and t[7:] in MENU:
            L[i + 1], L[i + 2] = s_(f'{x}, {y0 + PITCH * MENU.index(t[7:])}'), s_(f'{BTN_W}, {BTN_H}'); done += 1
            assert '_up' in txt(L[i + 10]) and '_dn' in txt(L[i + 11]), (txt(L[i + 10]), txt(L[i + 11])); L[i + 10], L[i + 11] = s_('mkbut_up'), s_('mkbut_dn')
        elif t == 'BUTTON credits': L[i + 1] = s_(f'{LOGO[0] - OX}, {LOGO[1] - OY}'); done += 1
        elif t == 'TEXTBOX_R versionnumber': L[i + 1] = s_(f'{W - 115 - OX}, {H - 22 - OY}'); done += 1
    assert done == 9, done
    save_uil(dst, head, L)


def find(folder, name):
    r = [f for f in os.listdir(folder) if f.lower() == name.lower()]; return os.path.join(folder, r[0]) if r else None


def button(gfx, n, out):
    """Родная кнопка 140x20, растянутая с сохранением краёв."""
    im = Image.open(find(gfx, n + '.tga') or find(gfx, n + '.bmp')).convert('RGB'); c = 8; k = BTN_H / im.height
    a, m, z = (im.crop(q).resize(r, Image.LANCZOS) for q, r in (((0, 0, c, im.height), (round(c * k), BTN_H)), ((c, 0, im.width - c, im.height), (BTN_W - 2 * round(c * k), BTN_H)), ((im.width - c, 0, im.width, im.height), (round(c * k), BTN_H))))
    b = Image.new('RGB', (BTN_W, BTN_H)); b.paste(m, (a.width, 0)); b.paste(a, (0, 0)); b.paste(z, (BTN_W - z.width, 0)); tga(b, out)


if __name__ == '__main__':
    art, gfx, uis, data = sys.argv[1:5]; im = picture(Image.open(art).convert('RGB')); out = os.path.join(data, 'UI_GFX')
    tga(im, os.path.join(out, 'mkmenu.tga')); tga(im.crop((OX, OY, OX + 640, OY + 400)), os.path.join(out, 'Title.tga'))
    for n, (x, y, w, h) in ANIMS.items():
        fw, fh = struct.unpack_from('<HH', open(os.path.join(gfx, n), 'rb').read(18), 12); c = im.crop((x + OX, y + OY, x + OX + w, y + OY + h)); s = Image.new('RGB', (fw, fh))
        for k in range(0, fw, w): s.paste(c, (k, 0))
        tga(s, os.path.join(out, n))
    x, y, w, h = LOGO; tga(im.crop((x, y, x + w, y + h)), os.path.join(out, 'WWLOGO.TGA'))
    for n in ('up', 'dn'): button(gfx, 'but1_' + n, os.path.join(out, f'mkbut_{n}.tga'))
    menu(find(uis, 'MainMenu.uil'), os.path.join(data, 'UI_DATA/MainMenu.uil'))
    if len(sys.argv) > 5: im.save(sys.argv[5])
