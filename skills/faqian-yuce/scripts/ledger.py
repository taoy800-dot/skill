#!/usr/bin/env python3
"""预测账本：回测旧片、发前封存、发后核对、用自己的数据校准。

账本是一个 CSV（默认 账本/预测账本.csv），每条视频一行。三种来源分开记、分开算误差：
    history  已发旧片的盲测（先测后看后台；只能用来校准，不能当「预测准」的证据）
    sealed   发前封存的新片（发布前写下预测和指纹，发布后才填真实值；这才是真本事）

子命令：
    add-history  --id 片名 --result 放映结果.json --real2 30.7 [--real5 51.3] [--plays 120000]
    seal         --id 片名 --result 放映结果.json        发布前执行；打印一行封存记录，建议同时发到聊天里留证
    verify       --id 片名 --real2 30.7 [--real5 51.3] [--plays 120000]   发布后 18–24 小时执行
    calibrate    用所有已有真实值的行，拟合「原始值 → 真实值」，写 账本/校准.json
    report       分开列出旧片回测和封存实测的误差、排序准不准

所有命令都可以加 --ledger 指定账本路径。
"""
import argparse, csv, datetime, hashlib, json, os, sys

COLS = ["id", "kind", "sealed_at", "sha256", "raw_2s", "raw_5s", "pred_2s", "pred_5s",
        "real_2s", "real_5s", "plays", "verified_at"]


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def load(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(path, rows):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def find(rows, vid):
    for r in rows:
        if r["id"] == vid:
            return r
    return None


def read_result(path):
    raw = open(path, "rb").read()
    res = json.loads(raw.decode("utf-8"))
    return res, hashlib.sha256(raw).hexdigest()


def fit(xs, ys):
    """最小二乘 y = a + b x；点太少或 x 不变时退化为只平移。"""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if n < 4 or sxx < 1e-9:
        return my - mx, 1.0
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    b = max(0.3, min(3.0, b))          # 防止几条数据拟合出离谱斜率
    return my - b * mx, b


def loo_mae(xs, ys):
    if len(xs) < 3:
        return None
    errs = []
    for i in range(len(xs)):
        a, b = fit(xs[:i] + xs[i + 1:], ys[:i] + ys[i + 1:])
        errs.append(abs(a + b * xs[i] - ys[i]))
    return round(sum(errs) / len(errs), 2)


def rank(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    for k, i in enumerate(order):
        r[i] = k
    return r


def spearman(x, y):
    n = len(x)
    if n < 3:
        return None
    rx, ry = rank(x), rank(y)
    d2 = sum((a - b) ** 2 for a, b in zip(rx, ry))
    return round(1 - 6 * d2 / (n * (n * n - 1)), 3)


def cmd_add_history(a, rows):
    res, h = read_result(a.result)
    if find(rows, a.id):
        sys.exit(f"账本里已有 {a.id}")
    rows.append({"id": a.id, "kind": "history", "sha256": h, "raw_2s": res["bounce_2s_raw"],
                 "raw_5s": res["stay_5s_raw"], "pred_2s": res.get("bounce_2s", ""), "pred_5s": res.get("stay_5s", ""),
                 "real_2s": a.real2, "real_5s": a.real5 or "", "plays": a.plays or "", "verified_at": now()})
    print(f"已记入旧片回测：{a.id}（只用于校准，不算预测成绩）")


def cmd_seal(a, rows):
    res, h = read_result(a.result)
    if find(rows, a.id):
        sys.exit(f"账本里已有 {a.id}；封存后不能改，换个 id 重新测")
    t = now()
    rows.append({"id": a.id, "kind": "sealed", "sealed_at": t, "sha256": h, "raw_2s": res["bounce_2s_raw"],
                 "raw_5s": res["stay_5s_raw"], "pred_2s": res["bounce_2s"], "pred_5s": res["stay_5s"]})
    print("已封存。把下面这行发到聊天或备忘录里留证（发布后用同一份 放映结果.json 可以复算指纹）：")
    print(f"【封存】{a.id} | {t} | 预测 2 秒跳出 {res['bounce_2s']}% · 5 秒留存 {res['stay_5s']}% | sha256 {h[:16]}")


def cmd_verify(a, rows):
    r = find(rows, a.id)
    if not r:
        sys.exit(f"账本里没有 {a.id}")
    if r["kind"] != "sealed":
        sys.exit(f"{a.id} 不是封存记录")
    if r.get("real_2s"):
        sys.exit(f"{a.id} 已经核对过，不能覆盖")
    r.update({"real_2s": a.real2, "real_5s": a.real5 or "", "plays": a.plays or "", "verified_at": now()})
    p = fnum(r["pred_2s"])
    print(f"{a.id}：预测 {p}% · 真实 {a.real2}% · 相差 {abs(p - a.real2):.2f} 个点")
    hrs = (datetime.datetime.fromisoformat(r["verified_at"]) - datetime.datetime.fromisoformat(r["sealed_at"])).total_seconds() / 3600
    print(f"封存到核对相隔 {hrs:.1f} 小时")


def cmd_calibrate(a, rows):
    out = {}
    for key, raw, real in (("bounce_2s", "raw_2s", "real_2s"), ("stay_5s", "raw_5s", "real_5s")):
        pts = [(fnum(r[raw]), fnum(r[real])) for r in rows if fnum(r.get(raw)) is not None and fnum(r.get(real)) is not None]
        if len(pts) < 3:
            print(f"{key}：有真实值的只有 {len(pts)} 条，至少要 3 条才校准（建议 10 条以上）")
            continue
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        ca, cb = fit(xs, ys)
        out[key] = {"a": round(ca, 4), "b": round(cb, 4), "n": len(pts), "loo_mae": loo_mae(xs, ys),
                    "spearman_raw_vs_real": spearman(xs, ys), "fitted_at": now()}
        warn = "（少于 10 条，只当参考）" if len(pts) < 10 else ""
        print(f"{key}：真实 ≈ {ca:.2f} + {cb:.3f} × 原始值 · {len(pts)} 条 · 留一法平均误差 {out[key]['loo_mae']} 个点"
              f" · 排序相关 {out[key]['spearman_raw_vs_real']}{warn}")
    path = os.path.join(os.path.dirname(a.ledger) or ".", "校准.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"写入 {path}")


def cmd_report(a, rows):
    for kind, title in (("history", "旧片回测（含校准用的数据，误差偏乐观）"), ("sealed", "发前封存实测（真正的成绩）")):
        sel = [r for r in rows if r["kind"] == kind and fnum(r.get("real_2s")) is not None]
        pend = [r for r in rows if r["kind"] == kind and fnum(r.get("real_2s")) is None]
        print(f"\n== {title}：{len(sel)} 条已核对" + (f"，{len(pend)} 条待核对" if pend else ""))
        if not sel:
            continue
        if kind == "history":
            # 旧片用留一法：每条都用「其余旧片」拟合的校准去预测，避免自己考自己
            xs = [fnum(r["raw_2s"]) for r in sel]
            ys = [fnum(r["real_2s"]) for r in sel]
            for i, r in enumerate(sel):
                if len(sel) >= 3:
                    ca, cb = fit(xs[:i] + xs[i + 1:], ys[:i] + ys[i + 1:])
                    r["pred_2s"] = round(ca + cb * xs[i], 2)
                else:
                    r["pred_2s"] = xs[i]
            print("  （预测值 = 用其余旧片校准后的留一法预测）")
        for r in sel:
            p, t = fnum(r["pred_2s"]), fnum(r["real_2s"])
            print(f"  {r['id']}: 预测 {p} · 真实 {t} · 差 {abs(p - t):.2f}" + (f" · 播放 {r['plays']}" if r.get("plays") else ""))
        errs = [abs(fnum(r["pred_2s"]) - fnum(r["real_2s"])) for r in sel]
        print(f"  2 秒跳出率平均误差 {sum(errs) / len(errs):.2f} 个点，最大 {max(errs):.2f}")
        pl = [(fnum(r["pred_2s"]), fnum(r["plays"])) for r in sel if fnum(r.get("plays"))]
        if len(pl) >= 3:
            print(f"  预测跳出率 vs 播放量 排序相关 {spearman([-p for p, _ in pl], [q for _, q in pl])}"
                  "（1 = 跳出越低播放越高，完全一致）")
        if len(sel) < 10:
            print(f"  样本只有 {len(sel)} 条：结论只当参考，不对外说「准」")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ledger", default="账本/预测账本.csv")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add-history"); p.add_argument("--id", required=True); p.add_argument("--result", required=True)
    p.add_argument("--real2", type=float, required=True); p.add_argument("--real5", type=float); p.add_argument("--plays", type=float)
    p = sub.add_parser("seal"); p.add_argument("--id", required=True); p.add_argument("--result", required=True)
    p = sub.add_parser("verify"); p.add_argument("--id", required=True); p.add_argument("--real2", type=float, required=True)
    p.add_argument("--real5", type=float); p.add_argument("--plays", type=float)
    sub.add_parser("calibrate"); sub.add_parser("report")
    a = ap.parse_args()
    rows = load(a.ledger)
    {"add-history": cmd_add_history, "seal": cmd_seal, "verify": cmd_verify,
     "calibrate": cmd_calibrate, "report": cmd_report}[a.cmd](a, rows)
    if a.cmd in ("add-history", "seal", "verify"):
        save(a.ledger, rows)


if __name__ == "__main__":
    main()
