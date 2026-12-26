"""Beautiful static HTML report for LBEE progress."""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
OUT = HERE / "report.html"


COLORS = {'小毬线': '#f3b98b', '叶留佳线': '#f39ab4', '来谷线': '#8a86dd', '铃线': '#efc96a', '美鱼线': '#8fc8e0', '库特线': '#e08a8a', '佐佐美线': '#b9a0e8', '沙耶线': '#7f86cf', '佳奈多线': '#b45fc4', '共通线': '#c9a5b6', 'RF线': '#7cc7bd', '其他/短篇': '#c9bfb0', '其他/番外': '#c9bfb0', '无文本（战斗/演出）': '#d8cfd4'}


def ava(name):
    ch = (name or '?')[0]
    return '<span class="ava" style="background:%s">%s</span>' % (COLORS.get(name, '#c9bfb0'), ch)


def main():
    if getattr(sys, "frozen", False):
        import io, lbee_progress as LP
        buf = io.StringIO(); so = sys.stdout; sys.stdout = buf
        oldargv = sys.argv; sys.argv = ["lbee_progress.py", "--top", "300"]
        try: LP.main()
        finally: sys.stdout = so; sys.argv = oldargv
        lines = buf.getvalue().splitlines()
    else:
        r = subprocess.run([sys.executable, str(HERE / "lbee_progress.py"), "--top", "300"], capture_output=True, text=True, encoding="utf-8")
        lines = r.stdout.splitlines()
    mode = next((l for l in lines if l.startswith("mode:")), "")
    total = next((l for l in lines if l.startswith("read ")), "")
    rm = json.loads((HERE / "route_map.json").read_text(encoding="utf-8"))
    rows = []
    for l in lines:
        m = re.match(r"^(\w+)\s+(\d+)\s+(\d+)\s+([\d.]+)%\s+(\d+)/(\d+)", l)
        if m:
            name, rd, tot, pct, ar, at = m.groups()
            rows.append(dict(name=name, rd=int(rd), tot=int(tot), pct=float(pct), ar=int(ar), at=int(at), route=rm.get(name, "未分类")))
    _tp = HERE / "scene_titles.json"
    _titles = json.loads(_tp.read_text(encoding="utf-8")) if _tp.exists() else {}

    def _tt(n):
        return html.escape(_titles.get(n, {}).get("title", n))

    def _sn(n):
        sn = _titles.get(n, {}).get("snippet", "")
        return (" · " + html.escape(sn)) if sn else ""
    rows = [x for x in rows if x["tot"] > 0]
    tr = sum(x["rd"] for x in rows); tn = sum(x["tot"] for x in rows)

    # group by route (ordered by read desc)
    groups = {}
    for x in rows:
        groups.setdefault(x["route"], []).append(x)
    order = sorted(groups, key=lambda k: -(sum(v["rd"] for v in groups[k]) / max(sum(v["tot"] for v in groups[k]), 1)))

    cards = []
    for k in order:
        g = groups[k]; g.sort(key=lambda v: -v["pct"])
        gr = sum(v["rd"] for v in g); gt = sum(v["tot"] for v in g); gp = 100 * gr / gt if gt else 0.0
        cards.append(f'<div class="rcard"><div class="rname">{ava(k)}{html.escape(k)}</div><div class="rsub">{len(g)} 个场景</div><div class="rbar"><i style="width:{gp:.1f}%"></i></div><div class="rpct">{gp:.1f}%</div></div>')

    secs = []
    for k in order:
        g = groups[k]; g.sort(key=lambda v: -v["pct"])
        gr = sum(v["rd"] for v in g); gt = sum(v["tot"] for v in g)
        trs = "".join(
            f'<tr><td>{_tt(v["name"])}<br><span class="sn">{v["name"]}{_sn(v["name"])}</span></td><td class="num">{v["rd"]:,}</td><td class="num dim">{v["tot"]:,}</td>'
            f'<td class="barcol"><div class="bar"><i style="width:{v["pct"]:.1f}%"></i></div></td><td class="num">{v["pct"]:.1f}%</td>'
            f'<td class="num dim">{v["ar"]}/{v["at"]}</td></tr>'
            for v in g)
        secs.append(f'''<section class="block"><div class="bhead">{ava(k)}<h2>{html.escape(k)}</h2><span class="bsum">{gr:,} / {gt:,} 文本 · {(100*gr/gt if gt else 0):.1f}%</span></div>
<table><thead><tr><th>场景</th><th>已读</th><th>文本数</th><th></th><th>已读率</th><th>锚点</th></tr></thead><tbody>{trs}</tbody></table></section>''')

    doc = f"""<!doctype html><html lang="zh"><meta charset="utf-8"><title>LBEE 进度报告</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--ink:#33242d;--dim:#93808a;--acc:#c7587e;--bg:#f7f2f5;--card:#fff}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,"Segoe UI","Microsoft YaHei",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1060px;margin:0 auto;padding:36px 24px 60px}}
h1{{font-size:26px;margin:0 0 4px;font-weight:700;letter-spacing:.5px}}
.sub{{color:var(--dim);font-size:13px}}
.chips{{margin:10px 0 26px}}
.chip{{display:inline-block;background:#fff;border:1px solid #f0dfe6;border-radius:999px;padding:3px 12px;font-size:12px;margin:0 6px 6px 0;color:#7c5a68}}
.hero{{display:grid;grid-template-columns:1.1fr 2fr;gap:16px;margin-bottom:22px}}
@media(max-width:760px){{.hero{{grid-template-columns:1fr}}}}
.card{{background:var(--card);border-radius:16px;padding:18px 22px;box-shadow:0 1px 3px rgba(60,30,45,.08)}}
.big{{font-size:44px;font-weight:750;color:var(--acc);line-height:1.1}}
.big small{{font-size:16px;color:var(--dim);font-weight:400}}
.meta{{color:var(--dim);font-size:13px;margin-top:8px}}
.hbar{{height:14px;background:#f3e6eb;border-radius:999px;overflow:hidden;margin:14px 0 8px}}
.hbar i{{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#e59ab6,#c7587e)}}
.rgrid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(185px,1fr));gap:10px}}
.rcard{{background:#fff;border-radius:12px;padding:12px 14px;box-shadow:0 1px 2px rgba(60,30,45,.06)}}
.rname{{font-weight:650;font-size:14px;display:flex;align-items:center;gap:7px}}
.ava{{display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:50%;color:#fff;font-size:13px;font-weight:700;flex:none;box-shadow:0 1px 2px rgba(0,0,0,.12)}}
.rsub{{color:var(--dim);font-size:11px;margin:1px 0 7px}}
.rbar{{height:6px;background:#f3e6eb;border-radius:999px;overflow:hidden}}
.rbar i{{display:block;height:100%;background:var(--acc);border-radius:999px}}
.rpct{{font-size:12px;color:var(--acc);font-weight:600;margin-top:4px}}
h2.sect{{font-size:16px;margin:34px 0 12px;color:#6f4f5d;font-weight:600}}
.block{{background:#fff;border-radius:16px;padding:18px 22px 10px;margin-bottom:18px;box-shadow:0 1px 3px rgba(60,30,45,.07)}}
.bhead{{display:flex;align-items:center;gap:9px;margin-bottom:8px}}
.bhead h2{{margin:0;font-size:17px}}
.bsum{{font-size:12px;color:var(--dim)}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th{{text-align:left;font-weight:500;color:var(--dim);font-size:11px;padding:6px 8px;border-bottom:1px solid #f1e7eb;letter-spacing:.5px}}
td{{padding:6px 8px;border-bottom:1px solid #f6eef1}}
tr:last-child td{{border-bottom:none}}
.sn{{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#6a4d59}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.dim{{color:var(--dim)}}
.barcol{{width:32%;min-width:110px}}
.bar{{height:8px;background:#f3e6eb;border-radius:999px;overflow:hidden}}
.bar i{{display:block;height:100%;background:linear-gradient(90deg,#e9a8bf,#c7587e);border-radius:999px}}
.note{{color:var(--dim);font-size:12px;margin-top:24px;line-height:1.8}}
</style>
<div class="wrap">
<h1>LBEE 进度报告</h1>
<div class="sub">Little Busters! English Edition · 已读文本统计</div>
<div class="chips"><span class="chip">{html.escape(mode)}</span><span class="chip">存档 data000.dat</span></div>

<div class="hero">
<div class="card"><div class="sub">总进度</div><div class="big">{100*tr/max(tn,1):.1f}<small>%</small></div><div class="meta">已读 {tr:,} / {tn:,} 条文本 · {len(rows)} 个场景</div></div>
<div class="card"><div class="sub" style="margin-bottom:8px">按路线进度</div><div class="hbar"><i style="width:{100*tr/max(tn,1):.1f}%"></i></div><div class="rgrid" style="margin-top:12px">{''.join(cards)}</div></div>
</div>

<h2 class="sect">各路线明细</h2>
{''.join(secs)}

<p class="note">说明：① 路线归属按 SEEN 编号段 + 文本中角色名频次自动推断（初版，可改 route_map.json）。<br>
② 补丁改过的 10 个场景（标 *）的已读率为估算下限（旧位图只覆盖补丁前文本编号）。<br>
③ 锚点 = branches.txt 中的分支文本点，显示“已读/总数”。</p>
</div></html>"""
    OUT.write_text(doc, encoding="utf-8")
    print("wrote", OUT, len(doc), "chars")


if __name__ == "__main__":
    main()
