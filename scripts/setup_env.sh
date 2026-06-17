#!/bin/bash
# 注釈動画・サムネ生成に必要な環境(venv + pillow + 日本語フォント)を作業ディレクトリに用意する。
# 使い方: bash setup_env.sh [作業ディレクトリ]   (省略時はカレント)
# 前提: macOS（ヒラギノフォント使用）、python3、ffmpeg がインストール済み。
set -e
DIR="${1:-$(pwd)}"

# pillow をクリーンな venv に入れる（システムの壊れた pillow を避けるため）
python3 -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install -q --upgrade pip >/dev/null 2>&1 || true
"$DIR/venv/bin/pip" install -q pillow

# 日本語フォント（ラベル=W6, サムネ見出し=W9/W7）
cp "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc" "$DIR/font.ttc"
cp "/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc" "$DIR/fontW7.ttc"
cp "/System/Library/Fonts/ヒラギノ角ゴシック W9.ttc" "$DIR/fontW9.ttc"

echo "OK: $DIR に venv / font.ttc / fontW7.ttc / fontW9.ttc を用意しました"
echo "実行は $DIR/venv/bin/python を使ってください"
