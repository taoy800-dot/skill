#!/usr/bin/env python3
"""生成「我的 skill 图谱」网页。

用法：
    python tools/skill_map.py --calls ../claude-usage-log/skill调用记录.csv -o tools/我的skill图谱.html

数据来源：
    tools/图谱数据.json             每个 skill 的类别、状态、解决什么问题、怎么叫、提醒（手工维护）
    skills/<id>/CHANGELOG.md        自制 skill 的版本变化（自动读取，格式「## 1.2.0 · 2026-12-12」）
    skill调用记录.csv（日志仓库）     每次用 skill 干活记一行：日期,skill,项目,任务,依据

什么时候重新生成：用了某个 skill、改了某个 skill、收录了新 skill 之后。
"""
import argparse, csv, datetime, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def changelog(skill_id):
    p = os.path.join(ROOT, "skills", skill_id, "CHANGELOG.md")
    if not os.path.exists(p):
        return []
    out, cur = [], None
    for line in open(p, encoding="utf-8"):
        m = re.match(r"^##\s+([0-9.]+)\s*·\s*(\d{4}-\d{2}-\d{2})", line)
        if m:
            cur = {"ver": m.group(1), "d": m.group(2), "t": f"升到 {m.group(1)}"}
            out.append(cur)
        elif cur and not cur.get("done") and line.strip() and not line.startswith("#"):
            txt = re.sub(r"[`*]", "", line.strip().lstrip("- ")).strip()
            txt = re.split(r"[：:。]", txt)[0] if len(txt) > 60 else txt
            cur["t"] = f"升到 {cur['ver']}：{txt[:60]}"
            cur["done"] = True
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calls", default=os.path.join(ROOT, "..", "claude-usage-log", "skill调用记录.csv"))
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "tools", "我的skill图谱.html"))
    ap.add_argument("--today", help="生成日期，默认今天（本地时间）")
    a = ap.parse_args()

    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    data = json.load(open(os.path.join(ROOT, "tools", "图谱数据.json"), encoding="utf-8"))
    calls = list(csv.DictReader(open(a.calls, encoding="utf-8"))) if os.path.exists(a.calls) else []

    timeline, todos = [], []
    for s in data["skills"]:
        mine = sorted([c for c in calls if c["skill"] == s["id"]], key=lambda c: c["日期"])
        s["calls"] = len(mine)
        s["last"] = mine[-1]["日期"] if mine else ""
        s["callsList"] = [{"d": c["日期"], "t": c["任务"], "p": c["项目"]} for c in reversed(mine)]
        hist = changelog(s["id"])
        if hist:
            s["ver"] = hist[0]["ver"]
            s["history"] = [{"d": h["d"], "t": h["t"]} for h in hist]
        else:
            s["ver"] = ""
            s["history"] = [{"d": s["added"], "t": "收进仓库" if s["status"] != "已提炼" else "方法提炼进超级剪辑"}] if s.get("added") else []
        first = min([h["d"] for h in s["history"]] or ["1900-01-01"])
        s["isNew"] = (today - datetime.date.fromisoformat(first)).days <= 7
        short = re.sub(r"（.*?）", "", s["name"]).split(" ")[0]
        for h in s["history"]:
            timeline.append({"d": h["d"], "who": short, "t": h["t"]})
        for t in s.get("todo", []):
            todos.append({"who": short, "t": t, "link": ""})

    # 同一天收进来的多个包合并成一条，时间线更好读
    merged = {}
    for e in timeline:
        if e["t"] in ("收进仓库", "方法提炼进超级剪辑"):
            k = (e["d"], e["t"])
            merged.setdefault(k, []).append(e["who"])
    timeline = [e for e in timeline if e["t"] not in ("收进仓库", "方法提炼进超级剪辑")]
    for (d, t), whos in merged.items():
        timeline.append({"d": d, "who": "、".join(whos), "t": t})
    timeline.sort(key=lambda e: e["d"], reverse=True)

    data["timeline"] = timeline[:14]
    data["todos"] = [{"who": "仓库", "t": g["t"], "link": g.get("link", "")} for g in data.get("global_todo", [])] + todos
    data["generated"] = today.isoformat()

    tpl = open(os.path.join(ROOT, "tools", "图谱模板.html"), encoding="utf-8").read()
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = tpl.replace("/*DATA*/null", js)
    open(a.out, "w", encoding="utf-8").write(html)
    leaves = sum(len(s.get("subs") or [1]) for s in data["skills"])
    print(f"写入 {a.out}：{len(data['skills'])} 个条目、{leaves} 个 skill、{len(calls)} 条调用记录")


if __name__ == "__main__":
    main()
