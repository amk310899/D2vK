"""Новые юниты: 30 — Kia игрока (харвестер), 31-33 — Брюс, Сыкуха, Колокольчик, 34-36 — они же присевшие.
Родной харвестер (8) не меняется: он остаётся врагам, скрипт миссии пересаживает на Kia только харвестеры игрока.
usage: python cats.py <data папка игры (правится на месте, на входе — DATA.R16 с домом и чистый Templates.bin)> <src> [preview.png]"""
import os, struct, sys
from PIL import Image
import r16
from gfx import car_frames, to_frames
from templates import Templates, indexes, MUA, MU, ME

CATS = [('bruce', 'CAT_Bruce'), ('sykukha', 'CAT_Sykukha'), ('kolokolchik', 'CAT_Kolokolchik')]
KIA, FIRST = 30, 31
KIA_UNLOAD = 60                            # номер взрыва-анимации «Kia открывает багажник» (у врагов остаётся EX_HARV = 0)
INVULNERABLE = 7                           # тип брони в ARMOUR.BIN


def poses(src, name):
    """Кадры 32x32 из архива: pose -> [кадр][направление]."""
    r = {}
    for p in ('stand', 'walk', 'attack', 'poop'):
        im = Image.open(os.path.join(src, f'cats_D2K/sprites/{name}_{p}.png')).convert('RGBA'); n = im.width // 32
        r[p] = [[im.crop((c * 32, k * 32, c * 32 + 32, k * 32 + 32)) for k in range(8)] for c in range(n)]
    return r


def sheet(p, squat):
    """34 позы x 8 направлений, как у пехоты: 0 стоит, 1-6 шаг, 7-11 стрельба, 12-16 ползёт, 17-21 стрельба лёжа, 22-33 гибель и скука."""
    s, w, a, t = p['stand'][0], p['walk'], p['attack'], p['poop']
    if squat: return [t[k // 4 % 2] for k in range(34)]
    hit = [a[0], a[1], a[2], a[1], a[0]]
    rows = [s] + w + hit + [s, w[0], w[2], w[3], w[5]] + hit
    look = [4, 3, 2, 3, 4, 5, 6, 5]; turn = [4, 5, 6, 7, 0, 1, 2, 3]
    for k in range(12): rows.append([s[4]] * 5 + [s[look[k % 8]], s[turn[k % 8]], s[4]])   # бессмертны: вместо гибели — просто сидит
    return rows


if __name__ == '__main__':
    data, src = sys.argv[1:3]; tp, rp = os.path.join(data, 'bin/Templates.bin'), os.path.join(data, 'DATA.R16')
    t = Templates(tp); F = r16.load(rp); ix = indexes(t); assert ix['end'] == len(F) and t.num('u_count') == KIA and t.num('e_count') == KIA_UNLOAD == t.num('aa_count'), 'нужны исходные файлы'
    like = F[ix['unit_art'][0]]
    # графика: 4 арта (Брюс, чёрный кот и оба присевшие)
    car, boot = car_frames(src, F[ix['unit_art'][t.get('units', 8, 'art')]]); u0 = F[ix['anim_art'][0]]
    for f in boot: f.fw, f.fh = u0.fw, u0.fh
    kia_art = t.num('ua_count'); new, art0 = car, kia_art + 1
    t.setarr('ua_frames', kia_art, 1); t.setarr('ua_dirs', kia_art, 32)
    P = [poses(src, 'bruce'), poses(src, 'sykukha')]
    for squat in (0, 1):
        for p in P: new += to_frames([im for row in sheet(p, squat) for im in row], [(16, 20)] * 272, like)
    i = ix['unit_icon'] + KIA; F[i:i] = [None] * 7                                      # пустые значки панели
    F[ix['unit_icon']:ix['unit_icon']] = boot                                            # новая анимация — последняя в списке
    e = KIA_UNLOAD; t.setarr('aa_frames', e, 11); t.setnum('aa_count', e + 1); t.setnum('e_count', e + 1); t.setname('e_names', e, 50, 'EX_KIA')
    o = t.off['exps']; t.d[o + e * 8:o + e * 8 + 8] = t.d[o:o + 8]; t.d[o + e * 8] = e
    o = t.tail + 86; t.d[o + 4 * e:o + 4 * e + 4] = t.d[o:o + 4]
    i = ix['unit_art_end']; F[i:i] = new
    for k in range(4): t.setarr('ua_frames', art0 + k, 34); t.setarr('ua_dirs', art0 + k, 8)
    t.setnum('ua_count', art0 + 4)
    # когти: как пулемёт пехоты, но в упор и слабо
    w = t.num('w_count'); sz = 28; o = t.off['wpns']; t.d[o + w * sz:o + w * sz + sz] = t.d[o:o + sz]
    t.set('wpns', w, 'damage', 40); t.set('wpns', w, 'range', 48); t.set('wpns', w, 'sound', -1); t.setname('w_names', w, 50, 'CLAWS'); t.setnum('w_count', w + 1)
    # новое оружие должно иметь свою графику снаряда: пустой кадр в конце списка снарядов
    pa = t.num('pa_count'); t.setarr('pa_dirs', pa, 1); t.setnum('pa_count', pa + 1); t.set('wpns', w, 'art', pa)
    ix2 = ix['anim_art'][0] + len(new); F[ix2:ix2] = [None]
    g0 = t.d[-1]; o = t.off['units']
    t.d[o + KIA * 256:o + KIA * 256 + 256] = t.d[o + 8 * 256:o + 9 * 256]; t.set('units', KIA, 'art', kia_art); t.set('units', KIA, 'owner', 16); t.setname('u_names', KIA, 450, 'KIA HARVESTER')
    for k in range(6):
        u = FIRST + k; c = k % 3; t.d[o + u * 256:o + u * 256 + 256] = t.d[o:o + 256]
        for f, v in dict(owner=16, group=g0 + c, armour=INVULNERABLE, hp=2000, speed=78643, w1=w if k < 3 else -1, w1_delay=25, sight=3, cost=0, tech=-1,
                         art=art0 + (0 if c == 0 else 1) + (2 if k >= 3 else 0), flags=0x08800000, not_edible=1, build_speed=0).items(): t.set('units', u, f, v)
        t.set('units', u, 'voices', *[0xFFFFFFFF] * 18); t.setname('u_names', u, 450, CATS[c][1] if k < 3 else CATS[c][1] + '_WC')
    for c in range(3): t.setname('ug_names', g0 + c, 50, CATS[c][1])
    t.d[-1] = g0 + 3; t.setnum('u_count', FIRST + 6)
    ix = indexes(t); assert ix['end'] == len(F), (ix['end'], len(F))
    t.save(tp); r16.save(rp, F); print('юнитов', t.num('u_count'), 'кадров', len(F), 'группы', g0, 'оружие', w)
    if len(sys.argv) > 3:
        PL = r16.palettes(F); S = Image.new('RGB', (8 * 34, 12 * 26), (206, 160, 102))
        for a in range(12):
            for k in range(8):
                f = F[ix['unit_art'][art0] + a * 8 + k]; im = r16.image(f, PL); S.paste(im, (k * 34 + 16 - f.ox, a * 26 + 18 - f.oy), im)
        S.resize((S.width * 3, S.height * 3), Image.NEAREST).save(sys.argv[3])
