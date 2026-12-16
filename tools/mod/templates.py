"""Templates.bin (Dune 2000, Gruntmods/D2K+): разбор и сборка. Раскладка — по _structures.pas из D2kEditor."""
import struct

MU, MB, MW, ME, MUA, MBA = 60, 100, 64, 64, 90, 120       # типы юнитов, зданий, оружия, взрывов, арта юнитов/зданий
UNIT, BLD, WPN, EXP = 256, 268, 28, 8

U = dict(owner=('B', 0), group=('B', 1), armour=('B', 2), turn=('B', 3), hp=('I', 4), speed=('I', 8), w1=('b', 12), w2=('b', 13),
         w1_delay=('B', 14), sight=('B', 16), infantry=('B', 17), use_name=('B', 18), art=('i', 20), barrel_art=('i', 24), cost=('I', 28),
         build_speed=('I', 32), tech=('b', 36), starport=('B', 37), up_needed=('B', 39), pre1=('i', 40), pre1_house=('B', 44), behavior=('B', 45),
         death=('b', 47), pre2=('i', 48), can_crush=('B', 53), hbar=('B', 54), w1_off=('b', 55), flags=('I', 56), dirs=('32B', 60),
         voices=('18I', 92), voice_pri=('I', 164), muzzle=('b', 168), speed_type=('B', 169), mp_only=('B', 170), restriction=('B', 173),
         no_auto=('B', 177), restr_terrain=('B', 186), death_snd_n=('B', 187), death_snd=('I', 188), not_edible=('B', 192))
B = dict(hp=('I', 0), owner=('B', 4), w1=('b', 12), art=('i', 20), tiles_all=('I', 80), tiles_solid=('I', 84), flags=('I', 88), behavior=('B', 92),
         dirs=('32B', 100), art_h=('B', 134), art_w=('B', 135), group=('B', 136), buildup_show=('B', 137), buildup=('B', 138), anim=('B', 139))
W = dict(speed=('I', 0), damage=('I', 4), flags=('I', 8), sound=('i', 12), art=('B', 16), hit=('b', 17), trail=('b', 18), aa=('B', 20),
         warhead=('B', 21), inaccuracy=('B', 22), behavior=('B', 23), range=('I', 24))


class Templates:
    def __init__(s, path):
        s.d = bytearray(open(path, 'rb').read()); p = 0; s.off = {}
        # AnimationArtFrames/ExplosionStrings в файле: 64 исходных, остальные 64 — мод хранит в конце (см. load_templates_bin)
        for n, size in (('units', MU * UNIT), ('blds', MB * BLD), ('wpns', MW * WPN), ('exps', ME * EXP), ('ua_frames', 4 * MUA), ('ua_dirs', 4 * MUA),
                        ('ua_count', 4), ('u_count', 1), ('aa_count', 4), ('aa_frames', 4 * ME), ('e_count', 1), ('w_count', 4), ('pa_dirs', 4 * MW),
                        ('pa_count', 1), ('ba_count', 4), ('ba_dirs', 4 * MBA), ('b_count', 1), ('b_names', MB * 450), ('w_names', MW * 50),
                        ('e_names', ME * 50), ('u_names', MU * 450), ('ug_names', MU * 50), ('bg_names', MB * 50)):
            s.off[n] = p; p += size
        s.tail = p

    def num(s, n): return struct.unpack_from({'u_count': 'B', 'b_count': 'B', 'e_count': 'B', 'pa_count': 'B'}.get(n, '<i'), s.d, s.off[n])[0]
    def arr(s, n, k, f='i'): return list(struct.unpack_from('<%d%s' % (k, f), s.d, s.off[n]))
    def setarr(s, n, i, v): struct.pack_into('<i', s.d, s.off[n] + 4 * i, v)
    def setnum(s, n, v): struct.pack_into({'u_count': 'B', 'b_count': 'B', 'e_count': 'B', 'pa_count': 'B'}.get(n, '<i'), s.d, s.off[n], v)

    def get(s, table, i, f):
        fl, sz = {'units': (U, UNIT), 'blds': (B, BLD), 'wpns': (W, WPN)}[table]; c, o = fl[f]
        v = struct.unpack_from('<' + c, s.d, s.off[table] + i * sz + o); return v if len(v) > 1 else v[0]

    def set(s, table, i, f, *v):
        fl, sz = {'units': (U, UNIT), 'blds': (B, BLD), 'wpns': (W, WPN)}[table]; c, o = fl[f]
        struct.pack_into('<' + c, s.d, s.off[table] + i * sz + o, *v)

    def name(s, n, i, l): o = s.off[n] + i * l; return s.d[o:o + l].split(b'\0')[0].decode('latin1')
    def setname(s, n, i, l, v): o = s.off[n] + i * l; s.d[o:o + l] = v.encode('latin1').ljust(l, b'\0')
    def save(s, path): open(path, 'wb').write(s.d)


def indexes(t, technical=206, empty_icons=10):
    """Номера первых кадров в DATA.R16 (как compute_image_indexes в D2kEditor)."""
    i, r = technical, {}
    def run(n, counts):
        nonlocal i; r[n] = []
        for c in counts: r[n].append(i); i += c
    fr, di = t.arr('ua_frames', MUA), t.arr('ua_dirs', MUA)
    run('unit_art', [fr[k] * di[k] for k in range(t.num('ua_count'))]); r['unit_art_end'] = i
    run('bld_art', [d * 2 + 1 for d in t.arr('ba_dirs', t.num('ba_count'))])
    run('proj_art', t.arr('pa_dirs', t.num('pa_count')))
    run('anim_art', t.arr('aa_frames', t.num('aa_count')))
    r['unit_icon'] = i; i += t.num('u_count') + empty_icons
    r['bld_icon'] = i; i += t.num('b_count') + 1
    o = t.tail + 86 + 4 * ME; nb = t.num('b_count')
    run('buildup', t.d[o + MB:o + MB + nb]); run('bld_anim', t.d[o:o + nb]); r['end'] = i
    return r
