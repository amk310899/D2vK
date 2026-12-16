"""Самопроверка: скрипт котов собирается без дыр в блоках, миссии читаются обратно. python test_rules.py <папка миссий>"""
import os, re, sys
A = sys.argv[1]; sys.argv = sys.argv[:1]
import cat_script as c
from mis import Mis
OPEN = {233, 234, 237, 240, 241, 242, 243, 246, 247}
n = 0
for f in os.listdir(A):
    if not re.fullmatch(r'_[AHO]\dV\d\.MIS', f, re.I): continue
    m = Mis(os.path.join(A, f)); d = 0
    for e in m.events:
        d += (e[13] in OPEN) - (e[13] == 255); assert d >= 0, f
    assert d == 0 and len(m.events) > 300 and len(m.conds) <= 256, f
    run = next(e for e in m.events if e[13] == 235 and e[12] == 1); side = 'AHO'.index(f[1].upper())
    assert not any(q[25] == 1 and q[24] == side and q[27] == 8 for q in m.conds) and any(e[13] == 53 and e[15] == side and e[16] == 30 for e in m.events), f
    assert run[13] == 235 and m.events[int.from_bytes(run[8:12], 'little')][13] == 233, f
    assert m.conds[run[19]][25] == 3, f; n += 1
assert n == 43, n; print('ok', n)
