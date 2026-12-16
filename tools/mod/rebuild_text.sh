#!/bin/sh
# usage: rebuild_text.sh <папка распакованного русификатора> <папка игры> <strings_ru.json>
F="$1/Текст от Фаргус/Data"; G="$2/data"
python "$(dirname "$0")/build_text.py" "$G/UI_DATA/TextEng.UIB" "$F/Ui_data/Text.uib" "$F/Bin/Font.bin" "$3" "$G/UI_DATA/TextRus.UIB"
