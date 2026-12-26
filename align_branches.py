"""Align branches.txt [@textid] anchors to LBEE text entries (patched SCRIPT.PAK).

Pass 1: exact after normalisation (punctuation/speaker markers removed).
Pass 2: fuzzy via difflib for leftovers, threshold + monotonic check.

Usage: python align_branches.py [--script <SCRIPT.PAK>] [--branches <branches.txt>] [--out align.tsv]
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lbee-hcg"))
from lbee import pak as pakmod, seen

BRANCHES = r"D:\LBEX全剧情分支V1.0\branches.txt"
SCRIPT = r"D:\SteamLibrary\steamapps\common\Little Busters! English Edition\files\SCRIPT.PAK"
OUT = ROOT / "lbee-progress" / "align_branches.tsv"

PUNCT = re.compile(r"[\s「」『』（）()【】…・,.!?！？　`@]")


def norm(s: str) -> str:
    return PUNCT.sub("", s)


def parse_branches(path):
    d = open(path, "rb").read().decode("gbk", "ignore").splitlines()
    sec = None
    rec = {}
    for l in d:
        m = re.match(r"\[seen(\d+)[-\]]", l)
        if m:
            sec = int(m.group(1))
            rec.setdefault(sec, {})
            continue
        if sec and "[@" in l:
            mm = re.search(r"\[@(\d+)\]\s*\"(.*?)\"", l)
            if mm:
                rec[sec].setdefault(int(mm.group(1)), mm.group(2))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default=SCRIPT)
    ap.add_argument("--branches", default=BRANCHES)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    rec = parse_branches(args.branches)
    pk = pakmod.Pak.open(args.script)
    rows = []
    stats = dict(total=0, exact_unique=0, exact_ambig=0, fuzzy_hi=0, fuzzy_mid=0, low=0, scene_missing=0)

    for sec, rr in rec.items():
        name = "SEEN%04d" % sec
        try:
            te = seen.Script.parse(name, pk.read(pk.find(name))).text_entries()
        except Exception:
            stats["scene_missing"] += len(rr)
            continue
        jp = [norm(t.get("jp") or "") for t in te]
        pos = {}
        for i, s in enumerate(jp):
            pos.setdefault(s, []).append(i)

        last = -1
        for tid in sorted(rr):
            q = norm(rr[tid])
            stats["total"] += 1
            cand = pos.get(q)
            if cand:
                if len(cand) == 1:
                    idx, how, sc = cand[0], "exact", 1.0
                    stats["exact_unique"] += 1
                else:
                    # ambiguous duplicates: pick the one closest after last anchor
                    idx = min(cand, key=lambda i: (i < last, abs(i - tid)))
                    how, sc = "exact_dup", 1.0
                    stats["exact_ambig"] += 1
            else:
                best, sc = None, 0.0
                for i, s in enumerate(jp):
                    if not s:
                        continue
                    r = difflib.SequenceMatcher(None, q, s).ratio()
                    if r > sc:
                        best, sc = i, r
                idx = best
                how = "fuzzy"
                if sc >= 0.90:
                    stats["fuzzy_hi"] += 1
                elif sc >= 0.75:
                    stats["fuzzy_mid"] += 1
                else:
                    stats["low"] += 1
            rows.append((sec, name, tid, idx, how, round(sc, 3)))
            if idx is not None and idx > last:
                last = idx

    with open(args.out, "w", encoding="utf-8") as f:
        f.write("scene\tscript\ttextid\tlbee_idx\thow\tscore\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")

    print(stats)
    print("wrote", args.out, len(rows), "rows")


if __name__ == "__main__":
    main()
