"""DATA.R16: чтение и запись. Кадр: B fmt (0 пусто, 1 своя палитра следом, 2 палитра предыдущего кадра с тем же palHandle),
i w h ox oy, I imgHandle palHandle, B bpp frameH frameW align, w*h*bpp/8 байт, при fmt=1 и 8 бит — ещё 8 + 256*u16 (RGB555)."""
import struct
HDR = '<BiiiiIIBBBB'


class Frame:
    __slots__ = 'fmt w h ox oy ih ph bpp fh fw al data pal'.split()


def load(path):
    d = open(path, 'rb').read(); p, out = 0, []
    while p < len(d):
        if d[p] == 0: out.append(None); p += 1; continue
        f = Frame(); f.fmt, f.w, f.h, f.ox, f.oy, f.ih, f.ph, f.bpp, f.fh, f.fw, f.al = struct.unpack_from(HDR, d, p); p += 29
        n = f.w * f.h * (f.bpp // 8); f.data = d[p:p + n]; p += n; f.pal = None
        if f.fmt == 1 and f.ph and f.bpp == 8: f.pal = d[p:p + 520]; p += 520
        out.append(f)
    return out


def save(path, frames):
    b = bytearray()
    for f in frames:
        if f is None: b.append(0); continue
        b += struct.pack(HDR, f.fmt, f.w, f.h, f.ox, f.oy, f.ih, f.ph, f.bpp, f.fh, f.fw, f.al) + f.data + (f.pal or b'')
    open(path, 'wb').write(b)


def palettes(frames):
    r = {}
    for f in frames:
        if f and f.pal: r.setdefault(f.ph, struct.unpack_from('<256H', f.pal, 8))
    return r


def image(f, pals):
    from PIL import Image
    px = [(v >> 10 & 31, v >> 5 & 31, v & 31) for v in (pals[f.ph] if f.bpp == 8 else struct.unpack('<%dH' % (f.w * f.h), f.data))]
    im = Image.new('RGBA', (f.w, f.h)); seq = f.data if f.bpp == 8 else range(f.w * f.h)
    im.putdata([(0, 0, 0, 0) if f.bpp == 8 and i == 0 else (0, 0, 0, 115) if f.bpp == 8 and i == 1 else tuple(c * 255 // 31 for c in px[i]) + (255,) for i in seq])
    return im
