#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
操作画面録画に赤枠＋説明ラベルを焼き込み、3パターンの動画を生成する。
使い方:
    venv/bin/python annotate_video.py --config steps.json

steps.json の例:
{
  "video": "/path/to/input.mp4",
  "font": "font.ttc",          # ラベル用フォント(日本語可)
  "fontsize": 50,
  "box_color": "red",
  "box_thickness": 10,
  "outdir": ".",
  "screen_width": 1080, "screen_height": 1920,
  "screen_left": 96, "screen_right": 984,   # 黒帯回避のラベル描画可能X範囲
  "steps": [
    {"t0":1.0,"t1":3.5,"label":"①アプリを開く","box":[140,175,185,185],"va":"below","ha":"left"}
  ]
}
- box は [x, y, w, h]（元動画ピクセル座標、左上原点）
- t0,t1 は枠を表示する秒数。可能ならナレーション音声の該当区間に合わせる
- va: "above"/"below"（枠の上/下にラベル）, ha: "left"/"center"
出力: outdir/注釈_枠とラベル.mp4, 注釈_枠のみ.mp4, 注釈_点滅枠.mp4
"""
import argparse, json, os, subprocess
from PIL import Image, ImageDraw, ImageFont


def make_label(text, path, font_path, fontsize=50, pad=20, radius=20):
    font = ImageFont.truetype(font_path, fontsize)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bbox = dummy.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    W, H = tw + pad * 2, th + pad * 2
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([3, 4, W - 1, H - 1], radius=radius, fill=(0, 0, 0, 90))      # 影
    d.rounded_rectangle([0, 0, W - 4, H - 5], radius=radius, fill=(228, 30, 38, 240))  # 赤背景
    d.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=(255, 255, 255, 255))
    img.save(path)
    return W, H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding="utf-8"))

    video = cfg["video"]
    font_path = cfg.get("font", "font.ttc")
    fontsize = cfg.get("fontsize", 50)
    box_color = cfg.get("box_color", "red")
    box_t = cfg.get("box_thickness", 10)
    outdir = cfg.get("outdir", ".")
    SH = cfg.get("screen_height", 1920)
    sl = cfg.get("screen_left", 0)
    sr = cfg.get("screen_right", cfg.get("screen_width", 1080))
    steps = cfg["steps"]
    os.makedirs(os.path.join(outdir, "labels"), exist_ok=True)

    # ラベルPNG生成 + overlay座標計算（画面内にクランプ）
    labels = []
    for i, s in enumerate(steps):
        p = os.path.join(outdir, "labels", f"s{i+1}.png")
        lw, lh = make_label(s["label"], p, font_path, fontsize)
        bx, by, bw, bh = s["box"]
        ha, va = s.get("ha", "left"), s.get("va", "below")
        lx = bx + bw // 2 - lw // 2 if ha == "center" else bx - 20
        ly = (by - lh - 16) if va == "above" else (by + bh + 18)
        lx = max(sl + 8, min(lx, sr - lw - 8))
        ly = max(40, min(ly, SH - lh))
        labels.append((p, lx, ly))
        print(f"step{i+1}: {s['label']}  box={s['box']}  label({lx},{ly}) {s['t0']}-{s['t1']}s")

    def box_chain(blink):
        parts = []
        for s in steps:
            bx, by, bw, bh = s["box"]
            t0, t1 = s["t0"], s["t1"]
            if blink:
                en = f"between(t\\,{t0}\\,{t1})*lt(mod(t-{t0}\\,0.6)\\,0.34)"
            else:
                en = f"between(t\\,{t0}\\,{t1})"
            parts.append(f"drawbox=x={bx}:y={by}:w={bw}:h={bh}:color={box_color}:t={box_t}:enable='{en}'")
        return ",".join(parts)

    def encode(out, vf=None, fc=None, inputs=None):
        cmd = ["ffmpeg", "-y"] + (inputs or ["-i", video])
        if fc:
            cmd += ["-filter_complex", fc, "-map", "[outv]", "-map", "0:a"]
        else:
            cmd += ["-vf", vf]
        cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium",
                "-pix_fmt", "yuv420p", "-c:a", "copy", out]
        subprocess.run(cmd, check=True)
        print("->", out)

    # A: 枠 + ラベル
    inputs = ["-i", video]
    for p, _, _ in labels:
        inputs += ["-i", p]
    fc = f"[0:v]{box_chain(False)}[bg];"
    cur = "bg"
    for idx, (s, (p, lx, ly)) in enumerate(zip(steps, labels)):
        nxt = "outv" if idx == len(steps) - 1 else f"v{idx}"
        fc += (f"[{cur}][{idx+1}:v]overlay=x={lx}:y={ly}:"
               f"enable='between(t\\,{s['t0']}\\,{s['t1']})'[{nxt}];")
        cur = nxt
    encode(os.path.join(outdir, "注釈_枠とラベル.mp4"), fc=fc.rstrip(";"), inputs=inputs)

    # B: 枠のみ
    encode(os.path.join(outdir, "注釈_枠のみ.mp4"), vf=box_chain(False))

    # C: 点滅枠（ラベルなし）
    encode(os.path.join(outdir, "注釈_点滅枠.mp4"), vf=box_chain(True))
    print("ALL DONE")


if __name__ == "__main__":
    main()
