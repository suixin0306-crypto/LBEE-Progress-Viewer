"""LBEE 进度查看器启动器：自动找 Steam → 游戏 → 存档 → 生成 HTML 并打开。

用法:  python lbee_launcher.py         自动检测并打开报告
       python lbee_launcher.py --list  只打印检测结果
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

if getattr(sys, 'frozen', False):
    HERE = Path(sys._MEIPASS)
else:
    HERE = Path(__file__).resolve().parent
GAME_DIR = "Little Busters! English Edition"


def reg_steam() -> str | None:
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        v, _ = winreg.QueryValueEx(k, "SteamPath")
        return v
    except Exception:
        return None


def steam_libraries(steam: Path):
    libs = [steam]
    vdf = steam / "steamapps" / "libraryfolders.vdf"
    if vdf.is_file():
        import re
        t = vdf.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'"path"\s+"([^"]+)"', t):
            p = Path(m.group(1).replace("\\\\", "\\"))
            if p.is_dir() and p not in libs:
                libs.append(p)
    return libs


def detect():
    steam = reg_steam()
    if not steam or not Path(steam).is_dir():
        for c in (r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"):
            if Path(c).is_dir():
                steam = c
                break
    if not steam:
        return None
    steam = Path(steam)
    script = None
    for lib in steam_libraries(steam):
        cand = lib / "steamapps" / "common" / GAME_DIR / "files" / "SCRIPT.PAK"
        if cand.is_file():
            script = cand
            break
    saves = []
    ud = steam / "userdata"
    if ud.is_dir():
        for d in ud.iterdir():
            p = d / "635940" / "remote" / "data000.dat"
            if p.is_file():
                saves.append(p)
    saves.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return {"steam": steam, "script": script, "saves": saves}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    info = detect()
    if not info:
        print("找不到 Steam。请用 LBEE进度查看器.html 手动拖入 data000.dat。")
        return 1
    print("Steam     :", info["steam"])
    print("SCRIPT.PAK:", info["script"] or "(未找到游戏)")
    print("存档账号  :", [str(s.parent.parent.name) for s in info["saves"]] or "(无)")
    if info["saves"]:
        s = info["saves"][0]
        print("默认存档  :", s, " 修改时间", __import__("datetime").datetime.fromtimestamp(s.stat().st_mtime))
    if args.list or not info["script"] or not info["saves"]:
        return 0 if args.list else 1

    save, script = info["saves"][0], info["script"]
    os.environ["LBEE_SAVE"] = str(save); os.environ["LBEE_SCRIPT"] = str(script)
    import gen_html
    gen_html.main()
    out = HERE / "report.html"
    print("wrote", out)
    webbrowser.open(out.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
