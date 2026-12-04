"""Inspect or apply the 20-player Anchorage Kuznechiki calibrated roster, X-Factors, portraits & 27 eGlu lineups."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import sys

MOD_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.dirname(MOD_DIR)
DEFAULT_ROOT = os.path.dirname(TOOLS_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import headshot_manager as hm
import savedata_sync as ss

SNAP_PATH = os.path.join(MOD_DIR, "assets", "roster", "kuznechiki_db_snapshot.json")
PORTRAITS_DIR = os.path.join(MOD_DIR, "assets", "roster", "portraits_512")


def apply_all(game_dir: str, dry_run: bool = False) -> None:
    snap = json.load(open(SNAP_PATH, "r", encoding="utf-8"))
    raw_edits = snap["players_custom_edits"]
    eglu_rows = snap["team22_eglu_rows"]
    edits_by_pid = {int(k): v for k, v in raw_edits.items()}

    print(f"Loaded Kuznechiki snapshot: {len(edits_by_pid)} players, {len(eglu_rows)} eGlu rows")
    if dry_run:
        for pid, d in sorted(edits_by_pid.items()):
            print(f"  pid={pid:5d} {d.get('fname','')} {d.get('lname','')} | #{d.get('live_jersey')} head={d.get('headid')}")
        return

    # 1. Record ubpc_custom_edits.json & sync to all saves + Chunk 185 via existing headshot_manager/savedata_sync APIs!
    edits_meta_dst = os.path.join(game_dir, "user", "mods_backup", "ubpc_custom_edits.json")
    os.makedirs(os.path.dirname(edits_meta_dst), exist_ok=True)
    with open(edits_meta_dst, "w", encoding="utf-8") as f:
        json.dump(raw_edits, f, indent=2, ensure_ascii=False)
    print(f"[OK] Saved {edits_meta_dst}")

    res_saves = ss.sync_edits_to_all_saves(edits_by_pid, root_dir=game_dir)
    print(f"[OK] Synced ubPc/dSvy/mHuy edits to {len(res_saves)} save files")

    # 2. Patch Chunk 185 ubPc/dSvy/mHuy directly
    toc_p = os.path.join(game_dir, r"game-UPDATE\Patch\Gen4b\globals.toc")
    if not os.path.exists(toc_p):
        toc_p = os.path.join(game_dir, r"game\Data\Gen4b\globals.toc")
    is_patch, cas_idx, off, sz = hm.resolve_chunk185_location(toc_p)
    cas_p = hm.resolve_cas_path(is_patch, cas_idx, root_dir=game_dir)
    chunk_b = bytearray(hm.decompress_chunk185(cas_p, off, sz))
    upd_c = ss.apply_ubpc_edits_to_t3db_buffer(chunk_b, edits_by_pid)
    bak_c = os.path.join(game_dir, r"user\mods_backup\kuznechiki_mod\db\chunk185.before_roster.bin")
    os.makedirs(os.path.dirname(bak_c), exist_ok=True)
    hm._pack_and_write_chunk185(chunk_b, cas_p, cas_idx, off, sz, toc_p, bak_c)
    print(f"[OK] Applied {upd_c} player edits to active Chunk 185 ({cas_p}@{off})")

    # 3. Also patch Team 22 eGlu lineup rows in RosterCustom0 if present
    rc_dir = os.path.join(game_dir, r"user\home\1000\savedata\CUSA37934\RosterCustom0")
    rc_data = os.path.join(rc_dir, "DATA")
    rc_idx = os.path.join(rc_dir, "INDEX")
    if os.path.exists(rc_data) and os.path.exists(rc_idx):
        raw = open(rc_data, "rb").read()
        entries = ss._parse_saveload_index(rc_idx)
        if entries:
            secs = [ss._assemble_saveload_entry(raw, e) for e in entries]
            ti = next(i for i, s in enumerate(secs) if b"\x04\x22\x4d\x18" in s and ss._decompress_lz4_section(s))
            _, decomp = ss._decompress_lz4_section(secs[ti])
            buf = bytearray(decomp)
            db_off = buf.find(b"DB\x00\x08")
            n_t = struct.unpack_from("<I", buf, db_off + 16)[0]
            d_end = db_off + 24 + n_t * 8
            tl = sorted((d_end + struct.unpack_from("<I", buf, db_off + 24 + i * 8 + 4)[0],
                         bytes(buf[db_off + 24 + i * 8 : db_off + 28 + i * 8]).decode("latin-1"))
                        for i in range(n_t))
            ei = next(k for k, (_, tn) in enumerate(tl) if tn == "eGlu")
            toff, tend = tl[ei][0], tl[ei + 1][0]
            hdr = struct.unpack_from("<10I", buf, toff)
            rsz, cre, nf = hdr[2], (hdr[5] >> 16) & 0xFFFF, hdr[7]
            dbase = toff + 40
            rbase = dbase + nf * 16
            fmap = {buf[dbase + i * 16 + 8 : dbase + i * 16 + 12].decode("latin-1"): struct.unpack_from("<I", buf, dbase + i * 16 + 4)[0] for i in range(nf)}
            fdepths = {buf[dbase + i * 16 + 8 : dbase + i * 16 + 12].decode("latin-1"): struct.unpack_from("<I", buf, dbase + i * 16 + 12)[0] for i in range(nf)}
            # Update Team 22 rows by matching sorted index!
            t22_idx = []
            for ri in range(cre):
                p = rbase + ri * rsz
                v = int.from_bytes(buf[p : p + rsz], "little")
                if ((v >> fmap["dXSB"]) & ((1 << fdepths["dXSB"]) - 1)) == 22:
                    t22_idx.append(ri)
            if len(t22_idx) == len(eglu_rows):
                for ri, row_d in zip(t22_idx, eglu_rows):
                    p = rbase + ri * rsz
                    v = int.from_bytes(buf[p : p + rsz], "little")
                    for fn, fval in row_d.items():
                        if fn in fmap:
                            bo, bd = fmap[fn], fdepths[fn]
                            m = (1 << bd) - 1
                            v = (v & ~(m << bo)) | ((int(fval) & m) << bo)
                    buf[p : p + rsz] = v.to_bytes(rsz, "little")
                crc = ss._t3db_mpeg2_crc32(bytes(buf[toff + 40 : tend]))
                struct.pack_into("<I", buf, tend, crc)
                secs[ti] = ss._compress_t3db_section(secs[ti], buf)
                po = sorted([i for i in range(len(entries)) if i != ti], key=lambda i: entries[i]["chunks"][0][0]) + [ti]
                out_d = bytearray(); spans = {}
                for i in po:
                    s0 = len(out_d); out_d.extend(secs[i]); e0 = len(out_d)
                    spans[i] = (s0, e0, len(secs[i]))
                out_i = bytearray()
                for i, ent in enumerate(entries):
                    s0, e0, tot = spans[i]
                    out_i.extend(ent["raw_name"])
                    out_i.extend(struct.pack("<QQQQQQ", 1, tot, s0, e0, 0, 0))
                open(rc_data, "wb").write(bytes(out_d))
                open(rc_idx, "wb").write(bytes(out_i))
                print(f"[OK] Updated {len(t22_idx)} Team 22 eGlu rows in RosterCustom0 (CRC=0x{crc:08x})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply Anchorage Kuznechiki 20-player calibrated roster & eGlu lineups.")
    parser.add_argument("--game-dir", default=DEFAULT_ROOT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    apply_all(os.path.abspath(args.game_dir), dry_run=args.dry_run)


if __name__ == "__main__":
    main()
