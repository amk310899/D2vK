"""Kia Sportage, вариант А3: металлик с отражением неба и песка, солнечные блики по пикселям, своя палитра без дизеринга.
Геометрия, камера, свет и тень — как у А2 (car_render.py / car_render_mesh.py из архива машины).
usage: python car_a3.py <scripts из car_kia_sportage_A2> <model.3ds> <папка вывода> -> frames/car_00..31.png, unload/unload_00..10.png"""
import math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SCR, MODEL, OUT = sys.argv[1:4]
SS, CW, CH, PPM = 8, 64, 64, float(os.environ.get('PPM', 9.8))
PITCH = math.radians(50); SP, CP = math.sin(PITCH), math.cos(PITCH)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
LIGHT, CAM = unit((-.56, .42, 1.0)), np.array((0, SP, CP))
PAINT, GLASS = (74, 41, 25), (16, 22, 30)
HY, HZ, MAXA = -1.67, 1.64, 78                             # багажник


def scene():
    sys.path.insert(0, SCR); sys.argv = ['x', MODEL, OUT]
    import car_render_mesh as cm
    cr, S = cm.cr, cm.S; objs, mats = cm.load(MODEL); ymin = min(v[1] for o in objs if not o['name'].startswith(cm.SKIP) for v in o['v'])
    kind = {cr.BROWN: ('paint', PAINT), cr.GLASS: ('glass', GLASS), cr.RIM: ('metal', (172, 174, 176)), cr.CHROME: ('metal', (190, 192, 194)), cr.LAMP: ('lamp', (236, 240, 244)), (226, 232, 238): ('lamp', (236, 240, 244)), cr.TAIL: ('lamp', (196, 26, 20))}
    T = []
    for o in objs:
        if o['name'].startswith(cm.SKIP): continue
        for i, f in enumerate(o['f']):
            m = o['fm'].get(i, ''); col = cm.wheel_color(m) if m.lower().startswith('wheel') else cm.MAT.get(m) or tuple(max(20, int(v * .5)) for v in (mats.get(m, {}).get('diffuse') or (90, 90, 90)))
            col = cm.OBJ.get(o['name'], col); T.append(([o['v'][j] for j in f], kind.get(col, ('matte', col)), o['name'].startswith('boot_ok')))
    return T, ymin, S, 2 * max((max(v[1] for t in T for v in t[0]) - ymin) * S / 2, 0)


def env(R):
    """что отражает кузов: небо Арракиса сверху, светлая полоса горизонта, песок снизу"""
    z = R[..., 2:3]; sky, hor, sand = np.array((150, 158, 176.)), np.array((255, 226, 178.)), np.array((150, 96, 52.))
    up = np.clip(z, 0, 1) ** .55; dn = np.clip(-z, 0, 1) ** .5
    return np.where(z > 0, hor * (1 - up) + sky * up, hor * (1 - dn) + sand * dn)


def shade(kind, col, N):
    N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); nl = np.clip(N @ LIGHT, 0, 1)[..., None]; nv = np.clip(N @ CAM, 0, 1)[..., None]
    R = 2 * nv * N - CAM; rl = np.clip(R @ LIGHT, 0, 1)[..., None]; c = np.array(col, float); sun = np.array((255, 240, 214.))
    if kind == 'paint': f = .07 + .55 * (1 - nv) ** 3; return c * (.34 + .74 * nl) + env(R) * f + c * 1.4 * rl ** 6 + sun * (.34 * rl ** 20 + .9 * rl ** 90)
    if kind == 'glass': f = .12 + .6 * (1 - nv) ** 3; return c * (.5 + .5 * nl) + env(R) * f * .8 + sun * (.25 * rl ** 20 + .95 * rl ** 140)
    if kind == 'metal': return c * (.35 + .55 * nl) + env(R) * .18 + sun * .7 * rl ** 18
    if kind == 'lamp': return c * (.62 + .42 * nl) + sun * .6 * rl ** 30
    return c * (.42 + .62 * nl) + sun * .05 * rl ** 10


def render(job):
    k, boot = job; T, ymin, S, L = DATA; a = math.radians(-k * 11.25); fx, fy = -math.sin(a), -math.cos(a); W, H = CW * SS, CH * SS
    b = math.radians(MAXA * boot / 10); cb, sb = math.cos(b), math.sin(b)
    P = np.array([t[0] for t in T], float); g = np.array([t[2] for t in T])
    if boot: Q = P[g].copy(); y, z = P[g][..., 1] - HY, P[g][..., 2] - HZ; Q[..., 1] = HY + y * cb + z * sb; Q[..., 2] = HZ - y * sb + z * cb; P[g] = Q
    mats = [t[1] for t in T]
    if boot:
        q = np.array(((-.66, -1.74, 1.56), (.66, -1.74, 1.56), (.66, -2.1, .84), (-.66, -2.1, .84))); P = np.concatenate([P, [q[[0, 1, 2]], q[[0, 2, 3]]]]); mats = mats + [('matte', (24, 20, 18))] * 2
    X, Y, Z = (P[..., 1] - ymin) * S - L / 2, P[..., 0] * S, P[..., 2] * S
    V = np.stack(((X * fx - Y * fy) * PPM, (X * fy + Y * fx) * PPM, Z * PPM), -1)
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); ln = np.linalg.norm(N, axis=1); ok = ln > 1e-9; V, N, mats = V[ok], N[ok], [m for m, o in zip(mats, ok) if o]; area = ln[ok]; N = N / area[:, None]
    N[(N @ CAM) < 0] *= -1
    ids = {m: i for i, m in enumerate(dict.fromkeys(mats))}; mid = np.array([ids[m] for m in mats])
    key = np.concatenate([np.round(V.reshape(-1, 3), 1), np.repeat(mid, 3)[:, None]], 1); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1)
    acc = np.zeros((inv.max() + 1, 3)); np.add.at(acc, inv, np.repeat(N * area[:, None], 3, 0)); vn = acc[inv]; vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9); vn = vn.reshape(-1, 3, 3)
    hard = np.einsum('ijk,ik->ij', vn, N) < .55; vn[hard] = np.repeat(N[:, None], 3, 1)[hard]
    sx, sy, sz = (V[..., 0] + CW / 2) * SS, (V[..., 1] * CP - V[..., 2] * SP + CH / 2 + 4) * SS, V[..., 1] * SP + V[..., 2] * CP
    zb = np.full((H, W), -1e9); nb = np.zeros((H, W, 3)); mb = np.full((H, W), -1)
    for i in range(len(V)):
        x, y, z = sx[i], sy[i], sz[i]; den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-9: continue
        x0, x1, y0, y1 = max(0, int(x.min())), min(W - 1, int(x.max()) + 1), max(0, int(y.min())), min(H - 1, int(y.max()) + 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.arange(x0, x1 + 1) + .5, (np.arange(y0, y1 + 1) + .5)[:, None]
        l0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; l1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; l2 = 1 - l0 - l1
        zz = l0 * z[0] + l1 * z[1] + l2 * z[2]; s = np.s_[y0:y1 + 1, x0:x1 + 1]; m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (zz > zb[s])
        if not m.any(): continue
        zb[s][m] = zz[m]; mb[s][m] = mid[i]; nb[s][m] = (l0[..., None] * vn[i, 0] + l1[..., None] * vn[i, 1] + l2[..., None] * vn[i, 2])[m]
    rgb = np.zeros((H, W, 3))
    for (kind, col), i in ids.items():
        m = mb == i
        if m.any(): rgb[m] = shade(kind, col, nb[m])
    al = (mb >= 0).astype(float); rgb = np.clip(rgb, 0, 255)
    box = lambda q: q.reshape(CH, SS, CW, SS, -1).mean((1, 3))                              # усреднение с учётом прозрачности: край без тёмной каймы
    A = box(al[..., None]); C = box(rgb * al[..., None]) / np.maximum(A, 1e-6)
    im = Image.fromarray(np.clip(C, 0, 255).astype('uint8'), 'RGB').filter(ImageFilter.UnsharpMask(.8, 70, 0)); body = Image.merge('RGBA', (*im.split(), Image.fromarray(((A[..., 0] > .45) * 255).astype('uint8'))))
    sh = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sh); gx = (V[..., 0] - LIGHT[0] / LIGHT[2] * V[..., 2] + CW / 2) * SS; gy = ((V[..., 1] - LIGHT[1] / LIGHT[2] * V[..., 2]) * CP + CH / 2 + 4) * SS
    for i in range(len(V)): d.polygon(list(zip(gx[i], gy[i])), fill=255)
    out = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); out.putalpha(sh.resize((CW, CH), Image.BOX).point(lambda v: 115 if v > 127 else 0)); out.alpha_composite(body)
    return out


def init(): global DATA; DATA = scene()        # в каждом процессе


if __name__ == '__main__':
    if 'PPM' in os.environ: init(); render((12, 0)).save(os.path.join(OUT, 'icon.png')); sys.exit()      # крупная машина для значка на панели
    for q in ('frames', 'unload'): os.makedirs(os.path.join(OUT, q), exist_ok=True)
    jobs = [(k, 0) for k in range(32)] + [(12, b) for b in range(11)]
    with Pool(min(8, os.cpu_count() or 2), init) as pool: R = pool.map(render, jobs, 1)
    for (k, b), im in zip(jobs[:32], R): im.save(os.path.join(OUT, f'frames/car_{k:02d}.png'))
    for b, im in enumerate(R[32:]): im.save(os.path.join(OUT, f'unload/unload_{b:02d}.png'))
    print('ok', len(R))
