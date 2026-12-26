"""Fix the two TODOs of the LBEE progress viewer.

1) target_script: global_exact/global_fuzzy anchors live in another LBEE script
   (SEEN3000 -> SEEN3001). Recompute and store target_script.

2) 10 patched scenes: data000.dat kidoku bitmap is in the pre-patch (official zh
   baseline, SCRIPT.PAK 4701741A) text ordinal space. Build baseline_idx -> patched_idx
   map by text content (exact-normalised lookup + LIS to enforce monotonic order) and
   write map_patched.json for the viewer.
"""
from __future__ import annotations

import csv
import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lbee-hcg"))
from lbee import pak as P, seen

HERE = Path(__file__).resolve().parent
BASE = HERE / "align_branches_final.tsv"
LOW = HERE / "lowscore_diff.tsv"
PATCHED = r"D:\SteamLibrary\steamapps\common\Little Busters! English Edition\files\SCRIPT.PAK"
BASELINE = r"D:\LBbuding\steam原来的\SCRIPT.PAK"

PUNCT = re.compile(r"[\s「」『』（）()【】…・,.!?！？　`@]")


def norm(s):
    return PUNCT.sub("", s)


def lis_map(pairs):
    """pairs: [(i,j)] with i ascending -> keep long increasing subsequence on j."""
    import bisect
    tails = []  # (value, idx)
    prev = [-1] * len(pairs)
    for k, (_, j) in enumerate(pairs):
        v = j
        p = bisect.bisect_left([t[0] for t in tails], v)
        if p == len(tails):
            tails.append((v, k))
        else:
            tails[p] = (v, k)
        prev[k] = tails[p - 1][1] if p else -1
    out = []
    k = tails[-1][1]
    while k >= 0:
        out.append(pairs[k]); k = prev[k]
    return out[::-1]


def main():
    rows = list(csv.DictReader(open(BASE, encoding="utf-8"), delimiter="\t"))
    low = {(x["script"], x["textid"]): x for x in csv.DictReader(open(LOW, encoding="utf-8"), delimiter="\t")}
    pk = P.Pak.open(PATCHED)
    texts = {}
    idx = {}
    for e in pk.entries:
        if not (e.name or "").startswith("SEEN"):
            continue
        try:
            texts[e.name] = [norm(t.get("jp") or "") for t in seen.Script.parse(e.name, pk.read(e)).text_entries()]
        except Exception:
            continue
    for nm, ts in texts.items():
        for i, s in enumerate(ts):
            if s:
                idx.setdefault(s, []).append((nm, i))

    fixed = 0
    for r in rows:
        if r["how"] in ("global_exact", "global_fuzzy"):
            ex = norm(low[(r["script"], r["textid"])]["ex_text"])
            if r["how"] == "global_exact":
                h = idx.get(ex)
                if h:
                    r["target_script"] = h[0][0]; fixed += 1
            else:
                best = (0.0, None)
                for nm, ts in texts.items():
                    for i, s in enumerate(ts):
                        if not s or abs(len(s) - len(ex)) > max(8, len(ex) // 2):
                            continue
                        sm = difflib.SequenceMatcher(None, ex, s)
                        if sm.quick_ratio() < 0.55:
                            continue
                        r2 = sm.ratio()
                        if r2 > best[0]:
                            best = (r2, (nm, i))
                if best[1]:
                    r["target_script"] = best[1][0]; fixed += 1
        if not r.get("target_script"):
            r["target_script"] = r["script"]

    fn = list(rows[0].keys())
    with open(BASE, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fn, delimiter="\t"); w.writeheader(); w.writerows(rows)
    print("target_script filled for global rows:", fixed)

    # ---- baseline -> patched text ordinal maps for the 10 old-bitmap scenes ----
    bpk = P.Pak.open(BASELINE)
    kid = None
    import struct
    raw = open(r"D:\Steam\userdata\1444837045\635940\remote\data000.dat", "rb").read()
    kidlen = {}
    pos = 0
    while True:
        i = raw.find(b"SEEN", pos)
        if i < 0: break
        nm = raw[i:i + 8].decode("ascii", "ignore").rstrip("\x00")
        ln = struct.unpack_from("<I", raw, i + 9)[0]
        kidlen[nm] = ln; pos = i + 13 + ln

    mapping = {}
    for nm, bits_len in kidlen.items():
        if nm not in texts: continue
        if bits_len * 8 >= len(texts[nm]): continue  # matches already
        try: base_te = seen.Script.parse(nm, bpk.read(bpk.find(nm))).text_entries()
        except Exception: continue
        base = [norm(t.get("jp") or "") for t in base_te]
        pat = texts[nm]
        posmap = {}
        for i, s in enumerate(pat):
            posmap.setdefault(s, []).append(i)
        pairs = []
        for bi, s in enumerate(base):
            if s in posmap:
                # choose first unused candidate
                pairs.append((bi, posmap[s][0]))
        # enforce monotonic via LIS
        keep = lis_map(pairs)
        mapping[nm] = {str(a): b for a, b in keep}
        print(nm, "base", len(base), "patched", len(pat), "pairs", len(pairs), "monotonic", len(keep))

    json.dump(mapping, open(HERE / "map_patched.json", "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
