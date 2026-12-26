"""LBEE progress viewer — CLI prototype (scheme A).

Data sources
  * data000.dat  : kidoku (read-text) bitmap per scene
  * SCRIPT.PAK   : text_entries() gives the text list used as index space
  * align_branches_final.tsv : branches.txt [@textid] -> LBEE text index
Usage
  python lbee_progress.py                 # overall + per scene
  python lbee_progress.py --top 15
  python lbee_progress.py --scene SEEN0513
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lbee-hcg"))
from lbee import pak as pakmod
from lbee import seen

HERE = Path(__file__).resolve().parent
DEFAULT_SAVE = Path(r"D:\Steam\userdata\1444837045\635940\remote\data000.dat")
DEFAULT_SCRIPT = Path(r"D:\SteamLibrary\steamapps\common\Little Busters! English Edition\files\SCRIPT.PAK")
import os as _os
if _os.environ.get("LBEE_SAVE"): DEFAULT_SAVE = Path(_os.environ["LBEE_SAVE"])
if _os.environ.get("LBEE_SCRIPT"): DEFAULT_SCRIPT = Path(_os.environ["LBEE_SCRIPT"])

KNOWN = {
    "5B22D9A65356037FCB1C46E4674C40E77E241974FCA65B743DCBD0B3BAA34ACE": "patched v1.7.7",
    "96EAC18C730013299994CB88B35A3F6AD36633670A72AC2A4BDA8A99F81D7CFF": "patched v1.7.6",
    "CA361B814FA400871E9298CA240EA65175539DA9840EEC688503338FB002BAFE": "patched v1.7.4",
    "4701741AF149A895A0BEF023A8C4550B1DB6BD0BBEB36AAFDE4F21A920A6284B": "official-zh-baseline",
}


def parse_kidoku(data: bytes):
    pos, rows = 0, {}
    while True:
        i = data.find(b"SEEN", pos)
        if i < 0:
            break
        name = data[i:i + 8].decode("ascii", "ignore").rstrip("\x00")
        ln = struct.unpack_from("<I", data, i + 9)[0]
        rows[name] = data[i + 13:i + 13 + ln]
        pos = i + 13 + ln
    return rows


def bit(bits: bytes, idx: int) -> bool:
    if idx < 0 or idx * 1 >= len(bits) * 8:
        return False
    return bool((bits[idx >> 3] >> (idx & 7)) & 1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", type=Path, default=DEFAULT_SAVE)
    ap.add_argument("--script", type=Path, default=DEFAULT_SCRIPT)
    ap.add_argument("--align", type=Path, default=HERE / "align_branches_final.tsv")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--scene")
    args = ap.parse_args()

    h = hashlib.sha256(args.script.read_bytes()).hexdigest().upper()
    print("mode:", KNOWN.get(h, "unknown"), "|", h[:16])

    pk = pakmod.Pak.open(args.script)
    kid = parse_kidoku(args.save.read_bytes())

    anchors = {}
    if args.align.exists():
        for r in csv.DictReader(open(args.align, encoding="utf-8"), delimiter="\t"):
            if r["how"] in ("unresolved", "dynamic"):
                continue
            try:
                anchors.setdefault(r.get("target_script") or r["script"], []).append((int(r["textid"]), int(r["lbee_idx"])))
            except ValueError:
                pass

    import json as _json
    mpf = HERE / "map_patched.json"
    map_p = _json.loads(mpf.read_text(encoding="utf-8")) if mpf.exists() else {}
    rows = []
    for name, bits in kid.items():
        try:
            te = seen.Script.parse(name, pk.read(pk.find(name))).text_entries()
        except Exception:
            continue
        n = len(te)
        cap = len(bits) * 8
        if cap < n:                      # patched scene: bitmap uses baseline text ordinals
            mm = map_p.get(name, {})
            read = 0
            for bstr, pi in mm.items():
                bi = int(bstr)
                if bi < cap and (bits[bi >> 3] >> (bi & 7)) & 1:
                    read += 1
            rows.append((name, read, n, cap, 100.0 * read / max(n, 1)))
        else:
            read = sum(1 for i in range(n) if bit(bits, i))
            rows.append((name, read, n, cap, 100.0 * read / max(n, 1)))

    print(f"{'scene':10s} {'read':>6s} {'texts':>6s} {'%':>7s}  anchors(read/total)")
    rows.sort(key=lambda r: (r[4] is not None, -(r[4] or 0)))
    for name, read, n, cap, pct in rows[: args.top]:
        a = anchors.get(name, [])
        aok = sum(1 for _, i in a if i < n and bit(kid[name], i))
        print(f"{name:10s} {read:6d} {n:6d} {('%6.1f%%' % pct) if pct is not None else '  (old bitmap)':>7s}  {aok}/{len(a)}")

    tot_read = sum(r[1] for r in rows if r[4] is not None)
    tot_n = sum(r[2] for r in rows if r[4] is not None)
    print(f"\nread {tot_read}/{tot_n} = {100.0*tot_read/max(tot_n,1):.1f}%")
    if args.scene:
        for tid, i in anchors.get(args.scene, []):
            print(" ", tid, "->", i, "READ" if bit(kid[args.scene], i) else "unread")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
