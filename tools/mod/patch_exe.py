"""DUNE2000.DAT (Gruntmods 1.6.7): картинка харвестера у завода выбирается по типу юнита (Kia = 30 -> анимация 60, остальные -> 0),
а не по общей настройке. 16 байт на месте, длина кода не меняется. usage: python patch_exe.py <исходный DAT> <куда>"""
import sys
VA, RAW = 0x429296, 0x429296 - 0x400C00
OLD = bytes.fromhex('a118616d00' '81e1ff000000' '25ff000000')      # mov eax,[6D6118]; and ecx,FF; and eax,FF
NEW = bytes.fromhex('31c0' '80fa1e' '7502' 'b03c' '0fb6c9') + b'\x90' * 4   # xor eax,eax; cmp dl,30; jne +2; mov al,60; movzx ecx,cl
d = bytearray(open(sys.argv[1], 'rb').read()); assert d[RAW:RAW + 16] == OLD and len(NEW) == 16, 'другая версия программы'
d[RAW:RAW + 16] = NEW; open(sys.argv[2], 'wb').write(d); print('программа исправлена')
