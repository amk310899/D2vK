"""Kia у очистного завода: 11 кадров открывания багажника вместо EX_HARV (4273-4283, машина смотрит вниз-вправо, как кадр 12).
usage: python car_boot.py <scripts из car_kia_sportage_A2> <model.3ds> <папка sprite архива>"""
import math, os, sys
from PIL import Image
scripts, model, sprite = sys.argv[1:4]; out = os.path.join(sprite, 'unload'); os.makedirs(out, exist_ok=True)
sys.path.insert(0, scripts); sys.argv = ['x', model, out]
import car_render_mesh as cm
cr, S = cm.cr, cm.S
HY, HZ, N, MAXA = -1.67, 1.64, 11, 78                      # петли багажника (в координатах модели), кадров, градусов

objs, mats = cm.load(model)
ymin = min(v[1] for o in objs if not o['name'].startswith(cm.SKIP) for v in o['v'])
def frame(k):
    a = math.radians(MAXA * k / (N - 1)); c, s = math.cos(a), math.sin(a)
    def swing(v): y, z = v[1] - HY, v[2] - HZ; return (v[0], HY + y * c + z * s, HZ - y * s + z * c)   # крышка идёт назад и вверх
    P = []
    for o in objs:
        if o['name'].startswith(cm.SKIP): continue
        vs = [swing(v) for v in o['v']] if o['name'].startswith('boot_ok') else o['v']
        V = [((y - ymin) * S, x * S, z * S) for x, y, z in vs]
        for i, (p, q, r) in enumerate(o['f']):
            m = o['fm'].get(i, '')
            col = cm.wheel_color(m) if m.lower().startswith('wheel') else cm.MAT.get(m) or tuple(max(20, int(v * .5)) for v in (mats.get(m, {}).get('diffuse') or (90, 90, 90)))
            P.append(([V[p], V[q], V[r]], cm.OBJ.get(o['name'], col), 0))
    if k:                                                   # тёмный проём
        A, B, C, D = [((y - ymin) * S, x * S, z * S) for x, y, z in ((-.66, -1.74, 1.56), (.66, -1.74, 1.56), (.66, -2.1, .84), (-.66, -2.1, .84))]
        P += [([A, B, C], (24, 20, 18), 0), ([A, C, D], (24, 20, 18), 0), ([C, B, A], (24, 20, 18), 0), ([D, C, A], (24, 20, 18), 0)]
    cr.MODEL = P; cr.L = max(v[0] for t in P for v in t[0]) if not k else cr.L
    return cr.render(-12 * 11.25).convert('RGBA')

raw = [frame(k) for k in range(N)]
# палитра — те же цвета, что у 32 кадров; где рендер не изменился, берём готовый кадр 12 пиксель в пиксель
ref = [Image.open(os.path.join(sprite, 'frames', f'car_{k:02d}.png')).convert('RGBA') for k in range(32)]
cols = sorted({p[:3] for im in ref for p in im.get_flattened_data() if p[3] > 200})
def near(c): return min(cols, key=lambda q: 3 * (q[0] - c[0]) ** 2 + 4 * (q[1] - c[1]) ** 2 + 2 * (q[2] - c[2]) ** 2)
b, g = raw[0].load(), ref[12].load()
for k, im in enumerate(raw):
    p = im.load()
    for x in range(im.width):
        for y in range(im.height):
            if x >= 25 or p[x, y] == b[x, y]: p[x, y] = g[x, y]          # меняется только корма
            elif p[x, y][3] > 200: p[x, y] = near(p[x, y][:3]) + (255,)
    im.save(os.path.join(out, f'unload_{k:02d}.png'))
W = Image.new('RGB', (64 * N, 64), (200, 160, 100))
for k, im in enumerate(raw): W.paste(im, (64 * k, 0), im)
W.resize((W.width * 2, 128), Image.NEAREST).save(os.path.join(out, 'preview_x2.png'))
print('изменено пикселей в последнем кадре:', sum(i != j for i, j in zip(raw[-1].get_flattened_data(), ref[12].get_flattened_data())))
