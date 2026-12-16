"""Поведение котов в миссиях: появляются у базы, сами ходят в туалет в пустыню, возвращаются, если пропали.
Скрипт одинаковый для всех миссий (раз в секунду игры), координаты считает сам. Формат событий — D2K+ (см. mis.py).
usage: python cat_script.py <папка с исходными миссиями> <папка, куда писать> [debug]"""
import os, re, struct, sys
from mis import Mis

HARV, KIA = 8, 30                             # см. cats.py; анимацию разгрузки по типу юнита выбирает patch_exe.py
# DUNE2000.DAT (Gruntmods 1.6.7): очередь доставки карриолом, 10 записей по 56 байт у каждой стороны; байт — тип первого юнита
DELIVERY, SIDE_STEP, SLOT = 0x7BEB64, 0x26990, 56
CAT, WC = (31, 32, 33), (34, 35, 36)
TICK = 25                                  # 25 тиков = 1 секунда игры
EVERY, FIRST_WC = (120, 240), (40, 120)
if len(sys.argv) > 3: EVERY, FIRST_WC = (25, 35), (3, 5)   # проверка: всё быстро
# через сколько секунд в туалет: обычно и первый раз
NEAR, FAR, SAND_FAR = 6, 10, 14            # пустыня от базы в клетках: ближняя, дальняя граница; запасная, если песок далеко
SIT, RETURN_AFTER = 6, 30
# переменные (миссии кампании своих не используют)
ME, BX, BY, N, S, I, A, B, C, D, HAVE, TRY, NB, NU = range(200, 214)
ST, TM, TX, TY, GONE, MX, MY, MT = (range(214 + 3 * k, 217 + 3 * k) for k in range(8))
WT = range(252, 255); FOUND = 251      # WT — через сколько секунд кот перейдёт на другое место
WALK = (12, 35); PICK = 0                         # PICK — номер события блока выбора места, ставит inject
SET, ADD, SUB, AND, SHR = 0, 1, 2, 11, 15
EQ, NE, GE, GT, LE, LT = range(6)


class Script:
    def __init__(s): s.e = []
    def ev(s, t, a0=0, a1=0, a2=0, a3=0, a4=0, v=0, a6=None, x=0, y=0, cv=0, av=0, flags=0, skip=0, data=b''):
        d = bytearray(data.ljust(25, b'\0'))
        if a6 is not None: struct.pack_into('<I', d, 1, a6)
        s.e.append(struct.pack('<4B4BIBBBBBBB12sBB12sBB', x, 0, 0, 0, y, 0, 0, 0, v, 0, t, a1, a0, a2, a3, a4, b'', cv, av, b'', skip, flags) + bytes(d))
    # --- переменные
    def set(s, var, v, op=SET, isvar=False): s.ev(120, a1=var, a4=op, v=v, av=32 if isvar else 0)
    def rnd(s, var, lo, hi): s.ev(125, a2=var, v=lo, a6=hi)
    # --- блоки
    def cond(s, *c, t=237):
        """c: (переменная, операция, значение[, 'v' если значение — переменная]); всё через И"""
        ops = vf = 0; va, vl = bytearray(8), bytearray(8)
        for i, q in enumerate(c): ops |= q[1] << (4 * i); va[i], vl[i] = q[0], q[2]; vf |= (1 << i) if len(q) > 3 else 0
        s.ev(t, data=b'\0' + struct.pack('<IHBB', ops, 0, vf, len(c)) + bytes(va) + bytes(vl))
    def els(s): s.ev(239)
    def end(s): s.ev(255)
    def flt(s, *c):
        """фильтр: (критерий, сравнение 0 = / 1 != / 2 >= / 3 <, значение)"""
        ty, va = bytearray(8), bytearray(8)
        for i, (k, op, v) in enumerate(c): ty[i], va[i] = k | op << 6, v
        return b'\0' + bytes(4) + struct.pack('<HH', 0, 0) + bytes(ty) + bytes(va)
    def loop_units(s, *c): s.ev(246, a0=ME, a1=S, a2=I, av=1, data=s.flt(*c))
    def loop_blds(s, *c): s.ev(247, a0=ME, a1=S, a2=I, av=1, data=s.flt(*c))
    def brk(s): s.ev(253)
    def uprop(s, var, off, size=0): s.ev(140, a0=ME, a1=size, a2=off, a3=I, a4=var, av=1)
    def bprop(s, var, off): s.ev(141, a0=ME, a1=0, a2=off, a3=I, a4=var, av=1)
    def stroll(s):
        """случайная свободная клетка базы (камень, 2-6 клеток от дома) -> A, B; FOUND = 1"""
        s.ev(235, v=PICK)
    def move(s, x, y):
        s.ev(56, a0=ME, av=1, flags=8, skip=I, a4=0); s.ev(80, a0=ME, a4=1, x=x, y=y, cv=3, av=1)
    def retype(s, t): s.ev(53, a0=ME, a2=t, av=1, flags=8, skip=I)


def picker(w, h):
    s = Script(); R = 6; s.ev(233, data=b'cat walk'); s.set(FOUND, 0); s.set(TRY, 0)
    s.ev(240, data=b'\0' + struct.pack('<IHBB', LT, 0, 0, 1) + bytes((TRY, 0, 0, 0, 0, 0, 0, 0)) + bytes((40, 0, 0, 0, 0, 0, 0, 0))); s.set(TRY, 1, ADD)
    s.rnd(A, 0, 2 * R); s.set(A, BX, ADD, True); s.rnd(B, 0, 2 * R); s.set(B, BY, ADD, True)
    s.cond((A, GT, R + 1), (B, GT, R + 1), (A, LT, R + w - 2), (B, LT, R + h - 2)); s.set(A, R, SUB); s.set(B, R, SUB)
    s.ev(194, a1=A, a2=BX, a3=0, a4=N); s.ev(145, a1=2, a2=4, a3=A, a4=D); s.set(NU, D, SET, True)
    s.set(D, 14, SHR); s.set(D, 5, AND); s.set(NU, 24, AND)                                   # 1 = пехота да, червь нет: камень; 24 = занято юнитом или зданием
    s.cond((N, GE, 4), (D, EQ, 1), (NU, EQ, 0)); s.set(FOUND, 1); s.set(TRY, 200); s.end()
    s.end(); s.end(); s.end(); return s.e


def build(w, h, debug=False):
    s = Script(); s.ev(233, data=b'cats')
    s.ev(161, a4=ME); s.set(HAVE, 0); s.set(NB, 0)
    # где база: любой боец -> любое здание -> дом (стройплощадка)
    s.loop_units((1, 3, 31)); s.uprop(BX, 74); s.uprop(BY, 75); s.set(HAVE, 1); s.brk(); s.end()
    s.loop_blds(); s.bprop(BX, 22); s.bprop(BY, 23); s.set(HAVE, 1); s.set(NB, 1); s.brk(); s.end()
    s.loop_blds((3, 0, 2)); s.bprop(BX, 22); s.bprop(BY, 23); s.set(BX, 1, ADD); s.set(BY, 1, ADD); s.brk(); s.end()
    # всё потеряно: коты уходят, иначе миссию нельзя было бы проиграть
    s.cond((HAVE, EQ, 0)); s.ev(50, a0=ME, a4=1, av=1, data=s.flt((1, 2, 31))); s.els()
    for c in range(3):
        s.ev(130, a0=ME, a1=N, av=1, data=s.flt((1, 0, CAT[c]))); s.ev(130, a0=ME, a1=A, av=1, data=s.flt((1, 0, WC[c]))); s.set(N, A, ADD, True)
        s.cond((N, EQ, 0))
        # кота нет: сначала — сразу, потом — через RETURN_AFTER секунд
        s.cond((GONE[c], GT, 0)); s.set(GONE[c], 1, SUB); s.els()
        s.rnd(A, 0, 6); s.set(A, BX, ADD, True); s.rnd(B, 2, 5); s.set(B, BY, ADD, True)
        s.cond((A, GT, 3), (B, LT, h)); s.set(A, 3, SUB)
        s.ev(145, a1=2, a2=4, a3=A, a4=D); s.set(D, 14, SHR); s.set(D, 1, AND)                 # клетка проходима пехотой
        s.cond((D, EQ, 1), (A, LT, w)); s.ev(23, a0=ME, a2=CAT[c], a4=4, x=A, y=B, cv=3, av=1, a6=C); s.rnd(TM[c], *FIRST_WC); s.set(ST[c], 0); s.end()
        s.end(); s.end()
        s.els()
        s.set(GONE[c], RETURN_AFTER)
        s.cond((TM[c], GT, 0)); s.set(TM[c], 1, SUB); s.end()
        # нарост взрывается сам, как природный: «подобрать» его штатной командой игры
        s.cond((MT[c], GT, 0)); s.set(MT[c], 1, SUB)
        s.cond((MT[c], EQ, 0)); s.ev(71, a0=ME, av=1, data=s.mound(MX[c], MY[c])); s.end(); s.end()
        # кот присел
        s.loop_units((1, 0, WC[c]))
        s.cond((TM[c], EQ, 0))
        s.retype(CAT[c]); s.uprop(MX[c], 74); s.uprop(MY[c], 75); s.set(MT[c], 20); s.set(ST[c], 3); s.rnd(TM[c], *EVERY)
        s.rnd(WT[c], *WALK); s.stroll(); s.cond((FOUND, EQ, 0)); s.set(A, BX, SET, True); s.set(B, BY, SET, True); s.set(B, 3, ADD); s.end(); s.move(A, B)
        s.end(); s.brk(); s.end()
        # кот гуляет
        s.loop_units((1, 0, CAT[c])); s.uprop(D, 16)
        if debug: s.set(240 + c, D, SET, True); s.uprop(243 + c, 72); s.uprop(246 + c, 73); s.uprop(249 + c, 74)
        s.cond((ST[c], EQ, 3), (MT[c], EQ, 18)); s.ev(27, a0=8, a1=5, x=MX[c], y=MY[c], cv=3); s.set(ST[c], 0); s.end()   # отошёл — на месте нарост
        s.cond((ST[c], EQ, 1))
        s.uprop(A, 74); s.uprop(B, 75)
        s.cond((A, EQ, TX[c], 'v'), (B, EQ, TY[c], 'v'), (D, LE, 3)); s.retype(WC[c]); s.set(ST[c], 2); s.set(TM[c], SIT); s.els()
        s.uprop(A, 72); s.uprop(B, 73)
        s.cond((D, LE, 3), (TM[c], LT, 55)); s.set(ST[c], 0); s.rnd(TM[c], 20, 40); s.els()                                  # не дошёл: попробует позже
        s.cond((D, GT, 3), (A, NE, TX[c], 'v'), (B, NE, TY[c], 'v'), (TM[c], LT, 58)); s.set(ST[c], 0); s.rnd(TM[c], *EVERY); s.end()   # игрок отдал другой приказ
        s.end(); s.end(); s.end()
        s.cond((ST[c], EQ, 0), (TM[c], GT, 0), (D, LE, 3))                                                                  # прогулка по базе, если кот рядом с ней
        s.cond((WT[c], GT, 0)); s.set(WT[c], 1, SUB); s.els(); s.rnd(WT[c], *WALK)
        s.uprop(A, 74); s.uprop(B, 75); s.ev(194, a1=A, a2=BX, a3=0, a4=N)
        s.cond((N, LE, 81)); s.stroll(); s.cond((FOUND, EQ, 1)); s.move(A, B); s.end(); s.end(); s.end(); s.uprop(D, 16); s.end()
        s.cond((ST[c], EQ, 0), (TM[c], EQ, 0), (D, LE, 3))
        # ищем свободную клетку песка в кольце вокруг базы
        s.set(TRY, 0); s.ev(240, data=b'\0' + struct.pack('<IHBB', LT, 0, 0, 1) + bytes((TRY, 0, 0, 0, 0, 0, 0, 0)) + bytes((60, 0, 0, 0, 0, 0, 0, 0)))
        s.set(TRY, 1, ADD); R = SAND_FAR
        s.rnd(A, 0, 2 * R); s.set(A, BX, ADD, True); s.rnd(B, 0, 2 * R); s.set(B, BY, ADD, True)
        s.cond((A, GT, R + 1), (B, GT, R + 1), (A, LT, R + w - 2), (B, LT, R + h - 2)); s.set(A, R, SUB); s.set(B, R, SUB)
        s.ev(194, a1=A, a2=BX, a3=0, a4=N); s.ev(145, a1=2, a2=4, a3=A, a4=D); s.set(D, 14, SHR); s.set(D, 5, AND)            # пехота и червь: это песок
        s.set(NU, FAR * FAR); s.cond((TRY, GT, 40)); s.set(NU, SAND_FAR * SAND_FAR); s.end()
        s.cond((N, GE, NEAR * NEAR), (N, LE, NU, 'v'), (D, EQ, 5))
        s.set(TX[c], A, SET, True); s.set(TY[c], B, SET, True); s.move(A, B); s.set(ST[c], 1); s.set(TM[c], 60); s.set(TRY, 200); s.end()
        s.end(); s.end()
        s.cond((ST[c], EQ, 0)); s.rnd(TM[c], 30, 60); s.end()                                                               # песка рядом нет — позже
        s.end(); s.brk(); s.end()
        s.end()
    s.end()
    s.end(); return s.e


def mound(s, x, y):
    """фильтр ящиков: X = x, Y = y (переменные)"""
    ty, va = bytearray(8), bytearray(8); ty[0], ty[1], va[0], va[1] = 10, 11, x, y
    return b'\0' + bytes(4) + struct.pack('<HH', 3 << 8, 0) + bytes(ty) + bytes(va)
Script.mound = mound


def inject(src, dst, debug=False):
    m = Mis(src); w, h = struct.unpack('<HH', open(os.path.join(os.path.dirname(src), os.path.basename(src)[1:-4] + '.MAP'), 'rb').read(4))
    global PICK
    PICK = len(m.events); m.events += picker(w, h); at = len(m.events); m.events += build(w, h, debug)
    m.conds.append(struct.pack('<IIIBBBBBBBBfBBBB', TICK, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0., 0, 3, 0, 3))                      # Timer % 25
    r = Script(); r.ev(235, v=at); e = bytearray(r.e[0]); e[12] = 1; e[19] = len(m.conds) - 1; m.events.append(bytes(e))
    # Kia — только у игрока: каждый тик его харвестеры меняются на Kia, у врагов всё родное
    side = 'AHO'.index(os.path.basename(src)[1].upper()); k = Script()
    k.ev(53, a0=side, a2=KIA, data=k.flt((1, 0, HARV)));
    for o in range(8):
        if o != side: k.ev(53, a0=o, a2=HARV, data=k.flt((1, 0, KIA)))
    # под карриолом, который везёт игроку новый харвестер, тоже Kia
    k.set(A, DELIVERY + SIDE_STEP * side); k.ev(241, a2=N, v=0, a6=9); k.ev(148, a1=0, a4=B, v=A, av=32)
    k.cond((B, EQ, HARV)); k.ev(48, a1=0, a3=SET, v=A, a6=KIA, av=32); k.end(); k.set(A, SLOT, ADD); k.end()
    m.events += k.e
    for i, c in enumerate(m.conds):                                                              # «у игрока нет харвестера» теперь про Kia
        if c[25] == 1 and c[24] == side and c[27] == HARV: m.conds[i] = c[:27] + bytes([KIA])
    if debug:                              # состояние котов на экране, каждый тик
        g = Script(); g.ev(124, a2=214, a3=12, a4=1); g.ev(124, a2=240, a3=12, a4=2); g.ev(161, a4=ME); g.ev(124, a2=BX, a3=2, a4=3); g.ev(124, a2=MX[0], a3=6, a4=4); g.e = g.e[::-1]; m.events += g.e
    m.save(dst); return len(m.events), w, h


if __name__ == '__main__':
    a, b = sys.argv[1:3]
    for f in sorted(os.listdir(a)):
        if re.fullmatch(r'_[AHO]\dV\d\.MIS', f, re.I): print(f, *inject(os.path.join(a, f), os.path.join(b, f), len(sys.argv) > 3), end='; ')
