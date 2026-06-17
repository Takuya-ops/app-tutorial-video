---
name: app-tutorial-video
description: >-
  アプリやスマホの操作画面録画を、赤枠・説明枠・ラベルで「どこをタップしているか」を
  分かりやすくした解説（ハウツー）動画に編集し、さらに YouTube Shorts / TikTok /
  Instagram Reels 向けの投稿文（キャプション・ハッシュタグ）とサムネイル画像まで作る。
  ユーザーが「操作画面の動画にタップ箇所の枠やラベルを付けたい」「使い方解説動画を作りたい」
  「この画面録画をSNS（ショート動画/リール）用に編集してキャプションとサムネも欲しい」
  と依頼したとき、または操作チュートリアル動画の注釈付けを求めたときに使用する。
---

# アプリ操作解説動画の作成（注釈＋SNS投稿一式）

操作画面の録画（縦型ショートが多い）を入力に、3種類の注釈付き動画＋サムネ2案＋
3SNS分の投稿文を作る。最終成果物:

- `注釈_枠とラベル.mp4` … 赤枠＋日本語ラベル（最も親切。解説向き）
- `注釈_枠のみ.mp4` … 赤枠だけ（元動画を邪魔しない）
- `注釈_点滅枠.mp4` … 赤枠が点滅（注目を集める）
- `thumbnail_*.jpg` … サムネ2案（A=親しみ/万人向け、B=インパクト/バズ狙い）
- 投稿文（YouTube Shorts / TikTok / Instagram Reels のキャプション＋ハッシュタグ）

## 前提・環境セットアップ

必要: `ffmpeg`/`ffprobe`、文字起こし用 `whisper`（openai-whisper）、`python3`。作業はユーザーの
作業ディレクトリ（動画がある場所など）で行い、そこに環境を用意する。

```bash
bash <skill>/scripts/setup_env.sh <作業ディレクトリ>
```

これで作業ディレクトリに `venv`（pillow入り）と日本語フォント `font.ttc / fontW7.ttc /
fontW9.ttc`（ヒラギノ角ゴ）が用意される。以降 Python は **`<作業ディレクトリ>/venv/bin/python`** を使う。

**重要な落とし穴:**
- 多くの環境で **ffmpeg に `drawtext` が無い**（freetype無効）。だからテキストは ffmpeg で直接
  描かず、**pillow でラベルPNGを生成 → ffmpeg の `overlay` で合成**する（スクリプトがその方式）。
- システムの pillow はバイナリ非互換で壊れていることがある。**必ず venv にクリーンインストール**する
  （setup_env.sh が実施）。
- 記号（▶ ■ → など）はフォントにグリフが無いと豆腐（□）になる。生成後に必ず目視確認し、
  豆腐が出たら日本語/英数字に置き換える。①〜⑩(丸数字)はヒラギノにあり使用可。
- macOS前提（ヒラギノフォント）。他OSではフォントパスを差し替える。

## ワークフロー

### 1. 動画情報を取得
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate \
  -show_entries format=duration -of default=noprint_wrappers=1 "INPUT.mp4"
```
解像度（座標の基準）と長さを確認する。縦型録画は黒帯が付くことが多く、座標は**黒帯込みの絶対座標**で扱う。

### 2. フレームを抽出して操作の流れを把握
1秒ごとに抽出し、タイル化した一覧（コンタクトシート）を1枚読んで全体像を掴む:
```bash
ffmpeg -i "INPUT.mp4" -vf "fps=1,scale=200:356,tile=8x8" -frames:v 1 contact_sheet.jpg
```
画面が切り替わる瞬間（＝タップの瞬間）を検出:
```bash
ffmpeg -i "INPUT.mp4" -vf "select='gt(scene,0.1)',showinfo" -f null - 2>&1 | grep pts_time
```

### 3. 音声を文字起こしして「操作ステップ」と「タイミング」を確定（最重要）
ナレーションがある場合、**枠のタイミングと文言は音声に合わせる**のが肝。SRTで秒数付きで得る:
```bash
ffmpeg -i "INPUT.mp4" -vn -ar 16000 -ac 1 audio.wav
whisper audio.wav --language Japanese --model small --output_format srt --output_dir transcript
```
SRTの各区間が1操作に対応することが多い（例:「次に〇〇をタップします」→ その秒数に〇〇の枠）。
ナレーションが無い場合は、画面遷移の直前フレーム＝操作時点として扱う。

### 4. タップ箇所の座標を特定し、テスト描画で検証
各操作の「押す直前」のフレームを**原寸**で抽出し、対象アイコン/ボタンの (x,y,w,h) を読み取る:
```bash
ffmpeg -ss <秒> -i "INPUT.mp4" -frames:v 1 frame.jpg
```
座標が正しいか、本番前に必ずテスト描画で確認する（ズレたら数値を調整して再確認）:
```bash
ffmpeg -ss <秒> -i "INPUT.mp4" -frames:v 1 -vf "drawbox=x=X:y=Y:w=W:h=H:color=red:t=8" test.jpg
```

**音声と画面がズレる場合の方針:** 録画では「先に操作 → 後からナレーション」になりがち。対象UIが
画面に映っている区間内で、できるだけ音声の該当区間に重ねて枠を出す。映っていない操作（例: 起動後に
アプリアイコンを説明）は、そのUIが見える区間に枠を出し、ラベル文言を音声に合わせる。判断に迷う
ズレはユーザーに確認する。

### 5. steps.json を作って注釈動画を生成
`scripts/annotate_video.py` 冒頭のコメントが steps.json の仕様。各ステップは
`{t0,t1,label,box:[x,y,w,h],va,ha}`。ラベル文言は音声/操作内容に合わせ「①〇〇をタップ」のように
番号を振ると順序が伝わる。`screen_left/right` に実画面のX範囲を入れるとラベルが黒帯に被らない。
```bash
<作業dir>/venv/bin/python <skill>/scripts/annotate_video.py --config steps.json
```
3パターン（枠とラベル/枠のみ/点滅枠）が出力される。生成後、代表フレームを抜いて枠位置とラベルを目視確認する。

### 6. サムネを2案作る
「結果が映る実画面」や「親しみやすい公式/イラスト画面」のフレームをサムネ素材に選んで抽出する。
`scripts/make_thumbnails.py` 冒頭コメントが thumb.json の仕様とサムネ設計原則。A=万人向け、
B=インパクト系の2案を作る:
```bash
<作業dir>/venv/bin/python <skill>/scripts/make_thumbnails.py --config thumb.json
```
生成後、豆腐（□）や文字の見切れ・端UIとの重なりが無いか目視確認し、あれば修正する。

### 7. SNS投稿文を作る
`references/sns-captions.md` のテンプレートに沿って、YouTube Shorts / TikTok / Instagram Reels の
キャプションとハッシュタグを動画の題材に合わせて作る。各プラットフォームの最適化（タイトル/タグ数/
CTA/サムネ使い分け）はそのファイルを参照。

## 仕上げ
- 中間ファイル（抽出フレーム、コンタクトシート、audio.wav、transcript 等）は最後に削除して成果物だけ残す。
- BGMはこちらで焼き込まず、各アプリで公式楽曲を薄く乗せる方法を案内するのが基本（著作権セーフ＆
  プラットフォーム最適化）。ユーザーが希望すればフリー音源を薄く重ねた版も作れる。
- 追加要望に応じて、冒頭への「結果フック」差し込み、サムネ別パターン、字幕追加などを行う。
