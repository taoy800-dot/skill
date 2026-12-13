#!/usr/bin/env python3
"""对标视频拆解：切点、镜头时长、开头 3 秒逐帧、全片缩略墙、主强调色。
用法: python breakdown.py 视频1.mp4 [视频2.mp4 ...] -o 输出目录 [--scene 0.3]
依赖: ffmpeg/ffprobe 在 PATH 中；Pillow（pip install pillow）。
"""
import argparse, json, os, re, statistics, subprocess, sys, colorsys

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")

def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "json", path])
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = v["r_frame_rate"].split("/")
    return float(j["format"]["duration"]), v["width"], v["height"], round(float(n) / float(d or 1), 2)

def sheet(src, args_with_text, out):
    """先带时间码出图；若 ffmpeg 没有字体支持（常见于部分 Windows 版本）就去掉时间码重试。"""
    r = run(["ffmpeg", "-v", "error", "-y"] + src + ["-vf", args_with_text] + out)
    if r.returncode != 0:
        plain = ",".join(x for x in args_with_text.split(",") if not x.startswith("drawtext"))
        run(["ffmpeg", "-v", "error", "-y"] + src + ["-vf", plain] + out)

def cuts(path, thr):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"])
    ts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    out = []
    for t in ts:                      # 0.25 秒内的连续触发算同一刀
        if not out or t - out[-1] > 0.25: out.append(t)
    return out

def accent(path, dur, tmp):
    from PIL import Image
    frames = os.path.join(tmp, "_acc_%03d.png")
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps={min(1, 40 / max(dur, 1))},scale=160:-1", frames])
    bins = [0] * 36; sums = [[0, 0, 0] for _ in range(36)]
    files = sorted(f for f in os.listdir(tmp) if f.startswith("_acc_"))
    for f in files:
        im = Image.open(os.path.join(tmp, f)).convert("RGB")
        for r, g, b in list(im.getdata()):
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s > 0.55 and v > 0.55:          # 只统计高饱和亮色 = 候选强调色
                k = int(h * 36) % 36; bins[k] += 1
                sums[k][0] += r; sums[k][1] += g; sums[k][2] += b
        os.remove(os.path.join(tmp, f))
    total = sum(bins) or 1
    top = sorted(range(36), key=lambda i: -bins[i])[:3]
    out = []
    for i in top:
        if bins[i] / total < 0.05: continue
        r, g, b = (int(c / bins[i]) for c in sums[i])   # 该色相区间内像素的平均色
        out.append((f"#{r:02X}{g:02X}{b:02X}", round(bins[i] / total * 100)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("-o", "--out", default="拆解输出")
    ap.add_argument("--scene", type=float, default=0.1, help="切点灵敏度，越小切点越多（深色底/画中画多的视频用 0.08–0.12，实拍硬切用 0.2–0.3）")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for idx, v in enumerate(a.videos, 1):
        name = f"V{idx:02d}"
        d = os.path.join(a.out, name); os.makedirs(d, exist_ok=True)
        dur, w, h, fps = probe(v)
        cs = cuts(v, a.scene)
        bounds = [0.0] + cs + [dur]
        shots = [round(bounds[i + 1] - bounds[i], 2) for i in range(len(bounds) - 1)]
        # 开头 3 秒：每 0.2 秒一帧，15 格
        TC = "drawtext=text='%{pts\\:hms}':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6"
        sheet(["-t", "3", "-i", v], f"fps=5,scale=480:-1,{TC},tile=5x3", ["-frames:v", "1", os.path.join(d, "开头3秒_每0.2秒.jpg")])
        # 全片缩略墙：每 3 秒一帧
        sheet(["-i", v], f"fps=1/3,scale=480:-1,{TC},tile=4x4", [os.path.join(d, "缩略墙_%02d.jpg")])
        # 每个切点后 0.1 秒一帧，便于看转场与入场
        for i, t in enumerate(cs[:60]):
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t + 0.1:.2f}", "-i", v, "-frames:v", "1", "-vf", "scale=640:-1", os.path.join(d, f"切点_{i+1:02d}_{t:.1f}s.jpg")])
        acc = accent(v, dur, d)
        info = dict(name=name, file=os.path.basename(v), dur=round(dur, 1), size=f"{w}x{h}", fps=fps,
                    cuts=len(cs), first_cut=round(cs[0], 2) if cs else None,
                    shot_median=round(statistics.median(shots), 2), shot_mean=round(statistics.mean(shots), 2),
                    cuts_per_min=round(len(cs) / dur * 60, 1), accent=acc, cut_times=[round(t, 2) for t in cs])
        rows.append(info)
        json.dump(info, open(os.path.join(d, "数据.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 拆解表（自动部分 + 待人工/AI 看图填写的列）
    L = ["# 拆解表", "", "自动量出的列直接可信；标 ✍ 的列要看 `开头3秒_每0.2秒.jpg`、`缩略墙`、`切点_*.jpg` 后填写。", "",
         "| 视频 | 时长 | 画幅 | 切点数 | 中位镜头(s) | 每分钟切 | 主强调色(占亮色%) | ✍第一个大标题(s) | ✍第一次出成片(s) | ✍字号≈画面高 | ✍人物位置 | ✍字幕样式 | ✍动效/卡片变化 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        acc = " ".join(f"{c}({p}%)" for c, p in r["accent"]) or "无明显强调色"
        L.append(f"| {r['name']} {r['file']} | {r['dur']}s | {r['size']} | {r['cuts']} | {r['shot_median']} | {r['cuts_per_min']} | {acc} |  |  |  |  |  |  |")
    L += ["", "## 规律（≥3 条视频一致才算规律；只有 1 条做到的记为「可选手法」）", "", "1. ", "", "## 反例 / 例外", "", "- "]
    open(os.path.join(a.out, "拆解表.md"), "w", encoding="utf-8").write("\n".join(L))
    print(json.dumps([{k: v for k, v in r.items() if k != "cut_times"} for r in rows], ensure_ascii=False, indent=1))
    print("输出目录:", os.path.abspath(a.out))

if __name__ == "__main__":
    main()
