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
BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "headshot_manager")
LEGACY_MATT_BAK = os.path.join(ROOT_DIR, "user", "mods_backup", "headshot", "p25291_orig_block.bin")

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


def decompress_chunk185(cas_path: str, offset: int, size: int) -> bytes:
    """Read and decompress all CAS blocks of Chunk 185 (supports raw flag_hi==0x00 and Oodle 0x70)."""
    with open(cas_path, "rb") as f:
        f.seek(offset)
        chunk = f.read(size)
    if len(chunk) != size:
        raise RuntimeError(f"Short read from {cas_path}@{offset}: {len(chunk)} != {size}")

    out = bytearray()
    pos = 0
    while pos + 8 <= len(chunk):
        unc, flag_hi, codec, c16 = struct.unpack(">IBBH", chunk[pos:pos + 8])
        if unc == 0:
            break
        if flag_hi == 0x00:
            end_pos = pos + 8 + unc
            if end_pos > len(chunk):
                raise RuntimeError(f"Raw block overflows chunk at {pos}: {end_pos} > {len(chunk)}")
            out.extend(chunk[pos + 8:end_pos])
            pos = end_pos
        elif (flag_hi & 0x01) != 0 and (codec & 0xF0) == 0x70:
            comp = ((codec & 0x0F) << 16) | c16
            end_pos = pos + 8 + comp
            if comp == 0 or end_pos > len(chunk):
                raise RuntimeError(f"Oodle block overflows chunk at {pos}: comp={comp}")
            out.extend(oodle_decompress(chunk[pos + 8:end_pos], unc))
            pos = end_pos
        else:
            raise RuntimeError(
                f"Unsupported CAS block header at {pos}: unc={unc}, flag_hi=0x{flag_hi:02x}, codec=0x{codec:02x}"
            )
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
        {"lOnr", "wBIz", "HdeP", "QbMR", "MFzJ", "dXSB", "SvcL", "kKYN"}
    )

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
            players_by_pid[pid] = {
                "pid": pid,
                "gid": gid,
                "game_ids": [gid],
                "fname": fname,
                "lname": lname,
                "bplace": bplace,
                "full_name": f"{fname} {lname}".strip(),
                "team_ids": set(tids),
                "league_ids": set(lids),
            }
        else:
            existing = players_by_pid[pid]
            if gid not in existing["game_ids"]:
                existing["game_ids"].append(gid)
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

    return {
        "players": players,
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

    league_options: list[dict] = [{"league_id": None, "name": "Все", "label": "Все", "orderid": -1}]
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
        if league_id is not None and league_id not in p.get("league_ids", ()):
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
        self.root.title("NHL 24 PC — Менеджер модов (Портреты / Логотипы / Арена)")
        self.root.geometry("1260x780")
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
        self.logos_tab = LogosTab(self.notebook)
        self.arena_tab = ArenaTab(self.notebook)
        self.notebook.add(self.logos_tab, text="  Логотипы клуба  ")
        self.notebook.add(self.arena_tab, text="  Арена (Борта)  ")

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
        self.player_sub.pack(anchor="w", pady=(2, 10))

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
        edit_box.pack(side=tk.LEFT)
        tk.Label(edit_box, text="Интерактивный редактор фрейма (Drag & Zoom)", bg="#161D2E", fg="#A3BE8C", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.edit_canvas = tk.Canvas(edit_box, width=320, height=220, bg="#0D111A", highlightthickness=0, cursor="fleur")
        self.edit_canvas.pack()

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
                self.root.after(0, lambda: self._on_data_loaded(db, portraits, matched))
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

    def _on_data_loaded(self, db: dict, portraits: dict[int, dict], matched: list[dict]):
        prev_league_id = self._get_selected_league_id()
        prev_team_id = self._get_selected_team_id()

        self.players = db["players"]
        self.leagues = db["leagues"]
        self.teams = db["teams"]
        self.portraits = portraits
        self.matched_players = matched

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

    def _render_card_preview(self, canvas: tk.Canvas, img: Image.Image | None, attr_name: str):
        bg = Image.new("RGBA", (320, 220), (14, 72, 46, 255))
        draw = ImageDraw.Draw(bg)
        draw.rectangle([0, 188, 320, 220], fill=(240, 244, 248, 255))
        if img is not None:
            thumb = img.resize((320, 220), Image.LANCZOS)
            bg.alpha_composite(thumb)
        tk_img = ImageTk.PhotoImage(bg)
        setattr(self, attr_name, tk_img)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=tk_img)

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

        try:
            cur_img = decode_slot_to_image(slot)
            self._render_card_preview(self.cur_canvas, cur_img, "_cur_tk_img")
        except Exception as e:
            self._render_card_preview(self.cur_canvas, None, "_cur_tk_img")
            self.player_sub.config(text=f"Ошибка чтения текущего портрета: {e}")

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
    assert league_opts[1]["league_id"] == 0 and league_opts[1]["label"] == "NHL"
    assert league_opts[2]["league_id"] == 1 and league_opts[2]["label"] == "AHL"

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
