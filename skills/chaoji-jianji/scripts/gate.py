#!/usr/bin/env python3
"""阶段闸门：按 plan → cut → preview → package → export 顺序检查每一阶段的证据。
通过后在 <工程>/_gate/<阶段>.json 记下证据文件的指纹；前面任何证据文件一改，后面的阶段全部作废，要从改动处重过。
用法:
  python gate.py <工程目录> plan|cut|preview|package|export [--mp4 成片.mp4] [--lufs -14]
  python gate.py <工程目录> report        # 汇报各阶段状态（最终回复原样贴这个输出）
各阶段要的证据（都放在 <工程>/_gate/ 下）:
  plan     receipts/plan.md（回执：从规则文档抄的关键行）、plan.md（## 候选角度 ≥5 条；## 开头 ≥2 版；## 发布包 含 标题/封面/正文/标签）
  cut      receipts/cut.md、proofread.md（一行「通读：…」+ 「## 疑点」表或「无疑点：理由」）
  preview  user_confirmed_cut.txt（只写使用者原话，或「FULL_AUTO: 原话」）
  package  receipts/package.md、storyboard.md（分镜表 ≥5 拍，含「多给了什么」列）、review.md（≥2 轮，第 1 轮写出缺陷）、
           工程里任意位置的 质检结果.json（qc_frames.py 输出：无黑屏；有卡住段时 review.md 要有「## 静止段」说明）
  export   user_confirmed_export.txt（原话）、--mp4 指定的成片（响度 = --lufs ±0.5，真峰值 ≤ −1 dBTP）
"""
import argparse, glob, hashlib, json, os, re, subprocess, sys, time

STAGES = ["plan", "cut", "preview", "package", "export"]

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()[:16]

def read(p):
    try: return open(p, encoding="utf-8").read()
    except OSError: return None

def section(text, title):
    m = re.search(rf"^##\s*{title}.*?$(.*?)(?=^##\s|\Z)", text or "", re.S | re.M)
    return m.group(1) if m else ""

def items(block):
    return [l for l in block.splitlines() if re.match(r"\s*([-*]|\d+[.、]|\|(?!\s*-))", l) and not re.match(r"\s*\|\s*(#|序号|角度|时间)\s*\|", l)]

def need_text(G, rel, errs, min_len=10):
    t = read(os.path.join(G, rel))
    if t is None: errs.append(f"缺 _gate/{rel}"); return None
    if len(t.strip()) < min_len: errs.append(f"_gate/{rel} 是空的或太短"); return None
    return t

def check(P, stage, a):
    G = os.path.join(P, "_gate"); errs, files = [], []
    rec = lambda r: files.append(os.path.join(G, r))
    if stage == "plan":
        if need_text(G, "receipts/plan.md", errs, 20): rec("receipts/plan.md")
        t = need_text(G, "plan.md", errs)
        if t:
            rec("plan.md")
            n = len(items(section(t, "候选角度")))
            if n < 5: errs.append(f"plan.md「## 候选角度」只有 {n} 条，要 ≥5 条（每条写采用或放弃的理由）")
            o = section(t, "开头"); v = len(re.findall(r"^###\s", o, re.M)) or len(items(o))
            if v < 2: errs.append(f"plan.md「## 开头」只有 {v} 版，要 ≥2 版")
            pub = section(t, "发布包")
            miss = [k for k in ["标题", "封面", "正文", "标签"] if k not in pub]
            if miss: errs.append("plan.md「## 发布包」缺：" + "、".join(miss))
    elif stage == "cut":
        if need_text(G, "receipts/cut.md", errs, 20): rec("receipts/cut.md")
        t = need_text(G, "proofread.md", errs)
        if t:
            rec("proofread.md")
            if not re.search(r"^通读：", t, re.M): errs.append("proofread.md 缺一行「通读：共 N 条字幕，首行「…」，末行「…」」")
            if "## 疑点" not in t and "无疑点：" not in t: errs.append("proofread.md 要有「## 疑点」表，或写「无疑点：理由」")
    elif stage == "preview":
        t = need_text(G, "user_confirmed_cut.txt", errs, 2)
        if t:
            rec("user_confirmed_cut.txt")
            if re.search(r"示例|占位|TODO|<.*>", t): errs.append("user_confirmed_cut.txt 看起来不是使用者原话")
    elif stage == "package":
        if need_text(G, "receipts/package.md", errs, 20): rec("receipts/package.md")
        sb = need_text(G, "storyboard.md", errs)
        if sb:
            rec("storyboard.md")
            rows = [l for l in sb.splitlines() if l.strip().startswith("|") and not re.match(r"\s*\|[\s:|-]+\|\s*$", l)]
            if len(rows) - 1 < 5: errs.append(f"storyboard.md 分镜表只有 {max(len(rows)-1,0)} 拍，要 ≥5 拍")
            if "多给了什么" not in sb: errs.append("storyboard.md 要有「画面比耳朵多给了什么」一列")
        rv = need_text(G, "review.md", errs)
        if rv:
            rec("review.md")
            rounds = re.findall(r"^##\s*第\s*(\d+)\s*轮", rv, re.M)
            if len(set(rounds)) < 2: errs.append(f"review.md 只有 {len(set(rounds))} 轮，要 ≥2 轮（标题写「## 第1轮」「## 第2轮」）")
            if not re.search(r"缺陷|问题", section(rv, r"第\s*1\s*轮")): errs.append("review.md 第 1 轮必须写出找到的缺陷")
        qcs = [q for q in glob.glob(os.path.join(P, "**", "质检结果.json"), recursive=True)]
        if not qcs: errs.append("没找到 质检结果.json：先对成片跑 scripts/qc_frames.py")
        else:
            q = max(qcs, key=os.path.getmtime); files.append(q); d = json.load(open(q, encoding="utf-8"))
            if d.get("黑屏秒"): errs.append(f"质检有黑屏：{d['黑屏秒']} 秒")
            frz = [v for k, v in d.items() if k.startswith("卡住")]
            if frz and frz[0] and (not rv or "## 静止段" not in rv): errs.append(f"质检有卡住段 {frz[0]}：要么改，要么在 review.md 加「## 静止段」写理由（引台词原话）")
    elif stage == "export":
        t = need_text(G, "user_confirmed_export.txt", errs, 2)
        if t: rec("user_confirmed_export.txt")
        if not a.mp4 or not os.path.isfile(a.mp4): errs.append("用 --mp4 指定成片文件")
        else:
            files.append(a.mp4)
            r = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.mp4, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stderr
            I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
            if not I: errs.append("测不出响度（ffmpeg 不可用或文件没有音轨）")
            else:
                i = float(I[-1]); tp = float(TP[-1]) if TP else 0
                if abs(i - a.lufs) > 0.5: errs.append(f"响度 {i} LUFS，要 {a.lufs} ±0.5")
                if tp > -1: errs.append(f"真峰值 {tp} dBTP，要 ≤ −1")
    return errs, files

def stale(P, upto):
    """返回第一个失效的阶段：没过，或它记下的证据文件被改过。"""
    G = os.path.join(P, "_gate")
    for s in STAGES[:upto]:
        p = os.path.join(G, f"{s}.json")
        if not os.path.isfile(p): return s, "还没通过"
        d = json.load(open(p, encoding="utf-8"))
        for f, h in d["files"].items():
            if not os.path.isfile(f) or sha(f) != h: return s, f"证据文件改过：{os.path.relpath(f, P)}"
    return None, ""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("stage", choices=STAGES + ["report"])
    ap.add_argument("--mp4"); ap.add_argument("--lufs", type=float, default=-14.0); a = ap.parse_args()
    P = os.path.abspath(a.project); G = os.path.join(P, "_gate"); os.makedirs(os.path.join(G, "receipts"), exist_ok=True)
    if a.stage == "report":
        print(f"闸门报告 · {P}")
        for i, s in enumerate(STAGES):
            bad, why = stale(P, i + 1)
            ok = bad is None or STAGES.index(bad) > i
            p = os.path.join(G, f"{s}.json")
            when = json.load(open(p, encoding="utf-8"))["time"] if os.path.isfile(p) else ""
            print(f"  {'✅' if ok else '❌'} {s:8} {when if ok else (why if bad == s else '等前面阶段通过')}")
        return
    i = STAGES.index(a.stage); bad, why = stale(P, i)
    if bad: print(f"❌ {a.stage} 不能开始：{bad} {why}。从 {bad} 重过。"); sys.exit(1)
    errs, files = check(P, a.stage, a)
    if errs:
        print(f"❌ {a.stage} 没通过："); [print("  -", e) for e in errs]; sys.exit(1)
    json.dump({"stage": a.stage, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "files": {f: sha(f) for f in files}},
              open(os.path.join(G, f"{a.stage}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in STAGES[i + 1:]:            # 本阶段重过后，后面的旧结果作废
        p = os.path.join(G, f"{s}.json")
        if os.path.isfile(p): os.remove(p)
    print(f"✅ {a.stage} 通过（证据 {len(files)} 个文件已记指纹）")

if __name__ == "__main__":
    main()
