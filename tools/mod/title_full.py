"""Экраны меню под каждое разрешение: главное меню на весь экран, меню «Разрешение экрана», поля у выбора Дома и брифингов.
Игра считает координаты в .uil от угла 640x400 по центру экрана. Первые 4 байта .uil — число строк, его обязательно обновлять.
Наборы кладутся в <игра>/mkres/<ШxВ>/UI_GFX|UI_DATA, в data копирует их программа запуска (tools/launcher).
usage: python title_full.py <картинка 1586x992> <UI_GFX родной> <UI_DATA родной> <папка игры>"""
import os, random, re, shutil, struct, sys
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SIZES = [(640, 480), (800, 600), (1024, 768), (1280, 720), (1600, 900), (1920, 1080)]
DEFAULT, CODE = (1280, 720), 101                     # кнопка i пишет CODE + i в SerialComPort, программа запуска читает
ANIMS = {'LOGOANIM.TGA': (211, 0, 220, 100), 'L_EYE.TGA': (437, 43, 160, 70), 'R_EYE.TGA': (38, 40, 160, 70)}
MENU = ['startCampaignGame 0', 'loadMission 0', 'startSelectedGame 0', 'startMultiplayer 0', 'replayIntro 0', 'options 0', 'exit 0']
AX, AY, AX1, AY1 = 553, 497, 1034, 899                # рамка на картинке


def tga(im, path):
    im = im.convert('RGB'); w, h = im.size; px = im.transpose(Image.FLIP_TOP_BOTTOM).tobytes()
    a = struct.pack('<%dH' % (w * h), *[0x8000 | r >> 3 << 10 | g >> 3 << 5 | b >> 3 for r, g, b in zip(px[::3], px[1::3], px[2::3])])
    open(path, 'wb').write(struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 16, 1) + a + b'\0' * 8 + b'TRUEVISION-XFILE.\0')


def grain(im):
    """лёгкий шум против ступенек в 16 битах"""
    r = random.Random(50); b = im.tobytes(); n = [r.randint(0, 7) for _ in range(4099)]; k = len(n)
    return Image.frombytes('RGB', im.size, bytes(min(255, v + n[i // 3 % k]) for i, v in enumerate(b)))


def paste_soft(base, piece, xy, r=10, left=True):
    m = Image.new('L', piece.size, 0); ImageDraw.Draw(m).rectangle((r if left else -3 * r, r, piece.width - 1 - r, piece.height - 1 + r), fill=255)
    base.paste(piece, xy, m.filter(ImageFilter.GaussianBlur(r / 2)))


def layout(W, H):
    k = max(W / 1586, H / 992); cx = (1586 * k - W) / 2; foot = max(24, round(38 * H / 720)); y0 = round(AY * k); bot = min(round(AY1 * k), H - foot)
    F = (round(AX * k - cx), y0 - round(4 * k), round(AX1 * k - cx), bot); ih = (F[3] - F[1]) - 2 * round(36 * k * (F[3] - F[1]) / ((AY1 - AY) * k)); pitch = ih // 7
    bh = min(round(pitch * .84), 40); bw = round((F[2] - F[0]) * .7); x = (F[0] + F[2]) // 2 - bw // 2; y = (F[1] + F[3]) // 2 - (pitch * 6 + bh) // 2
    return k, cx, foot, F, (x, y, bw, bh, pitch)


def picture(art, W, H):
    k, cx, foot, F, _ = layout(W, H); s = art.resize((round(1586 * k), round(992 * k)), Image.LANCZOS); im = s.crop((round(cx), 0, round(cx) + W, H))
    strip = art.crop((AX - 37, 901, AX1 + 37, 937)).resize((round((AX1 - AX + 74) * k), round(36 * k)), Image.LANCZOS); y = F[3] - round(4 * k); soft = max(2, round(6 * k))
    while y < H: paste_soft(im, strip, (F[0] - round(37 * k), y), soft); y += max(6, strip.height - 2 * soft)          # песок вместо копирайта под рамкой
    im.paste(art.crop((AX, AY, AX1, AY1)).resize((F[2] - F[0], F[3] - F[1]), Image.LANCZOS), F[:2])
    lr = 0
    if 992 * k > H + 4 or cx > 4:                                                                                 # надпись Westwood возвращаем в кадр
        lg = art.crop((0, 850, 440, 992)); q = min(k, (F[0] - 6) / 440); lg = lg.resize((round(440 * q), round(142 * q)), Image.LANCZOS); paste_soft(im, lg, (0, H - lg.height), max(3, round(14 * q)), False); lr = round(404 * q)
    d = ImageDraw.Draw(im); t = 'Издание к 50-летию Михаила Александровича'; f = ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf', max(12, round(19 * H / 720)))
    x, y = max(W // 2 - d.textlength(t, font=f) / 2, lr + 6), H - foot + (foot - f.size) // 2 - 1
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 2)): d.text((x + dx, y + dy), t, font=f, fill=(34, 14, 6))
    d.text((x, y), t, font=f, fill=(255, 214, 140)); return grain(im)


def uil(path):
    d = open(path, 'rb').read(); L, p = [], 4
    while p < len(d): n = struct.unpack_from('<H', d, p)[0]; L.append(d[p + 2:p + 2 + n]); p += 2 + n
    n = struct.unpack_from('<I', d)[0]; assert n <= len(L), path; L = Lines(L); L.tail = len(L) - n; return L


class Lines(list): tail = 0      # строки за счётчиком (есть только в MainMenu): удалять их нельзя, игра дочитывает последнюю кнопку до конца и без них виснет
def save_uil(path, L): open(path, 'wb').write(struct.pack('<I', len(L) - getattr(L, 'tail', 0)) + b''.join(struct.pack('<H', len(e)) + e for e in L))
def s_(v): return v.encode() + b'\0'
def txt(e): return e.rstrip(b'\0').decode('latin1').strip()
def box(name, x, y, w, h, gfx): return [s_(v) for v in ('GROUPBOX ' + name, f'{x}, {y}', f'{w}, {h}', 'Black', 'Black', gfx, 'END_GROUPBOX')]
def find(folder, name): return next((os.path.join(folder, f) for f in os.listdir(folder) if f.lower() == name.lower()), None)


def button(gfx, n, bw, bh, out):
    """Родная кнопка 140x20, растянутая с сохранением краёв."""
    im = Image.open(find(gfx, n + '.tga') or find(gfx, n + '.bmp')).convert('RGB'); c = 8; k = bh / im.height; e = round(c * k)
    a, m, z = (im.crop(q).resize(r, Image.LANCZOS) for q, r in (((0, 0, c, im.height), (e, bh)), ((c, 0, im.width - c, im.height), (bw - 2 * e, bh)), ((im.width - c, 0, im.width, im.height), (e, bh))))
    b = Image.new('RGB', (bw, bh)); b.paste(m, (e, 0)); b.paste(a, (0, 0)); b.paste(z, (bw - e, 0)); tga(b, out)


def main_menu(src, dst, W, H, logo):
    L = uil(src); OX, OY = (W - 640) // 2, (H - 400) // 2; _, _, _, F, (x, y, bw, bh, pitch) = layout(W, H); done = 0
    g = next(i for i, e in enumerate(L) if txt(e) == 'GROUPBOX gb'); e = next(i for i in range(g, len(L)) if txt(L[i]) == 'END_GROUPBOX'); del L[g:e + 1]
    i = next(i for i, e in enumerate(L) if txt(e) == 'END_BACKGROUND'); L[i + 1:i + 1] = box('gb', -OX, -OY, W, H, 'mkmenu')      # фон во весь экран, под кнопками
    for i, e in enumerate(L):
        t = txt(e)
        if t.startswith('BUTTON ') and t[7:] in MENU:
            assert '_up' in txt(L[i + 10]) and '_dn' in txt(L[i + 11]); done += 1
            L[i + 1], L[i + 2], L[i + 10], L[i + 11] = s_(f'{x - OX}, {y - OY + pitch * MENU.index(t[7:])}'), s_(f'{bw}, {bh}'), s_('mkbut_up'), s_('mkbut_dn')
        elif t == 'BUTTON credits': L[i + 1] = s_(f'{logo[0] - OX}, {logo[1] - OY}'); done += 1
        elif t == 'TEXTBOX_R versionnumber': L[i + 1] = s_(f'{W - 112 - OX}, {H - 20 - OY}'); done += 1
    assert done == 9, done; save_uil(dst, L)


def size_menu(dst, W, H):
    """Меню «Разрешение экрана» (вместо ролика RIntro1): те же места, что у кнопок главного меню."""
    OX, OY = (W - 640) // 2, (H - 400) // 2; _, _, _, F, (x, y, bw, bh, pitch) = layout(W, H)
    L = box('gb', F[0] - OX, F[1] - OY, F[2] - F[0], F[3] - F[1], 'mkframe')
    def but(n, i, text, font, *act):
        L.extend(s_(v) for v in (f'BUTTON {n}', f'{x - OX}, {y - OY + pitch * i}', f'{bw}, {bh}', text, 'LightRed', 'VDarkRed', 'Red', 'DarkRed', font, 'ButtonDownColour', 'mkbut_up', 'mkbut_dn') + act + ('END_BUTTON',))
    for i, (w, h) in enumerate(SIZES):
        if (w, h) == (W, H): but(f'res{i}', i, f'MK_RES{i}', 'JHighLightText', 'BackMenu')                                       # текущее: просто вернуться
        else: but(f'res{i}', i, f'MK_RES{i}', 'ButtonUpColour', f'SetValueU1To gNetSerialComPort {CODE + i}', 'SetValueECTo gGameState GameStateQuit')
    but('back', 6, 'Cancel', 'ButtonUpColour', 'BackMenu'); save_uil(dst, L)


def margins(gfx, uis, out_gfx, out_data, W, H):
    """Выбор Дома и брифинги: вместо чёрных полей — размытое затемнённое продолжение их фона."""
    made = {}; OX, OY = (W - 640) // 2, (H - 400) // 2
    for f in sorted(os.listdir(uis)):
        if not re.fullmatch(r'housesel|l[aho]\dmis\d?', f.lower()[:-4]) or not f.lower().endswith('.uil'): continue
        L = uil(os.path.join(uis, f)); b = [i for i, e in enumerate(L) if txt(e).startswith('BACKGROUND ')]; assert len(b) == 1, f
        name = txt(L[b[0]]).split()[1].lower(); im = Image.open(find(gfx, name + '.tga')).convert('RGB'); assert im.size == (640, 400)
        if name not in made:
            k = max(W / 640, H / 400); big = im.resize((round(640 * k), round(400 * k)), Image.LANCZOS); q = ((big.width - W) // 2, (big.height - H) // 2)
            big = grain(big.crop((q[0], q[1], q[0] + W, q[1] + H)).filter(ImageFilter.GaussianBlur(W / 28)).point(lambda v: int(v * .55))); big.paste(im, (OX, OY)); made[name] = 'mkbg%d' % len(made); tga(big, os.path.join(out_gfx, made[name] + '.tga'))
        L[b[0] + 2:b[0] + 2] = box('mkbg', -OX, -OY, W, H, made[name]); save_uil(os.path.join(out_data, f), L)


def build(job):
    art, gfx, uis, game, (W, H) = job; root = os.path.join(game, 'mkres', f'{W}x{H}'); g, u = os.path.join(root, 'UI_GFX'), os.path.join(root, 'UI_DATA')
    shutil.rmtree(root, ignore_errors=True); os.makedirs(g); os.makedirs(u); OX, OY = (W - 640) // 2, (H - 400) // 2
    im = picture(Image.open(art).convert('RGB'), W, H); _, _, _, F, (x, y, bw, bh, pitch) = layout(W, H); im.save(os.path.join(game, '..', f'menu_{W}x{H}.png'))
    tga(im, os.path.join(g, 'mkmenu.tga')); tga(im.crop(F), os.path.join(g, 'mkframe.tga')); tga(im.crop((OX, OY, OX + 640, OY + 400)), os.path.join(g, 'Title.tga'))
    for n, (ax, ay, aw, ah) in ANIMS.items():
        fw, fh = struct.unpack_from('<HH', open(os.path.join(gfx, n), 'rb').read(18), 12); c = im.crop((ax + OX, ay + OY, ax + OX + aw, ay + OY + ah)); s = Image.new('RGB', (fw, fh))
        for k in range(0, fw, aw): s.paste(c, (k, 0))
        tga(s, os.path.join(g, n))
    logo = (10, H - 45, 148, 31); tga(im.crop((logo[0], logo[1], logo[0] + 148, logo[1] + 31)), os.path.join(g, 'WWLOGO.TGA'))
    for n in ('up', 'dn'): button(gfx, 'but1_' + n, bw, bh, os.path.join(g, f'mkbut_{n}.tga'))
    main_menu(find(uis, 'MainMenu.uil'), os.path.join(u, 'MainMenu.uil'), W, H, logo); size_menu(os.path.join(u, 'RIntro1.uil'), W, H); margins(gfx, uis, g, u, W, H)
    return f'{W}x{H}'


if __name__ == '__main__':
    art, gfx, uis, game = sys.argv[1:5]
    with Pool(6) as p: print('экраны:', *p.map(build, [(art, gfx, uis, game, s) for s in SIZES], 1))
    for q in ('UI_GFX', 'UI_DATA'): shutil.copytree(os.path.join(game, 'mkres', '%dx%d' % DEFAULT, q), os.path.join(game, 'data', q), dirs_exist_ok=True)
