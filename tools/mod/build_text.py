"""TextRus.UIB = строки Gruntmods <- перевод Фаргуса <- перевод строк Gruntmods <- наши тексты.
usage: python build_text.py <TextEng.UIB> <Text.uib Фаргуса> <Font.bin Фаргуса> <strings_ru.json> <out TextRus.UIB>"""
import collections, json, os, re, struct, sys


# опечатки и разнобой перевода Фаргуса; имена домов — как в брифингах
FIX = [(r'Атрид[ие]с', 'Атрейдес'), (r'Садукар', 'Сардаукар'), ('Севрер', 'Сервер'), ('Коммандующ', 'Командующ'),
       ('пристутств', 'присутств'), (r'^ВЫБЕРИТЕ КЛАН$', 'ВЫБЕРИТЕ ДОМ'), (r'^ВАШ КЛАН$', 'ВАШ ДОМ'), (r'^Клан$', 'Дом'),
       ('играть кланом', 'играть за Дом')]


def read_uib(path, enc):
    b = open(path, 'rb').read(); n, p, out = struct.unpack_from('<I', b)[0], 4, []
    for _ in range(n):
        kv = []
        for _ in range(2):
            l = struct.unpack_from('<H', b, p)[0]; kv.append(b[p + 2:p + 2 + l].rstrip(b'\0').decode(enc)); p += 2 + l
        out.append(tuple(kv))
    assert p == len(b)
    return out


def write_uib(path, pairs):
    b = struct.pack('<I', len(pairs))
    for kv in pairs:
        for s in kv:
            e = s.encode('cp1251') + b'\0'; b += struct.pack('<H', len(e)) + e
    open(path, 'wb').write(b)


if __name__ == '__main__':
    eng, farg, font, ours, out = sys.argv[1:]
    base = read_uib(eng, 'cp1252'); fl = read_uib(farg, 'cp1251'); ru = dict(fl)
    many = collections.defaultdict(list)                     # CreditEntry и др.: один ключ на много строк, важен порядок
    for k, v in fl: many[k].append(v)
    ru.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ru_gruntmods.json'), encoding='utf-8')))
    ru.update(json.load(open(ours, encoding='utf-8')))
    ru['Language'] = 'RUS'                                   # по этой строке игра берёт UI_RUS.R16
    keys = [k for k, _ in base]; pairs = []; own = set(json.load(open(ours, encoding='utf-8')))
    seen = collections.Counter(); total = collections.Counter(keys)
    for k, v in base:
        i = seen[k]; seen[k] += 1
        if k in own or total[k] == 1: pairs.append((k, ru.get(k, v)))
        else: pairs.append((k, many[k][i] if len(many[k]) == total[k] else v if len(set(many[k])) != 1 else many[k][0]))
    pairs = [(k, re.sub(r'\((SM|MED|LRG|XL) ([\d-]+) player\)', lambda m: '(%s, игроков: %s)' % (
        {'SM': 'мал.', 'MED': 'сред.', 'LRG': 'бол.', 'XL': 'огр.'}[m[1]], m[2]), v)) for k, v in pairs]
    pairs = [(k, v.replace('’', "'")) for k, v in pairs]
    for bad_, good in FIX: pairs = [(k, re.sub(bad_, good, v)) for k, v in pairs]
    pairs += [(k, v) for k, v in ru.items() if k not in set(keys)]      # коты
    fb = open(font, 'rb').read()
    bad = {c for _, v in pairs for c in v if c not in ' ¬' and fb[c.encode('cp1251')[0]] == 32}
    assert not bad, f'нет букв в шрифте: {bad}'
    write_uib(out, pairs); assert read_uib(out, 'cp1251') == pairs
    print(len(pairs), 'строк; без перевода:', sum(v == dict(base).get(k) for k, v in pairs))
