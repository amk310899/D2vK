#!/bin/sh
# Вся сборка мода: чистая игра -> папка GAME с модом.
# usage: build_all.sh <установленная Gruntmods 1.6.7> <GAME> <SRC: распакованные архивы мода> <RUS: распакованный русификатор>
set -e
ORIG=$1; GAME=$2; SRC=$3; RUS=$4; H=$(cd "$(dirname "$0")" && pwd); D=$GAME/data; F="$RUS/Текст от Фаргус/Data"
export PYTHONIOENCODING=utf-8
# адрес DELIVERY в cat_script.py верен только для этой программы
[ "$(sha256sum "$ORIG/DUNE2000.DAT" | cut -c1-16)" = "d77acca449d0cd84" ] || { echo "другая версия DUNE2000.DAT"; exit 1; }
[ -d "$D" ] || cp -r "$ORIG" "$GAME"
python "$H/patch_exe.py" "$ORIG/DUNE2000.DAT" "$GAME/DUNE2000.DAT"
# русский язык: набор Rus рядом с Eng, выбирается Language=Rus в dune2000.ini
python "$H/build_text.py" "$ORIG/data/UI_DATA/TextEng.UIB" "$F/Ui_data/Text.uib" "$F/Bin/Font.bin" "$SRC/texts_D2K/strings_ru.json" "$D/UI_DATA/TextRus.UIB"
cp "$F/Bin/Font.bin" "$D/bin/FONTRus.BIN"; cp "$F/font.fnt" "$D/FONTRus.FNT"; cp "$F/fontcol.fnt" "$D/FONTCOLRus.FNT"
mkdir -p "$D/GAMESFXRus"; cp "$ORIG/data/GAMESFXEng/"* "$D/GAMESFXRus/"; cp "$RUS/Озвучка от Stream/data/GAMESFX/"* "$D/GAMESFXRus/"
# заставка
python "$H/title_full.py" "$SRC/title_screen_v3/source/title_art_final.jpg" "$ORIG/data/UI_GFX" "$ORIG/data/UI_DATA" "$GAME"
# графика и юниты (всегда от исходных файлов)
cp "$ORIG/data/bin/Templates.bin" "$D/bin/Templates.bin"
python "$H/gfx.py" "$ORIG/data/DATA.R16" "$ORIG/data/bin/Templates.bin" "$SRC" "$D/DATA.R16"
python "$H/cats.py" "$D" "$SRC"
# поведение котов в 43 миссиях кампании
python "$H/cat_script.py" "$ORIG/data/Missions" "$D/Missions"; echo
python "$H/test_rules.py" "$D/Missions"
# программа запуска: выбор разрешения в меню игры
CSC="/c/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe"; ICO=${ICO:-C:/D2K_Build/out/dune.ico}
"$CSC" -nologo -target:winexe -platform:x86 "-win32icon:$(cygpath -w "$ICO")" "-out:$(cygpath -w "$GAME/Dune2000MK.exe")" "$(cygpath -w "$H/../launcher/Dune2000MK.cs")"
