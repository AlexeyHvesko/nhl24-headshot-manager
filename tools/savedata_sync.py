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


def _extract_lz4_t3db(raw: bytes) -> tuple[int, bytearray] | None:
    lz_off = raw.find(b"\x04\x22\x4d\x18")
    if lz_off < 17:
        return None
    try:
        decomp = bytearray(lz4.frame.decompress(raw[lz_off:]))
    except Exception:
        return None
    db_off = decomp.find(b"DB\x00\x08")
    if db_off == -1:
        return None
    return lz_off, decomp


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
            parsed = _extract_lz4_t3db(raw)
            if not parsed:
                continue
            lz_off, decomp = parsed
            db_off = decomp.find(b"DB\x00\x08")
            num_tbl = struct.unpack_from("<I", decomp, db_off + 16)[0]
            has_ubpc = any(
                decomp[db_off + 24 + i * 8:db_off + 28 + i * 8] == b"ubPc"
                for i in range(num_tbl)
            )
            if not has_ubpc:
                continue
            results.append({
                "path": path,
                "folder": folder,
                "display_name": _parse_save_display_name(raw[:lz_off], folder),
            })
        except Exception:
            continue
    return results


def apply_ubpc_edits_to_t3db_buffer(
    chunk_bytes: bytearray,
    edits_by_pid: dict[int, dict],
) -> int:
    """Apply {pid: edit_dict} onto an uncompressed T3DB buffer (Chunk 185 or savedata DB) in-place."""
    db_off = chunk_bytes.find(b"DB\x00\x08")
    if db_off == -1:
        raise RuntimeError("Сигнатура DB\\x00\\x08 не найдена")

    ubpc_rlow: dict[str, int] = {}
    xml_start = chunk_bytes.find(b"<database", 0, db_off)
    if xml_start != -1:
        root = ET.fromstring(bytes(chunk_bytes[xml_start:db_off]).decode("latin-1"))
        for tbl_el in root.findall(".//table"):
            if tbl_el.attrib.get("shortname") == "ubPc":
                ubpc_rlow = {
                    f_el.attrib.get("shortname"): int(f_el.attrib.get("rangelow", "0"))
                    for f_el in tbl_el.findall(".//field")
                    if f_el.attrib.get("shortname")
                }
                break

    _magic, _unk1, _db_sz, _unk2, tbl_count, _unk3 = struct.unpack_from("<4sIIIII", chunk_bytes, db_off)
    dir_start = db_off + 24
    dir_end = dir_start + tbl_count * 8
    tbl_list = []
    for i in range(tbl_count):
        name_b, rel_off = struct.unpack_from("<4sI", chunk_bytes, dir_start + i * 8)
        tbl_list.append((dir_end + rel_off, name_b.decode("latin-1")))
    tbl_list.sort()

    ubpc_off, ubpc_end = None, None
    for idx_t, (toff, tname) in enumerate(tbl_list):
        if tname == "ubPc":
            ubpc_off = toff
            ubpc_end = tbl_list[idx_t + 1][0] if idx_t + 1 < len(tbl_list) else len(chunk_bytes)
            break
    if ubpc_off is None:
        raise RuntimeError("Таблица ubPc не найдена")

    hdr = struct.unpack_from("<10I", chunk_bytes, ubpc_off)
    rec_sz = hdr[2]
    cur_rec = (hdr[5] >> 16) & 0xFFFF
    num_fields = hdr[7]
    desc_base = ubpc_off + 40

    wanted_set = {
        "lOnr", "HdeP", "QbMR", "pPaD", "CbNl",
        "KTDQ", "Zufj", "YQMS", "YVhA", "RAXG", "uGEA", "Upwy", "oUIh", "qgwv", "NDxv", "Uyza",
    }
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
    updated_records = 0

    for i in range(cur_rec):
        pos = rec_base + i * rec_sz
        rec = chunk_bytes[pos:pos + rec_sz]
        val_le = int.from_bytes(rec, "little")
        cur_pid = ((val_le >> l_off) & l_mask) + l_rlow
        ed = edits_by_pid.get(cur_pid)
        if not ed:
            continue

        int_updates: dict[str, int] = dict(ed.get("appearance") or {})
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

        if "fname" in ed and "HdeP" in field_map:
            fn_bytes = _encode_str_field(ed["fname"], field_map["HdeP"][1] // 8)
            f_off = field_map["HdeP"][0] // 8
            chunk_bytes[pos + f_off:pos + f_off + len(fn_bytes)] = fn_bytes
        if "lname" in ed and "QbMR" in field_map:
            ln_bytes = _encode_str_field(ed["lname"], field_map["QbMR"][1] // 8)
            q_off = field_map["QbMR"][0] // 8
            chunk_bytes[pos + q_off:pos + q_off + len(ln_bytes)] = ln_bytes
        updated_records += 1

    if updated_records > 0 and ubpc_end < len(chunk_bytes):
        new_crc = _t3db_mpeg2_crc32(bytes(chunk_bytes[ubpc_off + 40:ubpc_end]))
        struct.pack_into("<I", chunk_bytes, ubpc_end, new_crc)

    return updated_records


def patch_save_file(save_path: str, edits_by_pid: dict[int, dict], root_dir: str = ROOT_DIR) -> int:
    """Decompress savedata DATA, update matching ubPc records + CRC32, and recompress via LZ4 Frame."""
    if not edits_by_pid:
        return 0
    with open(save_path, "rb") as f:
        raw = f.read()

    parsed = _extract_lz4_t3db(raw)
    if not parsed:
        raise RuntimeError(f"Не удалось распаковать LZ4 T3DB в {save_path}")
    lz_off, decomp = parsed

    updated = apply_ubpc_edits_to_t3db_buffer(decomp, edits_by_pid)
    if updated == 0:
        return 0

    os.makedirs(SAVES_BACKUP_DIR, exist_ok=True)
    folder = os.path.basename(os.path.dirname(save_path))
    bak_path = os.path.join(SAVES_BACKUP_DIR, f"{folder}_DATA.orig")
    if not os.path.exists(bak_path):
        shutil.copy2(save_path, bak_path)

    new_lz = lz4.frame.compress(
        bytes(decomp),
        compression_level=9,
        block_size=lz4.frame.BLOCKSIZE_MAX64KB,
        block_linked=False,
        content_checksum=True,
        store_size=False,
    )
    comp_flag = raw[lz_off - 1:lz_off]  # usually b"\x01"
    new_sec4 = comp_flag + new_lz + struct.pack("<I", len(decomp))
    hdr = bytearray(raw[:lz_off - 1])
    struct.pack_into("<Q", hdr, lz_off - 17, len(new_sec4))

    with open(save_path, "wb") as f:
        f.write(bytes(hdr) + new_sec4)
        f.flush()

    idx_path = os.path.join(os.path.dirname(save_path), "INDEX")
    if os.path.exists(idx_path):
        bak_idx = os.path.join(SAVES_BACKUP_DIR, f"{folder}_INDEX.orig")
        if not os.path.exists(bak_idx):
            shutil.copy2(idx_path, bak_idx)
        with open(idx_path, "rb") as f:
            idx_buf = bytearray(f.read())
        sec4_off = lz_off - 17
        new_sec4_total = 16 + len(new_sec4)
        for r_i in range(len(idx_buf) // 80):
            base_r = r_i * 80
            _unk, _sz, r_off, _end = struct.unpack_from("<QQQQ", idx_buf, base_r + 32)
            if r_off == sec4_off:
                struct.pack_into("<Q", idx_buf, base_r + 40, new_sec4_total)
                struct.pack_into("<Q", idx_buf, base_r + 56, sec4_off + new_sec4_total)
                break
        with open(idx_path, "wb") as f:
            f.write(bytes(idx_buf))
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
