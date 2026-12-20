#!/usr/bin/env python3
"""AI 观众放映厅：把开头打分换算成 100 个虚拟座位的离场曲线，算出 2 秒跳出率和 5 秒留存。

用法：
    python simulate.py 打分.json -o 测片/片名
    python simulate.py 打分.json -o 测片/片名 --calib 账本/校准.json

打分.json 格式见 references/打分细则.md。核心是 6 个时间格（0–0.5、0.5–1、1–1.5、1.5–2、2–3、3–5 秒），
每格 5 项分数（0–3 分）：
    hook       钩子：这一格有没有让人想知道下一秒（悬念、反差、结果先行、冲突）
    clarity    看懂：这一格一眼能看懂在讲什么（字大、主体清楚、一句话一个意思）
    motion     动起来：画面在变化（有动作、有新元素进场），不是静止的 PPT
    relevance  对的人：目标观众会觉得「这说的是我」
    quality    质感：清晰、亮度够、声音干净、不像随手拍的废片

输出：
    放映结果.json   2 秒跳出率、5 秒留存、每 0.1 秒在场人数、每类观众的留存、每个座位的离场时间
    放映厅.html     10×10 座位逐个灭灯的动画（浏览器打开即可，也能录屏当素材）

座位分 5 类观众，人数、耐心、在意什么都写在 PERSONAS 里。这些是起始假设，必须用自己账号的历史数据
校准（scripts/ledger.py calibrate）之后，数字才有参考价值。
"""
import argparse, json, math, os, random

WINDOWS = [(0.0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 5.0)]
FEATURES = ["hook", "clarity", "motion", "relevance", "quality"]

# 起始假设，不是测量值。seats 合计 100；base 是每秒离场倾向（越大越没耐心）；
# patience 越大，好开头对它的挽留越明显；weights 是这类人在意哪几项（合计 1）。
PERSONAS = [
    {"key": "swipe", "name": "深夜速划型", "seats": 30, "base": 0.60, "patience": 2.0,
     "weights": {"hook": 0.35, "clarity": 0.15, "motion": 0.30, "relevance": 0.10, "quality": 0.10}},
    {"key": "casual", "name": "随便看看型", "seats": 30, "base": 0.32, "patience": 1.5,
     "weights": {"hook": 0.30, "clarity": 0.20, "motion": 0.20, "relevance": 0.15, "quality": 0.15}},
    {"key": "target", "name": "目标观众", "seats": 25, "base": 0.14, "patience": 1.2,
     "weights": {"hook": 0.20, "clarity": 0.25, "motion": 0.05, "relevance": 0.40, "quality": 0.10}},
    {"key": "fan", "name": "老粉", "seats": 5, "base": 0.05, "patience": 0.5,
     "weights": {"hook": 0.20, "clarity": 0.20, "motion": 0.10, "relevance": 0.30, "quality": 0.20}},
    {"key": "misfit", "name": "误入型", "seats": 10, "base": 1.00, "patience": 1.0,
     "weights": {"hook": 0.40, "clarity": 0.10, "motion": 0.20, "relevance": 0.20, "quality": 0.10}},
]

FLAG_PENALTY = {   # 硬伤：直接加大离场倾向（倍数）
    "slow_start": 1.35,      # 第一秒没声音、没动作、没字
    "dark_or_blur": 1.25,    # 开头发黑、发糊、竖屏里一条横屏小画面
    "unreadable": 1.20,      # 字太小或太多，手机上读不出
    "ad_feel": 1.30,         # 一上来就像广告、硬推产品
    "mismatch": 1.25,        # 封面/标题承诺的东西开头没出现
}


def window_score(scores, w_idx, weights):
    s = sum(weights[f] * scores[f][w_idx] / 3.0 for f in FEATURES)
    return max(0.0, min(1.0, s))


def hazard(p, s, flag_mult):
    # s 在 0–1：0.5 是「一般」，1 是开头满分，0 是劝退
    return p["base"] * math.exp(-p["patience"] * (2 * s - 1)) * flag_mult


def simulate(doc, personas):
    scores = doc["scores"]
    for f in FEATURES:
        if len(scores.get(f, [])) != len(WINDOWS):
            raise SystemExit(f"打分.json 的 {f} 需要 {len(WINDOWS)} 个分数（对应 0–0.5/0.5–1/1–1.5/1.5–2/2–3/3–5 秒）")
    flag_mult = 1.0
    for fl in doc.get("flags", []):
        flag_mult *= FLAG_PENALTY.get(fl, 1.0)

    def survive(p, t):
        acc = 0.0
        for i, (a, b) in enumerate(WINDOWS):
            if t <= a:
                break
            dt = min(t, b) - a
            acc += hazard(p, window_score(scores, i, p["weights"]), flag_mult) * dt
        return math.exp(-acc)

    total = sum(p["seats"] for p in personas)
    curve = []
    for k in range(51):
        t = k / 10
        curve.append(round(sum(p["seats"] * survive(p, t) for p in personas) * 100 / total, 2))
    per = {p["name"]: {"seats": p["seats"], "stay_2s": round(survive(p, 2.0) * 100, 1),
                        "stay_5s": round(survive(p, 5.0) * 100, 1)} for p in personas}

    # 抽一个具体的座位图（固定种子，同一份打分每次一样），只给动画用，不参与统计
    rng = random.Random(doc.get("seed", 7))
    seats = []
    for p in personas:
        for _ in range(p["seats"]):
            u = rng.random()
            leave = None
            lo, hi = 0.0, 5.0
            if survive(p, 5.0) < u:          # 5 秒内离场：二分找离场时刻
                for _ in range(30):
                    mid = (lo + hi) / 2
                    if survive(p, mid) < u:
                        hi = mid
                    else:
                        lo = mid
                leave = round(hi, 2)
            seats.append({"type": p["key"], "leave": leave})
    rng.shuffle(seats)

    # 哪一格丢人最多：用来定位要改的地方
    loss = []
    for (a, b) in WINDOWS:
        sa = curve[int(round(a * 10))]
        sb = curve[int(round(b * 10))]
        loss.append({"t": [a, b], "lost": round(sa - sb, 2), "lost_per_s": round((sa - sb) / (b - a), 2)})
    worst = max(loss[:4], key=lambda x: x["lost_per_s"])

    return {"bounce_2s_raw": round(100 - curve[20], 2), "stay_5s_raw": round(curve[50], 2),
            "curve_0_5s_every_0.1": curve, "personas": per, "loss_by_window": loss,
            "worst_window_0_2s": worst["t"], "flags": doc.get("flags", []), "seats": seats}


def apply_calib(res, calib):
    for key, raw in (("bounce_2s", "bounce_2s_raw"), ("stay_5s", "stay_5s_raw")):
        c = calib.get(key)
        if c:
            v = c["a"] + c["b"] * res[raw]
            res[key] = round(max(0.0, min(100.0, v)), 2)
            res[key + "_note"] = f"已按 {c['n']} 条自有数据校准（留一法平均误差 {c['loo_mae']} 个点）"
        else:
            res[key] = res[raw]
            res[key + "_note"] = "未校准：只能看高低顺序，不能当真实数字"
    return res


HTML = """<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><title>AI 观众放映厅 · __TITLE__</title>
<style>
html,body{margin:0;background:#0d0f14;color:#e9ecf2;font-family:"PingFang SC","Noto Sans SC",sans-serif}
.wrap{max-width:720px;margin:0 auto;padding:28px 20px}
.tag{display:inline-block;font-size:13px;color:#9fb3c8;border:1px solid #2a3442;border-radius:99px;padding:4px 12px}
h1{font-size:28px;margin:14px 0 4px}.sub{color:#8c97a8;font-size:14px}
.hud{display:flex;gap:12px;margin:18px 0}.box{flex:1;background:#151a23;border:1px solid #263040;border-radius:12px;padding:12px 14px}
.box b{display:block;font-size:28px;margin-top:4px}.box span{font-size:12px;color:#8c97a8}
canvas{width:100%;background:radial-gradient(ellipse at 50% 0%,#1c2433 0%,#0d0f14 70%);border-radius:14px}
.row{display:flex;gap:10px;align-items:center;margin-top:14px}button{background:#e8b64c;color:#111;border:0;border-radius:8px;padding:8px 16px;font-weight:700;cursor:pointer}
input[type=range]{flex:1}.legend{font-size:12px;color:#8c97a8;margin-top:10px;line-height:1.8}
</style></head><body><div class="wrap">
<span class="tag">AI 观众放映厅 · 发前预测</span><h1>__TITLE__</h1><div class="sub">100 个虚拟观众只看开头 5 秒，谁想划走，谁的座位就灭灯</div>
<div class="hud"><div class="box"><span>播放时间</span><b id="t">0.0s</b></div><div class="box"><span>仍在观看</span><b id="n">100 / 100</b></div>
<div class="box"><span>2 秒跳出率（预测）</span><b id="b">__B2__%</b></div></div>
<canvas id="c" width="1200" height="760"></canvas>
<div class="row"><button id="p">重播</button><input id="s" type="range" min="0" max="50" value="0"></div>
<div class="legend">__NOTE__</div></div>
<script>
const R=__DATA__;const c=document.getElementById('c'),x=c.getContext('2d');
function draw(t){x.clearRect(0,0,1200,760);let alive=0;
R.seats.forEach((s,i)=>{const col=i%10,row=Math.floor(i/10);const sc=0.62+row*0.045;
const cx=600+(col-4.5)*96*sc,cy=90+row*58*(0.85+row*0.03);const on=s.leave===null||s.leave>t;if(on)alive++;
const fade=(s.leave!==null&&s.leave<=t)?Math.max(0,1-(t-s.leave)/0.25):1;
x.fillStyle='rgba(40,58,86,0.9)';x.fillRect(cx-30*sc,cy+22*sc,60*sc,10*sc);
const g=x.createRadialGradient(cx,cy,2,cx,cy,30*sc);
if(on||fade>0){g.addColorStop(0,`rgba(255,244,205,${on?1:fade})`);g.addColorStop(0.6,`rgba(232,200,120,${on?0.9:fade*0.9})`);g.addColorStop(1,'rgba(232,182,76,0)');}
else{g.addColorStop(0,'rgba(60,64,74,0.9)');g.addColorStop(1,'rgba(60,64,74,0)');}
x.fillStyle=g;x.beginPath();x.arc(cx,cy,30*sc,0,7);x.fill();});
document.getElementById('t').textContent=t.toFixed(1)+'s';document.getElementById('n').textContent=alive+' / 100';}
let t0=null,play=true;function loop(ts){if(!play)return;if(t0===null)t0=ts;const t=Math.min(5,(ts-t0)/1000);
document.getElementById('s').value=Math.round(t*10);draw(t);if(t<5)requestAnimationFrame(loop);}
document.getElementById('p').onclick=()=>{t0=null;play=true;requestAnimationFrame(loop)};
document.getElementById('s').oninput=e=>{play=false;draw(e.target.value/10)};requestAnimationFrame(loop);
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scores")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--calib", help="ledger.py calibrate 生成的 校准.json")
    a = ap.parse_args()
    doc = json.load(open(a.scores, encoding="utf-8"))
    personas = doc.get("personas") or PERSONAS
    res = simulate(doc, personas)
    calib = json.load(open(a.calib, encoding="utf-8")) if a.calib and os.path.exists(a.calib) else {}
    res = apply_calib(res, calib)
    res["video"] = doc.get("video", "")
    os.makedirs(a.out, exist_ok=True)
    json.dump(res, open(os.path.join(a.out, "放映结果.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    note = (f"{res['bounce_2s_note']}。各类观众 2 秒留存："
            + "；".join(f"{k} {v['stay_2s']}%" for k, v in res["personas"].items())
            + f"。丢人最多的时段：{res['worst_window_0_2s'][0]}–{res['worst_window_0_2s'][1]} 秒。")
    html = (HTML.replace("__TITLE__", res["video"] or "测片")
            .replace("__B2__", str(res["bounce_2s"]))
            .replace("__NOTE__", note)
            .replace("__DATA__", json.dumps({"seats": res["seats"]})))
    open(os.path.join(a.out, "放映厅.html"), "w", encoding="utf-8").write(html)
    print(f"2 秒跳出率：{res['bounce_2s']}%（{res['bounce_2s_note']}）")
    print(f"5 秒留存：{res['stay_5s']}%（{res['stay_5s_note']}）")
    print(f"未校准原始值：2 秒跳出 {res['bounce_2s_raw']}%，5 秒留存 {res['stay_5s_raw']}%")
    for k, v in res["personas"].items():
        print(f"  {k}（{v['seats']} 座）：2 秒还在 {v['stay_2s']}%，5 秒还在 {v['stay_5s']}%")
    print("每格流失：" + "  ".join(f"{w['t'][0]}–{w['t'][1]}s 走 {w['lost']}" for w in res["loss_by_window"]))
    print(f"前 2 秒最该改：{res['worst_window_0_2s'][0]}–{res['worst_window_0_2s'][1]} 秒")


if __name__ == "__main__":
    main()
