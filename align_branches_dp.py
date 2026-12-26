"""DP monotonic alignment of branches textid anchors to LBEE texts (fixes duplicate-line ambiguity).

For each scene: anchors A (sorted textid) vs LBEE texts B (jp, normalised).
LCS-style DP: score 1 per exact-normalised match, small tie-break favouring j near textid.
Leftover anchors: fuzzy difflib inside the still-free gap between neighbours.
Outputs align_branches_dp.tsv and lowscore_diff.tsv.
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
OUTDIR = ROOT / "lbee-progress"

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
            sec = int(m.group(1)); rec.setdefault(sec, {}); continue
        if sec and "[@" in l:
            mm = re.search(r"\[@(\d+)\]\s*\"(.*?)\"", l)
            if mm:
                rec[sec].setdefault(int(mm.group(1)), mm.group(2))
    return rec


def main():
    rec = parse_branches(BRANCHES)
    pk = pakmod.Pak.open(SCRIPT)
    out = []
    low = []
    stats = dict(exact_dp=0, fuzzy=0, unresolved=0)

    for sec, rr in rec.items():
        name = "SEEN%04d" % sec
        te = seen.Script.parse(name, pk.read(pk.find(name))).text_entries()
        A = sorted((tid, norm(txt)) for tid, txt in rr.items())
        B = [norm(t.get("jp") or "") for t in te]
        n, m = len(A), len(B)
        # DP score: match -> +1000 + proximity bonus; skip -> 0
        dp = [[0] * (m + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            ai = A[i - 1][1]
            row, prev = dp[i], dp[i - 1]
            for j in range(1, m + 1):
                v = row[j - 1] if row[j - 1] > prev[j] else prev[j]
                if ai and ai == B[j - 1]:
                    s = prev[j - 1] + 1000 - abs(j - A[i - 1][0]) // 50
                    if s > v:
                        v = s
                row[j] = v
        # backtrace
        i, j = n, m
        pairs = {}
        while i > 0 and j > 0:
            if A[i - 1][1] and A[i - 1][1] == B[j - 1] and dp[i][j] == dp[i - 1][j - 1] + 1000 - abs(j - A[i - 1][0]) // 50:
                pairs[i - 1] = (j - 1, "exact_dp", 1.0); i -= 1; j -= 1
            elif dp[i][j] == dp[i - 1][j]:
                i -= 1
            else:
                j -= 1
        # leftovers -> fuzzy in free gap
        assigned = sorted(v[0] for v in pairs.values())
        for k in range(n):
            if k in pairs:
                stats["exact_dp"] += 1; continue
            tid, q = A[k]
            lo = max([p[0] + 1 for p in pairs.values() if p[0] < tid + 999999 and p[0] >= 0] or [0])
            # simpler: search whole B but avoid indices already used
            best, sc = None, 0.0
            for jj, s in enumerate(B):
                if not s or jj in assigned:
                    continue
                r = difflib.SequenceMatcher(None, q, s).ratio()
                if r > sc:
                    best, sc = jj, r
            if best is not None and sc >= 0.60:
                pairs[k] = (best, "fuzzy", round(sc, 3)); stats["fuzzy"] += 1
            else:
                stats["unresolved"] += 1
                low.append((name, tid, rr[tid], best, round(sc, 3), (te[best].get("jp") or "") if best is not None else ""))
                pairs[k] = (-1, "none", round(sc, 3))
        for k in range(n):
            idx, how, sc = pairs[k]
            out.append((sec, name, A[k][0], idx, how, sc))

    with open(OUTDIR / "align_branches_dp.tsv", "w", encoding="utf-8") as f:
        f.write("scene\tscript\ttextid\tlbee_idx\thow\tscore\n")
        for r in out: f.write("\t".join(map(str, r)) + "\n")
    with open(OUTDIR / "lowscore_diff.tsv", "w", encoding="utf-8") as f:
        f.write("script\ttextid\tex_text\tbest_idx\tscore\tbest_lbee_jp\n")
        for r in low: f.write("\t".join(str(x) for x in r) + "\n")
    print(stats, "rows", len(out), "low", len(low))


if __name__ == "__main__":
    main()
