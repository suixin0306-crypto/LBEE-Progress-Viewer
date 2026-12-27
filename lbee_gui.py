"""LBEE 进度查看器 — 美化版原生窗口 (tkinter Canvas 自绘, 路线卡片 + 角色头像)。"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tkinter as tk
from tkinter import font as tkfont

import lbee_progress as LP
import lbee_launcher as LA

BG = "#f7f2f5"
INK = "#33242d"
ACC = "#c7587e"
DIM = "#93808a"
TRACK = "#f3e6eb"
COLORS = {"小毬线": "#f3b98b", "叶留佳线": "#f39ab4", "来谷线": "#8a86dd", "铃线": "#c9a07a",
          "美鱼线": "#8fc8e0", "库特线": "#e08a8a", "佐佐美线": "#b9a0e8", "沙耶线": "#7f86cf",
          "佳奈多线": "#b45fc4", "共通线": "#c9a5b6", "RF线": "#7cc7bd", "其他/短篇": "#c9bfb0", "其他/番外": "#c9bfb0",
          "无文本（战斗/演出）": "#d8cfd4"}
BAR = {"小毬线": "#e59a5f", "叶留佳线": "#e06d92", "来谷线": "#6f6fd0", "铃线": "#a9714b", "美鱼线": "#5fa8cc", "库特线": "#cc6c6c", "佐佐美线": "#9578d4", "沙耶线": "#5a62b8", "佳奈多线": "#b45fc4", "共通线": "#b0859a", "RF线": "#2f9e8f", "其他/短篇": "#a89b8a", "其他/番外": "#a89b8a", "无文本（战斗/演出）": "#b8adb3"}
IMG_SLUG = {"小毬线": "komari", "叶留佳线": "haruka", "来谷线": "kurugaya", "铃线": "rin",
            "美鱼线": "mio", "库特线": "kud", "佐佐美线": "sasami", "沙耶线": "saya",
            "佳奈多线": "kanata", "共通线": "riki", "RF线": "kyousuke", "其他/短篇": "masato"}
FONT = "Microsoft YaHei UI"
MONO = "Consolas"


def collect():
    info = LA.detect()
    if not info or not info["script"] or not info["saves"]:
        return None
    save, script = info["saves"][0], info["script"]
    old = sys.argv
    sys.argv = ["lbee_progress.py", "--save", str(save), "--script", str(script), "--top", "300"]
    buf = io.StringIO(); so = sys.stdout; sys.stdout = buf
    try:
        LP.main()
    finally:
        sys.stdout = so; sys.argv = old
    lines = buf.getvalue().splitlines()
    mode = next((l for l in lines if l.startswith("mode:")), "")
    rows = []
    for l in lines:
        m = re.match(r"^(\w+)\s+(\d+)\s+(\d+)\s+([\d.]+)%\s+(\d+)/(\d+)", l)
        if m:
            n, rd, tot, pct, ar, at = m.groups()
            rows.append(dict(name=n, rd=int(rd), tot=int(tot), pct=float(pct), ar=int(ar), at=int(at)))
    rm = {}
    rmp = HERE / "route_map.json"
    if rmp.exists():
        rm = json.loads(rmp.read_text(encoding="utf-8"))
    for r in rows:
        r["route"] = rm.get(r["name"], "未分类")
    rows = [r for r in rows if r["tot"] > 0]   # drop zero-text scripts (battle /演出)
    titles = {}
    tp = HERE / "scene_titles.json"
    if tp.exists():
        titles = json.loads(tp.read_text(encoding="utf-8"))
    av = {}
    try:
        from lbee import pak as P, seen
        pk = P.Pak.open(script)
        for r in rows:
            code = r["name"]
            t = titles.get(code, {}).get("title", "")
            slug = None
            for kw, sl in (("真人", "masato"), ("谦吾", "kengo"), ("謙吾", "kengo"), ("恭介", "kyousuke")):
                if kw in t:
                    slug = sl
                    break
            if slug is None:
                try:
                    te = seen.Script.parse(code, pk.read(pk.find(code))).text_entries()
                    tx = " ".join((x.get("en") or "") for x in te)
                    cnt = {"masato": tx.count("真人"), "kengo": tx.count("谦吾") + tx.count("謙吾"), "kyousuke": tx.count("恭介")}
                    b = max(cnt, key=cnt.get)
                    if cnt[b] >= 6 and cnt[b] >= len(te) * 0.02:
                        slug = b
                except Exception:
                    pass
            if slug:
                av[code] = slug
    except Exception:
        pass
    hp = HERE / "route_hints.json"
    hints = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else {}
    gp = HERE / "route_guides.json"
    guides = json.loads(gp.read_text(encoding="utf-8")) if gp.exists() else {}
    return dict(save=save, script=script, mode=mode, rows=rows, titles=titles, avatar=av, hints=hints, guides=guides)


class App(tk.Tk):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.sel = "全部"
        self.title("LBEE 进度查看器")
        self.geometry("1060x760")
        self.minsize(900, 600)
        self.configure(bg=BG)
        try:
            self.iconbitmap(str(HERE / "app.ico"))
        except Exception:
            pass
        self.f_title = tkfont.Font(family=FONT, size=22, weight="bold")
        self.f_big = tkfont.Font(family=FONT, size=32, weight="bold")
        self.f_card = tkfont.Font(family=FONT, size=13, weight="bold")
        self.f_body = tkfont.Font(family=FONT, size=10)
        self.f_small = tkfont.Font(family=FONT, size=9)
        self.f_scene = tkfont.Font(family=MONO, size=10, weight="bold")
        self.f_stitle = tkfont.Font(family=FONT, size=10, weight="bold")
        self.f_pct = tkfont.Font(family=FONT, size=11, weight="bold")
        self.imgs = {}
        for route, slug in IMG_SLUG.items():
            p = HERE / "chars" / (slug + ".png")
            if p.exists():
                try:
                    self.imgs[route] = tk.PhotoImage(file=str(p))
                except Exception:
                    pass
        self.titles = self.data.get("titles", {})
        self.rowimgs = {}
        for slug in set(IMG_SLUG.values()) | {"kyousuke", "masato", "kengo", "riki"}:
            pth = HERE / "chars" / ("row_" + slug + ".png")
            if pth.exists():
                try:
                    self.rowimgs[slug] = tk.PhotoImage(file=str(pth))
                except Exception:
                    pass
        self.spoiler_ok = set()
        self.kimg = None
        _kp = HERE / "chars" / "kengo.png"
        if _kp.exists():
            try:
                self.kimg = tk.PhotoImage(file=str(_kp))
            except Exception:
                pass
        self.cv = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.sb = tk.Scrollbar(self, orient="vertical", command=self.cv.yview, width=14)
        self.cv.configure(yscrollcommand=self.sb.set)
        self.sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(int(-e.delta / 60), "units"))
        self.cv.bind("<Button-1>", self.on_click)
        self.cv.bind("<Configure>", lambda e: self.redraw())
        self.hits = []
        self.rowhits = []
        self.anchorthits = []
        self._anchor_cache = {}
        self.anchor_scene = None
        self.revealed = set()
        self.hint_view = False
        self.show_scenes = False
        self.peek = None
        self.peek_job = None
        self._mtime = None
        try:
            self._mtime = os.stat(str(data["save"])).st_mtime_ns
        except Exception:
            pass
        self.last_sync = time.strftime("%H:%M:%S")
        self.bind("<FocusIn>", self._on_focus)
        self._poll()
        self.redraw()

    def rr(self, x1, y1, x2, y2, r, fill, outline=""):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
               x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.cv.create_polygon(pts, smooth=True, splinesteps=24, fill=fill, outline=outline)

    def redraw(self):
        cv = self.cv
        cv.delete("all")
        self.hits = []
        self.rowhits = []
        W = max(cv.winfo_width(), 900)
        d = self.data
        rows = d["rows"]

        cv.create_text(30, 30, text="LBEE 进度查看器", anchor="w", font=self.f_title, fill=INK)
        cv.create_text(30, 62, text="Little Busters! English Edition · 已读文本统计   ·   作者 Oya4me", anchor="w", font=self.f_small, fill=DIM)
        mw = self.f_small.measure(d["mode"]) + 26
        self.rr(W - 30 - mw, 22, W - 30, 48, 13, "#ffffff")
        cv.create_text(W - 30 - mw / 2, 35, text=d["mode"], font=self.f_small, fill="#8a6a78")
        cv.create_text(W - 30, 62, text=f"已同步 {self.last_sync}", anchor="e", font=self.f_small, fill="#b09aa4")

        tr = sum(r["rd"] for r in rows); tn = sum(r["tot"] for r in rows)
        pct = 100 * tr / max(tn, 1)
        self.rr(28, 88, W - 28, 190, 16, "#ffffff")
        cv.create_text(54, 108, text="总进度", anchor="w", font=self.f_small, fill=DIM)
        cv.create_text(54, 150, text=f"{pct:.1f}%", anchor="w", font=self.f_big, fill=ACC)
        cv.create_text(200, 152, text=f"已读 {tr:,} / {tn:,} 条文本 · {len(rows)} 个场景", anchor="w", font=self.f_small, fill=DIM)
        bx1, bx2, by = 470, W - 54, 145
        self.rr(bx1, by, bx2, by + 14, 7, TRACK)
        if pct > 0:
            self.rr(bx1, by, bx1 + max(14, (bx2 - bx1) * pct / 100), by + 14, 7, ACC)
        self._sumy = 202
        if self.hint_view:
            self.draw_hints(W)
        elif self.anchor_scene is not None:
            self.draw_anchors(W)
        elif self.sel == "全部":
            self.draw_overview(W, rows, pct)
        else:
            self.draw_detail(W, rows)
        cv.create_text(W - 30, self._bottom + 24, text="© Oya4me · LBEE 进度查看器", anchor="e", font=self.f_small, fill=DIM)
        cv.configure(scrollregion=(0, 0, W, self._bottom + 60))

    def _on_focus(self, e=None):
        try:
            mt = os.stat(str(self.data["save"])).st_mtime_ns
        except Exception:
            return
        if self._mtime is None or mt != self._mtime:
            self._mtime = mt
            self._reload()

    def _poll(self):
        try:
            mt = os.stat(str(self.data["save"])).st_mtime_ns
        except Exception:
            mt = None
        if mt is not None and mt != self._mtime:
            self._mtime = mt
            self._reload()
        self.after(2000, self._poll)

    def _reload(self):
        try:
            d = collect()
        except Exception:
            return
        if not d:
            return
        self.data = d
        self.titles = d.get("titles", {})
        self._anchor_cache = {}
        self.last_sync = time.strftime("%H:%M:%S")
        self.redraw()

    # ---------------- overview: route cards with character images ----------------
    def draw_overview(self, W, rows, overall_pct):
        cv = self.cv
        groups = {}
        for r in rows:
            groups.setdefault(r["route"], []).append(r)
        stats = {k: (sum(x["rd"] for x in v), sum(x["tot"] for x in v)) for k, v in groups.items()}
        order = sorted(groups, key=lambda k: -(stats[k][0] / max(stats[k][1], 1)))
        y0 = 208
        cv.create_text(32, y0, text="路线总览 · 点击卡片查看该路线的场景", anchor="w", font=self.f_small, fill=DIM)
        cols, gap = 3, 14
        cw = (W - 56 - gap * (cols - 1)) // cols
        ch = 124
        y = y0 + 20
        for i, k in enumerate(order):
            x = 28 + (i % cols) * (cw + gap)
            yy = y + (i // cols) * (ch + gap)
            self.rr(x, yy, x + cw, yy + ch, 14, "#ffffff")
            img = self.imgs.get(k)
            if img is not None:
                cv.create_image(x + 14, yy + 9, image=img, anchor="nw")
            else:
                col = COLORS.get(k, "#c9bfb0")
                cv.create_oval(x + 22, yy + 26, x + 78, yy + 82, fill=col, outline="")
                cv.create_text(x + 50, yy + 54, text=(k or "?")[0], font=self.f_card, fill="white")
            tx = x + 112
            cv.create_text(tx, yy + 30, text=k, anchor="w", font=self.f_card, fill=INK)
            cv.create_text(tx, yy + 50, text=f"{len(groups[k])} 个场景", anchor="w", font=self.f_small, fill=DIM)
            p = 100 * stats[k][0] / max(stats[k][1], 1)
            cv.create_text(x + cw - 16, yy + 32, text=f"{p:.1f}%", anchor="e", font=self.f_pct, fill=BAR.get(k, ACC))
            bx2 = x + cw - 16
            bx1 = tx
            self.rr(bx1, yy + 72, bx2, yy + 82, 5, TRACK)
            if p > 0:
                self.rr(bx1, yy + 72, bx1 + max(8, (bx2 - bx1) * p / 100), yy + 82, 5, BAR.get(k, ACC))
            cv.create_text(tx, yy + 100, text=f"已读 {stats[k][0]:,} / {stats[k][1]:,}", anchor="w", font=self.f_small, fill=DIM)
            self.hits.append((x, yy, x + cw, yy + ch, k))
        yb = y + ((len(order) + cols - 1) // cols) * (ch + gap) + 14
        guides = self.data.get("guides", {})
        if guides:
            cv.create_text(32, yb, text="路线解锁提示 · 中文攻略要点", anchor="w", font=self.f_card, fill="#6f4f5d")
            yb += 28
            gx, gy, gw, gh = 28, yb, cw, 124
            self.rr(gx, gy, gx + gw, gy + gh, 14, "#ffffff")
            if self.kimg is not None:
                cv.create_image(gx + 14, gy + 9, image=self.kimg, anchor="nw")
            tx = gx + 112
            cv.create_text(tx, gy + 30, text="线路提示", anchor="w", font=self.f_card, fill=INK)
            cv.create_text(tx, gy + 52, text=f"解锁条件 · 中文攻略要点 · {len(guides)} 条", anchor="w", font=self.f_small, fill=DIM)
            cv.create_text(tx, gy + 88, text="点击查看合集 →", anchor="w", font=self.f_small, fill=ACC)
            self.hits.append((gx, gy, gx + gw, gy + gh, "__hints__"))
            yb += gh + 10
        self._bottom = yb

    # ---------------- detail: scenes of one route ----------------
    def draw_detail(self, W, rows):
        cv = self.cv
        sel_rows = [r for r in rows if r["route"] == self.sel]
        sel_rows.sort(key=lambda r: -r["pct"])
        y = 208
        self.rr(28, y, 132, y + 30, 15, "#ffffff")
        cv.create_text(80, y + 15, text="← 返回总览", font=self.f_small, fill="#6f4f5d")
        self.hits.append((28, y, 132, y + 30, "全部"))
        img = self.imgs.get(self.sel)
        if img is not None:
            cv.create_image(W - 28 - 88, y, image=img, anchor="nw")
        tr = sum(r["rd"] for r in sel_rows); tn = sum(r["tot"] for r in sel_rows)
        cv.create_text(150, y + 4, text=self.sel, anchor="w", font=self.f_card, fill=INK)
        cv.create_text(150, y + 24, text=f"{len(sel_rows)} 个场景 · 已读 {tr:,} / {tn:,} 条文本", anchor="w", font=self.f_small, fill=DIM)
        yy = y + 54
        for r in sel_rows:
                h = 48
                self.rr(28, yy, W - 28, yy + h, 12, "#ffffff")
                code = r["name"]; tinfo = self.titles.get(code, {})
                locked = r["rd"] == 0
                avslug = self.data.get("avatar", {}).get(code) or IMG_SLUG.get(r["route"])
                img2 = self.rowimgs.get(avslug) if avslug else None
                if img2 is not None:
                    cv.create_image(40, yy + 8, image=img2, anchor="nw")
                else:
                    col = "#d8cfd4" if locked else COLORS.get(r["route"], "#c9bfb0")
                    cv.create_oval(46, yy + 18, 58, yy + 30, fill=col, outline="")
                if locked:
                    title = "未解锁场景"; snip = "尚未读过 · 点击查看（可能剧透）"
                else:
                    title = tinfo.get("title") or code
                    snip = tinfo.get("snippet") or ""
                cv.create_text(76, yy + 15, text=title, anchor="w", font=self.f_stitle, fill=INK if not locked else "#9a8d93")
                if snip:
                    cv.create_text(76, yy + 34, text=snip, anchor="w", font=self.f_small, fill=DIM)
                tw = self.f_stitle.measure(title)
                cv.create_text(76 + tw + 10, yy + 16, text=code, anchor="w", font=self.f_small, fill="#b9adb2")
                px = W - 44
                cv.create_text(px, yy + 24, text=f"{r['pct']:.1f}%", anchor="e", font=self.f_pct, fill=BAR.get(r["route"], ACC) if r["pct"] >= 99.9 else INK)
                bx2 = px - 58
                bx1 = bx2 - 150
                self.rr(bx1, yy + 19, bx2, yy + 29, 5, TRACK)
                if r["pct"] > 0:
                    self.rr(bx1, yy + 19, bx1 + max(10, 150 * r["pct"] / 100), yy + 29, 5, BAR.get(r["route"], ACC))
                cv.create_text(bx1 - 12, yy + 24, text=f"{r['rd']:,} / {r['tot']:,}", anchor="e", font=self.f_small, fill=DIM)
                cv.create_text(bx1 - 130, yy + 24, text=f"锚点 {r['ar']}/{r['at']}", anchor="e", font=self.f_small, fill=DIM)
                self.rowhits.append((yy, yy + h, r["name"]))
                yy += h + 6
        self._bottom = yy + 10

    def draw_hints(self, W):
        cv = self.cv
        y = 208
        self.rr(28, y, 132, y + 30, 15, "#ffffff")
        cv.create_text(80, y + 15, text="← 返回总览", font=self.f_small, fill="#6f4f5d")
        self.hits.append((28, y, 132, y + 30, "__back_overview__"))
        cv.create_text(150, y + 6, text="线路提示合集", anchor="w", font=self.f_card, fill=INK)
        cv.create_text(150, y + 28, text="解锁条件 + 中文攻略流程（整理自《知识导图笔记》）", anchor="w", font=self.f_small, fill=DIM)
        y += 50
        guides = self.data.get("guides", {})
        groups = {}
        for r in self.data["rows"]:
            groups.setdefault(r["route"], []).append(r)
        stats = {k: (sum(x["rd"] for x in v), sum(x["tot"] for x in v)) for k, v in groups.items()}
        order = sorted(groups, key=lambda k: -(stats[k][0] / max(stats[k][1], 1)))
        for k in order:
            g = guides.get(k)
            if not g:
                continue
            gx, gx2 = 28, W - 28
            rx = gx + 118
            rw = gx2 - rx - 24
            top = y
            himg = self.kimg if k == "共通线" else self.imgs.get(k)
            if himg is not None:
                cv.create_image(gx + 16, y + 12, image=himg, anchor="nw")
            col = BAR.get(k, ACC)
            cv.create_oval(rx, y + 22, rx + 12, y + 34, fill=col, outline="")
            cv.create_text(rx + 20, y + 16, text=k, anchor="nw", font=self.f_card, fill=INK)
            it = cv.create_text(rx, y + 44, text="解锁条件：" + (g.get("hint") or ""), anchor="nw", width=rw, font=self.f_body, fill="#8a6a78", justify="left")
            bb = cv.bbox(it) or (0, y + 44, 0, y + 64)
            cy = bb[3] + 8
            steps = g.get("steps") or []
            for ii, st in enumerate(steps):
                it = cv.create_text(rx, cy, text=f"{ii + 1}. {st}", anchor="nw", width=rw, font=self.f_body, fill=INK, justify="left")
                bb = cv.bbox(it) or (0, cy, 0, cy + 20)
                cy = bb[3] + 4
            bottom = max(cy + 4, y + 118 + 8)
            bgid = self.rr(gx, top, gx2, bottom, 16, "#ffffff")
            cv.tag_lower(bgid)
            self.rr(gx + 8, top + 12, gx + 13, bottom - 12, 3, col)
            y = bottom + 12
        y += 6
        cv.create_text(32, y + 4, text="中文攻略链接：steamcommunity.com/sharedfiles/filedetails/?id=3127423271  |  bilibili.com/read/mobile?id=25202521", anchor="w", font=self.f_small, fill="#b09aa4")
        cv.create_text(32, y + 26, text="攻略流程参考：Oya4me 的【知识导图笔记】  https://qfile.qq.com/q/CFzFjiQC9q", anchor="w", font=self.f_small, fill="#b09aa4")
        self._bottom = y + 50

    def kud_confirm(self, lines):
        w = tk.Toplevel(self)
        w.title("库特的小提醒")
        w.configure(bg="white")
        w.resizable(False, False)
        try:
            w.iconbitmap(str(HERE / "app.ico"))
        except Exception:
            pass
        w.transient(self)
        w.grab_set()
        fr = tk.Frame(w, bg="white")
        fr.pack(padx=20, pady=16)
        img = self.imgs.get("库特线")
        if img is not None:
            tk.Label(fr, image=img, bg="white").pack(side="left", padx=(0, 14), anchor="n")
        right = tk.Frame(fr, bg="white")
        right.pack(side="left")
        for i, ln in enumerate(lines):
            tk.Label(right, text=ln, font=(FONT, 11 if i == 0 else 10, "bold" if i == 0 else "normal"),
                     bg="white", fg=INK, justify="left", anchor="w").pack(anchor="w", pady=(0 if i == 0 else 5, 0))
        btns = tk.Frame(w, bg="white")
        btns.pack(fill="x", padx=20, pady=(0, 14))
        res = {"v": False}

        def yes():
            res["v"] = True
            w.destroy()

        tk.Button(btns, text="再想想…", command=w.destroy, bg="#f3e6eb", relief="flat", padx=12, pady=4).pack(side="right")
        tk.Button(btns, text="要看", command=yes, bg=ACC, fg="white", relief="flat", padx=14, pady=4).pack(side="right", padx=(0, 8))
        w.bind("<Escape>", lambda e: w.destroy())
        w.bind("<Return>", lambda e: yes())
        w.update_idletasks()
        w.geometry("+%d+%d" % (self.winfo_rootx() + 180, self.winfo_rooty() + 260))
        w.wait_window(w)
        return res["v"]

    def open_scene(self, nm):
        r = next((x for x in self.data["rows"] if x["name"] == nm), None)
        if r is not None and r["rd"] == 0:
            if not self.kud_confirm(["哇呼……这个场景你还没有读过呢。", "现在看的话，可能会被剧透的哦……", "库特有点担心呢。真的要查看吗？"]):
                return
        self.anchor_scene = nm
        self.peek = None
        self.cv.yview_moveto(0)
        self.redraw()

    def clear_peek(self):
        self.peek = None
        self.peek_job = None
        self.redraw()

    def reveal_anchor(self, info):
        scene, tid, idx, jp, zh = info
        if not self.kud_confirm(["哇呼……这个锚点你还没读过呢。", "读了的话，剧情可能会被剧透的哦？", "那个……真的要看吗？"]):
            return
        if self.peek_job is not None:
            try:
                self.after_cancel(self.peek_job)
            except Exception:
                pass
        self.peek = (scene, tid)
        self.peek_job = self.after(5000, self.clear_peek)
        self.redraw()

    def on_click(self, e):
        x = self.cv.canvasx(e.x); y = self.cv.canvasy(e.y)
        if self.hint_view:
            for x1, y1, x2, y2, k in self.hits:
                if x1 <= x <= x2 and y1 <= y <= y2:
                    if k == "__back_overview__":
                        self.hint_view = False
                        self.redraw()
                    return
            return
        if self.anchor_scene is not None:
            for y1, y2, info in self.anchorthits:
                if y1 <= y <= y2:
                    self.reveal_anchor(info)
                    return
            for x1, y1, x2, y2, k in self.hits:
                if x1 <= x <= x2 and y1 <= y <= y2 and k == "__back__":
                    if self.peek_job is not None:
                        try:
                            self.after_cancel(self.peek_job)
                        except Exception:
                            pass
                    self.peek = None
                    self.peek_job = None
                    self.anchor_scene = None
                    self.redraw()
                    return
            return
        for x1, y1, x2, y2, k in self.hits:
            if x1 <= x <= x2 and y1 <= y <= y2:
                if k == "__hints__":
                    self.hint_view = True
                    self.cv.yview_moveto(0)
                    self.redraw()
                    return
                if k != self.sel:
                    self.sel = k
                    self.cv.yview_moveto(0)
                    self.redraw()
                return
        for y1, y2, nm in self.rowhits:
            if y1 <= y <= y2:
                self.open_scene(nm)
                return

    def draw_anchors(self, W):
        cv = self.cv
        scene = self.anchor_scene
        name = self.titles.get(scene, {}).get("title", scene)
        y = 208
        self.rr(28, y, 150, y + 30, 15, "#ffffff")
        cv.create_text(89, y + 15, text="← 返回场景列表", font=self.f_small, fill="#6f4f5d")
        self.hits.append((28, y, 150, y + 30, "__back__"))
        cv.create_text(166, y + 6, text=name, anchor="w", font=self.f_card, fill=INK)
        sn = self.titles.get(scene, {}).get("snippet", "")
        cv.create_text(166, y + 28, text=((sn + "  ·  ") if sn else "") + scene, anchor="w", font=self.f_small, fill=DIM)
        y += 52
        if scene in self._anchor_cache:
            data = self._anchor_cache[scene]
        else:
            data = collect_anchors(self.data, scene)
            self._anchor_cache[scene] = data
        self.anchorthits = []
        if not data:
            cv.create_text(40, y, text="该场景没有分支锚点（不是选择枝所在的分支点）。", anchor="w", font=self.f_body, fill=DIM)
            y += 30
        else:
            cv.create_text(40, y, text=f"分支锚点 · {len(data)} 条（● 已读 / ○ 未读；点击未读项可确认查看，5 秒后自动恢复未读）", anchor="w", font=self.f_small, fill=DIM)
            y += 26
            for ok, tid, idx, jp, zh in data:
                jp2 = (jp or "").replace("\n", " "); zh2 = (zh or "").replace("\n", " ")
                disp = zh2 or jp2
                peeking = (scene, tid) == self.peek
                masked = (not ok) and not peeking
                if masked:
                    line = f"○ #{tid} → {idx}   [未读] 点击查看（可能剧透）"
                    col = "#aaa"; dot = "#d8cfd4"
                else:
                    line = f"● #{tid} → {idx}   {disp}"
                    if peeking:
                        line += "    （临时查看，5 秒后恢复未读）"
                    col = "#1a7f37"; dot = "#1a7f37"
                cv.create_oval(40, y + 5, 50, y + 15, fill=dot, outline="")
                it = cv.create_text(60, y, text=line, anchor="nw", width=W - 100, font=self.f_body, fill=col, justify="left")
                bb = cv.bbox(it)
                bottom = max(bb[3], y + 20) if bb else y + 20
                if masked:
                    self.anchorthits.append((y, bottom, (scene, tid, idx, jp, zh)))
                y = bottom + 8
        self._bottom = y + 10

    def on_dbl(self, e):
        y = self.cv.canvasy(e.y)
        name = None
        for y1, y2, nm in self.rowhits:
            if y1 <= y <= y2:
                name = nm
                break
        if not name:
            return
        rrow = next((x for x in self.data["rows"] if x["name"] == name), None)
        if rrow is not None and rrow["rd"] == 0 and name not in self.spoiler_ok:
            if not self.kud_confirm(["哇呼……这个场景你还没有读过呢。", "现在看的话，可能会被剧透的哦……", "库特有点担心呢。真的要查看吗？"]):
                return
            self.spoiler_ok.add(name)
            self.redraw()
        data = collect_anchors(self.data, name)
        w = tk.Toplevel(self)
        w.title(f"{name} · 分支锚点")
        w.geometry("680x560")
        w.configure(bg="white")
        txt = tk.Text(w, wrap="word", font=(FONT, 10), bg="white", relief="flat", padx=10, pady=8)
        sb = tk.Scrollbar(w, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); txt.pack(fill="both", expand=True)
        if not data:
            tinfo = self.titles.get(name, {})
            txt.insert("end", f"{tinfo.get('title', name)}（{name}）\n\n该场景没有分支锚点（不是选择枝所在的分支点）。\n")
            sn = tinfo.get("snippet") or ""
            if sn:
                txt.insert("end", f"开头：{sn}\n")
        masked = {}
        for ok, tid, idx, jp, zh in data:
            jp = (jp or "").replace("\n", " ")
            zh = (zh or "").replace("\n", " ")
            disp = zh or jp
            ln = int(txt.index("end-1c").split(".")[0])
            if ok:
                txt.insert("end", f"● #{tid} → {idx}  {disp}\n")
            else:
                txt.insert("end", f"○ #{tid} → {idx}  [未读] 点击查看（可能剧透）\n")
                masked[ln] = (tid, idx, jp, zh)
            txt.tag_add("r" if ok else "u", f"{ln}.0", f"{ln}.end")
        txt.tag_configure("r", foreground="#1a7f37")
        txt.tag_configure("u", foreground="#aaa")

        def on_anchor_click(event):
            ln = int(txt.index(f"@{event.x},{event.y}").split(".")[0])
            if ln not in masked:
                return "break"
            tid, idx, jp, zh = masked[ln]
            if not self.kud_confirm(["哇呼……这个锚点你还没读过呢。", "读了的话，剧情可能会被剧透的哦？", "那个……真的要看吗？"]):
                return "break"
            masked.pop(ln)
            txt.config(state="normal")
            txt.delete(f"{ln}.0", f"{ln}.end")
            txt.insert(f"{ln}.0", f"● #{tid} → {idx}  {zh or jp}")
            txt.tag_remove("u", f"{ln}.0", f"{ln}.end")
            txt.tag_add("r", f"{ln}.0", f"{ln}.end")
            txt.config(state="disabled")
            return "break"

        txt.bind("<Button-1>", on_anchor_click)
        txt.config(state="disabled")


def collect_anchors(data, scene):
    try:
        import csv
        kid = LP.parse_kidoku(Path(data["save"]).read_bytes())
        bits = kid.get(scene, b"")
        from lbee import pak as P, seen
        pk = P.Pak.open(data["script"])
        te = seen.Script.parse(scene, pk.read(pk.find(scene))).text_entries()
        out = []
        for r in csv.DictReader(open(HERE / "align_branches_final.tsv", encoding="utf-8"), delimiter="\t"):
            if r["how"] in ("unresolved", "dynamic"):
                continue
            ts = r.get("target_script") or r["script"]
            if ts != scene:
                continue
            i = int(r["lbee_idx"]); ok = LP.bit(bits, i)
            jp = (te[i].get("jp") or "")[:70] if 0 <= i < len(te) else ""
            zh = (te[i].get("en") or "")[:70] if 0 <= i < len(te) else ""
            out.append((ok, r["textid"], i, jp, zh))
        return out
    except Exception:
        return []


def main():
    d = collect()
    if not d:
        r = tk.Tk(); r.withdraw()
        from tkinter import messagebox
        messagebox.showerror("LBEE 进度查看器", "找不到 Steam 或存档 (data000.dat)。")
        return 1
    App(d).mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
