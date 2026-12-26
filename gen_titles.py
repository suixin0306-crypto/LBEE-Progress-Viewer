"""Build scene_titles.json: human-readable titles for LBEE scenes.

Title priority: branches.txt section name (92 scenes) -> first meaningful Chinese line -> "场景 XXXX".
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "lbee-hcg"))
from lbee import pak as P, seen

SCRIPT = r"D:\SteamLibrary\steamapps\common\Little Busters! English Edition\files\SCRIPT.PAK"
BRANCHES = r"D:\LBEX全剧情分支V1.0\branches.txt"


def branch_titles():
    d = open(BRANCHES, "rb").read().decode("gbk", "ignore").splitlines()
    out = {}
    for l in d:
        m = re.match(r"^\[seen(\d+)-(.+?)\]", l)
        if not m:
            continue
        n = int(m.group(1)); h = m.group(2).strip()
        h = h.replace("RF线-", "RF线").replace("RF线", "RF线 ", 1).strip() if "RF线" in h else h
        if h.startswith("RF线 ") and not h[4:5].isdigit() and h[4:5] != "（":
            h = "RF线·" + h[4:].strip()
        out["SEEN%04d" % n] = h
    return out


def clean(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^`?[^@「」]{0,12}@", "", s)
    s = s.strip("「」『』 \"'　")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def is_meaningful(s: str) -> bool:
    cjk = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
    return len(s) >= 6 and cjk >= 3


def main():
    bt = branch_titles()
    pk = P.Pak.open(SCRIPT)
    titles = {}
    for e in pk.entries:
        if not (e.name or "").startswith("SEEN"):
            continue
        try:
            te = seen.Script.parse(e.name, pk.read(e)).text_entries()
        except Exception:
            continue
        snippet = ""
        for t in te:
            s = clean(t.get("en") or "")
            if is_meaningful(s):
                snippet = s
                break
        if len(snippet) > 24:
            snippet = snippet[:24] + "…"
        if e.name in bt:
            titles[e.name] = {"title": bt[e.name], "snippet": snippet}
        elif snippet:
            titles[e.name] = {"title": snippet, "snippet": ""}
        else:
            titles[e.name] = {"title": "场景 " + e.name[4:], "snippet": ""}
    (HERE / "scene_titles.json").write_text(json.dumps(titles, ensure_ascii=False, indent=0), encoding="utf-8")
    print("scenes", len(titles))
    for k in list(titles)[:8]:
        print(k, titles[k])
    print("fallback 场景:", sum(1 for v in titles.values() if v["title"].startswith("场景 ")))


if __name__ == "__main__":
    main()
