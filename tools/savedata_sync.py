import glob
import json
import os
import re
import shutil
import struct
import xml.etree.ElementTree as ET

import lz4.frame

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDITS_META_PATH = os.path.join(ROOT_DIR, "user", "mods_backup", "ubpc_custom_edits.json")
SAVES_BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "savedata_backups")

DEFAULT_TABLE_RLOW: dict[str, dict[str, int]] = {
    "ubPc": {
        "tHoo": -1, "xVYH": -1, "AEHM": -1, "QOur": -1, "ZbNy": -1, "gZCm": -1,
        "OeNu": -1, "RAXG": -1, "Uyza": -1, "dbBW": -1, "eYRz": -1, "AQdN": -1,
        "GowQ": -1, "SZeY": -1, "dXei": -1, "gkKW": -1, "nLzZ": -1, "rhhC": -1,
        "vgWu": -1, "yhnf": -256, "BXgY": -1, "dXSB": -1, "fwFd": -1, "oENT": -1,
        "DECd": -1, "JOpO": -1, "TBmW": -1,
    },
    "dSvy": {
        "vuvk": -1, "wZsE": -1, "yNtf": -1, "Bddj": -1, "BJvn": -1, "CINa": -1,
        "dXrY": -1, "dDdU": -1, "eetx": -1, "eKLh": -1, "mBef": -1, "AkYV": -1,
        "AQqR": -1, "DBkc": -1, "JeAq": -1, "qEsn": -1, "tzoh": -16, "Iugq": -1,
        "LnUP": -1, "LTmf": -1, "QoMA": -1, "Sdwo": -1,
    },
    "mHuy": {
        "auWp": -1, "vRxQ": -1, "wZsE": -1, "mBef": -1, "tzoh": -16, "QoMA": -1,
    },
}


def _t3db_mpeg2_crc32(data: bytes) -> int:
    """Compute EA T3DB table CRC32 (IEEE normal 0x04C11DB7, init=0xFFFFFFFF, xorout=0)."""
    tbl = getattr(_t3db_mpeg2_crc32, "_tbl", None)
    if tbl is None:
        tbl = []
        for i in range(256):
            c = i << 24
            for _ in range(8):
                c = ((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if (c & 0x80000000) else ((c << 1) & 0xFFFFFFFF)
            tbl.append(c)
        _t3db_mpeg2_crc32._tbl = tbl
    c = 0xFFFFFFFF
    for b in data:
        c = ((c << 8) ^ tbl[((c >> 24) ^ b) & 0xFF]) & 0xFFFFFFFF
    return c


def load_ubpc_edits() -> dict[str, dict]:
    if os.path.exists(EDITS_META_PATH):
        try:
            with open(EDITS_META_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_ubpc_edits(edits: dict[str, dict]) -> None:
    os.makedirs(os.path.dirname(EDITS_META_PATH), exist_ok=True)
    with open(EDITS_META_PATH, "w", encoding="utf-8") as f:
        json.dump(edits, f, indent=2, ensure_ascii=False)


def record_ubpc_edit(
    pid: int,
    fname: str | None = None,
    lname: str | None = None,
    headid: int | None = None,
    headtexture: int | None = None,
    appearance: dict[str, int] | None = None,
    bio: dict[str, int] | None = None,
    skater_stats: dict[str, int] | None = None,
    goalie_stats: dict[str, int] | None = None,
    game_ids: list[int] | None = None,
) -> dict[str, dict]:
    edits = load_ubpc_edits()
    entry = edits.setdefault(str(pid), {})
    if fname is not None:
        entry["fname"] = fname
    if lname is not None:
        entry["lname"] = lname
    if headid is not None:
        entry["headid"] = int(headid)
    if headtexture is not None:
        entry["headtexture"] = int(headtexture)
    if appearance:
        entry.setdefault("appearance", {}).update({k: int(v) for k, v in appearance.items()})
    if bio:
        entry.setdefault("bio", {}).update({k: int(v) for k, v in bio.items()})
    if skater_stats:
        entry.setdefault("skater_stats", {}).update({k: int(v) for k, v in skater_stats.items()})
    if goalie_stats:
        entry.setdefault("goalie_stats", {}).update({k: int(v) for k, v in goalie_stats.items()})
    if game_ids:
        entry["game_ids"] = sorted({int(x) for x in game_ids})
    save_ubpc_edits(edits)
    return edits


def remove_stats_edit(pid: int) -> dict[str, dict]:
    """Remove saved bio/skater_stats/goalie_stats edits for pid while keeping name/appearance if present."""
    edits = load_ubpc_edits()
    key = str(pid)
    if key in edits:
        for k in ("bio", "skater_stats", "goalie_stats"):
            edits[key].pop(k, None)
        if not any(k in edits[key] for k in ("fname", "lname", "headid", "headtexture", "appearance")):
            edits.pop(key, None)
        save_ubpc_edits(edits)
    return edits


def _parse_save_display_name(header_bytes: bytes, fallback: str) -> str:
    try:
        txt = header_bytes.decode("utf-8", errors="ignore")
        m = re.search(r'"FileDisplayName"\s*:\s*"([^"]+)"', txt)
        if m:
            return m.group(1)
    except Exception:
        pass
    return fallback


def _parse_saveload_index(idx_path: str) -> list[dict] | None:
    """Parse variable-chunk EA __SaveLoad INDEX file (48B header + num_chunks*32B per entry)."""
    if not idx_path or not os.path.exists(idx_path):
        return None
    try:
        with open(idx_path, "rb") as f:
            d = f.read()
        entries: list[dict] = []
        off = 0
        while off + 48 <= len(d):
            raw_name = d[off:off + 32]
            name = raw_name.split(b"\x00", 1)[0].decode("latin-1", errors="ignore")
            nch, tot = struct.unpack_from("<QQ", d, off + 32)
            if not name and nch == 0 and tot == 0:
                break
            if nch == 0 or off + 48 + nch * 32 > len(d):
                return None
            chunks = [struct.unpack_from("<QQQQ", d, off + 48 + i * 32) for i in range(nch)]
            entries.append({
                "raw_name": raw_name,
                "name": name,
                "total_sz": tot,
                "chunks": chunks,
            })
            off += 48 + nch * 32
        return entries or None
    except Exception:
        return None


def _assemble_saveload_entry(raw: bytes, entry: dict) -> bytes:
    parts = []
    for s, e, _u1, _u2 in entry["chunks"]:
        if s > e or e > len(raw):
            return b""
        parts.append(raw[s:e])
    return b"".join(parts)


def _decompress_lz4_section(sec_bytes: bytes) -> tuple[int, bytearray] | None:
    lz_off = sec_bytes.find(b"\x04\x22\x4d\x18")
    if lz_off < 17:
        return None
    sec_off = lz_off - 17
    old_payload_len = struct.unpack_from("<Q", sec_bytes, sec_off)[0]
    old_sec_end = sec_off + 16 + old_payload_len
    if old_payload_len >= 8 and old_sec_end <= len(sec_bytes):
        lz_slice = sec_bytes[lz_off:old_sec_end - 4]
    else:
        lz_slice = sec_bytes[lz_off:]
    try:
        decomp = bytearray(lz4.frame.decompress(lz_slice))
    except Exception:
        try:
            decomp = bytearray(lz4.frame.decompress(sec_bytes[lz_off:]))
        except Exception:
            return None
    db_off = decomp.find(b"DB\x00\x08")
    if db_off == -1:
        return None
    return lz_off, decomp


def _extract_lz4_t3db(raw: bytes, save_path: str | None = None) -> tuple[int, bytearray] | None:
    if save_path:
        idx_path = os.path.join(os.path.dirname(save_path), "INDEX")
        entries = _parse_saveload_index(idx_path)
        if entries:
            for ent in entries:
                sec = _assemble_saveload_entry(raw, ent)
                if b"\x04\x22\x4d\x18" in sec:
                    res = _decompress_lz4_section(sec)
                    if res:
                        return res
    return _decompress_lz4_section(raw)


def _extract_save_meta_bytes(raw: bytes, save_path: str, lz_off_fallback: int) -> bytes:
    idx_path = os.path.join(os.path.dirname(save_path), "INDEX")
    entries = _parse_saveload_index(idx_path)
    if entries:
        meta_parts = [_assemble_saveload_entry(raw, ent) for ent in entries if "MetaData" in ent["name"]]
        if meta_parts:
            return b"".join(meta_parts)
    return raw[:lz_off_fallback]


def find_t3db_saves(root_dir: str = ROOT_DIR) -> list[dict]:
    """Find all NHL 24 savedata DATA files (RosterCustom*, Franchise*, etc.) containing ubPc."""
    pattern = os.path.join(root_dir, "user", "home", "*", "savedata", "CUSA37934", "*", "DATA")
    results: list[dict] = []
    for path in sorted(glob.glob(pattern)):
        folder = os.path.basename(os.path.dirname(path))
        if folder.lower().startswith("profile"):
            continue
        try:
            with open(path, "rb") as f:
                raw = f.read()
            parsed = _extract_lz4_t3db(raw, save_path=path)
            if not parsed:
                continue
            lz_off, decomp = parsed
            db_off = decomp.find(b"DB\x00\x08")
            if db_off == -1 or db_off + 24 > len(decomp):
                continue
            num_tbl = struct.unpack_from("<I", decomp, db_off + 16)[0]
            if num_tbl == 0 or num_tbl > 4096 or db_off + 24 + num_tbl * 8 > len(decomp):
                continue
            has_ubpc = any(
                decomp[db_off + 24 + i * 8:db_off + 28 + i * 8] == b"ubPc"
                for i in range(num_tbl)
            )
            if not has_ubpc:
                continue
            meta_bytes = _extract_save_meta_bytes(raw, path, lz_off)
            results.append({
                "path": path,
                "folder": folder,
                "display_name": _parse_save_display_name(meta_bytes, folder),
            })
        except Exception:
            continue
    return results


def _patch_t3db_int_table(
    chunk_bytes: bytearray,
    tbl_off: int,
    tbl_end: int,
    key_field: str,
    updates_by_key: dict[int, dict[str, int]],
    rlow_map: dict[str, int],
) -> int:
    """Patch integer fields in any T3DB table keyed by key_field and update MPEG-2 CRC32."""
    if not updates_by_key:
        return 0
    hdr = struct.unpack_from("<10I", chunk_bytes, tbl_off)
    rec_sz = hdr[2]
    cur_rec = (hdr[5] >> 16) & 0xFFFF
    num_fields = hdr[7]
    desc_base = tbl_off + 40

    wanted = {key_field}
    for upd in updates_by_key.values():
        wanted.update(upd.keys())

    field_map: dict[str, tuple[int, int]] = {}
    for i in range(num_fields):
        _ftype, bit_off, fsn_b, bit_depth = struct.unpack_from("<II4sI", chunk_bytes, desc_base + i * 16)
        fsn = fsn_b.decode("latin-1")
        if fsn in wanted:
            field_map[fsn] = (bit_off, bit_depth)

    if key_field not in field_map:
        return 0

    k_off, k_depth = field_map[key_field]
    k_mask = (1 << k_depth) - 1
    k_rlow = rlow_map.get(key_field, 0)
    rec_base = desc_base + num_fields * 16
    updated_records = 0

    for i in range(cur_rec):
        pos = rec_base + i * rec_sz
        rec = chunk_bytes[pos:pos + rec_sz]
        val_le = int.from_bytes(rec, "little")
        cur_key = ((val_le >> k_off) & k_mask) + k_rlow
        upd = updates_by_key.get(cur_key)
        if not upd:
            continue

        int_changed = False
        for fkey, fval in upd.items():
            if fkey in field_map:
                f_off_b, f_depth = field_map[fkey]
                f_mask = (1 << f_depth) - 1
                f_raw = (int(fval) - rlow_map.get(fkey, 0)) & f_mask
                val_le = (val_le & ~(f_mask << f_off_b)) | (f_raw << f_off_b)
                int_changed = True
        if int_changed:
            chunk_bytes[pos:pos + rec_sz] = val_le.to_bytes(rec_sz, "little")
            updated_records += 1

    if updated_records > 0 and tbl_end < len(chunk_bytes):
        new_crc = _t3db_mpeg2_crc32(bytes(chunk_bytes[tbl_off + 40:tbl_end]))
        struct.pack_into("<I", chunk_bytes, tbl_end, new_crc)
    return updated_records


def apply_ubpc_edits_to_t3db_buffer(
    chunk_bytes: bytearray,
    edits_by_pid: dict[int, dict],
) -> int:
    """Apply {pid: edit_dict} onto an uncompressed T3DB buffer (ubPc + dSvy + mHuy) in-place."""
    db_off = chunk_bytes.find(b"DB\x00\x08")
    if db_off == -1:
        raise RuntimeError("Сигнатура DB\\x00\\x08 не найдена")

    rlow_by_tbl: dict[str, dict[str, int]] = {k: dict(v) for k, v in DEFAULT_TABLE_RLOW.items()}
    xml_start = chunk_bytes.find(b"<database", 0, db_off)
    if xml_start != -1:
        root = ET.fromstring(bytes(chunk_bytes[xml_start:db_off]).decode("latin-1"))
        for tbl_el in root.findall(".//table"):
            t_sn = tbl_el.attrib.get("shortname")
            if t_sn:
                rlow_by_tbl[t_sn] = {
                    f_el.attrib.get("shortname"): int(f_el.attrib.get("rangelow", "0"))
                    for f_el in tbl_el.findall(".//field")
                    if f_el.attrib.get("shortname")
                }

    _magic, _unk1, _db_sz, _unk2, tbl_count, _unk3 = struct.unpack_from("<4sIIIII", chunk_bytes, db_off)
    dir_start = db_off + 24
    dir_end = dir_start + tbl_count * 8
    tbl_list = []
    for i in range(tbl_count):
        name_b, rel_off = struct.unpack_from("<4sI", chunk_bytes, dir_start + i * 8)
        tbl_list.append((dir_end + rel_off, name_b.decode("latin-1")))
    tbl_list.sort()

    tbl_bounds: dict[str, tuple[int, int]] = {}
    for idx_t, (toff, tname) in enumerate(tbl_list):
        tend = tbl_list[idx_t + 1][0] if idx_t + 1 < len(tbl_list) else len(chunk_bytes)
        tbl_bounds[tname] = (toff, tend)

    if "ubPc" not in tbl_bounds:
        raise RuntimeError("Таблица ubPc не найдена")

    ubpc_off, ubpc_end = tbl_bounds["ubPc"]
    ubpc_rlow = rlow_by_tbl.get("ubPc", {})
    hdr = struct.unpack_from("<10I", chunk_bytes, ubpc_off)
    rec_sz = hdr[2]
    cur_rec = (hdr[5] >> 16) & 0xFFFF
    num_fields = hdr[7]
    desc_base = ubpc_off + 40

    wanted_set = {
        "lOnr", "wBIz", "HdeP", "QbMR", "pPaD", "CbNl",
        "KTDQ", "Zufj", "YQMS", "YVhA", "RAXG", "uGEA", "Upwy", "oUIh", "qgwv", "NDxv", "Uyza",
        "vjla", "gkKW", "AQdN", "GRkp", "ypBQ", "sNZW", "sVRt", "qFnd", "JKLp", "Kswi", "Lelh",
    }
    for ed in edits_by_pid.values():
        if ed.get("bio"):
            wanted_set.update(ed["bio"].keys())
        if ed.get("appearance"):
            wanted_set.update(ed["appearance"].keys())

    field_map: dict[str, tuple[int, int]] = {}
    for i in range(num_fields):
        _ftype, bit_off, fsn_b, bit_depth = struct.unpack_from("<II4sI", chunk_bytes, desc_base + i * 16)
        fsn = fsn_b.decode("latin-1")
        if fsn in wanted_set:
            field_map[fsn] = (bit_off, bit_depth)

    if "lOnr" not in field_map:
        raise RuntimeError("Поле lOnr отсутствует в ubPc")

    def _encode_str_field(val: str, max_bytes: int) -> bytes:
        raw = val.strip().encode("utf-8")[: max_bytes - 1]
        return raw.ljust(max_bytes, b"\x00")

    rec_base = desc_base + num_fields * 16
    l_off, l_depth = field_map["lOnr"]
    l_mask = (1 << l_depth) - 1
    l_rlow = ubpc_rlow.get("lOnr", 0)
    w_info = field_map.get("wBIz")
    w_rlow = ubpc_rlow.get("wBIz", 0)

    updated_ubpc = 0
    skater_updates_by_gid: dict[int, dict[str, int]] = {}
    goalie_updates_by_gid: dict[int, dict[str, int]] = {}

    for pid, ed in edits_by_pid.items():
        for g in ed.get("game_ids") or ():
            if ed.get("skater_stats"):
                skater_updates_by_gid[int(g)] = dict(ed["skater_stats"])
            if ed.get("goalie_stats"):
                goalie_updates_by_gid[int(g)] = dict(ed["goalie_stats"])

    for i in range(cur_rec):
        pos = rec_base + i * rec_sz
        rec = chunk_bytes[pos:pos + rec_sz]
        val_le = int.from_bytes(rec, "little")
        cur_pid = ((val_le >> l_off) & l_mask) + l_rlow
        ed = edits_by_pid.get(cur_pid)
        if not ed:
            continue

        if w_info is not None:
            w_off, w_depth = w_info
            cur_gid = ((val_le >> w_off) & ((1 << w_depth) - 1)) + w_rlow
            if ed.get("skater_stats"):
                skater_updates_by_gid[cur_gid] = dict(ed["skater_stats"])
            if ed.get("goalie_stats"):
                goalie_updates_by_gid[cur_gid] = dict(ed["goalie_stats"])

        int_updates: dict[str, int] = {}
        if ed.get("appearance"):
            int_updates.update(ed["appearance"])
        if ed.get("bio"):
            int_updates.update(ed["bio"])
        if "headid" in ed:
            int_updates["pPaD"] = ed["headid"]
        if "headtexture" in ed:
            int_updates["CbNl"] = ed["headtexture"]

        int_changed = False
        for fkey, fval in int_updates.items():
            if fkey in field_map:
                f_off_b, f_depth = field_map[fkey]
                f_mask = (1 << f_depth) - 1
                f_raw = (int(fval) - ubpc_rlow.get(fkey, 0)) & f_mask
                val_le = (val_le & ~(f_mask << f_off_b)) | (f_raw << f_off_b)
                int_changed = True
        if int_changed:
            chunk_bytes[pos:pos + rec_sz] = val_le.to_bytes(rec_sz, "little")

        str_changed = False
        if "fname" in ed and "HdeP" in field_map:
            fn_bytes = _encode_str_field(ed["fname"], field_map["HdeP"][1] // 8)
            f_off = field_map["HdeP"][0] // 8
            chunk_bytes[pos + f_off:pos + f_off + len(fn_bytes)] = fn_bytes
            str_changed = True
        if "lname" in ed and "QbMR" in field_map:
            ln_bytes = _encode_str_field(ed["lname"], field_map["QbMR"][1] // 8)
            q_off = field_map["QbMR"][0] // 8
            chunk_bytes[pos + q_off:pos + q_off + len(ln_bytes)] = ln_bytes
            str_changed = True

        if int_changed or str_changed:
            updated_ubpc += 1

    if updated_ubpc > 0 and ubpc_end < len(chunk_bytes):
        new_crc = _t3db_mpeg2_crc32(bytes(chunk_bytes[ubpc_off + 40:ubpc_end]))
        struct.pack_into("<I", chunk_bytes, ubpc_end, new_crc)

    updated_dsvy = 0
    if skater_updates_by_gid and "dSvy" in tbl_bounds:
        d_off, d_end = tbl_bounds["dSvy"]
        updated_dsvy = _patch_t3db_int_table(
            chunk_bytes, d_off, d_end, "wBIz", skater_updates_by_gid, rlow_by_tbl.get("dSvy", {})
        )

    updated_mhuy = 0
    if goalie_updates_by_gid and "mHuy" in tbl_bounds:
        m_off, m_end = tbl_bounds["mHuy"]
        updated_mhuy = _patch_t3db_int_table(
            chunk_bytes, m_off, m_end, "wBIz", goalie_updates_by_gid, rlow_by_tbl.get("mHuy", {})
        )

    return updated_ubpc + updated_dsvy + updated_mhuy


def _compress_t3db_section(sec_bytes: bytes, decomp: bytearray) -> bytes:
    lz_off = sec_bytes.find(b"\x04\x22\x4d\x18")
    sec_off = lz_off - 17
    old_payload_len = struct.unpack_from("<Q", sec_bytes, sec_off)[0]
    old_sec_end = sec_off + 16 + old_payload_len
    new_lz = lz4.frame.compress(
        bytes(decomp),
        compression_level=9,
        block_size=lz4.frame.BLOCKSIZE_MAX64KB,
        block_linked=False,
        content_checksum=True,
        store_size=False,
    )
    comp_flag = sec_bytes[lz_off - 1:lz_off]  # usually b"\x01"
    new_payload = comp_flag + new_lz + struct.pack("<I", len(decomp))
    hdr = bytearray(sec_bytes[sec_off:lz_off - 1])
    struct.pack_into("<Q", hdr, 0, len(new_payload))
    tail = sec_bytes[old_sec_end:] if old_sec_end <= len(sec_bytes) else b""
    return sec_bytes[:sec_off] + bytes(hdr) + new_payload + tail


def patch_save_file(save_path: str, edits_by_pid: dict[int, dict], root_dir: str = ROOT_DIR) -> int:
    """Decompress savedata DATA, update matching ubPc records + CRC32, and recompress via LZ4 Frame."""
    if not edits_by_pid:
        return 0
    with open(save_path, "rb") as f:
        raw = f.read()

    idx_path = os.path.join(os.path.dirname(save_path), "INDEX")
    idx_entries = _parse_saveload_index(idx_path)

    os.makedirs(SAVES_BACKUP_DIR, exist_ok=True)
    folder = os.path.basename(os.path.dirname(save_path))
    bak_path = os.path.join(SAVES_BACKUP_DIR, f"{folder}_DATA.orig")

    if idx_entries:
        sections = [_assemble_saveload_entry(raw, ent) for ent in idx_entries]
        t3db_idx = next(
            (i for i, sec in enumerate(sections) if b"\x04\x22\x4d\x18" in sec and _decompress_lz4_section(sec)),
            None,
        )
        if t3db_idx is None:
            raise RuntimeError(f"Не удалось распаковать LZ4 T3DB в {save_path}")
        _lz_off, decomp = _decompress_lz4_section(sections[t3db_idx])
        updated = apply_ubpc_edits_to_t3db_buffer(decomp, edits_by_pid)
        if updated == 0:
            return 0

        if not os.path.exists(bak_path):
            shutil.copy2(save_path, bak_path)
        bak_idx = os.path.join(SAVES_BACKUP_DIR, f"{folder}_INDEX.orig")
        if os.path.exists(idx_path) and not os.path.exists(bak_idx):
            shutil.copy2(idx_path, bak_idx)

        sections[t3db_idx] = _compress_t3db_section(sections[t3db_idx], decomp)

        # Write non-T3DB sections in physical order first, then T3DB section last (matches single-chunk SaveLoad layout)
        phys_order = sorted(
            [i for i in range(len(idx_entries)) if i != t3db_idx],
            key=lambda i: idx_entries[i]["chunks"][0][0],
        ) + [t3db_idx]

        out_data = bytearray()
        new_spans: dict[int, tuple[int, int, int]] = {}
        for i in phys_order:
            s = len(out_data)
            out_data.extend(sections[i])
            e = len(out_data)
            new_spans[i] = (s, e, len(sections[i]))

        new_idx = bytearray()
        for i, ent in enumerate(idx_entries):
            s, e, tot = new_spans[i]
            new_idx.extend(ent["raw_name"])
            new_idx.extend(struct.pack("<QQ", 1, tot))
            new_idx.extend(struct.pack("<QQQQ", s, e, 0, 0))

        with open(save_path, "wb") as f:
            f.write(bytes(out_data))
            f.flush()
        with open(idx_path, "wb") as f:
            f.write(bytes(new_idx))
            f.flush()
        return updated

    parsed = _extract_lz4_t3db(raw)
    if not parsed:
        raise RuntimeError(f"Не удалось распаковать LZ4 T3DB в {save_path}")
    lz_off, decomp = parsed

    updated = apply_ubpc_edits_to_t3db_buffer(decomp, edits_by_pid)
    if updated == 0:
        return 0

    if not os.path.exists(bak_path):
        shutil.copy2(save_path, bak_path)

    sec4_off = lz_off - 17
    new_sec4_block = _compress_t3db_section(raw[sec4_off:], decomp)
    with open(save_path, "wb") as f:
        f.write(raw[:sec4_off] + new_sec4_block)
        f.flush()
    return updated


def sync_edits_to_all_saves(
    edits_by_pid: dict[int, dict] | None = None,
    root_dir: str = ROOT_DIR,
) -> list[dict]:
    """Sync given (or all stored) ubPc edits to all saved rosters and franchise saves."""
    if edits_by_pid is None:
        raw_edits = load_ubpc_edits()
        edits_by_pid = {int(k): v for k, v in raw_edits.items()}
    if not edits_by_pid:
        return []

    saves = find_t3db_saves(root_dir=root_dir)
    report: list[dict] = []
    for sv in saves:
        cnt = patch_save_file(sv["path"], edits_by_pid, root_dir=root_dir)
        report.append({
            "folder": sv["folder"],
            "display_name": sv["display_name"],
            "updated": cnt,
        })
    return report
