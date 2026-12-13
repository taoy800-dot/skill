#!/usr/bin/env python3
"""出片前每秒质检：每秒截一张图拼成检查墙，自动列出黑屏和画面卡住的时间段。
用法: python qc_frames.py 成片.mp4 -o 质检输出 [--freeze 6]
依赖: ffmpeg/ffprobe 在 PATH 中；Pillow、numpy。
"""
import argparse, json, os, subprocess, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("-o", "--out", default="质检输出")
    ap.add_argument("--freeze", type=float, default=6.0, help="画面卡住多少秒算问题（手册：4–6 秒必须换一次）")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf", "fps=1,scale=270:-2", os.path.join(tmp, "%05d.png")], check=True)
    files = sorted(os.listdir(tmp)); frames = [Image.open(os.path.join(tmp, f)).convert("RGB") for f in files]
    arr = [np.asarray(f.convert("L"), dtype=np.float32) for f in frames]
    black = [i for i, g in enumerate(arr) if g.mean() < 10]
    # 相邻秒的平均差 < 2.5 视为没有变化
    still = [i for i in range(1, len(arr)) if np.abs(arr[i] - arr[i - 1]).mean() < 2.5]
    runs, s = [], None
    for i in range(1, len(arr)):
        if i in still: s = s if s is not None else i - 1
        else:
            if s is not None and i - 1 - s >= a.freeze: runs.append((s, i - 1))
            s = None
    if s is not None and len(arr) - 1 - s >= a.freeze: runs.append((s, len(arr) - 1))
    # 检查墙：每张 10×4 格，标秒数
    w, h = frames[0].size; per = 40
    for p in range(0, len(frames), per):
        sheet = Image.new("RGB", (w * 10, h * 4), (0, 0, 0)); d = ImageDraw.Draw(sheet)
        for j, fr in enumerate(frames[p:p + per]):
            x, y = (j % 10) * w, (j // 10) * h; sheet.paste(fr, (x, y)); sec = p + j
            col = (255, 60, 60) if sec in black or any(r0 <= sec <= r1 for r0, r1 in runs) else (255, 255, 255)
            d.rectangle([x, y, x + 54, y + 22], fill=(0, 0, 0)); d.text((x + 4, y + 4), f"{sec}s", fill=col)
        sheet.save(os.path.join(a.out, f"每秒检查墙_{p // per + 1:02d}.jpg"), quality=88)
    rep = {"秒数": len(frames), "黑屏秒": black, f"卡住≥{a.freeze}秒": [f"{r0}s–{r1}s" for r0, r1 in runs]}
    json.dump(rep, open(os.path.join(a.out, "质检结果.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    print("下一步：用 Read 逐张看「每秒检查墙」，查字幕重叠、文字压产品/人脸、画面被硬裁、穿帮。")
    shutil.rmtree(tmp)

if __name__ == "__main__":
    main()
