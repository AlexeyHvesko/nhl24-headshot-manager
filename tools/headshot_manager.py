import ctypes
import hashlib
import json
import os
import re
import struct
import sys
import threading
import tkinter as tk
import xml.etree.ElementTree as ET
from collections import Counter
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageDraw, ImageTk

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TOOLS_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import pyswizzle
from bc3_encoder import encode_image_to_bc3

OODLE_PATH = os.path.join(TOOLS_DIR, "oo2core_9_win64.dll")
CACHE_PATH = os.path.join(TOOLS_DIR, "portrait_index_cache.json")
APPEARANCE_CACHE_PATH = os.path.join(TOOLS_DIR, "appearance_icons_cache.json")
BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "headshot_manager")
LEGACY_MATT_BAK = os.path.join(ROOT_DIR, "user", "mods_backup", "headshot", "p25291_orig_block.bin")

HAIR_COLOR_NAMES = {
    0: "0 (Чёрный)",
    1: "1 (Тёмно-каштан.)",
    2: "2 (Каштановый)",
    3: "3 (Русый)",
    4: "4 (Средне-каштан.)",
    5: "5 (Светлый блонд)",
    6: "6 (Медно-каштан.)",
    7: "7 (Светло-седой)",
    8: "8 (Рыжий)",
    9: "9 (Пепельный блонд)",
    10: "10 (Тёмно-русый)",
    11: "11 (Золотистый блонд)",
    12: "12 (Седой)",
    13: "13 (Светло-каштан.)",
}

EYE_COLOR_NAMES = {
    0: "0 (Сине-серый)",
    1: "1 (Голубой/Серый)",
    2: "2 (Тёмно-карий)",
    3: "3 (Карий)",
    4: "4 (Ореховый)",
    5: "5 (Зелёно-карий)",
    6: "6 (Янтарно-зелёный)",
}

BEARD_STYLE_NAMES = {
    0: "0 (Нет бороды)",
    1: "1 (Лёгкая щетина)",
    2: "2 (Густая щетина)",
    3: "3 (Короткая борода)",
    4: "4 (Средняя борода)",
    5: "5 (Пышная борода)",
    6: "6 (Усы)",
    9: "9 (Эспаньолка)",
    10: "10 (Бакенбарды)",
    11: "11 (Шкиперская)",
}

HAIR_STYLE_NAMES = {
    -1: "-1 (Геймфейс)",
    0: "0 (Средняя вверх)",
    1: "1 (Средняя волнистая)",
    2: "2 (Длинные кудри маллет)",
    3: "3 (Выбритые виски)",
    4: "4 (Пышные кудри)",
    5: "5 (Средняя на пробор)",
    6: "6 (Длинная прямая пробор)",
    7: "7 (Средняя рваная чёлка)",
    8: "8 (Средняя пышная)",
    9: "9 (Короткая с чёлкой)",
    10: "10 (Короткая пробор)",
    11: "11 (Короткая боковая чёлка)",
    12: "12 (Средняя небрежная)",
    13: "13 (Средняя с чёлкой)",
    14: "14 (Короткий ёжик)",
    15: "15 (Виски полосы+хвост)",
    16: "16 (Короткие кудри торчком)",
    17: "17 (Короткая под машинку)",
    18: "18 (Полосы на висках)",
    19: "19 (Короткая аккуратная)",
    20: "20 (Средняя волнистая вверх)",
    21: "21 (Длинная прямая)",
    22: "22 (Зачёс с пробором)",
    23: "23 (Короткий бокс)",
    24: "24 (Высокий ёжик)",
    25: "25 (Длинная с хвостом)",
    26: "26 (Короткая с залысинами)",
    27: "27 (Короткая чёлка вверх)",
    28: "28 (Короткий полубокс)",
    29: "29 (Высокий лоб / редкие)",
    30: "30 (С залысинами)",
    31: "31 (Средние кудри)",
    32: "32 (Ирокез-ёжик)",
    33: "33 (Кудрявая с чёлкой)",
    34: "34 (Длинная косая чёлка)",
    35: "35 (Ирокез выбритые виски)",
    36: "36 (Короткая вперёд)",
    37: "37 (Короткая классика)",
    38: "38 (Средняя густая чёлка)",
    39: "39 (Короткая с чубом)",
    40: "40 (Очень короткая 3мм)",
    41: "41 (Дреды/косички)",
    42: "42 (Зачёс назад)",
    43: "43 (Маллет средний)",
    44: "44 (Короткая обычная)",
    45: "45 (Длинные пышные кудри)",
    46: "46 (Длинная до плеч)",
    47: "47 (Короткая канадка)",
    48: "48 (Маллет рваный)",
    49: "49 (Длинная зачёс назад)",
    50: "50 (Хвост с объёмом)",
    51: "51 (Пучок зачёс назад)",
    52: "52 (Кудрявый маллет)",
    53: "53 (Андеркат с пробором)",
    54: "54 (Торчащий ёжик)",
    55: "55 (Средняя с хвостиком)",
    56: "56 (Короткое афро/кудри)",
    57: "57 (Лысый)",
    58: "58 (Под 1мм / бритая)",
    59: "59 (Редкие с лысиной)",
    60: "60 (Залысины короткая)",
    61: "61 (Короткая на бок)",
    1000: "1000 (Жен. зачёс + хвост)",
    1001: "1001 (Жен. высокий хвост)",
    1002: "1002 (Жен. хвост спереди)",
    1003: "1003 (Жен. пучок наверху)",
    1004: "1004 (Жен. короткая волна)",
    1005: "1005 (Жен. средняя на бок)",
    1006: "1006 (Жен. длинная прямая)",
    1007: "1007 (Жен. длинный хвост)",
    1008: "1008 (Жен. зачёс с хвостом)",
    1009: "1009 (Жен. дреды до плеч)",
    1010: "1010 (Жен. пучок сзади)",
    1011: "1011 (Жен. длинная рваная)",
    1012: "1012 (Жен. гладкий хвост)",
}

oo = ctypes.CDLL(OODLE_PATH)
oo.OodleLZ_Decompress.restype = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]
oo.OodleLZ_Compress.restype = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p,
    ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_void_p
]


def oodle_decompress(comp_data: bytes, unc_size: int) -> bytes:
    out = ctypes.create_string_buffer(unc_size)
    res = oo.OodleLZ_Decompress(
        comp_data, len(comp_data), out, unc_size,
        1, 0, 0, None, 0, None, None, None, 0, 3
    )
    if res != unc_size:
        raise RuntimeError(f"Oodle decompress failed: {res} != {unc_size}")
    return bytes(out[:unc_size])


def oodle_compress_kraken(raw_data: bytes, level: int) -> bytes:
    cbuf = ctypes.create_string_buffer(len(raw_data) * 2)
    r = oo.OodleLZ_Compress(8, raw_data, len(raw_data), cbuf, level, None, None, None, None, None)
    if r <= 0:
        raise RuntimeError(f"Oodle Kraken lv{level} compress failed: {r}")
    return bytes(cbuf[:r])


def sha1_hex(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def decode_bc3_linear(buf: bytes, w: int, h: int) -> Image.Image:
    bw, bh = w // 4, h // 4
    img = Image.new("RGBA", (w, h))
    pix = img.load()
    for by in range(bh):
        for bx in range(bw):
            idx = (by * bw + bx) * 16
            blk = buf[idx:idx + 16]
            a0, a1 = blk[0], blk[1]
            a_bits = int.from_bytes(blk[2:8], "little")
            alphas = [a0, a1] + [0] * 6
            if a0 > a1:
                for i in range(1, 7):
                    alphas[i + 1] = ((7 - i) * a0 + i * a1) // 7
            else:
                for i in range(1, 5):
                    alphas[i + 1] = ((5 - i) * a0 + i * a1) // 5
                alphas[6], alphas[7] = 0, 255
            c0, c1, c_bits = struct.unpack("<HHI", blk[8:16])

            def rgb565(c: int):
                return (((c >> 11) & 0x1F) * 255 // 31, ((c >> 5) & 0x3F) * 255 // 63, (c & 0x1F) * 255 // 31)

            r0, g0, b0 = rgb565(c0)
            r1, g1, b1 = rgb565(c1)
            colors = [
                (r0, g0, b0),
                (r1, g1, b1),
                ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3) if c0 > c1 else ((r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2),
                ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3) if c0 > c1 else (0, 0, 0),
            ]
            for py in range(4):
                for px in range(4):
                    pi = py * 4 + px
                    a = alphas[(a_bits >> (pi * 3)) & 7]
                    r, g, b = colors[(c_bits >> (pi * 2)) & 3]
                    pix[bx * 4 + px, by * 4 + py] = (r, g, b, a)
    return img


CHUNK185_GUID = bytes.fromhex("47ebfef085b189dd407515c63805d360")
CHUNK185_FALLBACK_IDX = 185

LEAGUE_NAME_OVERRIDES: dict[str, str] = {
    "NHL": "NHL",
    "AHL": "AHL",
    "TXT_ECHL": "ECHL",
    "elitserien": "SHL (Elitserien)",
    "SMLIIGA": "Liiga (SM-Liiga)",
    "TXT_LEAGUE_DEL": "DEL",
    "TXT_LEAGUE_O2_EXTRALIGA": "O2 Extraliga",
    "TXT_LEAGUE_SWISS_LEAGUE": "Swiss League",
    "TXT_LEAGUE_EBEL": "EBEL",
    "TXT_CHAMPIONS_LEAGUE": "Champions League",
    "Allsvenskan": "Allsvenskan",
    "TXT_INTERNATIONAL": "International",
    "TXT_WORLD_CHAMPIONSHIPS": "World Championships",
    "TXT_W_WORLD_CHAMPIONSHIPS": "Women's World Championships",
    "TXT_WORLD_JUNIORS": "World Juniors",
    "OHL": "OHL",
    "QMJHL": "QMJHL",
    "WHL": "WHL",
    "PROSPECT_TEAMS": "Prospect Teams",
    "TXT_SPENGLER_CUP": "Spengler Cup",
    "TXT_LEAGUE_NHL_ALUMNI": "NHL Alumni",
    "TXT_LEAGUE_NHL_ALL_TIME": "NHL All-Time",
    "TXT_LEAGUE_MASCOT": "Mascots",
    "TXT_LEAGUE_3ON3": "3on3",
    "CUSTOM_TEAMS": "Custom Teams",
    "TXT_EASHL": "EASHL",
    "TXT_LEAGUE_PROAM": "Pro-Am",
    "TXT_W_INTERNATIONAL": "Women's International",
    "CHL": "CHL",
    "TXT_USA_LEAGUE": "USA League",
    "TXT_RUSSIA_LEAGUE": "Russia League",
    "TXT_ROW_LEAGUE": "Rest of World",
    "HUT": "HUT",
}


def format_league_name(raw_name: str) -> str:
    raw = (raw_name or "").strip()
    if not raw:
        return "Unknown League"
    if raw in LEAGUE_NAME_OVERRIDES:
        return LEAGUE_NAME_OVERRIDES[raw]
    cleaned = raw
    if cleaned.startswith("TXT_LEAGUE_"):
        cleaned = cleaned[len("TXT_LEAGUE_"):]
    elif cleaned.startswith("TXT_"):
        cleaned = cleaned[len("TXT_"):]
    cleaned = cleaned.replace("_", " ").strip()
    if not cleaned:
        return "Unknown League"
    if cleaned.isupper() and len(cleaned) <= 5:
        return cleaned
    return " ".join(w if (w.isupper() and len(w) <= 4) else w.capitalize() for w in cleaned.split())


def resolve_chunk185_location(toc_path: str) -> tuple[int, int, int, int]:
    """Resolve active Chunk 185 (is_patch, cas_idx, offset, size) from globals.toc."""
    with open(toc_path, "rb") as f:
        toc = f.read()
    if len(toc) < 0x22C + 64:
        raise RuntimeError(f"TOC file too small: {toc_path}")
    hdr = struct.unpack(">16I", toc[0x22C:0x22C + 64])
    guid_off = 0x22C + hdr[4]
    chunks_cnt = hdr[5]
    data_off = 0x22C + hdr[6]

    chunk_idx = None
    for i in range(chunks_cnt):
        g_start = guid_off + i * 20
        if g_start + 16 <= len(toc) and toc[g_start:g_start + 16] == CHUNK185_GUID:
            chunk_idx = i
            break

    if chunk_idx is None:
        if chunks_cnt > CHUNK185_FALLBACK_IDX:
            chunk_idx = CHUNK185_FALLBACK_IDX
        else:
            raise RuntimeError(f"Chunk 185 GUID not found in {toc_path}")

    rec_off = data_off + chunk_idx * 12
    if rec_off + 12 > len(toc):
        raise RuntimeError(f"Chunk 185 descriptor out of range in {toc_path}")
    is_patch, cas_idx, offset, size = struct.unpack(">HHII", toc[rec_off:rec_off + 12])
    return int(is_patch), int(cas_idx), int(offset), int(size)


def resolve_cas_path(is_patch: int, cas_idx: int, root_dir: str = ROOT_DIR) -> str:
    rel_cas = os.path.join("superbundlelayout", "nhl_installpackage_00", f"cas_{cas_idx:02d}.cas")
    if is_patch == 1:
        return os.path.join(root_dir, "game-UPDATE", "Patch", "Gen4b", rel_cas)
    return os.path.join(root_dir, "game", "Data", "Gen4b", rel_cas)


def _iter_chunk_blocks(chunk: bytes):
    """Yield (uncompressed_bytes, raw_block_with_header) for each CAS block in chunk."""
    pos = 0
    while pos + 8 <= len(chunk):
        unc, flag_hi, codec, c16 = struct.unpack(">IBBH", chunk[pos:pos + 8])
        if unc == 0:
            break
        if flag_hi == 0x00:
            end_pos = pos + 8 + unc
            if end_pos > len(chunk):
                raise RuntimeError(f"Raw block overflows chunk at {pos}: {end_pos} > {len(chunk)}")
            yield chunk[pos + 8:end_pos], chunk[pos:end_pos]
            pos = end_pos
        elif (flag_hi & 0x01) != 0 and (codec & 0xF0) == 0x70:
            comp = ((codec & 0xF) << 16) | c16
            end_pos = pos + 8 + comp
            if comp == 0 or end_pos > len(chunk):
                raise RuntimeError(f"Oodle block overflows chunk at {pos}: comp={comp}")
            yield oodle_decompress(chunk[pos + 8:end_pos], unc), chunk[pos:end_pos]
            pos = end_pos
        else:
            raise RuntimeError(
                f"Unsupported CAS block header at {pos}: unc={unc}, flag_hi=0x{flag_hi:02x}, codec=0x{codec:02x}"
            )


def decompress_chunk185(cas_path: str, offset: int, size: int) -> bytes:
    """Read and decompress all CAS blocks of Chunk 185 (supports raw flag_hi==0x00 and Oodle 0x70)."""
    with open(cas_path, "rb") as f:
        f.seek(offset)
        chunk = f.read(size)
    if len(chunk) != size:
        raise RuntimeError(f"Short read from {cas_path}@{offset}: {len(chunk)} != {size}")

    out = bytearray()
    for unc_part, _raw_blk in _iter_chunk_blocks(chunk):
        out.extend(unc_part)
    return bytes(out)


def _decode_t3db_string(raw_bytes: bytes) -> str:
    trimmed = raw_bytes.split(b"\x00", 1)[0]
    try:
        return trimmed.decode("utf-8").strip()
    except UnicodeDecodeError:
        return trimmed.decode("latin-1", "replace").strip()


def _read_t3db_table(
    db: bytes,
    tbl_offsets: dict[str, int],
    rangelow_map: dict[str, dict[str, int]],
    shortname: str,
    wanted_fields: set[str],
) -> list[dict]:
    if shortname not in tbl_offsets:
        raise RuntimeError(f"Table '{shortname}' missing from T3DB catalog")
    off = tbl_offsets[shortname]
    hdr = struct.unpack("<10I", db[off:off + 40])
    rec_sz = hdr[2]
    cur_rec = (hdr[5] >> 16) & 0xFFFF
    num_fields = hdr[7]
    tbl_rlow = rangelow_map.get(shortname, {})

    fields: list[tuple[int, int, str, int, int]] = []
    desc_base = off + 40
    for i in range(num_fields):
        ftype, bit_off, fsn_b, bit_depth = struct.unpack("<II4sI", db[desc_base + i * 16:desc_base + (i + 1) * 16])
        fsn = fsn_b.decode("latin-1")
        if fsn in wanted_fields:
            fields.append((ftype, bit_off, fsn, bit_depth, tbl_rlow.get(fsn, 0)))

    rec_base = desc_base + num_fields * 16
    records: list[dict] = []
    for i in range(cur_rec):
        rec = db[rec_base + i * rec_sz:rec_base + (i + 1) * rec_sz]
        val_le = int.from_bytes(rec, "little")
        row: dict = {}
        for ftype, bit_off, fsn, bit_depth, rlow in fields:
            if ftype == 0:
                b_start = bit_off // 8
                b_end = b_start + bit_depth // 8
                row[fsn] = _decode_t3db_string(rec[b_start:b_end])
            else:
                row[fsn] = ((val_le >> bit_off) & ((1 << bit_depth) - 1)) + rlow
        records.append(row)
    return records


def parse_chunk185_database(chunk_bytes: bytes) -> dict:
    """Parse XML schema + T3DB (DB\\x00\\x08) and join ubPc <- ZBac <- eGlu -> kOtt -> fsLK."""
    db_off = chunk_bytes.find(b"DB\x00\x08")
    if db_off == -1:
        raise RuntimeError("T3DB signature DB\\x00\\x08 not found in Chunk 185")
    xml_start = chunk_bytes.find(b"<database", 0, db_off)
    if xml_start == -1:
        raise RuntimeError("XML schema <database> not found before T3DB")

    root = ET.fromstring(chunk_bytes[xml_start:db_off].decode("latin-1"))
    rangelow_map: dict[str, dict[str, int]] = {}
    for tbl_el in root.findall(".//table"):
        t_sn = tbl_el.attrib.get("shortname")
        if t_sn:
            rangelow_map[t_sn] = {
                f_el.attrib.get("shortname"): int(f_el.attrib.get("rangelow", "0"))
                for f_el in tbl_el.findall(".//field")
                if f_el.attrib.get("shortname")
            }

    db = chunk_bytes[db_off:]
    _magic, _unk1, _db_sz, _unk2, num_tbl, _unk3 = struct.unpack("<4sIIIII", db[:24])
    dir_end = 24 + num_tbl * 8
    tbl_offsets: dict[str, int] = {}
    for i in range(num_tbl):
        sn = db[24 + i * 8:28 + i * 8].decode("latin-1")
        rel_off = struct.unpack("<I", db[28 + i * 8:32 + i * 8])[0]
        tbl_offsets[sn] = dir_end + rel_off

    fslk_rows = _read_t3db_table(db, tbl_offsets, rangelow_map, "fsLK", {"aQrQ", "vIys", "XMjH", "lOnr"})
    kott_rows = _read_t3db_table(
        db, tbl_offsets, rangelow_map, "kOtt",
        {"vfEq", "xMjj", "kKYN", "edFE", "bhQD", "cXHn", "AUsv", "xsnn"}
    )
    zbac_rows = _read_t3db_table(db, tbl_offsets, rangelow_map, "ZBac", {"vfEq", "ykFq", "RREB"})
    eglu_rows = _read_t3db_table(db, tbl_offsets, rangelow_map, "eGlu", {"XSWT", "dXSB", "toWX", "hSZj", "sVRt"})
    ubpc_rows = _read_t3db_table(
        db, tbl_offsets, rangelow_map, "ubPc",
        {
            "lOnr", "wBIz", "HdeP", "QbMR", "MFzJ", "dXSB", "SvcL", "kKYN", "pPaD", "CbNl",
            "KTDQ", "Zufj", "YQMS", "YVhA", "RAXG", "uGEA", "Upwy", "oUIh", "qgwv", "NDxv", "Uyza",
            "vjla", "gkKW", "AQdN", "GRkp", "ypBQ", "sNZW", "sVRt", "qFnd", "JKLp", "Kswi", "Lelh",
        }
    )

    skater_stat_fields = {
        "wBIz", "QgFs", "HJqY", "yBUg", "tEok", "QoMA", "mBef", "wZsE", "tzoh",
        "JGFa", "tPzs", "sWCm", "ndGk", "RRDb", "uSTl",
        "hFLF", "hzGi", "yqvu", "sWRi", "VREL", "rEzf", "Ttmh",
        "AdEb", "Fxkc", "qYyp", "XOqY", "DjIk",
        "EebO", "ejvH", "BBQK", "JvCD",
        "dURo", "zXqY", "NvCi", "Wcju",
        "dLlV", "VwrK", "XqhS", "ZaRf",
        "pvTO", "ytUT", "SrRz",
        "wsio", "rYOP", "Okso", "BUes",
    }
    goalie_stat_fields = {
        "wBIz", "QgFs", "HJqY", "tEok", "QoMA", "mBef", "wZsE", "tzoh",
        "JGFa", "tPzs", "sWCm", "ndGk", "RRDb", "uSTl",
        "hFLF", "dhJI", "NSSF", "vkBe",
        "lIcv", "mhsm", "qrTD", "xuje", "RNMn",
        "Bgdf", "HXim", "quhN", "PhqU",
        "HKiS", "jxLo", "dURo", "xNML", "ZaRf",
        "AdEb", "qYyp", "DjIk", "BUes", "Okso", "IkVU",
    }
    dsvy_by_gid: dict[int, dict] = {}
    if "dSvy" in tbl_offsets:
        for r in _read_t3db_table(db, tbl_offsets, rangelow_map, "dSvy", skater_stat_fields):
            dsvy_by_gid[r["wBIz"]] = r
    mhuy_by_gid: dict[int, dict] = {}
    if "mHuy" in tbl_offsets:
        for r in _read_t3db_table(db, tbl_offsets, rangelow_map, "mHuy", goalie_stat_fields):
            mhuy_by_gid[r["wBIz"]] = r

    leagues: dict[int, dict] = {}
    for r in fslk_rows:
        lid = r["aQrQ"]
        raw_name = r["vIys"]
        leagues[lid] = {
            "league_id": lid,
            "raw_name": raw_name,
            "name": format_league_name(raw_name),
            "orderid": r["XMjH"],
            "artid": r["lOnr"],
        }

    teams: dict[int, dict] = {}
    for r in kott_rows:
        tid = r["vfEq"]
        lid = r["xMjj"]
        city = r["bhQD"]
        nick = r["cXHn"]
        tname = r["AUsv"]
        abbr = r["xsnn"]
        display_name = tname or nick or city or abbr or f"Team {tid}"
        league_info = leagues.get(lid)
        teams[tid] = {
            "team_id": tid,
            "league_id": lid,
            "league_name": league_info["name"] if league_info else f"League {lid}",
            "active": r["kKYN"],
            "teamtype": r["edFE"],
            "cityname": city,
            "nickname": nick,
            "teamname": tname,
            "abbrname": abbr,
            "name": display_name,
        }

    zbac_to_gid: dict[int, int] = {r["vfEq"]: r["ykFq"] for r in zbac_rows}

    gid_to_teams: dict[int, set[int]] = {}
    team_roster_gids: dict[int, set[int]] = {}
    roster_links: list[dict] = []
    for r in eglu_rows:
        z_idx = r["XSWT"]
        tid = r["dXSB"]
        gid = zbac_to_gid.get(z_idx)
        if gid is None:
            continue
        gid_to_teams.setdefault(gid, set()).add(tid)
        team_roster_gids.setdefault(tid, set()).add(gid)
        roster_links.append({
            "key": r["toWX"],
            "playerindex": z_idx,
            "game_id": gid,
            "team_id": tid,
            "rosterstatus": r["hSZj"],
            "jersey": r["sVRt"],
        })

    players_by_pid: dict[int, dict] = {}
    valid_ubpc_rows = 0
    for r in ubpc_rows:
        fname = r["HdeP"]
        lname = r["QbMR"]
        if fname.startswith("SDB_"):
            continue
        if not lname or not any(c.isalpha() for c in lname):
            continue
        pid = r["lOnr"]
        if pid <= 0:
            continue
        valid_ubpc_rows += 1
        gid = r["wBIz"]
        bplace = r["MFzJ"]
        tids = set(gid_to_teams.get(gid, ()))
        lids = {teams[tid]["league_id"] for tid in tids if tid in teams}

        if pid not in players_by_pid:
            is_g = (gid in mhuy_by_gid) or (r["vjla"] == 4)
            stat_src = mhuy_by_gid.get(gid) if is_g else dsvy_by_gid.get(gid)
            players_by_pid[pid] = {
                "pid": pid,
                "gid": gid,
                "game_ids": [gid],
                "fname": fname,
                "lname": lname,
                "bplace": bplace,
                "full_name": f"{fname} {lname}".strip(),
                "headid": r["pPaD"],
                "headtexture": r["CbNl"],
                "is_generic": r["pPaD"] >= 50000,
                "is_goalie": is_g,
                "bio": {
                    "vjla": r["vjla"],
                    "gkKW": r["gkKW"],
                    "AQdN": r["AQdN"],
                    "GRkp": r["GRkp"],
                    "ypBQ": r["ypBQ"],
                    "sNZW": r["sNZW"],
                    "sVRt": r["sVRt"],
                    "qFnd": r["qFnd"],
                    "JKLp": r["JKLp"],
                    "Kswi": r["Kswi"],
                    "Lelh": r["Lelh"],
                },
                "stats": dict(stat_src) if stat_src else {},
                "ovr": stat_src.get("hFLF", 0) if stat_src else 0,
                "appearance": {
                    "KTDQ": r["KTDQ"],
                    "Zufj": r["Zufj"],
                    "YQMS": r["YQMS"],
                    "YVhA": r["YVhA"],
                    "RAXG": r["RAXG"],
                    "uGEA": r["uGEA"],
                    "Upwy": r["Upwy"],
                    "oUIh": r["oUIh"],
                    "qgwv": r["qgwv"],
                    "NDxv": r["NDxv"],
                    "Uyza": r["Uyza"],
                },
                "team_ids": set(tids),
                "league_ids": set(lids),
            }
        else:
            existing = players_by_pid[pid]
            if gid not in existing["game_ids"]:
                existing["game_ids"].append(gid)
            if not existing.get("stats"):
                stat_src = mhuy_by_gid.get(gid) if existing.get("is_goalie") else dsvy_by_gid.get(gid)
                if stat_src:
                    existing["stats"] = dict(stat_src)
                    existing["ovr"] = stat_src.get("hFLF", 0)
            existing["team_ids"].update(tids)
            existing["league_ids"].update(lids)

    team_roster_pids: dict[int, set[int]] = {}
    players: list[dict] = []
    for p in players_by_pid.values():
        sorted_tids = sorted(p["team_ids"])
        p["team_names"] = [teams[tid]["name"] for tid in sorted_tids if tid in teams]
        p["league_names"] = [
            leagues[lid]["name"]
            for lid in sorted(p["league_ids"], key=lambda x: leagues[x]["orderid"] if x in leagues else 999)
            if lid in leagues
        ]
        for tid in sorted_tids:
            team_roster_pids.setdefault(tid, set()).add(p["pid"])
        players.append(p)

    players.sort(key=lambda x: (x["lname"].lower(), x["fname"].lower(), x["pid"]))

    head_samples: dict[int, dict] = {}
    for p in players:
        hid = p["headid"]
        htex = p["headtexture"]
        if hid not in head_samples:
            head_samples[hid] = {
                "headid": hid,
                "headtexture": htex,
                "is_generic": p["is_generic"],
                "sample_name": p["full_name"],
                "sample_pid": p["pid"],
                "sample_pids": [p["pid"]],
                "count": 1,
            }
        else:
            head_samples[hid]["count"] += 1
            if len(head_samples[hid]["sample_pids"]) < 8:
                head_samples[hid]["sample_pids"].append(p["pid"])
    head_catalog = sorted(
        head_samples.values(),
        key=lambda x: (0 if x["is_generic"] else 1, x["headid"]),
    )

    xfactor_examples: dict[int, list[str]] = {}
    for p in sorted(players, key=lambda x: -x.get("ovr", 0)):
        st = p.get("stats") or {}
        for col in ("JGFa", "tPzs", "sWCm", "ndGk", "RRDb", "uSTl"):
            xf_id = st.get(col, 0)
            if xf_id > 0:
                lst = xfactor_examples.setdefault(xf_id, [])
                if p["full_name"] not in lst and len(lst) < 3:
                    lst.append(p["full_name"])

    return {
        "players": players,
        "head_catalog": head_catalog,
        "xfactor_examples": xfactor_examples,
        "teams": teams,
        "leagues": leagues,
        "roster_links": roster_links,
        "team_roster_gids": team_roster_gids,
        "team_roster_pids": team_roster_pids,
        "stats": {
            "ubpc_raw": len(ubpc_rows),
            "ubpc_valid": valid_ubpc_rows,
            "unique_players": len(players),
            "zbac_count": len(zbac_rows),
            "eglu_count": len(eglu_rows),
            "kott_count": len(kott_rows),
            "fslk_count": len(fslk_rows),
        },
    }


def load_roster_database(toc_path: str | None = None, root_dir: str = ROOT_DIR) -> dict:
    """Load full Player -> Team -> League database from active Chunk 185."""
    if toc_path is None:
        toc_path = os.path.join(root_dir, "game-UPDATE", "Patch", "Gen4b", "globals.toc")
    if not os.path.exists(toc_path):
        return {
            "players": [],
            "teams": {},
            "leagues": {},
            "roster_links": [],
            "team_roster_gids": {},
            "team_roster_pids": {},
            "stats": {},
        }
    is_patch, cas_idx, offset, size = resolve_chunk185_location(toc_path)
    cas_path = resolve_cas_path(is_patch, cas_idx, root_dir=root_dir)
    if not os.path.exists(cas_path):
        raise FileNotFoundError(f"Active CAS file not found: {cas_path}")
    chunk_bytes = decompress_chunk185(cas_path, offset, size)
    db = parse_chunk185_database(chunk_bytes)
    db["source"] = {"toc_path": toc_path, "cas_path": cas_path, "is_patch": is_patch, "cas_idx": cas_idx, "offset": offset, "size": size}
    return db


def load_ubpc_players() -> list[dict]:
    """Load player list from active Chunk 185 (backward-compatible wrapper)."""
    return load_roster_database()["players"]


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


def _pack_and_write_chunk185(
    chunk_bytes: bytearray | bytes,
    cas_path: str,
    cas_idx: int,
    offset: int,
    size: int,
    toc_path: str,
    bak_c185: str,
) -> None:
    cas_sz = os.path.getsize(cas_path)
    cas_tail_space = cas_sz - offset
    with open(cas_path, "rb") as f:
        f.seek(offset)
        orig_chunk = f.read(size)
        tail_after = f.read()
    can_grow_eof = cas_idx >= 2 and cas_tail_space >= size and not any(tail_after)
    max_slot = size
    if can_grow_eof:
        max_slot = cas_tail_space

    packed = None
    best_len = None

    # Reuse unchanged original CAS blocks so edits only recompress modified 256KB blocks
    try:
        orig_blocks = list(_iter_chunk_blocks(orig_chunk))
        if sum(len(u) for u, _ in orig_blocks) == len(chunk_bytes):
            reused = bytearray()
            u_off = 0
            for orig_unc, orig_blk in orig_blocks:
                blen = len(orig_unc)
                part = bytes(chunk_bytes[u_off:u_off + blen])
                u_off += blen
                if part == orig_unc:
                    reused.extend(orig_blk)
                else:
                    best_comp = min(
                        (oodle_compress_kraken(part, lvl) for lvl in (7, 8, 9)),
                        key=len,
                    )
                    codec_byte = 0x70 | ((len(best_comp) >> 16) & 0x0F)
                    c16 = len(best_comp) & 0xFFFF
                    reused.extend(struct.pack(">IBBH", len(part), 0x11, codec_byte, c16))
                    reused.extend(best_comp)
            best_len = len(reused)
            if len(reused) <= max_slot or can_grow_eof:
                packed = bytes(reused)
                max_slot = max(max_slot, len(packed))
    except Exception:
        packed = None

    if packed is None:
        for lvl in (9, 8, 7):
            cur = bytearray()
            for p in range(0, len(chunk_bytes), 262144):
                part = bytes(chunk_bytes[p:p + 262144])
                comp = oodle_compress_kraken(part, lvl)
                codec_byte = 0x70 | ((len(comp) >> 16) & 0x0F)
                c16 = len(comp) & 0xFFFF
                cur.extend(struct.pack(">IBBH", len(part), 0x11, codec_byte, c16))
                cur.extend(comp)
            if best_len is None or len(cur) < best_len:
                best_len = len(cur)
            if len(cur) <= max_slot or can_grow_eof:
                packed = bytes(cur)
                max_slot = max(max_slot, len(packed))
                break

    if packed is None:
        raise RuntimeError(f"Сжатый Chunk 185 ({best_len} Б) превышает лимит слота ({max_slot} Б)")

    with open(cas_path, "r+b") as f:
        f.seek(offset)
        f.write(packed.ljust(max_slot, b"\x00"))
        f.flush()

    if len(packed) != size:
        with open(toc_path, "rb") as f:
            toc_data = bytearray(f.read())
        old_b = struct.pack(">II", offset, size)
        new_b = struct.pack(">II", offset, len(packed))
        toc_data = toc_data.replace(old_b, new_b)
        with open(toc_path, "wb") as f:
            f.write(bytes(toc_data))
            f.flush()


def update_player_ubpc_in_chunk185(
    pid: int,
    new_fname: str | None = None,
    new_lname: str | None = None,
    new_headid: int | None = None,
    new_headtexture: int | None = None,
    appearance_updates: dict[str, int] | None = None,
    bio_updates: dict[str, int] | None = None,
    skater_stats: dict[str, int] | None = None,
    goalie_stats: dict[str, int] | None = None,
    game_ids: list[int] | None = None,
    toc_path: str | None = None,
    root_dir: str = ROOT_DIR,
) -> int:
    """Update ubPc/dSvy/mHuy records matching pid/game_ids in Chunk 185, with T3DB CRC32 and TOC sync."""
    from savedata_sync import apply_ubpc_edits_to_t3db_buffer

    if toc_path is None:
        toc_path = os.path.join(root_dir, "game-UPDATE", "Patch", "Gen4b", "globals.toc")
    is_patch, cas_idx, offset, size = resolve_chunk185_location(toc_path)
    cas_path = resolve_cas_path(is_patch, cas_idx, root_dir=root_dir)

    bak_dir = os.path.join(root_dir, "user", "mods_backup")
    os.makedirs(bak_dir, exist_ok=True)
    bak_c185 = os.path.join(bak_dir, "chunk185_orig_for_names.bin")
    if not os.path.exists(bak_c185):
        with open(cas_path, "rb") as f:
            f.seek(offset)
            with open(bak_c185, "wb") as bf:
                bf.write(f.read(size))

    chunk_bytes = bytearray(decompress_chunk185(cas_path, offset, size))
    ed: dict = {}
    if new_fname is not None:
        ed["fname"] = new_fname
    if new_lname is not None:
        ed["lname"] = new_lname
    if new_headid is not None:
        ed["headid"] = new_headid
    if new_headtexture is not None:
        ed["headtexture"] = new_headtexture
    if appearance_updates:
        ed["appearance"] = dict(appearance_updates)
    if bio_updates:
        ed["bio"] = dict(bio_updates)
    if skater_stats:
        ed["skater_stats"] = dict(skater_stats)
    if goalie_stats:
        ed["goalie_stats"] = dict(goalie_stats)
    if game_ids:
        ed["game_ids"] = list(game_ids)

    updated = apply_ubpc_edits_to_t3db_buffer(chunk_bytes, {pid: ed})
    if updated == 0:
        raise RuntimeError(f"Игрок p{pid} не найден в таблице ubPc/dSvy/mHuy")

    _pack_and_write_chunk185(chunk_bytes, cas_path, cas_idx, offset, size, toc_path, bak_c185)
    return updated


def restore_player_stats_from_backup(
    pid: int,
    is_goalie: bool,
    game_ids: list[int],
    toc_path: str | None = None,
    root_dir: str = ROOT_DIR,
) -> dict:
    """Restore original bio/dSvy/mHuy stats for pid from chunk185_orig_for_names.bin."""
    from savedata_sync import apply_ubpc_edits_to_t3db_buffer, remove_stats_edit, sync_edits_to_all_saves

    bak_c185 = os.path.join(root_dir, "user", "mods_backup", "chunk185_orig_for_names.bin")
    if not os.path.exists(bak_c185):
        raise RuntimeError("Бэкап chunk185_orig_for_names.bin не найден — характеристики ещё не менялись.")

    raw_bak = decompress_chunk185(bak_c185, 0, os.path.getsize(bak_c185))
    bak_db = parse_chunk185_database(raw_bak)
    orig_p = next((x for x in bak_db["players"] if x["pid"] == pid), None)
    if orig_p is None:
        raise RuntimeError(f"Игрок p{pid} не найден в оригинальном бэкапе Chunk 185.")

    bio_orig = dict(orig_p.get("bio") or {})
    stats_orig = {k: int(v) for k, v in (orig_p.get("stats") or {}).items() if k != "wBIz"}

    if toc_path is None:
        toc_path = os.path.join(root_dir, "game-UPDATE", "Patch", "Gen4b", "globals.toc")
    is_patch, cas_idx, offset, size = resolve_chunk185_location(toc_path)
    cas_path = resolve_cas_path(is_patch, cas_idx, root_dir=root_dir)
    chunk_bytes = bytearray(decompress_chunk185(cas_path, offset, size))

    restore_ed: dict = {"bio": bio_orig, "game_ids": list(game_ids or orig_p.get("game_ids") or [])}
    if stats_orig:
        restore_ed["goalie_stats" if is_goalie else "skater_stats"] = stats_orig

    apply_ubpc_edits_to_t3db_buffer(chunk_bytes, {pid: restore_ed})
    _pack_and_write_chunk185(chunk_bytes, cas_path, cas_idx, offset, size, toc_path, bak_c185)
    remove_stats_edit(pid)
    sync_edits_to_all_saves({pid: restore_ed}, root_dir=root_dir)
    return orig_p


def update_player_name_in_chunk185(
    pid: int,
    new_fname: str,
    new_lname: str,
    toc_path: str | None = None,
    root_dir: str = ROOT_DIR,
) -> int:
    """Backward-compatible wrapper to update player first/last name in ubPc."""
    return update_player_ubpc_in_chunk185(
        pid=pid, new_fname=new_fname, new_lname=new_lname, toc_path=toc_path, root_dir=root_dir
    )


def get_teams_for_league(
    teams: dict[int, dict],
    players: list[dict],
    league_id: int | None,
) -> list[dict]:
    """Return sorted active teams with players for league_id (or all leagues when None)."""
    team_ids_with_players: set[int] = set()
    for p in players:
        team_ids_with_players.update(p.get("team_ids", ()))

    matching = [
        t for t in teams.values()
        if t.get("active", 1) == 1
        and t["team_id"] in team_ids_with_players
        and (league_id is None or t["league_id"] == league_id)
    ]

    name_counts = Counter(t["name"] for t in matching)
    options: list[dict] = []
    for t in matching:
        if name_counts[t["name"]] > 1:
            label = f"{t['name']} ({t.get('league_name', '')})".strip()
        else:
            label = t["name"]
        options.append({
            "team_id": t["team_id"],
            "league_id": t["league_id"],
            "name": t["name"],
            "label": label,
        })

    options.sort(key=lambda item: (item["label"].lower(), item["team_id"]))
    return options


def build_filter_options(
    leagues: dict[int, dict],
    teams: dict[int, dict],
    players: list[dict],
) -> tuple[list[dict], dict[int | None, list[dict]]]:
    """Build combobox option lists for League and cascading Team dropdowns."""
    all_teams = get_teams_for_league(teams, players, None)
    active_league_ids = {t["league_id"] for t in all_teams if t["league_id"] in leagues}

    sorted_lids = sorted(
        active_league_ids,
        key=lambda lid: (leagues[lid].get("orderid", 999), leagues[lid]["name"].lower(), lid),
    )

    league_options: list[dict] = [
        {"league_id": None, "name": "Все", "label": "Все", "orderid": -1},
        {"league_id": -1, "name": "Свободные агенты / Доноры (генерик)", "label": "Свободные агенты / Доноры (генерик)", "orderid": -2},
    ]
    for lid in sorted_lids:
        lg = leagues[lid]
        league_options.append({
            "league_id": lid,
            "name": lg["name"],
            "label": lg["name"],
            "orderid": lg.get("orderid", 999),
        })

    all_team_entry = {"team_id": None, "league_id": None, "name": "Все", "label": "Все"}
    teams_by_league: dict[int | None, list[dict]] = {
        None: [all_team_entry] + all_teams,
    }
    for lid in sorted_lids:
        teams_by_league[lid] = [
            {"team_id": None, "league_id": lid, "name": "Все", "label": "Все"}
        ] + get_teams_for_league(teams, players, lid)

    return league_options, teams_by_league


def filter_players(
    players: list[dict],
    modified_meta: dict,
    league_id: int | None,
    team_id: int | None,
    query: str,
    only_modified: bool,
) -> list[dict]:
    """Filter players jointly by league, team, search query, and modified status."""
    q = (query or "").strip().lower()
    result: list[dict] = []
    for p in players:
        is_mod = str(p["pid"]) in modified_meta
        if only_modified and not is_mod:
            continue
        if league_id == -1:
            if p.get("team_ids") or not p.get("is_generic", True):
                continue
        elif league_id is not None and league_id not in p.get("league_ids", ()):
            continue
        if team_id is not None and team_id not in p.get("team_ids", ()):
            continue
        if q:
            in_name = q in p["full_name"].lower()
            in_pid = q in str(p["pid"])
            in_bplace = q in p.get("bplace", "").lower()
            in_teams = any(q in tname.lower() for tname in p.get("team_names", ()))
            if not (in_name or in_pid or in_bplace or in_teams):
                continue
        result.append(p)
    return result


def scan_portrait_slots(force_refresh: bool = False) -> dict[int, dict]:
    """Index all playerportraits/p<ID> 512x352 (180224B) slots across UPDATE and Data."""
    if not force_refresh and os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            return {int(k): v for k, v in raw.items()}
        except Exception:
            pass

    portraits: dict[int, dict] = {}
    pat = re.compile(rb"playerportraits/p(\d+)\x00")
    roots = [
        os.path.join(ROOT_DIR, "game-UPDATE", "Patch", "Gen4b", "superbundlelayout", "nhl_installpackage_02"),
        os.path.join(ROOT_DIR, "game", "Data", "Gen4b", "superbundlelayout", "nhl_installpackage_02"),
    ]
    for root in roots:
        if not os.path.exists(root):
            continue
        for fn in sorted(os.listdir(root)):
            if not fn.endswith(".cas"):
                continue
            fp = os.path.join(root, fn)
            with open(fp, "rb") as f:
                buf = f.read()
            for m in pat.finditer(buf):
                pid = int(m.group(1))
                if pid in portraits:
                    continue
                win_start = m.end()
                win = buf[win_start:win_start + 2048]
                rel = win.find(b"\x00\x02\xc0\x00")
                if rel != -1:
                    blk_off = win_start + rel
                    unc, flag_hi, codec, c16 = struct.unpack(">IBBH", buf[blk_off:blk_off + 8])
                    if unc == 180224 and (codec & 0xF0) == 0x70:
                        comp = ((codec & 0x0F) << 16) | c16
                        if 500 < comp < 180224:
                            portraits[pid] = {
                                "cas": fp,
                                "offset": blk_off,
                                "size": 8 + comp,
                            }

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in portraits.items()}, f, indent=2)
    return portraits


def read_slot_bytes(slot: dict) -> bytes:
    with open(slot["cas"], "rb") as f:
        f.seek(slot["offset"])
        return f.read(slot["size"])


def write_slot_bytes(slot: dict, data: bytes) -> None:
    assert len(data) == slot["size"]
    with open(slot["cas"], "r+b") as f:
        f.seek(slot["offset"])
        f.write(data)
        f.flush()
    verify = read_slot_bytes(slot)
    if sha1_hex(verify) != sha1_hex(data):
        raise RuntimeError("SHA-1 verification failed after writing to .cas!")


def decode_slot_to_image(slot: dict) -> Image.Image:
    blk = read_slot_bytes(slot)
    unc, flag_hi, codec, c16 = struct.unpack(">IBBH", blk[:8])
    comp = ((codec & 0x0F) << 16) | c16
    raw = oodle_decompress(blk[8:8 + comp], unc)
    lin = pyswizzle.ps4_deswizzle(raw, (512, 352), (4, 4), 16)
    return decode_bc3_linear(lin, 512, 352)


def scan_appearance_icons(force_refresh: bool = False) -> dict[str, dict[str, dict]]:
    """Index 164x164 / 168x168 in-game creationzone appearance icons from cas_02.cas."""
    if not force_refresh and os.path.exists(APPEARANCE_CACHE_PATH):
        try:
            with open(APPEARANCE_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if len(data.get("hairstyle", {})) >= 20 and len(data.get("heads", {})) >= 100:
                return data
        except Exception:
            pass

    icons: dict[str, dict[str, dict]] = {}
    pat = re.compile(
        rb"ui/textures/common/creationzone/appearance/"
        rb"(heads|hairstyle|haircolor|eyecolour|eyebrowstyle|beardstyle|beardcolour)/"
        rb"([a-z0-9_]+)\x00"
    )
    roots = [
        os.path.join(ROOT_DIR, "game-UPDATE", "Patch", "Gen4b", "superbundlelayout", "nhl_installpackage_02"),
        os.path.join(ROOT_DIR, "game", "Data", "Gen4b", "superbundlelayout", "nhl_installpackage_02"),
    ]
    for root in roots:
        if not os.path.exists(root):
            continue
        for fn in sorted(os.listdir(root)):
            if not fn.endswith(".cas"):
                continue
            fp = os.path.join(root, fn)
            with open(fp, "rb") as f:
                buf = f.read()
            for m in pat.finditer(buf):
                cat = m.group(1).decode("ascii")
                raw_key = m.group(2).decode("ascii")
                if "_launch_" in raw_key or "_brt" in raw_key:
                    continue
                # Extract trailing numeric ID (e.g. "head60081" -> "60081", "17" -> "17")
                num_m = re.search(r"(\d+)$", raw_key)
                if not num_m:
                    continue
                key_id = num_m.group(1)
                if key_id in icons.get(cat, {}):
                    continue
                win = buf[m.start():m.start() + 2048]
                idx, w, h = 0, 0, 0
                while True:
                    k = win.find(b"\x8c\x06", idx)
                    if k == -1:
                        break
                    idx = k + 2
                    if k >= 8:
                        u, _fl, co, c16 = struct.unpack(">IBBH", win[k - 8:k])
                        c = ((co & 0x0F) << 16) | c16
                        if (co & 0xF0) == 0x70 and c > 10:
                            if u == 132:
                                try:
                                    h132 = oodle_decompress(buf[m.start() + k:m.start() + k + c], 132)
                                    w, h = struct.unpack("<HH", h132[22:26])
                                except Exception:
                                    w, h = 0, 0
                            elif u > 1000 and w > 0:
                                icons.setdefault(cat, {})[key_id] = {
                                    "cas": fp,
                                    "offset": m.start() + k - 8,
                                    "size": 8 + c,
                                    "w": w,
                                    "h": h,
                                    "unc": u,
                                }
                                break

    with open(APPEARANCE_CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(icons, f, indent=2)
    return icons


def decode_appearance_icon(icon_info: dict) -> Image.Image:
    with open(icon_info["cas"], "rb") as f:
        f.seek(icon_info["offset"])
        blk = f.read(icon_info["size"])
    unc, _fl, codec, c16 = struct.unpack(">IBBH", blk[:8])
    comp = ((codec & 0x0F) << 16) | c16
    raw = oodle_decompress(blk[8:8 + comp], unc)
    w, h = icon_info["w"], icon_info["h"]
    swz = (192, 192) if unc == 36864 else (((w + 63) // 64) * 64, ((h + 63) // 64) * 64)
    lin = pyswizzle.ps4_deswizzle(raw, swz, (4, 4), 16)
    return decode_bc3_linear(lin, swz[0], swz[1]).crop((0, 0, w, h))


def get_backup_path(pid: int) -> str:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    p = os.path.join(BACKUP_DIR, f"p{pid}_orig.bin")
    if pid == 25291 and not os.path.exists(p) and os.path.exists(LEGACY_MATT_BAK):
        with open(LEGACY_MATT_BAK, "rb") as src, open(p, "wb") as dst:
            dst.write(src.read())
    return p


def get_meta_path() -> str:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    return os.path.join(BACKUP_DIR, "modified_index.json")


def load_modified_meta() -> dict[str, dict]:
    mp = get_meta_path()
    if os.path.exists(mp):
        try:
            with open(mp, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_modified_meta(meta: dict[str, dict]) -> None:
    with open(get_meta_path(), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


class HeadshotManagerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("NHL 24 PC — Менеджер модов (Портреты / Геймфейсы / Характеристики / Логотипы / Арена)")
        self.root.geometry("1440x880")
        self.root.configure(bg="#111622")

        self.players: list[dict] = []
        self.leagues: dict[int, dict] = {}
        self.teams: dict[int, dict] = {}
        self.portraits: dict[int, dict] = {}
        self.matched_players: list[dict] = []
        self.filtered_players: list[dict] = []
        self.league_options: list[dict] = [{"league_id": None, "name": "Все", "label": "Все"}]
        self.teams_by_league: dict[int | None, list[dict]] = {
            None: [{"team_id": None, "league_id": None, "name": "Все", "label": "Все"}]
        }
        self.team_options: list[dict] = self.teams_by_league[None]
        self.modified_meta: dict[str, dict] = load_modified_meta()
        self.selected_player: dict | None = None
        self._pinned_headid: int | None = None

        # Interactive Editor State (512x352 target coordinate space)
        self.source_img: Image.Image | None = None
        self.source_path: str | None = None
        self.offset_x: float = 0.0
        self.offset_y: float = 0.0
        self.zoom_scale: float = 1.0
        self.drag_start_x: float = 0.0
        self.drag_start_y: float = 0.0
        self.is_dragging: bool = False

        self._build_ui()
        self._load_data_async(force_refresh=False)

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#111622")
        style.configure("TLabel", background="#111622", foreground="#E5E9F0", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#111622", foreground="#FFFFFF", font=("Segoe UI", 14, "bold"))
        style.configure("Muted.TLabel", background="#111622", foreground="#8F9BB3", font=("Segoe UI", 9))
        style.configure(
            "Dark.TCombobox",
            fieldbackground="#0D111A",
            background="#253047",
            foreground="#FFFFFF",
            arrowcolor="#D8DEE9",
            bordercolor="#253047",
            lightcolor="#253047",
            darkcolor="#253047",
            selectbackground="#0D111A",
            selectforeground="#FFFFFF",
            padding=4,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", "#0D111A"), ("disabled", "#111622")],
            foreground=[("readonly", "#FFFFFF"), ("disabled", "#6C7A96")],
            background=[("active", "#2E3A54"), ("pressed", "#2E3A54")],
            selectbackground=[("readonly", "#0D111A")],
            selectforeground=[("readonly", "#FFFFFF")],
        )
        self.root.option_add("*TCombobox*Listbox.background", "#0D111A")
        self.root.option_add("*TCombobox*Listbox.foreground", "#E5E9F0")
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#2E6F40")
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")
        self.root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 10))

        top = tk.Frame(self.root, bg="#161D2E", pady=10, padx=16)
        top.pack(fill=tk.X)
        tk.Label(top, text="NHL 24 PC — Менеджер модов", bg="#161D2E", fg="#FFFFFF", font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT)
        self.status_lbl = tk.Label(top, text="Загрузка базы...", bg="#161D2E", fg="#A3BE8C", font=("Segoe UI", 10))
        self.status_lbl.pack(side=tk.RIGHT)

        style.configure("Dark.TNotebook", background="#111622", borderwidth=0)
        style.configure("Dark.TNotebook.Tab", background="#1B2336", foreground="#C8D3E6", padding=[16, 8], font=("Segoe UI", 10, "bold"))
        style.map("Dark.TNotebook.Tab", background=[("selected", "#2E6F40")], foreground=[("selected", "#FFFFFF")])

        self.notebook = ttk.Notebook(self.root, style="Dark.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True)

        portraits_tab = tk.Frame(self.notebook, bg="#111622")
        self.notebook.add(portraits_tab, text="  Портреты игроков  ")

        from logos_manager import LogosTab
        from arena_manager import ArenaTab
        from gameface_manager import GamefaceTab
        from stats_manager import StatsTab
        self.gameface_tab = GamefaceTab(self.notebook, on_select_headid=self._jump_to_donor_headid)
        self.logos_tab = LogosTab(self.notebook)
        self.arena_tab = ArenaTab(self.notebook)
        self.stats_tab = StatsTab(
            self.notebook,
            on_jump_to_portrait=self._jump_to_portrait_from_stats,
            on_player_bio_updated=self._on_stats_updated,
        )
        self.notebook.add(self.gameface_tab, text="  Геймфейсы (3D-лица)  ")
        self.notebook.add(self.logos_tab, text="  Логотипы клуба  ")
        self.notebook.add(self.arena_tab, text="  Арена (Борта)  ")
        self.notebook.add(self.stats_tab, text="  Характеристики / Статы  ")

        main = tk.Frame(portraits_tab, bg="#111622", padx=14, pady=12)
        main.pack(fill=tk.BOTH, expand=True)

        # Left column: League/Team Filters + Search + Player List
        left = tk.Frame(main, bg="#161D2E", width=380, padx=10, pady=10)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)

        filters_frame = tk.Frame(left, bg="#161D2E")
        filters_frame.pack(fill=tk.X, pady=(0, 4))
        filters_frame.columnconfigure(1, weight=1)

        tk.Label(filters_frame, text="Лига:", bg="#161D2E", fg="#D8DEE9", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 8), pady=(0, 8)
        )
        self.league_var = tk.StringVar(value="Все")
        self.league_combo = ttk.Combobox(
            filters_frame,
            textvariable=self.league_var,
            values=["Все"],
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 10),
        )
        self.league_combo.grid(row=0, column=1, sticky="ew", pady=(0, 8))
        self.league_combo.current(0)
        self.league_combo.bind("<<ComboboxSelected>>", self._on_league_changed)

        tk.Label(filters_frame, text="Команда:", bg="#161D2E", fg="#D8DEE9", font=("Segoe UI", 10, "bold")).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=(0, 8)
        )
        self.team_var = tk.StringVar(value="Все")
        self.team_combo = ttk.Combobox(
            filters_frame,
            textvariable=self.team_var,
            values=["Все"],
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 10),
        )
        self.team_combo.grid(row=1, column=1, sticky="ew", pady=(0, 8))
        self.team_combo.current(0)
        self.team_combo.bind("<<ComboboxSelected>>", lambda _e: self._apply_filter())

        tk.Label(left, text="Поиск игрока (имя, фамилия, ID):", bg="#161D2E", fg="#D8DEE9", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._apply_filter())
        search_entry = tk.Entry(left, textvariable=self.search_var, bg="#0D111A", fg="#FFFFFF", insertbackground="#FFFFFF", font=("Segoe UI", 11), relief=tk.FLAT)
        search_entry.pack(fill=tk.X, pady=(4, 8), ipady=5)

        filter_row = tk.Frame(left, bg="#161D2E")
        filter_row.pack(fill=tk.X, pady=(0, 8))
        self.only_mod_var = tk.BooleanVar(value=False)
        chk = tk.Checkbutton(
            filter_row, text="Только заменённые", variable=self.only_mod_var, command=self._apply_filter,
            bg="#161D2E", fg="#E5E9F0", selectcolor="#0D111A", activebackground="#161D2E", activeforeground="#FFFFFF", font=("Segoe UI", 9)
        )
        chk.pack(side=tk.LEFT)
        tk.Button(
            filter_row, text="Обновить индекс", command=lambda: self._load_data_async(force_refresh=True),
            bg="#253047", fg="#E5E9F0", relief=tk.FLAT, padx=8, pady=2, font=("Segoe UI", 9), cursor="hand2"
        ).pack(side=tk.RIGHT)

        list_frame = tk.Frame(left, bg="#0D111A")
        list_frame.pack(fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(list_frame)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = tk.Listbox(
            list_frame, yscrollcommand=sb.set, bg="#0D111A", fg="#E5E9F0",
            selectbackground="#2E6F40", selectforeground="#FFFFFF",
            font=("Consolas", 10), relief=tk.FLAT, activestyle="none"
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select_player)

        # Right column: Player Info + Previews + Interactive Editor + Actions
        right = tk.Frame(main, bg="#111622", padx=14)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.player_title = tk.Label(right, text="Выберите игрока из списка слева", bg="#111622", fg="#FFFFFF", font=("Segoe UI", 15, "bold"))
        self.player_title.pack(anchor="w")
        self.player_sub = tk.Label(right, text="Загрузите PNG: перетаскивайте мышью (Drag) и масштабируйте колёсиком (Zoom)", bg="#111622", fg="#8F9BB3", font=("Segoe UI", 10))
        self.player_sub.pack(anchor="w", pady=(2, 8))

        name_row = tk.Frame(right, bg="#161D2E", padx=10, pady=6)
        name_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(name_row, text="Имя:", bg="#161D2E", fg="#C8D3E6", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        self.fname_var = tk.StringVar()
        tk.Entry(name_row, textvariable=self.fname_var, width=18, bg="#0D111A", fg="#FFFFFF", insertbackground="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 12), ipady=3)
        tk.Label(name_row, text="Фамилия:", bg="#161D2E", fg="#C8D3E6", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        self.lname_var = tk.StringVar()
        tk.Entry(name_row, textvariable=self.lname_var, width=20, bg="#0D111A", fg="#FFFFFF", insertbackground="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 12), ipady=3)
        self.btn_save_name = tk.Button(
            name_row, text="Сохранить имя", command=self._save_player_name,
            bg="#2E5984", fg="#FFFFFF", relief=tk.FLAT, padx=10, pady=3, font=("Segoe UI", 9, "bold"), cursor="hand2", state=tk.DISABLED
        )
        self.btn_save_name.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_open_stats = tk.Button(
            name_row, text="Статы / OVR →", command=self._jump_to_stats_from_portrait,
            bg="#7C3AED", fg="#FFFFFF", relief=tk.FLAT, padx=10, pady=3, font=("Segoe UI", 9, "bold"), cursor="hand2", state=tk.DISABLED
        )
        self.btn_open_stats.pack(side=tk.LEFT)

        head_row = tk.Frame(right, bg="#161D2E", padx=10, pady=6)
        head_row.pack(fill=tk.X, pady=(0, 6))
        tk.Label(head_row, text="3D-голова (headid):", bg="#161D2E", fg="#C8D3E6", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 6))
        self.head_var = tk.StringVar()
        self.head_combo = ttk.Combobox(
            head_row, textvariable=self.head_var, values=[], width=44, style="Dark.TCombobox", font=("Segoe UI", 9)
        )
        self.head_combo.pack(side=tk.LEFT, padx=(0, 12))
        self.head_combo.bind("<<ComboboxSelected>>", self._on_head_combo_changed)
        self.head_combo.bind("<Return>", self._on_head_combo_changed)
        self.btn_save_head = tk.Button(
            head_row, text="Сохранить голову и внешность", command=self._save_player_head,
            bg="#2E5984", fg="#FFFFFF", relief=tk.FLAT, padx=10, pady=3, font=("Segoe UI", 9, "bold"), cursor="hand2", state=tk.DISABLED
        )
        self.btn_save_head.pack(side=tk.LEFT)

        app_frame = tk.Frame(right, bg="#161D2E", padx=10, pady=6)
        app_frame.pack(fill=tk.X, pady=(0, 8))
        self.app_vars: dict[str, tk.StringVar] = {}
        self.app_combos: dict[str, ttk.Combobox] = {}
        app_specs = [
            ("KTDQ", "Кожа:", [str(i) for i in range(1, 11)], 0, 0, 5),
            ("Zufj", "Глаза:", [EYE_COLOR_NAMES[i] for i in range(0, 7)], 0, 2, 16),
            ("RAXG", "Волосы:", [HAIR_STYLE_NAMES[-1]], 0, 4, 22),
            ("uGEA", "Цвет волос:", [HAIR_COLOR_NAMES[i] for i in range(0, 14)], 0, 6, 18),
            ("YQMS", "Брови:", [str(i) for i in range(0, 9)] + [str(i) for i in range(100, 104)], 1, 0, 5),
            ("YVhA", "Цвет бровей:", [HAIR_COLOR_NAMES[i] for i in range(0, 14)], 1, 2, 16),
            ("Upwy", "Борода:", [BEARD_STYLE_NAMES[i] for i in (0, 1, 2, 3, 4, 5, 6, 9, 10, 11)], 1, 4, 18),
            ("oUIh", "Цвет бороды:", [HAIR_COLOR_NAMES[i] for i in range(0, 14)], 1, 6, 18),
            ("qgwv", "Длина:", [str(i) for i in range(0, 5)], 1, 8, 4),
        ]
        for key, lbl_txt, vals, r_idx, c_idx, w_ch in app_specs:
            tk.Label(app_frame, text=lbl_txt, bg="#161D2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(
                row=r_idx, column=c_idx, sticky="w", padx=(0, 4), pady=2
            )
            var = tk.StringVar()
            cb = ttk.Combobox(
                app_frame, textvariable=var, values=vals, width=w_ch,
                state="readonly", style="Dark.TCombobox", font=("Segoe UI", 8)
            )
            cb.grid(row=r_idx, column=c_idx + 1, sticky="w", padx=(0, 10), pady=2)
            if key in ("RAXG", "uGEA", "Zufj", "YQMS", "YVhA", "Upwy", "oUIh"):
                cb.bind("<<ComboboxSelected>>", lambda _e, k=key: self._on_app_combo_changed(k))
            self.app_vars[key] = var
            self.app_combos[key] = cb

        previews = tk.Frame(right, bg="#111622")
        previews.pack(fill=tk.X, pady=4)

        # Current in-game portrait
        cur_box = tk.Frame(previews, bg="#161D2E", padx=8, pady=8)
        cur_box.pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(cur_box, text="Текущий портрет в игре", bg="#161D2E", fg="#D8DEE9", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.cur_canvas = tk.Canvas(cur_box, width=320, height=220, bg="#0D111A", highlightthickness=0)
        self.cur_canvas.pack()

        # Interactive Editor Canvas (320x220 preview for 512x352 target)
        edit_box = tk.Frame(previews, bg="#161D2E", padx=8, pady=8)
        edit_box.pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(edit_box, text="Интерактивный редактор фрейма (Drag & Zoom)", bg="#161D2E", fg="#A3BE8C", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.edit_canvas = tk.Canvas(edit_box, width=320, height=220, bg="#0D111A", highlightthickness=0, cursor="fleur")
        self.edit_canvas.pack()

        # Selected 3D head preview (sample player's portrait)
        head_box = tk.Frame(previews, bg="#161D2E", padx=8, pady=8)
        head_box.pack(side=tk.LEFT)
        self.head_prev_lbl = tk.Label(head_box, text="Превью выбранной головы", bg="#161D2E", fg="#88C0D0", font=("Segoe UI", 9, "bold"))
        self.head_prev_lbl.pack(anchor="w", pady=(0, 4))
        self.head_prev_canvas = tk.Canvas(head_box, width=256, height=220, bg="#0D111A", highlightthickness=0)
        self.head_prev_canvas.pack()

        # Bind mouse events for drag and zoom
        self.edit_canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.edit_canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.edit_canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.edit_canvas.bind("<MouseWheel>", self._on_mouse_wheel)  # Windows
        self.edit_canvas.bind("<Button-4>", lambda e: self._zoom(1.08))  # Linux up
        self.edit_canvas.bind("<Button-5>", lambda e: self._zoom(0.92))  # Linux down

        # Hint & Editor controls
        ctrl_row = tk.Frame(right, bg="#111622")
        ctrl_row.pack(fill=tk.X, pady=(6, 4))
        self.png_info_lbl = tk.Label(ctrl_row, text="Файл не выбран (нажмите 'Выбрать PNG')", bg="#111622", fg="#8F9BB3", font=("Segoe UI", 9))
        self.png_info_lbl.pack(side=tk.LEFT)

        tk.Button(
            ctrl_row, text="Сбросить позицию", command=self._reset_transform,
            bg="#253047", fg="#D8DEE9", relief=tk.FLAT, padx=8, pady=2, font=("Segoe UI", 8), cursor="hand2"
        ).pack(side=tk.RIGHT)
        tk.Button(
            ctrl_row, text="Прижать к низу", command=self._align_to_bottom,
            bg="#253047", fg="#D8DEE9", relief=tk.FLAT, padx=8, pady=2, font=("Segoe UI", 8), cursor="hand2"
        ).pack(side=tk.RIGHT, padx=6)

        # Action Buttons
        btns = tk.Frame(right, bg="#111622")
        btns.pack(fill=tk.X, pady=8)

        self.btn_pick = tk.Button(
            btns, text="1. Выбрать PNG (любой)", command=self._pick_png,
            bg="#2E5984", fg="#FFFFFF", relief=tk.FLAT, padx=14, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2"
        )
        self.btn_pick.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_install = tk.Button(
            btns, text="2. Установить портрет", command=self._install_portrait,
            bg="#2E7D32", fg="#FFFFFF", relief=tk.FLAT, padx=14, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2", state=tk.DISABLED
        )
        self.btn_install.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_restore = tk.Button(
            btns, text="Восстановить оригинал", command=self._restore_selected,
            bg="#8B3A3A", fg="#FFFFFF", relief=tk.FLAT, padx=14, pady=8, font=("Segoe UI", 10), cursor="hand2", state=tk.DISABLED
        )
        self.btn_restore.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_restore_all = tk.Button(
            btns, text="Откатить всех", command=self._restore_all,
            bg="#3B4252", fg="#E5E9F0", relief=tk.FLAT, padx=12, pady=8, font=("Segoe UI", 10), cursor="hand2"
        )
        self.btn_restore_all.pack(side=tk.RIGHT)

        self.btn_sync_saves = tk.Button(
            btns, text="Синхронизировать в сейвы", command=self._sync_all_saves,
            bg="#4C566A", fg="#FFFFFF", relief=tk.FLAT, padx=12, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2"
        )
        self.btn_sync_saves.pack(side=tk.RIGHT, padx=(0, 8))

        note = tk.Label(
            right,
            text="Управление во фрейме: Зажмите ЛКМ и двигайте фото в любую сторону. Колёсико мыши — масштаб (Zoom).\n"
                 "Нижняя белая плашка показывает точную нижнюю линию посадки плеч в игре. При нажатии 'Установить' фрейм кадрируется в 512×352.",
            bg="#111622", fg="#6C7A96", font=("Segoe UI", 9), justify=tk.LEFT
        )
        note.pack(anchor="w", pady=(10, 0))

        # Render initial empty frame
        self._render_edit_preview()

    def _load_data_async(self, force_refresh: bool):
        self.status_lbl.config(text="Индексация игроков и портретов...", fg="#EBCB8B")

        def worker():
            try:
                db = load_roster_database()
                players = db["players"]
                portraits = scan_portrait_slots(force_refresh=force_refresh)
                app_icons = scan_appearance_icons(force_refresh=force_refresh)
                matched = [p for p in players if p["pid"] in portraits]
                if 25291 in portraits and "25291" not in self.modified_meta:
                    bak = get_backup_path(25291)
                    if os.path.exists(bak):
                        cur_sha = sha1_hex(read_slot_bytes(portraits[25291]))
                        with open(bak, "rb") as bf:
                            bak_sha = sha1_hex(bf.read())
                        if cur_sha != bak_sha:
                            self.modified_meta["25291"] = {"name": "Matt Murray", "sha1": cur_sha}
                            save_modified_meta(self.modified_meta)
                self.root.after(0, lambda: self._on_data_loaded(db, portraits, matched, app_icons))
            except Exception as e:
                self.root.after(0, lambda: self.status_lbl.config(text=f"Ошибка: {e}", fg="#BF616A"))

        threading.Thread(target=worker, daemon=True).start()

    def _get_selected_league_id(self) -> int | None:
        idx = self.league_combo.current()
        if 0 <= idx < len(self.league_options):
            return self.league_options[idx]["league_id"]
        return None

    def _get_selected_team_id(self) -> int | None:
        idx = self.team_combo.current()
        if 0 <= idx < len(self.team_options):
            return self.team_options[idx]["team_id"]
        return None

    def _update_team_combobox(self, preserve_team_id: int | None = None):
        league_id = self._get_selected_league_id()
        self.team_options = self.teams_by_league.get(
            league_id,
            [{"team_id": None, "league_id": league_id, "name": "Все", "label": "Все"}],
        )
        self.team_combo["values"] = [opt["label"] for opt in self.team_options]
        target_idx = 0
        if preserve_team_id is not None:
            for i, opt in enumerate(self.team_options):
                if opt["team_id"] == preserve_team_id:
                    target_idx = i
                    break
        self.team_combo.current(target_idx)

    def _on_league_changed(self, _event=None):
        self._update_team_combobox(preserve_team_id=None)
        self._apply_filter()

    def _on_data_loaded(self, db: dict, portraits: dict[int, dict], matched: list[dict], app_icons: dict | None = None):
        prev_league_id = self._get_selected_league_id()
        prev_team_id = self._get_selected_team_id()

        self.players = db["players"]
        self.leagues = db["leagues"]
        self.teams = db["teams"]
        self.portraits = portraits
        self.appearance_icons = app_icons or {}
        self.matched_players = matched
        self.players_by_pid = {p["pid"]: p for p in self.players}
        self.head_catalog = {h["headid"]: h for h in db.get("head_catalog", [])}
        for h in self.head_catalog.values():
            best_pid = next((sp for sp in h.get("sample_pids", []) if sp in portraits and str(sp) not in self.modified_meta), None)
            if best_pid is None:
                best_pid = next((sp for sp in h.get("sample_pids", []) if sp in portraits), None)
            h["preview_pid"] = best_pid
            if best_pid and best_pid in self.players_by_pid:
                h["sample_name"] = self.players_by_pid[best_pid]["full_name"]
        self.head_combo["values"] = [
            f"{h['headid']} ({'генерик' if h['is_generic'] else 'геймфейс'}, {h['sample_name']}, x{h['count']})"
            for h in db.get("head_catalog", [])
        ]
        hair_players: dict[int, list[dict]] = {}
        for p in self.players:
            r = p.get("appearance", {}).get("RAXG", -1)
            if r >= 0:
                hair_players.setdefault(r, []).append(p)
        self.hair_labels = {-1: HAIR_STYLE_NAMES[-1]}
        self.hair_preview_pids: dict[int, int] = {}
        for r in sorted(hair_players.keys()):
            plist = hair_players[r]
            best_p = next((x for x in plist if x["pid"] in portraits and str(x["pid"]) not in self.modified_meta), None)
            if best_p is None:
                best_p = next((x for x in plist if x["pid"] in portraits), None)
            self.hair_labels[r] = HAIR_STYLE_NAMES.get(r, f"{r} (Причёска {r})")
            if best_p is not None:
                self.hair_preview_pids[r] = best_p["pid"]
        self.app_combos["RAXG"]["values"] = [self.hair_labels[k] for k in sorted(self.hair_labels.keys())]
        if hasattr(self, "gameface_tab"):
            self.gameface_tab.set_head_owners(self.players)

        self.league_options, self.teams_by_league = build_filter_options(
            self.leagues, self.teams, self.matched_players
        )
        self.league_combo["values"] = [opt["label"] for opt in self.league_options]
        league_idx = 0
        if prev_league_id is not None:
            for i, opt in enumerate(self.league_options):
                if opt["league_id"] == prev_league_id:
                    league_idx = i
                    break
        self.league_combo.current(league_idx)
        self._update_team_combobox(preserve_team_id=prev_team_id)

        self.status_lbl.config(text=f"Готово: {len(matched)} игроков с 512×352 портретами", fg="#A3BE8C")
        self._apply_filter()
        if hasattr(self, "stats_tab"):
            self.stats_tab.set_database(db, self.league_options, self.teams_by_league)

    def _apply_filter(self):
        q = self.search_var.get()
        only_mod = self.only_mod_var.get()
        league_id = self._get_selected_league_id()
        team_id = self._get_selected_team_id()

        self.filtered_players = filter_players(
            self.matched_players,
            self.modified_meta,
            league_id,
            team_id,
            q,
            only_mod,
        )
        self.listbox.delete(0, tk.END)
        for p in self.filtered_players:
            is_mod = str(p["pid"]) in self.modified_meta
            mark = "[MOD] " if is_mod else "      "
            self.listbox.insert(tk.END, f"{mark}p{p['pid']:<5d} | {p['full_name']}")

    def _format_player_teams(self, player: dict) -> str:
        tids = sorted(player.get("team_ids", ()))
        if not tids:
            return "Без команды"
        active_teams = [self.teams[tid] for tid in tids if tid in self.teams and self.teams[tid].get("active", 1) == 1]
        chosen = active_teams if active_teams else [self.teams[tid] for tid in tids if tid in self.teams]
        if not chosen:
            return "Без команды"
        if len(chosen) == 1:
            t = chosen[0]
            return f"{t['name']} ({t['league_name']})"
        shown = ", ".join(t["name"] for t in chosen[:2])
        if len(chosen) > 2:
            shown += f" (+{len(chosen) - 2})"
        return shown

    def _render_card_preview(self, canvas: tk.Canvas, img: Image.Image | None, attr_name: str, cw: int = 320, ch: int = 220):
        bg = Image.new("RGBA", (cw, ch), (14, 72, 46, 255))
        draw = ImageDraw.Draw(bg)
        bar_h = int(round(32 * (ch / 220.0)))
        draw.rectangle([0, ch - bar_h, cw, ch], fill=(240, 244, 248, 255))
        if img is not None:
            thumb = img.resize((cw, ch), Image.LANCZOS)
            bg.alpha_composite(thumb)
        tk_img = ImageTk.PhotoImage(bg)
        setattr(self, attr_name, tk_img)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=tk_img)

    def _render_icon_preview(self, img: Image.Image | None):
        bg = Image.new("RGBA", (256, 220), (13, 17, 26, 255))
        if img is not None:
            im = img.convert("RGBA")
            im.thumbnail((220, 200), Image.LANCZOS)
            bg.alpha_composite(im, ((256 - im.width) // 2, (220 - im.height) // 2))
        tk_img = ImageTk.PhotoImage(bg)
        self._head_prev_tk_img = tk_img
        self.head_prev_canvas.delete("all")
        self.head_prev_canvas.create_image(0, 0, anchor="nw", image=tk_img)

    def _apply_headid_to_ui(self, headid: int):
        h_entry = getattr(self, "head_catalog", {}).get(headid)
        if h_entry:
            self.head_var.set(
                f"{headid} ({'генерик' if h_entry['is_generic'] else 'геймфейс'}, {h_entry['sample_name']}, x{h_entry['count']})"
            )
        else:
            prefix = f"{headid} "
            matched = next((v for v in self.head_combo["values"] if v.startswith(prefix)), None)
            self.head_var.set(matched if matched else str(headid))
        hl = getattr(self, "hair_labels", {})
        if headid < 50000:
            self.app_vars["RAXG"].set(hl.get(-1, "-1 (геймфейс)"))
        elif self.app_vars["RAXG"].get().startswith("-1"):
            self.app_vars["RAXG"].set(hl.get(0, "0"))
        self._update_head_preview(headid)

    def _jump_to_stats_from_portrait(self):
        if not self.selected_player or not hasattr(self, "stats_tab"):
            return
        self.notebook.select(self.stats_tab)
        self.stats_tab.select_player_by_pid(self.selected_player["pid"])

    def _jump_to_portrait_from_stats(self, pid: int):
        self.notebook.select(0)
        idx = next((i for i, p in enumerate(self.filtered_players) if p["pid"] == pid), None)
        if idx is None:
            self.search_var.set("")
            self.only_mod_var.set(False)
            if self.league_options:
                self.league_combo.current(0)
                self._update_team_combobox()
            self._apply_filter()
            idx = next((i for i, p in enumerate(self.filtered_players) if p["pid"] == pid), None)
        if idx is not None:
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(idx)
            self.listbox.see(idx)
            self._on_select_player()
        else:
            messagebox.showinfo("Нет портрета", f"У игрока p{pid} нет портретного слота 512×352 в списке.")

    def _on_stats_updated(self, updated_p: dict):
        self.status_lbl.config(
            text=f"Характеристики {updated_p['full_name']} (OVR {updated_p.get('ovr', 0)}) обновлены в базе и сейвах!",
            fg="#A3BE8C",
        )

    def _jump_to_donor_headid(self, headid: int):
        """Switch to Portraits tab, pin target headid across donor selection, and pre-select it."""
        self.notebook.select(0)
        self._pinned_headid = int(headid)
        if self.selected_player is None:
            donor_label = "Свободные агенты / Доноры (генерик)"
            if donor_label in list(self.league_combo["values"]):
                self.league_var.set(donor_label)
                self._on_league_changed()
        self._apply_headid_to_ui(self._pinned_headid)
        if self.selected_player is not None:
            self.status_lbl.config(
                text=f"Зафиксирована голова headid={headid} для p{self.selected_player['pid']} — нажмите «Сохранить голову» или выберите другого донора.",
                fg="#A3BE8C",
            )
        else:
            self.status_lbl.config(
                text=f"Зафиксирована голова headid={headid} из вкладки «Геймфейсы» — выберите игрока-донора слева и нажмите «Сохранить голову».",
                fg="#A3BE8C",
            )

    def _update_head_preview(self, headid: int):
        h_entry = getattr(self, "head_catalog", {}).get(headid)
        icon_info = getattr(self, "appearance_icons", {}).get("heads", {}).get(str(headid))
        if icon_info:
            self.head_prev_lbl.config(text=f"3D-голова {headid} (рендер из игры)")
            try:
                self._render_icon_preview(decode_appearance_icon(icon_info))
                return
            except Exception:
                pass
        if not h_entry:
            self.head_prev_lbl.config(text=f"Голова {headid} (нет образца)")
            self._render_card_preview(self.head_prev_canvas, None, "_head_prev_tk_img", cw=256, ch=220)
            return
        ppid = h_entry.get("preview_pid")
        kind = "генерик" if h_entry["is_generic"] else "геймфейс"
        self.head_prev_lbl.config(text=f"Голова {headid} ({kind}: {h_entry['sample_name']})")
        if ppid and ppid in self.portraits:
            try:
                im = decode_slot_to_image(self.portraits[ppid])
                self._render_card_preview(self.head_prev_canvas, im, "_head_prev_tk_img", cw=256, ch=220)
                return
            except Exception:
                pass
        self._render_card_preview(self.head_prev_canvas, None, "_head_prev_tk_img", cw=256, ch=220)

    def _on_head_combo_changed(self, _event=None):
        self._pinned_headid = None
        raw = self.head_var.get().strip().split()[0] if self.head_var.get().strip() else ""
        try:
            hid = int(raw)
        except ValueError:
            return
        self._update_head_preview(hid)
        hl = getattr(self, "hair_labels", {})
        if hid < 50000:
            self.app_vars["RAXG"].set(hl.get(-1, "-1 (геймфейс)"))
        elif self.app_vars["RAXG"].get().startswith("-1"):
            self.app_vars["RAXG"].set(hl.get(0, "0"))

    def _on_app_combo_changed(self, key: str):
        raw = self.app_vars[key].get().strip().split()[0] if self.app_vars[key].get().strip() else ""
        try:
            val_id = int(raw)
        except ValueError:
            return
        cat_map = {
            "RAXG": ("hairstyle", "Причёска"),
            "uGEA": ("haircolor", "Цвет волос"),
            "Zufj": ("eyecolour", "Цвет глаз"),
            "YQMS": ("eyebrowstyle", "Брови"),
            "YVhA": ("haircolor", "Цвет бровей"),
            "Upwy": ("beardstyle", "Борода"),
            "oUIh": ("beardcolour", "Цвет бороды"),
        }
        cat, title = cat_map.get(key, ("", key))
        icons = getattr(self, "appearance_icons", {})
        info = icons.get(cat, {}).get(str(val_id))
        if info is None and key == "oUIh":
            info = icons.get("haircolor", {}).get(str(val_id))
        if info:
            self.head_prev_lbl.config(text=f"{title}: {self.app_vars[key].get()}")
            try:
                self._render_icon_preview(decode_appearance_icon(info))
                return
            except Exception:
                pass
        if key == "RAXG":
            ppid = getattr(self, "hair_preview_pids", {}).get(val_id)
            if ppid and ppid in self.portraits:
                sample_name = self.players_by_pid[ppid]["full_name"] if ppid in getattr(self, "players_by_pid", {}) else str(ppid)
                self.head_prev_lbl.config(text=f"Причёска {val_id} (образец: {sample_name})")
                try:
                    im = decode_slot_to_image(self.portraits[ppid])
                    self._render_card_preview(self.head_prev_canvas, im, "_head_prev_tk_img", cw=256, ch=220)
                    return
                except Exception:
                    pass
        self.head_prev_lbl.config(text=f"{title} {val_id} (нет иконки)")
        self._render_icon_preview(None)

    def _on_select_player(self, _event=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        p = self.filtered_players[sel[0]]
        self.selected_player = p
        slot = self.portraits[p["pid"]]
        is_mod = str(p["pid"]) in self.modified_meta
        mod_txt = " [ЗАМЕНЁН]" if is_mod else ""
        self.player_title.config(text=f"{p['full_name']} (p{p['pid']}){mod_txt}")
        team_txt = self._format_player_teams(p)
        self.player_sub.config(
            text=f"Команда: {team_txt} | Город: {p['bplace'] or '—'} | Архив: {os.path.basename(slot['cas'])} | Макс. слот: {slot['size'] - 8} байт"
        )
        self.btn_restore.config(state=tk.NORMAL if is_mod and os.path.exists(get_backup_path(p["pid"])) else tk.DISABLED)
        self.btn_install.config(state=tk.NORMAL if self.source_img is not None else tk.DISABLED)
        self.fname_var.set(p["fname"])
        self.lname_var.set(p["lname"])
        self.btn_save_name.config(state=tk.NORMAL)
        if hasattr(self, "btn_open_stats"):
            self.btn_open_stats.config(state=tk.NORMAL)
        hid = p.get("headid", 0)
        h_entry = getattr(self, "head_catalog", {}).get(hid)
        if h_entry:
            self.head_var.set(
                f"{hid} ({'генерик' if h_entry['is_generic'] else 'геймфейс'}, {h_entry['sample_name']}, x{h_entry['count']})"
            )
        else:
            self.head_var.set(str(hid))
        self.btn_save_head.config(state=tk.NORMAL)
        app = p.get("appearance", {})
        for k, var in self.app_vars.items():
            if k in app:
                v = app[k]
                if k == "RAXG":
                    var.set(getattr(self, "hair_labels", {}).get(v, str(v)))
                elif k in ("uGEA", "YVhA", "oUIh"):
                    var.set(HAIR_COLOR_NAMES.get(v, str(v)))
                elif k == "Zufj":
                    var.set(EYE_COLOR_NAMES.get(v, str(v)))
                elif k == "Upwy":
                    var.set(BEARD_STYLE_NAMES.get(v, str(v)))
                else:
                    var.set(str(v))
        if self._pinned_headid is not None:
            self._apply_headid_to_ui(self._pinned_headid)
            self.status_lbl.config(
                text=f"Для p{p['pid']} подставлена перенесённая голова headid={self._pinned_headid} — нажмите «Сохранить голову и внешность».",
                fg="#A3BE8C",
            )
        else:
            self._update_head_preview(hid)

        try:
            cur_img = decode_slot_to_image(slot)
            self._render_card_preview(self.cur_canvas, cur_img, "_cur_tk_img")
        except Exception as e:
            self._render_card_preview(self.cur_canvas, None, "_cur_tk_img")
            self.player_sub.config(text=f"Ошибка чтения текущего портрета: {e}")

    def _save_player_name(self):
        if not self.selected_player:
            return
        new_fn = self.fname_var.get().strip()
        new_ln = self.lname_var.get().strip()
        if not new_fn and not new_ln:
            messagebox.showwarning("Внимание", "Имя и фамилия не могут быть пустыми.")
            return
        p = self.selected_player
        try:
            from savedata_sync import record_ubpc_edit, sync_edits_to_all_saves

            self.status_lbl.config(text=f"Сохранение имени для p{p['pid']}...", fg="#EBCB8B")
            self.root.update_idletasks()
            cnt = update_player_name_in_chunk185(p["pid"], new_fn, new_ln)
            record_ubpc_edit(p["pid"], fname=new_fn, lname=new_ln)
            sv_rep = sync_edits_to_all_saves({p["pid"]: {"fname": new_fn, "lname": new_ln}})
            p["fname"] = new_fn
            p["lname"] = new_ln
            p["full_name"] = f"{new_fn} {new_ln}".strip()
            self.player_title.config(text=f"{p['full_name']} (p{p['pid']})")
            self._apply_filter()
            if hasattr(self, "stats_tab"):
                self.stats_tab._apply_filter()
            sv_note = f", сейвов: {sum(1 for x in sv_rep if x['updated'] > 0)}" if sv_rep else ""
            self.status_lbl.config(text=f"Имя обновлено ({cnt} зап.{sv_note}) для p{p['pid']}!", fg="#A3BE8C")
            messagebox.showinfo("Готово", f"Имя игрока p{p['pid']} обновлено на:\n{p['full_name']}\n\nОбновлено сохранений (Roster/Карьера): {len(sv_rep)}")
        except Exception as e:
            self.status_lbl.config(text="Ошибка сохранения имени", fg="#BF616A")
            messagebox.showerror("Ошибка", f"Не удалось сохранить имя:\n{e}")

    def _save_player_head(self):
        if not self.selected_player:
            return
        raw = self.head_var.get().strip().split()[0] if self.head_var.get().strip() else ""
        try:
            new_hid = int(raw)
        except ValueError:
            messagebox.showwarning("Внимание", "Укажите числовой ID головы (например, 60009).")
            return
        h_entry = getattr(self, "head_catalog", {}).get(new_hid)
        new_htex = h_entry["headtexture"] if h_entry else new_hid
        app_updates: dict[str, int] = {}
        for k, var in self.app_vars.items():
            v_str = var.get().strip().split()[0] if var.get().strip() else ""
            if v_str:
                try:
                    app_updates[k] = int(v_str)
                except ValueError:
                    pass
        if new_hid < 50000:
            app_updates["RAXG"] = -1
            app_updates["Uyza"] = -1
        else:
            if app_updates.get("RAXG", 0) == -1:
                app_updates["RAXG"] = 0
            app_updates["Uyza"] = 0
        if "qgwv" in app_updates:
            app_updates["NDxv"] = min(app_updates["qgwv"], 1 if app_updates["qgwv"] > 0 else 0)

        p = self.selected_player
        try:
            from savedata_sync import record_ubpc_edit, sync_edits_to_all_saves

            self.status_lbl.config(text=f"Сохранение головы {new_hid} и внешности для p{p['pid']}...", fg="#EBCB8B")
            self.root.update_idletasks()
            cnt = update_player_ubpc_in_chunk185(
                p["pid"], new_headid=new_hid, new_headtexture=new_htex, appearance_updates=app_updates
            )
            record_ubpc_edit(p["pid"], headid=new_hid, headtexture=new_htex, appearance=app_updates)
            sv_rep = sync_edits_to_all_saves({
                p["pid"]: {"headid": new_hid, "headtexture": new_htex, "appearance": app_updates}
            })
            p["headid"] = new_hid
            p["headtexture"] = new_htex
            p["is_generic"] = new_hid >= 50000
            p.setdefault("appearance", {}).update(app_updates)
            if "RAXG" in app_updates:
                self.app_vars["RAXG"].set(getattr(self, "hair_labels", {}).get(app_updates["RAXG"], str(app_updates["RAXG"])))
            self._update_head_preview(new_hid)
            self._pinned_headid = None
            sv_note = f", сейвов: {sum(1 for x in sv_rep if x['updated'] > 0)}" if sv_rep else ""
            self.status_lbl.config(text=f"Голова {new_hid} и внешность сохранены ({cnt} зап.{sv_note}) для p{p['pid']}!", fg="#A3BE8C")
            messagebox.showinfo(
                "Готово",
                f"Для p{p['pid']} обновлены голова (headid={new_hid}) и параметры внешности!\n"
                f"Автоматически обновлено сохранений (RosterCustom / Карьера): {len(sv_rep)}"
            )
        except Exception as e:
            self.status_lbl.config(text="Ошибка сохранения головы", fg="#BF616A")
            messagebox.showerror("Ошибка", f"Не удалось сохранить голову:\n{e}")

    def _sync_all_saves(self):
        try:
            from savedata_sync import load_ubpc_edits, sync_edits_to_all_saves

            edits = load_ubpc_edits()
            if not edits:
                messagebox.showinfo("Синхронизация", "Пока нет сохранённых правок имён, внешности или характеристик.")
                return
            self.status_lbl.config(text="Синхронизация правок во все ростеры и карьеры...", fg="#EBCB8B")
            self.root.update_idletasks()
            rep = sync_edits_to_all_saves()
            if not rep:
                self.status_lbl.config(text="Сохранения RosterCustom/Franchise не найдены", fg="#A3BE8C")
                messagebox.showinfo("Синхронизация", "Пользовательских составов или карьер (DATA с ubPc) на диске не найдено.")
                return
            lines = [f"- {x['folder']} ({x['display_name']}): обновлено записей {x['updated']}" for x in rep]
            self.status_lbl.config(text=f"Синхронизировано сохранений: {len(rep)}", fg="#A3BE8C")
            messagebox.showinfo("Синхронизация завершена", "Обновлены все найденные сохранения:\n\n" + "\n".join(lines))
        except Exception as e:
            self.status_lbl.config(text="Ошибка синхронизации сейвов", fg="#BF616A")
            messagebox.showerror("Ошибка", f"Не удалось синхронизировать сейвы:\n{e}")

    def _pick_png(self):
        path = filedialog.askopenfilename(
            title="Выберите изображение (PNG с прозрачностью)",
            filetypes=[("PNG images", "*.png"), ("All images", "*.*")]
        )
        if not path:
            return
        try:
            img = Image.open(path).convert("RGBA")
        except Exception as e:
            messagebox.showerror("Ошибка файла", f"Не удалось открыть изображение:\n{e}")
            return

        self.source_path = path
        self.source_img = img

        # Auto-fit initial scale to ~310px height inside 512x352 frame
        bbox = img.getbbox() or (0, 0, img.width, img.height)
        init_h = bbox[3] - bbox[1]
        self.zoom_scale = 310.0 / max(init_h, 50)
        cur_w = img.width * self.zoom_scale
        cur_h = img.height * self.zoom_scale
        self.offset_x = (512 - cur_w) / 2.0
        # Align bottom of cropped subject with bottom of frame (Y=352)
        bottom_in_img = bbox[3] * self.zoom_scale
        self.offset_y = 352.0 - bottom_in_img

        self.png_info_lbl.config(
            text=f"Файл: {os.path.basename(path)} ({img.width}×{img.height}) | Зум: {self.zoom_scale:.2f}x",
            fg="#A3BE8C"
        )
        self._render_edit_preview()
        if self.selected_player is not None:
            self.btn_install.config(state=tk.NORMAL)

    def _on_mouse_down(self, event):
        self.is_dragging = True
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _on_mouse_drag(self, event):
        if not self.is_dragging or self.source_img is None:
            return
        dx = (event.x - self.drag_start_x) * (512.0 / 320.0)
        dy = (event.y - self.drag_start_y) * (352.0 / 220.0)
        self.offset_x += dx
        self.offset_y += dy
        self.drag_start_x = event.x
        self.drag_start_y = event.y
        self._render_edit_preview()

    def _on_mouse_up(self, _event):
        self.is_dragging = False

    def _on_mouse_wheel(self, event):
        if self.source_img is None:
            return
        factor = 1.08 if event.delta > 0 else 0.92
        self._zoom(factor, event.x, event.y)

    def _zoom(self, factor: float, mouse_x: float = 160.0, mouse_y: float = 110.0):
        if self.source_img is None:
            return
        old_zoom = self.zoom_scale
        new_zoom = max(0.1, min(10.0, old_zoom * factor))
        # Zoom around mouse cursor position in 512x352 target space
        target_mx = mouse_x * (512.0 / 320.0)
        target_my = mouse_y * (352.0 / 220.0)

        self.offset_x = target_mx - (target_mx - self.offset_x) * (new_zoom / old_zoom)
        self.offset_y = target_my - (target_my - self.offset_y) * (new_zoom / old_zoom)
        self.zoom_scale = new_zoom

        if self.source_path:
            self.png_info_lbl.config(
                text=f"Файл: {os.path.basename(self.source_path)} | Зум: {self.zoom_scale:.2f}x | X:{int(self.offset_x)} Y:{int(self.offset_y)}",
                fg="#A3BE8C"
            )
        self._render_edit_preview()

    def _reset_transform(self):
        if self.source_img is None:
            return
        bbox = self.source_img.getbbox() or (0, 0, self.source_img.width, self.source_img.height)
        init_h = bbox[3] - bbox[1]
        self.zoom_scale = 310.0 / max(init_h, 50)
        cur_w = self.source_img.width * self.zoom_scale
        self.offset_x = (512 - cur_w) / 2.0
        self.offset_y = 352.0 - (bbox[3] * self.zoom_scale)
        self._render_edit_preview()

    def _align_to_bottom(self):
        if self.source_img is None:
            return
        bbox = self.source_img.getbbox() or (0, 0, self.source_img.width, self.source_img.height)
        self.offset_y = 352.0 - (bbox[3] * self.zoom_scale)
        self._render_edit_preview()

    def _render_composite_512x352(self) -> Image.Image:
        """Render the transformed source image into exact 512x352 canvas."""
        canvas = Image.new("RGBA", (512, 352), (0, 0, 0, 0))
        if self.source_img is None:
            return canvas

        rw = max(1, int(round(self.source_img.width * self.zoom_scale)))
        rh = max(1, int(round(self.source_img.height * self.zoom_scale)))
        scaled = self.source_img.resize((rw, rh), Image.LANCZOS)

        canvas.paste(scaled, (int(round(self.offset_x)), int(round(self.offset_y))), scaled)
        return canvas

    def _render_edit_preview(self):
        """Render preview onto edit_canvas (320x220) with card background and guideline overlay."""
        # 1. Background card mockup
        bg = Image.new("RGBA", (320, 220), (14, 72, 46, 255))
        draw = ImageDraw.Draw(bg)
        # White bar in 320x220 space (corresponds to Y=301..352 in 512x352) -> 188..220
        draw.rectangle([0, 188, 320, 220], fill=(240, 244, 248, 255))

        # 2. Transformed image
        if self.source_img is not None:
            comp_512 = self._render_composite_512x352()
            thumb = comp_512.resize((320, 220), Image.LANCZOS)
            bg.alpha_composite(thumb)

        # 3. Guideline overlay (subtle dashed lines for center and bottom line)
        draw = ImageDraw.Draw(bg)
        # Center vertical guide (X=160)
        for y in range(0, 188, 8):
            draw.line([(160, y), (160, min(188, y + 4))], fill=(255, 255, 255, 90), width=1)
        # Exact bottom cut line (Y=219)
        draw.line([(0, 219), (320, 219)], fill=(255, 60, 60, 180), width=1)

        tk_img = ImageTk.PhotoImage(bg)
        self._edit_tk_img = tk_img
        self.edit_canvas.delete("all")
        self.edit_canvas.create_image(0, 0, anchor="nw", image=tk_img)

    def _install_portrait(self):
        if self.selected_player is None or self.source_img is None:
            return
        p = self.selected_player
        pid = p["pid"]
        slot = self.portraits[pid]
        max_payload = slot["size"] - 8

        try:
            # 1. Render exactly 512x352 from user's interactive placement
            comp_img = self._render_composite_512x352()

            # Clean alpha halo and prepare for BC3
            comp_pixels = comp_img.load()
            for y in range(352):
                for x in range(512):
                    r, g, b, a = comp_pixels[x, y]
                    if a < 32:
                        comp_pixels[x, y] = (0, 0, 0, 0)
                    else:
                        a = 255 if a > 224 else (a // 32) * 32
                        comp_pixels[x, y] = (r, g, b, a)

            linear_bc3 = encode_image_to_bc3(comp_img)
            swizzled = bytes(pyswizzle.ps4_swizzle(linear_bc3, (512, 352), (4, 4), 16))

            best_payload = None
            best_len = None
            for lvl in (7, 8, 9):
                comp = oodle_compress_kraken(swizzled, lvl)
                if best_len is None or len(comp) < best_len:
                    best_len = len(comp)
                if len(comp) <= max_payload and (best_payload is None or len(comp) < len(best_payload)):
                    best_payload = comp

            if best_payload is None:
                over = best_len - max_payload
                messagebox.showerror(
                    "Не влезает в слот .cas",
                    f"Сжатая текстура получилась {best_len} байт, а лимит слота p{pid} — {max_payload} байт "
                    f"(превышение на {over} байт).\n\n"
                    f"Подсказка: уменьшите масштаб или чуть опустите фото во фрейме, чтобы убрать лишний мелкий шум одежды, и нажмите снова."
                )
                return

            bak_path = get_backup_path(pid)
            if not os.path.exists(bak_path):
                orig_blk = read_slot_bytes(slot)
                with open(bak_path, "wb") as bf:
                    bf.write(orig_blk)

            hdr = struct.pack(">IBBH", 180224, 0x11, 0x70, len(best_payload))
            new_blk = (hdr + best_payload).ljust(slot["size"], b"\x00")
            write_slot_bytes(slot, new_blk)

            self.modified_meta[str(pid)] = {"name": p["full_name"], "sha1": sha1_hex(new_blk)}
            save_modified_meta(self.modified_meta)
            self._apply_filter()
            self._render_card_preview(self.cur_canvas, comp_img, "_cur_tk_img")
            self.btn_restore.config(state=tk.NORMAL)
            messagebox.showinfo(
                "Готово!",
                f"Портрет для {p['full_name']} (p{pid}) успешно установлен!\n"
                f"Размер Kraken: {len(best_payload)} / {max_payload} байт."
            )
        except Exception as e:
            messagebox.showerror("Ошибка установки", str(e))

    def _restore_selected(self):
        if self.selected_player is None:
            return
        p = self.selected_player
        pid = p["pid"]
        bak_path = get_backup_path(pid)
        if not os.path.exists(bak_path):
            messagebox.showerror("Нет бэкапа", f"Бэкап для p{pid} не найден.")
            return
        try:
            with open(bak_path, "rb") as bf:
                orig_blk = bf.read()
            write_slot_bytes(self.portraits[pid], orig_blk)
            self.modified_meta.pop(str(pid), None)
            save_modified_meta(self.modified_meta)
            self._apply_filter()
            self._on_select_player()
            messagebox.showinfo("Восстановлено", f"Оригинальный портрет для {p['full_name']} (p{pid}) восстановлен.")
        except Exception as e:
            messagebox.showerror("Ошибка восстановления", str(e))

    def _restore_all(self):
        if not self.modified_meta:
            messagebox.showinfo("Инфо", "Нет заменённых портретов.")
            return
        if not messagebox.askyesno("Подтверждение", f"Восстановить оригинальные портреты для всех ({len(self.modified_meta)}) игроков?"):
            return
        restored = 0
        for pid_str in list(self.modified_meta.keys()):
            pid = int(pid_str)
            bak_path = get_backup_path(pid)
            if pid in self.portraits and os.path.exists(bak_path):
                with open(bak_path, "rb") as bf:
                    orig_blk = bf.read()
                write_slot_bytes(self.portraits[pid], orig_blk)
                self.modified_meta.pop(pid_str, None)
                restored += 1
        save_modified_meta(self.modified_meta)
        self._apply_filter()
        if self.selected_player:
            self._on_select_player()
        messagebox.showinfo("Готово", f"Восстановлено портретов: {restored}")


def _verify_roster_db_controls(db: dict, label: str) -> None:
    players = db["players"]
    teams = db["teams"]
    leagues = db["leagues"]
    team_roster_gids = db["team_roster_gids"]
    stats = db["stats"]

    assert stats["fslk_count"] >= 33, f"[{label}] Expected >=33 fsLK leagues, got {stats['fslk_count']}"
    assert stats["kott_count"] >= 500, f"[{label}] Expected >=500 kOtt teams, got {stats['kott_count']}"
    assert stats["eglu_count"] >= 10000, f"[{label}] Expected >=10000 eGlu links, got {stats['eglu_count']}"
    assert stats["zbac_count"] >= 10000, f"[{label}] Expected >=10000 ZBac links, got {stats['zbac_count']}"
    assert stats["ubpc_raw"] >= 9000, f"[{label}] Expected >=9000 ubPc rows, got {stats['ubpc_raw']}"

    for lg in leagues.values():
        assert not lg["name"].startswith("TXT_LEAGUE_"), f"[{label}] Unformatted league: {lg['name']}"
        assert not lg["name"].startswith("TXT_"), f"[{label}] Unformatted TXT_ league: {lg['name']}"

    assert teams[9]["name"] == "Dallas Stars" and teams[9]["league_id"] == 0
    assert teams[11]["name"] == "Edmonton Oilers" and teams[11]["league_id"] == 0
    assert teams[62]["name"] == "Texas Stars" and teams[62]["league_id"] == 1

    dal_cnt = len(team_roster_gids.get(9, ()))
    edm_cnt = len(team_roster_gids.get(11, ()))
    tex_cnt = len(team_roster_gids.get(62, ()))
    assert dal_cnt == 24, f"[{label}] Dallas Stars roster expected 24, got {dal_cnt}"
    assert edm_cnt == 21, f"[{label}] Edmonton Oilers roster expected 21, got {edm_cnt}"
    assert tex_cnt == 27, f"[{label}] Texas Stars roster expected 27, got {tex_cnt}"

    by_pid = {p["pid"]: p for p in players}
    assert 25291 in by_pid, f"[{label}] Matt Murray p25291 missing"
    p25291 = by_pid[25291]
    assert p25291["full_name"] == "Matt Murray"
    assert 62 in p25291["team_ids"] and 1 in p25291["league_ids"], f"[{label}] p25291 bad team/league: {p25291}"

    assert 7843 in by_pid, f"[{label}] Matt Murray p7843 missing"
    p7843 = by_pid[7843]
    assert len(p7843["team_ids"]) == 4 and 27 in p7843["team_ids"] and 0 in p7843["league_ids"]

    assert 1325 in by_pid and len(by_pid[1325]["team_ids"]) >= 4, f"[{label}] Evgeni Malkin p1325 multi-team failed"
    assert 404 in by_pid and len(by_pid[404]["team_ids"]) == 5, f"[{label}] Jaromir Jagr p404 merged teams failed"
    assert any(not p["team_ids"] for p in players), f"[{label}] Expected teamless players in DB"


def self_test():
    # 1. Verify active globals.toc -> Chunk 185 resolution & full decompression
    active_toc = os.path.join(ROOT_DIR, "game-UPDATE", "Patch", "Gen4b", "globals.toc")
    is_patch, cas_idx, offset, size = resolve_chunk185_location(active_toc)
    cas_path = resolve_cas_path(is_patch, cas_idx)
    raw_active = decompress_chunk185(cas_path, offset, size)
    assert len(raw_active) == 14839434, f"Expected 14839434 bytes from active Chunk 185, got {len(raw_active)}"
    db = parse_chunk185_database(raw_active)
    _verify_roster_db_controls(db, f"active cas_{cas_idx:02d}")
    print(
        f"Active Chunk 185: cas_{cas_idx:02d}.cas@{offset} ({size}B -> {len(raw_active)}B) | "
        f"stats={db['stats']}"
    )

    # 2. Verify original globals.toc.orig -> cas_01.cas if present on disk
    orig_toc = os.path.join(ROOT_DIR, "user", "mods_backup", "globals.toc.orig")
    if os.path.exists(orig_toc):
        o_patch, o_cas_idx, o_off, o_sz = resolve_chunk185_location(orig_toc)
        o_cas_path = resolve_cas_path(o_patch, o_cas_idx)
        assert o_cas_idx == 1, f"Expected globals.toc.orig Chunk 185 in cas_01.cas, got cas_{o_cas_idx:02d}"
        if os.path.exists(o_cas_path):
            raw_orig = decompress_chunk185(o_cas_path, o_off, o_sz)
            assert len(raw_orig) == 14839434, f"Expected 14839434 bytes from cas_01 Chunk 185, got {len(raw_orig)}"
            db_orig = parse_chunk185_database(raw_orig)
            _verify_roster_db_controls(db_orig, f"orig cas_{o_cas_idx:02d}")
            print(f"Orig Chunk 185 (cas_{o_cas_idx:02d}.cas@{o_off}): verified OK")

    # 3. Verify portrait matching & backward-compatible load_ubpc_players()
    players = load_ubpc_players()
    assert len(players) == len(db["players"])
    portraits = scan_portrait_slots(force_refresh=False)
    matched = [p for p in players if p["pid"] in portraits]
    matched_by_pid = {p["pid"]: p for p in matched}
    matt = [p for p in matched if p["pid"] == 25291]
    print(f"Self-test: players={len(players)}, portraits={len(portraits)}, matched={len(matched)}")
    print(f"Matt Murray entry: {matt}")
    assert len(matched) > 2000, f"Expected >2000 matched players, got {len(matched)}"
    assert len(matt) == 1 and matt[0]["full_name"] == "Matt Murray"
    assert 62 in matt[0]["team_ids"] and 1 in matt[0]["league_ids"]
    assert 7843 in matched_by_pid and len(matched_by_pid[7843]["team_ids"]) == 4
    assert 1325 in matched_by_pid and len(matched_by_pid[1325]["team_ids"]) >= 4
    teamless_matched = [p for p in matched if not p["team_ids"]]
    assert len(teamless_matched) > 0, "Expected teamless players in matched list"

    # 4. Verify cascading filter options and joint filter logic (no GUI)
    leagues = db["leagues"]
    teams = db["teams"]
    league_opts, teams_by_league = build_filter_options(leagues, teams, matched)
    assert league_opts[0]["league_id"] is None and league_opts[0]["label"] == "Все"
    assert len(league_opts) >= 20
    assert all("TXT_LEAGUE_" not in o["label"] and "TXT_" not in o["label"] for o in league_opts)
    assert league_opts[1]["league_id"] == -1
    assert league_opts[2]["league_id"] == 0 and league_opts[2]["label"] == "NHL"
    assert league_opts[3]["league_id"] == 1 and league_opts[3]["label"] == "AHL"

    all_active_teams = get_teams_for_league(teams, matched, None)
    all_active_tids = {t["team_id"] for t in all_active_teams}
    assert 318 not in all_active_tids and 332 not in all_active_tids, "Inactive duplicate teams 318/332 leaked"

    nhl_teams = get_teams_for_league(teams, matched, 0)
    nhl_tids = {t["team_id"] for t in nhl_teams}
    assert 9 in nhl_tids and 11 in nhl_tids and 62 not in nhl_tids

    ahl_teams = get_teams_for_league(teams, matched, 1)
    ahl_tids = {t["team_id"] for t in ahl_teams}
    assert 62 in ahl_tids and 9 not in ahl_tids

    # Joint filters: League + Team + Search + only_modified
    all_res = filter_players(matched, {}, None, None, "", False)
    assert len(all_res) == len(matched)
    assert any(not p["team_ids"] for p in all_res), "Все/Все must preserve teamless players"

    edm_mcdavid = filter_players(matched, {}, 0, 11, "McDavid", False)
    assert any("McDavid" in p["full_name"] for p in edm_mcdavid)

    tex_murray = filter_players(matched, {}, 1, 62, "Murray", False)
    tex_murray_pids = [p["pid"] for p in tex_murray]
    assert 25291 in tex_murray_pids and 7843 not in tex_murray_pids, (
        f"Expected p25291 (and not p7843) in AHL/Texas Stars Murray search, got {tex_murray_pids}"
    )
    tex_matt_murray = filter_players(matched, {}, 1, 62, "Matt Murray", False)
    assert [p["pid"] for p in tex_matt_murray] == [25291]

    # Multi-team player p7843 must match EVERY one of his 4 teams
    for tid in matched_by_pid[7843]["team_ids"]:
        res_t = filter_players(matched, {}, None, tid, "Murray", False)
        assert any(p["pid"] == 7843 for p in res_t), f"p7843 missing when filtering by team_id={tid}"

    # only_modified check
    mod_res = filter_players(matched, {"25291": {"name": "Matt Murray"}}, 1, 62, "", True)
    assert [p["pid"] for p in mod_res] == [25291]

    # Duplicate team-name disambiguation unit check
    dup_teams = {
        1: {"team_id": 1, "league_id": 0, "league_name": "NHL", "active": 1, "name": "Tigers"},
        2: {"team_id": 2, "league_id": 1, "league_name": "AHL", "active": 1, "name": "Tigers"},
    }
    dup_players = [{"pid": 1, "team_ids": {1}}, {"pid": 2, "team_ids": {2}}]
    dup_opts = get_teams_for_league(dup_teams, dup_players, None)
    assert [o["label"] for o in dup_opts] == ["Tigers (AHL)", "Tigers (NHL)"]

    # 5. Verify existing p25291 portrait decode
    img = decode_slot_to_image(portraits[25291])
    print(f"Decoded p25291 image: {img.size} {img.mode}")
    assert img.size == (512, 352)
    print("SELF-TEST PASSED!")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        root = tk.Tk()
        app = HeadshotManagerApp(root)
        root.mainloop()
