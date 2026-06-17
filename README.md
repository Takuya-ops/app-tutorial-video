# app-tutorial-video

アプリ／スマホの**操作画面録画**を、赤枠・説明枠・ラベルで「どこをタップしているか」を
分かりやすくした**解説（ハウツー）動画**に編集し、さらに **YouTube Shorts / TikTok /
Instagram Reels** 向けの投稿文（キャプション・ハッシュタグ）と**サムネイル画像**まで作る
[Claude Code](https://claude.com/claude-code) のスキルです。

## できること

1. 動画解析（フレーム抽出・コンタクトシート・シーン検出）で操作の流れを把握
2. 音声を whisper で文字起こしし、操作ステップとタイミングを確定
3. タップ箇所の座標を特定（テスト描画で検証）
4. 注釈動画を3パターン生成（枠とラベル／枠のみ／点滅枠）
5. サムネを2案生成（万人向け＆インパクト系）
6. 3SNS分の投稿文（キャプション＋ハッシュタグ）を作成

## インストール

このリポジトリを Claude Code のスキルディレクトリに置くだけです。

```bash
git clone git@github.com:Takuya-ops/app-tutorial-video.git \
  ~/.claude/skills/app-tutorial-video
```

その後 Claude Code に「この画面録画にタップ箇所の枠とラベルを付けて、SNS用の
キャプションとサムネも作って」のように頼むと起動します。

## 構成

```
app-tutorial-video/
├── SKILL.md                  # ワークフロー本体（7ステップ）
├── scripts/
│   ├── setup_env.sh          # venv + pillow + 日本語フォントを用意
│   ├── annotate_video.py     # steps.json から3パターンの注釈動画を生成
│   └── make_thumbnails.py    # thumb.json からサムネを生成
└── references/
    └── sns-captions.md       # 3SNSのキャプション/ハッシュタグ/サムネ方針
```

## 前提

- macOS（日本語フォントにヒラギノ角ゴを使用。他OSはフォントパスを差し替え）
- `ffmpeg` / `ffprobe`、`whisper`（openai-whisper）、`python3`
