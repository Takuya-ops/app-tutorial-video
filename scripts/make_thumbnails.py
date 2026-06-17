#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
縦型(9:16)サムネイルを設定から生成する。
使い方:
    venv/bin/python make_thumbnails.py --config thumb.json

thumb.json の例:
{
  "width": 1080, "height": 1920,
  "fonts": {"bold": "fontW9.ttc", "mid": "fontW7.ttc"},
  "thumbnails": [
    {
      "base": "frame.jpg",          # 背景にする動画フレーム。省略時は bg 単色
      "bg": [20,20,20,255],
      "darken": 70,                  # 0-255 背景を暗くする量（テキスト可読性向上）
      "out": "thumbnail_A.jpg",
      "bands": [                     # テキスト背景の帯（先に描画）
        {"y0":230,"h":560,"color":[0,0,0],"alpha":150},
        {"y0":640,"h":150,"color":[228,30,38],"alpha":245}
      ],
      "texts": [                     # 帯の上に描画（最前面）
        {"text":"もう英語で\n困らない","font":"bold","size":150,"x":540,"y":380,
         "color":[255,255,255],"outline":[0,0,0],"ow":10},
        {"text":"Google翻訳が通訳になる神機能","font":"mid","size":62,"x":540,"y":715,
         "color":[255,255,255],"outline":[120,0,0],"ow":4}
      ]
    }
  ]
}
サムネ設計原則:
- 文字は3〜9字×最大2行。スマホ親指サイズで読める特大サイズ(100px超推奨)
- 白文字＋黒フチ。赤帯/黄文字でアクセント
- 主役は中央±正方形に置く（IG/TikTokグリッドは正方形トリミング）
- 上の時刻/通知バー、下の言語バー等、端のUIに文字を被せない
- 記号(▶■→等)はフォントに無いと豆腐(□)になる。日本語/英数字で代替する
"""
import argparse, json
from PIL import Image, ImageDraw, ImageFont


def font(path, size):
    return ImageFont.truetype(path, size)


def outline_text(draw, xy, text, fnt, fill, outline, ow, anchor="mm", align="center"):
    x, y = xy
    fill = tuple(fill); outline = tuple(outline)
    for dx in range(-ow, ow + 1, 2):
        for dy in range(-ow, ow + 1, 2):
            if dx * dx + dy * dy <= ow * ow:
                draw.multiline_text((x + dx, y + dy), text, font=fnt, fill=outline,
                                    anchor=anchor, align=align, spacing=10)
    draw.multiline_text((x, y), text, font=fnt, fill=fill, anchor=anchor, align=align, spacing=10)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding="utf-8"))
    W, H = cfg.get("width", 1080), cfg.get("height", 1920)
    fonts = cfg.get("fonts", {})

    for t in cfg["thumbnails"]:
        if t.get("base"):
            img = Image.open(t["base"]).convert("RGBA").resize((W, H))
        else:
            img = Image.new("RGBA", (W, H), tuple(t.get("bg", [20, 20, 20, 255])))
        if t.get("darken"):
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, t["darken"])))
        for b in t.get("bands", []):
            col = b["color"] + [b.get("alpha", 230)] if len(b["color"]) == 3 else b["color"]
            img.alpha_composite(Image.new("RGBA", (W, b["h"]), tuple(col)), (b.get("x", 0), b["y0"]))
        d = ImageDraw.Draw(img)
        for tx in t.get("texts", []):
            fp = fonts.get(tx.get("font", "bold"), list(fonts.values())[0])
            outline_text(d, (tx.get("x", W // 2), tx["y"]), tx["text"], font(fp, tx["size"]),
                         tx.get("color", [255, 255, 255]), tx.get("outline", [0, 0, 0]),
                         tx.get("ow", 8), tx.get("anchor", "mm"))
        img.convert("RGB").save(t["out"], quality=92)
        print("saved", t["out"])


if __name__ == "__main__":
    main()
