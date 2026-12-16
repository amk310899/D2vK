"""Миссии .MIS (Dune 2000 / D2K+): чтение и запись. Раскладка — по _mission.pas из D2kEditor."""
import struct
EV, CN, OE, OC, XC, XE = 72, 28, 64, 48, 256, 1024
HEAD = 8 + 32 + 40 + 8 + 8 * 7608 + 64           # tech, money, unknown, house_id, ai, allegiance


class Mis:
    def __init__(s, path):
        d = open(path, 'rb').read(); p = HEAD; s.head = bytearray(d[:p])
        ev = d[p:p + EV * OE]; p += EV * OE; cn = d[p:p + CN * OC]; p += CN * OC
        s.names = d[p:p + 400]; p += 400; ne, nc = d[p], d[p + 1]; p += 2; s.rest = d[p:p + 4 + 692]; p += 4 + 692
        if p < len(d):
            ne, nc = struct.unpack_from('<HH', d, p); p += 4; cn += d[p:p + CN * (XC - OC)]; p += CN * (XC - OC); ev += d[p:p + EV * max(0, ne - OE)]
        else: assert p == len(d), (path, p, len(d))
        s.events = [ev[i * EV:i * EV + EV] for i in range(ne)]; s.conds = [cn[i * CN:i * CN + CN] for i in range(nc)]

    def save(s, path):
        e = b''.join(s.events).ljust(EV * OE, b'\0'); c = b''.join(s.conds).ljust(CN * XC, b'\0'); ne, nc = len(s.events), len(s.conds); assert nc <= XC
        b = bytes(s.head) + e[:EV * OE] + c[:CN * OC] + s.names + bytes((ne & 255, nc & 255)) + s.rest
        if ne > OE or nc > OC: b += struct.pack('<HH', ne, nc) + c[CN * OC:] + e[EV * OE:].ljust(EV * (XE - OE), b'\0')   # как в миссиях Gruntmods: всегда 1024 места
        open(path, 'wb').write(b)
