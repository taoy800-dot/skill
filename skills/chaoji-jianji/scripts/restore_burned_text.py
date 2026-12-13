#!/usr/bin/env python3
"""去掉素材里烧录的标题框/字幕框/角标，把被挡住的产品还原出来。
适用：别人（或旧版本）在画面上压了「半透明黑底框 + 白字」的素材。
原理：
  1. 半透明黑框是「原图 × m」叠上去的，除以 m 就能还原框下的画面（反向混合）；
  2. 白字笔画下面的像素彻底丢了：每个镜头挑中间一帧，用频域重建（FSR）补好；
  3. 镜头里其他帧按相机运动（仿射）把这张补好的参考帧对齐过来，只填字的位置，避免逐帧补图闪烁。
用法:
  python restore_burned_text.py 素材.mp4 -o 还原帧 [--title-alpha 0.565 --cap-alpha 0.408 --fps 30 --scene 0.3]
  输出：还原帧/%05d.jpg（全分辨率），还原帧/镜头.json；每个镜头的参考帧 ref_XX.png，检查用。
依赖: pip install rapidocr_onnxruntime opencv-contrib-python-headless numpy；ffmpeg。
注意：
  - 标题框、字幕框的透明度是固定样式。先在一帧里用 --probe 看拟合值（m = 1 − 黑框不透明度），再用固定值跑全片。
  - 运动很快的镜头（推拉幅度 > 8%）对齐可能出重影：改用该镜头的 ref_XX.png 加自己做的缓慢推拉。
  - 补出来的部分是“合理推测”，不是真实细节；产品关键部位被字压住时，优先找原始无字素材。
"""
import argparse, json, os, re, subprocess
import cv2, numpy as np

def ocr_lines(ocr, img):
    r, _ = ocr(img); out = []
    for b, txt, sc in (r or []):
        if float(sc) < 0.5: continue
        b = np.array(b); out.append([int(b[:, 0].min()), int(b[:, 1].min()), int(b[:, 0].max()), int(b[:, 1].max())])
    return out

def groups(lines, H):
    g = {"title": [], "cap": []}
    for l in lines:
        if l[3] < 180 and l[0] > 0.75 * 1080: continue          # 右上角标单独处理
        (g["title"] if l[3] < H * 0.42 else g["cap"] if l[1] > H * 0.6 else []).append(l)
    return {k: [min(x[0] for x in v), min(x[1] for x in v), max(x[2] for x in v), max(x[3] for x in v)] for k, v in g.items() if v}

def find_box(gray, tb):
    x0, y0, x1, y1 = tb; H, W = gray.shape; g = gray.astype(np.float32); xs = slice(max(x0, 0), min(x1, W))
    best = lambda rng, f: max((f(v), v) for v in rng)[1]
    top = best(range(max(y0 - 90, 3), y0 - 2), lambda y: np.mean(g[y - 2, xs] - g[y + 2, xs]))
    ys = slice(top + 6, min(y1, H - 3))
    left = best(range(max(x0 - 90, 3), x0 - 2), lambda x: np.mean(g[ys, x - 2] - g[ys, x + 2]))
    right = best(range(x1 + 2, min(x1 + 90, W - 3)), lambda x: np.mean(g[ys, x + 2] - g[ys, x - 2]))
    xs2 = slice(left + 20, right - 20)
    bot = best(range(max(y1 - 70, top + 40), min(y1 + 70, H - 3)), lambda y: np.median(g[y + 2, xs2] - g[y - 2, xs2]))
    return [left, top, right, bot]

def rr(shape, rect, r=16):
    m = np.zeros(shape[:2], np.uint8); x0, y0, x1, y1 = rect
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)]: cv2.circle(m, (cx, cy), r, 255, -1)
    return m

def text_mask(img, trect, box, title):
    x0, y0, x1, y1 = trect; x0 -= 10; y0 -= 10; x1 += 10; y1 += 10
    x0 = min(x0, box[0] + 4); x1 = max(x1, box[2] - 4)
    if title: x0 = max(min(x0, 30), 0)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); m = np.zeros(img.shape[:2], np.uint8); sub = hsv[y0:y1, x0:x1]
    inb = np.zeros(sub.shape[:2], bool); bx0, by0, bx1, by1 = box
    inb[max(by0 - y0, 0):max(by1 - y0, 0), max(bx0 - x0, 0):max(bx1 - x0, 0)] = True
    w = ((sub[..., 2] > np.where(inb, 190, 232)) & (sub[..., 1] < 80)) | \
        ((sub[..., 0] > 12) & (sub[..., 0] < 40) & (sub[..., 1] > 110) & (sub[..., 2] > np.where(inb, 140, 200)))
    m[y0:y1, x0:x1] = w.astype(np.uint8) * 255
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    sh = np.zeros_like(m); sh[5:, 4:] = m[:-5, :-4]; m |= sh                      # 字的投影
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))

def analyze(ocr, img, ta, ca):
    H = img.shape[0]; gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); P = []
    for k, tr in groups(ocr_lines(ocr, img), H).items():
        P.append({"kind": k, "text": tr, "rect": [int(v) for v in find_box(gray, tr)], "m": ta if k == "title" else ca})
    return P

def unblend(img, P, badge):
    out = img.astype(np.float32); hole = np.zeros(img.shape[:2], np.uint8)
    for b in P:
        bm = rr(img.shape, b["rect"]); out[bm > 0] /= b["m"]
        hole |= text_mask(img, b["text"], b["rect"], b["kind"] == "title")
        hole |= cv2.morphologyEx(bm, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
        x0, y0, x1, y1 = b["rect"]
        if b["kind"] == "title" and x0 > 90:      # 标题左侧的圆圈编号，真有白圈才擦
            hs = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[y0:y1, 28:x0]
            if ((hs[..., 2] > 200) & (hs[..., 1] < 60)).sum() > 150: hole[y0 - 6:y1 + 6, 28:x0 + 4] = 255
    out = np.clip(out, 0, 255).astype(np.uint8)
    if badge: x0, y0, x1, y1 = badge; hole[y0:y1, x0:x1] = 255
    return out, hole

def fsr(img, hole):
    res = img.copy(); ys = np.where(hole.any(1))[0]
    if len(ys) == 0: return res
    segs, s, p = [], ys[0], ys[0]
    for y in ys[1:]:
        if y - p > 60: segs.append((s, p)); s = y
        p = y
    segs.append((s, p))
    for a, b in segs:
        y0, y1 = max(a - 48, 0), min(b + 48, img.shape[0]); sub = img[y0:y1].copy(); dst = np.zeros_like(sub)
        cv2.xphoto.inpaint(sub, (255 - hole[y0:y1]).astype(np.uint8), dst, cv2.xphoto.INPAINT_FSR_FAST); res[y0:y1] = dst
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("-o", "--out", default="还原帧")
    ap.add_argument("--title-alpha", type=float, default=0.565, help="标题框 m = 1 − 黑框不透明度")
    ap.add_argument("--cap-alpha", type=float, default=0.408, help="字幕框 m")
    ap.add_argument("--badge", default="880,55,1050,140", help="角标擦除区域 x0,y0,x1,y1；没有就填 none")
    ap.add_argument("--fps", type=int, default=30); ap.add_argument("--scene", type=float, default=0.3)
    a = ap.parse_args()
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR(); os.makedirs(a.out, exist_ok=True); raw = os.path.join(a.out, "_raw"); os.makedirs(raw, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf", f"fps={a.fps}", "-q:v", "2", os.path.join(raw, "%05d.jpg")], check=True)
    n = len(os.listdir(raw))
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.video, "-vf", f"select='gt(scene,{a.scene})',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True)
    cuts = [0] + [int(round(float(t) * a.fps)) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)] + [n]
    badge = None if a.badge == "none" else [int(v) for v in a.badge.split(",")]
    S = 0.25; crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-4); meta = []
    rd = lambda i: cv2.imread(os.path.join(raw, f"{i:05d}.jpg"))
    for k in range(len(cuts) - 1):
        f0, f1 = cuts[k] + 1, cuts[k + 1]
        if f1 < f0: continue
        ref = (f0 + f1) // 2; img = rd(ref); P = analyze(ocr, img, a.title_alpha, a.cap_alpha)
        ub, hole = unblend(img, P, badge); clean = fsr(ub, hole); cv2.imwrite(os.path.join(a.out, f"ref_{k:02d}.png"), clean)
        feather = cv2.GaussianBlur(cv2.dilate(hole, np.ones((7, 7), np.uint8)).astype(np.float32) / 255, (0, 0), 3)[..., None]
        sm = lambda im: cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), None, fx=S, fy=S).astype(np.float32)
        mask = cv2.resize(255 - hole, None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST); gref = sm(ub)
        for direction in (1, -1):
            prev, Mp = gref, np.eye(3, dtype=np.float32)
            for i in (range(ref, f1 + 1) if direction == 1 else range(ref - 1, f0 - 1, -1)):
                u, _ = unblend(rd(i), P, badge); g = sm(u)
                if i == ref: Mi = np.eye(3, dtype=np.float32)
                else:
                    W = np.eye(2, 3, dtype=np.float32)
                    try: _, W = cv2.findTransformECC(prev, g, W, cv2.MOTION_AFFINE, crit, mask, 3)
                    except cv2.error: pass
                    M3 = np.eye(3, dtype=np.float32); M3[:2] = W; Mi = M3 @ Mp
                Ms = Mi.copy(); Ms[:2, 2] /= S
                warped = cv2.warpAffine(clean, Ms[:2], (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT)
                out = (u.astype(np.float32) * (1 - feather) + warped.astype(np.float32) * feather).astype(np.uint8)
                cv2.imwrite(os.path.join(a.out, f"{i:05d}.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 93]); prev, Mp = g, Mi
        meta.append({"镜头": k, "帧": [f0, f1], "参考帧": ref, "框": [(b["kind"], b["rect"]) for b in P]})
        print(f"镜头 {k}: 帧 {f0}-{f1}，框 {[b['rect'] for b in P]}", flush=True)
    json.dump(meta, open(os.path.join(a.out, "镜头.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import shutil; shutil.rmtree(raw)

if __name__ == "__main__":
    main()
