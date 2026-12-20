#!/usr/bin/env python3
"""提取视频开头 5 秒的可测特征，给「AI 观众放映厅」打分用。

用法：
    python extract_opening.py 视频.mp4 -o 测片/片名
    python extract_opening.py 视频.mp4 -o 测片/片名 --asr-model <sense-voice 模型目录>

输出：
    开头3秒_每0.1秒.jpg   30 张小图拼成的检查墙（先看这张）
    帧/t_0.00.jpg …       0–5 秒每 0.25 秒一张，原尺寸，需要细看时打开
    特征.json             机器量出的特征（见下）
    口播前6秒.txt         有模型时才生成：前 6 秒说了什么

特征.json 字段：
    duration           全片时长（秒）
    speech_onset       第一个声音（口播/音乐）出现的时间；> 0.5 秒是开头慢的信号
    cuts_0_5s          前 5 秒的切点时间
    windows            每 0.5 秒一格：motion（画面变化量 0–100）、brightness（平均亮度 0–255）、
                       loudness（短时响度 dB，越接近 0 越响）
"""
import argparse, json, os, re, subprocess, sys

import cv2
import numpy as np


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.strip() or 0)


def read_frames(path, until, step):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    out, t = [], 0.0
    while t <= until + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        out.append((round(t, 2), fr))
        t += step
    cap.release()
    return out, fps


def contact_sheet(frames, cols, width):
    tiles = []
    for t, fr in frames:
        h, w = fr.shape[:2]
        tw = width // cols
        th = int(h * tw / w)
        im = cv2.resize(fr, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(im, (0, 0), (tw, 26), (0, 0, 0), -1)
        cv2.putText(im, f"{t:.1f}s", (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(im)
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    return np.vstack(rows)


def speech_onset(path):
    r = run(["ffmpeg", "-hide_banner", "-t", "6", "-i", path, "-af", "silencedetect=n=-40dB:d=0.1", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    if starts and starts[0] < 0.05 and ends:
        return round(ends[0], 2)   # 开头就是静音，静音结束处才有声音
    return 0.0


def cuts(path, until=5.0, thr=0.12):
    r = run(["ffmpeg", "-hide_banner", "-t", str(until), "-i", path, "-vf",
             f"select='gt(scene,{thr})',showinfo", "-f", "null", "-"])
    return [round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def audio_db(path, until=5.0, step=0.5):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-t", str(until), "-i", path, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    out = []
    n = int(16000 * step)
    for i in range(int(until / step)):
        seg = a[i * n:(i + 1) * n]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        out.append(round(20 * np.log10(rms + 1e-6), 1))
    return out


def asr_first(path, model_dir, seconds=6.0):
    try:
        import sherpa_onnx
    except ImportError:
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-t", str(seconds), "-i", path, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=os.path.join(model_dir, "model.int8.onnx"), tokens=os.path.join(model_dir, "tokens.txt"),
        language="zh", use_itn=True, num_threads=2)
    s = rec.create_stream()
    s.accept_waveform(16000, a)
    rec.decode_stream(s)
    return s.result.text.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--asr-model", help="sherpa-onnx SenseVoice 模型目录（可选）")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, "帧"), exist_ok=True)

    dur = probe_duration(a.video)
    f01, _ = read_frames(a.video, min(2.9, dur), 0.1)
    cv2.imwrite(os.path.join(a.out, "开头3秒_每0.1秒.jpg"), contact_sheet(f01, 6, 1800), [cv2.IMWRITE_JPEG_QUALITY, 85])

    f25, _ = read_frames(a.video, min(5.0, dur), 0.25)
    for t, fr in f25:
        cv2.imwrite(os.path.join(a.out, "帧", f"t_{t:.2f}.jpg"), fr, [cv2.IMWRITE_JPEG_QUALITY, 88])

    db = audio_db(a.video)
    wins = []
    for i in range(10):
        t0, t1 = i * 0.5, (i + 1) * 0.5
        sel = [fr for t, fr in f25 if t0 <= t < t1 + 1e-6]
        if not sel:
            break
        grays = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (160, 160)) for f in sel]
        mot = [float(np.mean(cv2.absdiff(grays[j], grays[j - 1]))) for j in range(1, len(grays))]
        wins.append({"t": [t0, t1], "motion": round(min(100.0, (max(mot) if mot else 0) * 4), 1),
                     "brightness": round(float(np.mean(grays[0])), 1),
                     "loudness_db": db[i] if i < len(db) else None})

    feat = {"video": os.path.basename(a.video), "duration": round(dur, 2),
            "speech_onset": speech_onset(a.video), "cuts_0_5s": cuts(a.video), "windows": wins}
    if a.asr_model:
        txt = asr_first(a.video, a.asr_model)
        if txt is not None:
            open(os.path.join(a.out, "口播前6秒.txt"), "w", encoding="utf-8").write(txt + "\n")
            feat["asr_first_6s"] = txt
    json.dump(feat, open(os.path.join(a.out, "特征.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(feat, ensure_ascii=False, indent=1))
    print(f"\n输出目录: {a.out}  先看 开头3秒_每0.1秒.jpg，再按 references/打分细则.md 填 打分.json")


if __name__ == "__main__":
    main()
