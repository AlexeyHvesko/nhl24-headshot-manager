import json
import os
import struct
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
import pyswizzle
from PIL import Image, ImageTk

from bc3_encoder import encode_image_to_bc3
from headshot_manager import (
    ROOT_DIR,
    TOOLS_DIR,
    decode_bc3_linear,
    oodle_compress_kraken,
    oodle_decompress,
)

CACHE_PATH = os.path.join(TOOLS_DIR, "logos_index_cache.json")
BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "custom_logo")
META_PATH = os.path.join(BACKUP_DIR, "modified_logos.json")

# (display_label, creationzone_ui_id, pkg05_common_logo_name, in_game_hint, prefer_fullcolor)
CUSTOM_LOGO_DEFS = [
    ("ЛОГОТИП 1 (Дракон)", 30, "dragon", "Пользовательские логотипы → строка 1, №1 (3 цвета клуба)", False),
    ("ЛОГОТИП 2 (Ниндзя)", 31, "ninja", "Пользовательские логотипы → строка 1, №2 (3 цвета клуба)", False),
    ("ЛОГОТИП 3 (Бульдог)", 32, "bulldogs", "Пользовательские логотипы → строка 1, №3 (3 цвета клуба)", False),
    ("ЛОГОТИП 4 (Саблезуб)", 33, "sabretiger", "Пользовательские логотипы → строка 1, №4 (3 цвета клуба)", False),
    ("ЛОГОТИП 5 (Медведь)", 34, "bears", "Пользовательские логотипы → строка 1, №5 (3 цвета клуба)", False),
    ("ЛОГОТИП 6 (Лев)", 35, "lions", "Пользовательские логотипы → строка 2, №1 (3 цвета клуба)", False),
    ("ЛОГОТИП 7 (Змея)", 36, "viper", "Пользовательские логотипы → строка 2, №2 (3 цвета клуба)", False),
    ("ЛОГОТИП 8 (Викинг)", 40, "vikings", "Пользовательские логотипы → строка 2, №3 (3 цвета клуба)", False),
    ("ЛОГОТИП 9 (Акула)", 42, "sharks", "Пользовательские логотипы → строка 2, №4 (3 цвета клуба)", False),
    ("ЛОГОТИП 10 (Огр)", 43, "ogres", "Пользовательские логотипы → строка 2, №5 (3 цвета клуба)", False),
    ("ЛОГОТИП 11 (Маг)", 44, "wizards", "Пользовательские логотипы → строка 3, №1 (3 цвета клуба)", False),
    ("ЛОГОТИП 12 (Бизон)", 45, "bisons", "Пользовательские логотипы → строка 3, №2 (3 цвета клуба)", False),
    ("ЛОГОТИП 13 (Дьявол)", 46, "diablos", "Пользовательские логотипы → строка 3, №3 (3 цвета клуба)", False),
    ("ЛОГОТИП 14 (Лесоруб)", 47, "lumberjacks", "Пользовательские логотипы → строка 3, №4 (3 цвета клуба)", False),
    ("ЛОГОТИП 15 (Тигр)", 48, "tigers", "Пользовательские логотипы → строка 3, №5 (3 цвета клуба)", False),
    ("ЛОГОТИП 16 (Вепрь)", 50, "riverhogs", "Пользовательские логотипы → строка 4, №1 (3 цвета клуба)", False),
    ("ЛОГОТИП 17 (Спартанец)", 51, "sentinels", "Пользовательские логотипы → строка 4, №2 (3 цвета клуба)", False),
    ("ЛОГОТИП 19 (Десперадо)", 53, "desperados", "Пользовательские логотипы → строка 4, №4 (3 цвета клуба)", False),
    ("ЛОГОТИП 20 (Ястреб)", 54, "snowhawks", "Пользовательские логотипы → строка 4, №5 (3 цвета клуба)", False),
]


def candidate_game_files(*rel_parts: str) -> list[str]:
    """Return existing files in game-UPDATE/Patch/Gen4b and game/Data/Gen4b."""
    out = []
    for base in (
        os.path.join(ROOT_DIR, "game-UPDATE", "Patch", "Gen4b"),
        os.path.join(ROOT_DIR, "game", "Data", "Gen4b"),
    ):
        p = os.path.join(base, *rel_parts)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            out.append(p)
    return out


def resolve_game_file(*rel_parts: str) -> str:
    cands = candidate_game_files(*rel_parts)
    if cands:
        return cands[0]
    return os.path.join(ROOT_DIR, "game", "Data", "Gen4b", *rel_parts)


def encode_bc1_linear(img: Image.Image) -> bytes:
    """Fast vectorized BC1 (DXT1) encoder for RGB/RGBA image."""
    arr = np.array(img.convert("RGB"), dtype=np.uint8)
    h, w, _ = arr.shape
    bh, bw = h // 4, w // 4
    blocks = arr.reshape(bh, 4, bw, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3)
    n_blk = blocks.shape[0]

    blk_f = blocks.astype(np.float32)
    mean = blk_f.mean(axis=1, keepdims=True)
    d0 = np.sum((blk_f - mean) ** 2, axis=2)
    cmax = blocks[np.arange(n_blk), np.argmax(d0, axis=1)]
    d1 = np.sum((blk_f - cmax[:, None, :].astype(np.float32)) ** 2, axis=2)
    cmin = blocks[np.arange(n_blk), np.argmax(d1, axis=1)]

    def to_565(rgb):
        return (
            ((rgb[:, 0].astype(np.uint16) >> 3) << 11)
            | ((rgb[:, 1].astype(np.uint16) >> 2) << 5)
            | (rgb[:, 2].astype(np.uint16) >> 3)
        )

    c0, c1 = to_565(cmax), to_565(cmin)
    swap = c0 < c1
    if np.any(swap):
        c0, c1 = np.where(swap, c1, c0), np.where(swap, c0, c1)

    def from_565(c):
        return np.stack([
            ((c >> 11) & 0x1F).astype(np.float32) * (255.0 / 31.0),
            ((c >> 5) & 0x3F).astype(np.float32) * (255.0 / 63.0),
            (c & 0x1F).astype(np.float32) * (255.0 / 31.0),
        ], axis=-1)

    p0, p1 = from_565(c0), from_565(c1)
    pal = np.stack([p0, p1, (2.0 * p0 + p1) / 3.0, (p0 + 2.0 * p1) / 3.0], axis=1)
    diff = blocks[:, :, None, :].astype(np.float32) - pal[:, None, :, :]
    idx = np.argmin(np.sum(diff * diff, axis=3), axis=2).astype(np.uint32)
    bits = np.sum(idx << (np.arange(16, dtype=np.uint32) * 2)[None, :], axis=1, dtype=np.uint32)

    rec = np.empty(n_blk, dtype=[("c0", "<u2"), ("c1", "<u2"), ("bits", "<u4")])
    rec["c0"] = c0
    rec["c1"] = c1
    rec["bits"] = bits
    return rec.tobytes()


def _find_ui_slot(buf: bytes, needle: bytes, target_unc: int) -> dict | None:
    start = 0
    while True:
        pos = buf.find(needle, start)
        if pos == -1:
            return None
        win = buf[pos:pos + 1024]
        idx = 0
        while True:
            k = win.find(b"\x8c\x06", idx)
            if k == -1:
                break
            idx = k + 2
            if k >= 8:
                unc, fl, codec, c16 = struct.unpack(">IBBH", win[k - 8:k])
                comp = ((codec & 0x0F) << 16) | c16
                if unc == target_unc and (codec & 0xF0) == 0x70 and comp > 100:
                    return {"offset": pos + k - 8, "size": 8 + comp, "comp_max": comp, "unc": unc, "fl": fl}
        start = pos + len(needle)


def _find_hdr132_offsets(buf: bytes, bundle_pos: int, max_scan: int = 8192) -> list[int]:
    win = buf[bundle_pos:bundle_pos + max_scan]
    hdrs = []
    for off in range(8, len(win) - 8):
        if win[off:off + 2] == b"\x8c\x06":
            unc, fl, codec, c16 = struct.unpack(">IBBH", win[off - 8:off])
            if (codec & 0xF0) == 0x70:
                if unc == 132:
                    hdrs.append(bundle_pos + off - 8)
                elif unc >= 16384:
                    break
    return hdrs


def _resolve_active_chunks_via_toc(buf05: bytes, toc: bytes, hdr132_offs: list[int], expected_blocks: int) -> list[dict]:
    """Use contentsb.toc bundle table to resolve exact active (offset, size) even if KHL mod moved them."""
    if not hdr132_offs:
        return []
    tp = toc.find(struct.pack(">II", hdr132_offs[0], 0x4F))
    if tp == -1:
        return []
    start_tp = tp + len(hdr132_offs) * 8
    chunks = []
    for i in range(len(hdr132_offs)):
        o, s = struct.unpack_from(">II", toc, start_tp + i * 8)
        if o >= len(buf05) or s == 0 or s > 2_000_000:
            break
        # Verify blocks inside cas_01.cas
        p = o
        blk_sizes = []
        total_unc = 0
        while p < o + s and len(blk_sizes) < expected_blocks:
            u, fl, co, c16 = struct.unpack(">IBBH", buf05[p:p + 8])
            c = ((co & 0xF) << 16) | c16
            if (co & 0xF0) != 0x70 or u != 262144:
                break
            blk_sizes.append(8 + c)
            total_unc += u
            p += 8 + c
        if len(blk_sizes) == expected_blocks:
            chunks.append({"offset": o, "size": s, "blk_sizes": blk_sizes})
    return chunks


def scan_custom_logos(force_refresh: bool = False) -> dict[str, dict]:
    """Scan cas_02.cas, pkg05/cas_01.cas, and contentsb.toc for all custom logo slots."""
    if not force_refresh and os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if len(data) >= 18 and "sabretiger" in data and "castle" not in data:
                return data
        except Exception:
            pass

    cas02_cands = candidate_game_files("superbundlelayout", "nhl_installpackage_02", "cas_02.cas")
    cas05_cands = candidate_game_files("superbundlelayout", "nhl_installpackage_05", "cas_01.cas")
    toc_cands = candidate_game_files("contentsb.toc")

    cas02 = cas02_cands[-1]
    for p in cas02_cands:
        with open(p, "rb") as f:
            b = f.read()
        if _find_ui_slot(b, b"ui/textures/common/creationzone_XL/logos/30\x00", 262144):
            cas02 = p
            break

    cas05 = cas05_cands[-1]
    for p in cas05_cands:
        with open(p, "rb") as f:
            b = f.read()
        bp = b.find(b"content/common/logo/dragon/logo_dragon_common_logo_brt\x00")
        if bp != -1 and _find_hdr132_offsets(b, bp):
            cas05 = p
            break

    toc_path = toc_cands[-1]

    with open(cas02, "rb") as f:
        buf02 = f.read()
    with open(cas05, "rb") as f:
        buf05 = f.read()
    with open(toc_path, "rb") as f:
        toc = f.read()

    logos: dict[str, dict] = {}
    for label, ui_id, pkg_name, hint, prefer_fc in CUSTOM_LOGO_DEFS:
        xl_slot = _find_ui_slot(buf02, f"ui/textures/common/creationzone_XL/logos/{ui_id}\x00".encode(), 262144)
        sm_slot = _find_ui_slot(buf02, f"ui/textures/common/creationzone/logos/{ui_id}\x00".encode(), 36864)
        if not xl_slot or not sm_slot:
            continue
        for skey, sdict in (("xl_slot", xl_slot), ("sm_slot", sm_slot)):
            sbak = os.path.join(BACKUP_DIR, pkg_name, f"{skey}_orig.bin")
            if os.path.exists(sbak):
                bsz = os.path.getsize(sbak)
                if bsz > sdict["size"]:
                    sdict["size"] = bsz
                    sdict["comp_max"] = bsz - 8

        b_pos = buf05.find(f"content/common/logo/{pkg_name}/logo_{pkg_name}_common_logo_brt\x00".encode())
        if b_pos == -1:
            continue
        hdr_offs = _find_hdr132_offsets(buf05, b_pos)
        if len(hdr_offs) < 3:
            continue

        main_chunks = _resolve_active_chunks_via_toc(buf05, toc, hdr_offs, 2)
        if len(main_chunks) < 3:
            continue

        alpha_idx = 1
        recolor1_idx = 2
        color_idx = None
        best_alpha_score = -1
        best_chroma_score = -1
        best_mixed_score = -1

        for ci, ch in enumerate(main_chunks):
            if ch["size"] < 64:
                continue
            try:
                raw_c = bytearray()
                cp = ch["offset"]
                for _ in range(2):
                    u, fl, co, c16 = struct.unpack(">IBBH", buf05[cp:cp + 8])
                    cc = ((co & 0xF) << 16) | c16
                    raw_c.extend(oodle_decompress(buf05[cp + 8:cp + 8 + cc], u))
                    cp += 8 + cc
                lin = pyswizzle.ps4_deswizzle(bytes(raw_c), (1024, 1024), (4, 4), 8)
                c0 = np.frombuffer(lin, dtype="<u2")[0::4]
                r = ((c0 >> 11) & 0x1F).astype(np.int32) * 255 // 31
                g = ((c0 >> 5) & 0x3F).astype(np.int32) * 255 // 63
                b = (c0 & 0x1F).astype(np.int32) * 255 // 31
                chroma_mask = np.maximum(np.abs(r - g), np.abs(g - b)) > 80
                chroma_cnt = int(np.sum(chroma_mask))
                white_cnt = int(np.sum((r > 200) & (g > 200) & (b > 200) & (~chroma_mask)))

                non_black = (r + g + b) > 60
                pure_w = (r > 210) & (g > 210) & (b > 210)
                pure_r = (r > 200) & (g < 50) & (b < 50)
                pure_g = (g > 200) & (r < 50) & (b < 50)
                pure_b = (b > 200) & (r < 50) & (g < 50)
                mixed_cnt = int(np.sum(non_black & (~pure_w) & (~pure_r) & (~pure_g) & (~pure_b)))

                if chroma_cnt < 50 and white_cnt > best_alpha_score:
                    best_alpha_score = white_cnt
                    alpha_idx = ci
                if mixed_cnt > 10000 and mixed_cnt > best_mixed_score:
                    best_mixed_score = mixed_cnt
                    color_idx = ci
                elif chroma_cnt > best_chroma_score:
                    best_chroma_score = chroma_cnt
                    recolor1_idx = ci
            except Exception:
                pass

        if recolor1_idx == alpha_idx:
            recolor1_idx = 2 if alpha_idx != 2 else 1

        coeff_chunks = []
        coeff_pos = buf05.find(f"content/common/logo/{pkg_name}/logo_{pkg_name}_coeff\x00".encode(), b_pos)
        if coeff_pos != -1:
            c_hdrs = _find_hdr132_offsets(buf05, coeff_pos, 4096)
            coeff_chunks = _resolve_active_chunks_via_toc(buf05, toc, c_hdrs, 2)

        norm_chunks = []
        norm_pos = buf05.find(f"content/common/logo/{pkg_name}/logo_{pkg_name}_normal\x00".encode(), b_pos)
        if norm_pos != -1:
            n_hdrs = _find_hdr132_offsets(buf05, norm_pos, 4096)
            norm_chunks = _resolve_active_chunks_via_toc(buf05, toc, n_hdrs, 4)

        for pfx, clist in (("main", main_chunks), ("coeff", coeff_chunks), ("norm", norm_chunks)):
            for ci, ch in enumerate(clist):
                cbak = os.path.join(BACKUP_DIR, pkg_name, f"{pfx}_{ci}_orig.bin")
                if os.path.exists(cbak):
                    ch["size"] = max(ch["size"], os.path.getsize(cbak))

        logos[pkg_name] = {
            "label": label,
            "hint": hint,
            "ui_id": ui_id,
            "pkg_name": pkg_name,
            "prefer_fullcolor": bool(prefer_fc and color_idx is not None),
            "cas02": cas02,
            "cas05": cas05,
            "toc_path": toc_path,
            "xl_slot": xl_slot,
            "sm_slot": sm_slot,
            "main_chunks": main_chunks,
            "alpha_idx": alpha_idx,
            "recolor1_idx": recolor1_idx,
            "color_idx": color_idx,
            "coeff_chunks": coeff_chunks,
            "norm_chunks": norm_chunks,
        }

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(logos, f, indent=2, ensure_ascii=False)
    return logos


def _pack_chunk_exact(raw_parts: list[bytes], max_slot_size: int, label: str) -> bytes:
    out = bytearray()
    for part in raw_parts:
        best = None
        for lvl in (7, 8, 9):
            comp = oodle_compress_kraken(part, lvl)
            if best is None or len(comp) < len(best):
                best = comp
        codec_byte = 0x70 | ((len(best) >> 16) & 0x0F)
        c16 = len(best) & 0xFFFF
        out.extend(struct.pack(">IBBH", 262144, 0x11, codec_byte, c16))
        out.extend(best)
    if len(out) > max_slot_size:
        raise RuntimeError(f"{label}: сжатый чанк {len(out)} > лимита слота {max_slot_size}")
    return bytes(out)


def _update_contentsb_toc(toc_path: str, updates: dict[int, tuple[int, int]]):
    """updates: {cas05_offset: (orig_sz, new_sz)}. Updates both chunk and bundle tables."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    bak_toc = os.path.join(BACKUP_DIR, "contentsb.toc.orig")
    if not os.path.exists(bak_toc):
        with open(toc_path, "rb") as src, open(bak_toc, "wb") as dst:
            dst.write(src.read())

    with open(toc_path, "rb") as f:
        toc = bytearray(f.read())

    h = struct.unpack(">16I", toc[0x22C:0x22C + 64])
    tbl = 0x22C + h[6]
    after_tbl = 0x22C + h[8]

    for off, (orig_sz, new_sz) in updates.items():
        for i in range(h[5]):
            pos = tbl + i * 12
            fl, cas_idx, c_off, c_sz = struct.unpack_from(">HHII", toc, pos)
            if cas_idx == 0x0501 and c_off == off:
                struct.pack_into(">I", toc, pos + 8, new_sz)
        # Update bundle table entries matching offset (handles repeated re-patching of same slot)
        off_bytes = struct.pack(">I", off)
        p = after_tbl
        while True:
            bp = toc.find(off_bytes, p)
            if bp == -1 or bp + 8 > len(toc):
                break
            cur_sz = struct.unpack_from(">I", toc, bp + 4)[0]
            if 12 <= cur_sz <= max(orig_sz, new_sz):
                struct.pack_into(">I", toc, bp + 4, new_sz)
            p = bp + 4

    with open(toc_path, "wb") as f:
        f.write(toc)
        f.flush()


def _bleed_rgb_into_transparent(rgb: np.ndarray, mask: np.ndarray, radius: int = 16) -> np.ndarray:
    """Propagate edge RGB colors outward into transparent pixels to prevent black border/BC1 bleed."""
    out = rgb.copy()
    filled = mask.copy()
    for _ in range(radius):
        if np.all(filled):
            break
        acc = np.zeros(out.shape, dtype=np.int32)
        cnt = np.zeros(filled.shape, dtype=np.int32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sy0, sy1 = max(0, -dy), out.shape[0] - max(0, dy)
            sx0, sx1 = max(0, -dx), out.shape[1] - max(0, dx)
            dy0, dy1 = max(0, dy), out.shape[0] - max(0, -dy)
            dx0, dx1 = max(0, dx), out.shape[1] - max(0, -dx)
            m = filled[sy0:sy1, sx0:sx1]
            acc[dy0:dy1, dx0:dx1] += out[sy0:sy1, sx0:sx1] * m[:, :, None]
            cnt[dy0:dy1, dx0:dx1] += m
        new_px = (~filled) & (cnt > 0)
        if not np.any(new_px):
            break
        out[new_px] = (acc[new_px] // cnt[new_px][:, None]).astype(np.uint8)
        filled |= new_px
    return out


def auto_split_3_colors(rgba_img: Image.Image) -> tuple[Image.Image, Image.Image, list[tuple[int, int, int]]]:
    """Quantize opaque pixels into up to 3 dominant colors -> (alpha_rgb, recolor1_rgb, palette)."""
    arr = np.array(rgba_img.convert("RGBA"))
    a_ch = arr[:, :, 3].copy()
    a_ch[a_ch < 8] = 0
    a_ch[a_ch > 247] = 255
    alpha_arr = np.dstack([a_ch, a_ch, a_ch])

    opaque = a_ch > 8
    solid = a_ch > 200
    if not np.any(opaque):
        return Image.fromarray(alpha_arr, "RGB"), Image.new("RGB", rgba_img.size, (0, 0, 0)), []

    sample_src = Image.fromarray(arr, "RGBA").resize((128, 128), Image.Resampling.BILINEAR)
    s_rgba = np.array(sample_src)
    s_mask = s_rgba[:, :, 3] > (200 if np.any(s_rgba[:, :, 3] > 200) else 40)
    if np.any(s_mask):
        flat = s_rgba[s_mask][:, :3]
        strip = Image.fromarray(flat.reshape(1, -1, 3), "RGB")
        q = strip.quantize(colors=3, method=Image.Quantize.MEDIANCUT)
        pal_raw = q.getpalette()[:9]
        centers = [tuple(pal_raw[i:i + 3]) for i in range(0, len(pal_raw), 3)]
        uniq = []
        for c in centers:
            if all(sum((a - b) ** 2 for a, b in zip(c, u)) > 2500 for u in uniq):
                uniq.append(c)
        centers = uniq[:3]
    else:
        centers = [(255, 255, 255)]

    if not centers:
        centers = [(255, 255, 255)]

    # Use core (solid) pixels if available to compute soft weights, or all opaque pixels
    rgb_pts = arr[opaque][:, :3].astype(np.float32)
    c_np = np.array(centers, dtype=np.float32)
    dist2 = np.sum((rgb_pts[:, None, :] - c_np[None, :, :]) ** 2, axis=2)

    # Smooth transition between nearest colors where pixels are genuine anti-aliased mixes,
    # keeping core regions crisp 1-hot on R/G/B.
    inv_w = 1.0 / np.maximum(dist2, 16.0) ** 2
    weights = inv_w / np.sum(inv_w, axis=1, keepdims=True)
    # Snap strong dominance (> 0.85) to pure channel for maximum clarity and compression
    top_idx = np.argmax(weights, axis=1)
    top_val = weights[np.arange(len(weights)), top_idx]
    pure = np.eye(len(centers), dtype=np.float32)[top_idx]
    blended = np.where((top_val > 0.85)[:, None], pure, weights)

    channels = np.array([[255.0, 0.0, 0.0], [0.0, 255.0, 0.0], [0.0, 0.0, 255.0]], dtype=np.float32)[:len(centers)]
    rec_pts = np.clip(np.round(blended @ channels), 0, 255).astype(np.uint8)

    rec_arr = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.uint8)
    rec_arr[opaque] = rec_pts
    # Bleed recolor1 colors outward into transparent regions so edge filtering never blends with black (0,0,0)
    bleed_src = solid if np.any(solid) else opaque
    if np.any(~bleed_src):
        rec_bleed = rec_arr.copy()
        rec_bleed = _bleed_rgb_into_transparent(rec_bleed, bleed_src, radius=16)
        rec_arr[~opaque] = rec_bleed[~opaque]
        # Also replace dim semi-transparent edge pixels' recolor with bled pure color so alpha carries the AA alone
        rim = opaque & (~bleed_src)
        rec_arr[rim] = rec_bleed[rim]
    return Image.fromarray(alpha_arr, "RGB"), Image.fromarray(rec_arr, "RGB"), centers


def _encode_ui_slot_autofit(framed_512: Image.Image, dim: int, swz_dim: int, slot: dict, label: str) -> bytes:
    """Encode RGBA image to BC3+Kraken, automatically reducing color/gradient noise if needed to fit slot."""
    res = framed_512.resize((dim, dim), Image.Resampling.LANCZOS)
    attempts: list[Image.Image] = [res]
    arr0 = np.array(res)
    arr0[arr0[:, :, 3] < 24, 3] = 0
    clean_res = Image.fromarray(arr0, "RGBA")

    bin_a = np.where(arr0[:, :, 3] >= 128, 255, 0).astype(np.uint8)
    for n_colors in (64, 32, 16, 8, 4):
        q_rgb = clean_res.convert("RGB").quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
        a_ch = arr0[:, :, 3] if n_colors >= 16 else bin_a
        attempts.append(Image.fromarray(np.dstack([np.array(q_rgb), a_ch]), "RGBA"))

    for div in (2, 4, 8):
        sub = max(16, dim // div)
        small = clean_res.resize((sub, sub), Image.Resampling.BILINEAR)
        s_bin_a = np.where(np.array(small)[:, :, 3] >= 128, 255, 0).astype(np.uint8)
        for n_colors in (32, 8, 4, 2):
            q_rgb = small.convert("RGB").quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
            q_rgba = Image.fromarray(np.dstack([np.array(q_rgb), s_bin_a]), "RGBA")
            attempts.append(q_rgba.resize((dim, dim), Image.Resampling.NEAREST))

    best_any_len = None
    for cand in attempts:
        canvas = Image.new("RGBA", (swz_dim, swz_dim), (0, 0, 0, 0))
        canvas.paste(cand, (0, 0), cand)
        bc3 = encode_image_to_bc3(canvas)
        swz = bytes(pyswizzle.ps4_swizzle(bc3, (swz_dim, swz_dim), (4, 4), 16))
        best = None
        for lvl in (7, 8, 9):
            comp = oodle_compress_kraken(swz, lvl)
            if best is None or len(comp) < len(best):
                best = comp
        if best_any_len is None or len(best) < best_any_len:
            best_any_len = len(best)
        if len(best) <= slot["comp_max"]:
            codec_byte = 0x70 | ((len(best) >> 16) & 0x0F)
            c16 = len(best) & 0xFFFF
            hdr = struct.pack(">IBBH", slot["unc"], slot["fl"], codec_byte, c16)
            return (hdr + best).ljust(slot["size"], b"\x00")
    raise RuntimeError(f"{label}: сжатый размер {best_any_len} > лимита слота {slot['comp_max']}")


def _pack_1024_autofit(img_1024_rgb: Image.Image, max_slot_sz: int, label: str) -> bytes:
    """Pack 1024x1024 RGB image into BC1+Kraken, falling back cleanly for tight slots."""
    attempts = [img_1024_rgb]
    for n_colors in (32, 16, 8, 4, 2):
        attempts.append(img_1024_rgb.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB"))
    for work_dim in (512, 256):
        sm = img_1024_rgb.resize((work_dim, work_dim), Image.Resampling.BILINEAR)
        for n_colors in (16, 8, 4):
            q = sm.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
            attempts.append(q.resize((1024, 1024), Image.Resampling.BILINEAR))
    for work_dim in (512, 256, 128):
        sm = img_1024_rgb.resize((work_dim, work_dim), Image.Resampling.BILINEAR)
        for n_colors in (8, 4, 2):
            q = sm.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
            attempts.append(q.resize((1024, 1024), Image.Resampling.NEAREST))

    for cand in attempts:
        swz = bytes(pyswizzle.ps4_swizzle(encode_bc1_linear(cand), (1024, 1024), (4, 4), 8))
        try:
            return _pack_chunk_exact([swz[:262144], swz[262144:]], max_slot_sz, label)
        except RuntimeError:
            pass
    raise RuntimeError(f"{label}: не удалось сжать в лимит {max_slot_sz} байт")


def install_custom_logo(slot_info: dict, framed_512: Image.Image, framed_1024: Image.Image | None = None) -> None:
    """Install framed 512x512 (and optional native 1024x1024) RGBA image into UI + 3D/Jersey/Ice."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    pkg = slot_info["pkg_name"]
    slot_bak_dir = os.path.join(BACKUP_DIR, pkg)
    os.makedirs(slot_bak_dir, exist_ok=True)

    # 1. Patch UI slots (XL 512x512 + SM 164x164)
    cas02 = slot_info["cas02"]
    with open(cas02, "r+b") as f:
        for key, dim, swz_dim in [("xl_slot", 512, 512), ("sm_slot", 164, 192)]:
            sl = slot_info[key]
            bak = os.path.join(slot_bak_dir, f"{key}_orig.bin")
            if not os.path.exists(bak):
                f.seek(sl["offset"])
                open(bak, "wb").write(f.read(sl["size"]))
            new_blk = _encode_ui_slot_autofit(framed_512, dim, swz_dim, sl, f"{pkg}/{key}")
            f.seek(sl["offset"])
            f.write(new_blk)
        f.flush()

    # 2. Prepare 1024x1024 3D/Jersey/Ice layers
    main_chunks = slot_info["main_chunks"]
    alpha_idx = slot_info.get("alpha_idx", 1)
    recolor1_idx = slot_info.get("recolor1_idx", 2)
    color_idx = slot_info.get("color_idx")
    use_fc = bool(slot_info.get("prefer_fullcolor") and color_idx is not None)

    img_1024 = framed_1024 if framed_1024 is not None else framed_512.resize((1024, 1024), Image.Resampling.LANCZOS)
    ka = np.array(img_1024)
    opaque = ka[:, :, 3] > 8

    if use_fc:
        a_ch = ka[:, :, 3].copy()
        a_ch[a_ch < 8] = 0
        a_ch[a_ch > 247] = 255
        alpha_im = Image.fromarray(np.dstack([a_ch, a_ch, a_ch]), "RGB")
        color_arr = np.zeros((1024, 1024, 3), dtype=np.uint8)
        color_arr[opaque] = ka[opaque][:, :3]
        alpha_packed = _pack_1024_autofit(alpha_im, main_chunks[alpha_idx]["size"], f"{pkg}/alpha")
        fc_packed = _pack_1024_autofit(Image.fromarray(color_arr, "RGB"), main_chunks[color_idx]["size"], f"{pkg}/color")
        rec1_packed = None
    else:
        alpha_im, rec1_im, _ = auto_split_3_colors(img_1024)
        alpha_packed = _pack_1024_autofit(alpha_im, main_chunks[alpha_idx]["size"], f"{pkg}/alpha")
        rec1_packed = _pack_1024_autofit(rec1_im, main_chunks[recolor1_idx]["size"], f"{pkg}/recolor1")
        fc_packed = None

    zeros_262k = b"\x00" * 262144
    flat_normal = b"\x80\x80\xff\xff" * (262144 // 4)
    cas05 = slot_info["cas05"]
    toc_updates = {}

    with open(cas05, "r+b") as f:
        for idx, ch in enumerate(main_chunks):
            bak = os.path.join(slot_bak_dir, f"main_{idx}_orig.bin")
            if not os.path.exists(bak):
                f.seek(ch["offset"])
                open(bak, "wb").write(f.read(ch["size"]))
            if idx == alpha_idx:
                packed = alpha_packed
            elif use_fc and idx == color_idx:
                packed = fc_packed
            elif (not use_fc) and idx == recolor1_idx:
                packed = rec1_packed
            else:
                packed = _pack_chunk_exact([zeros_262k, zeros_262k], ch["size"], f"{pkg}/main_{idx}")
            f.seek(ch["offset"])
            f.write(packed.ljust(ch["size"], b"\x00"))
            toc_updates[ch["offset"]] = (ch["size"], len(packed))

        for idx, ch in enumerate(slot_info["coeff_chunks"]):
            bak = os.path.join(slot_bak_dir, f"coeff_{idx}_orig.bin")
            if not os.path.exists(bak):
                f.seek(ch["offset"])
                open(bak, "wb").write(f.read(ch["size"]))
            packed = _pack_chunk_exact([zeros_262k, zeros_262k], ch["size"], f"{pkg}/coeff_{idx}")
            f.seek(ch["offset"])
            f.write(packed.ljust(ch["size"], b"\x00"))
            toc_updates[ch["offset"]] = (ch["size"], len(packed))

        for idx, ch in enumerate(slot_info["norm_chunks"]):
            bak = os.path.join(slot_bak_dir, f"norm_{idx}_orig.bin")
            if not os.path.exists(bak):
                f.seek(ch["offset"])
                open(bak, "wb").write(f.read(ch["size"]))
            packed = _pack_chunk_exact([flat_normal] * 4, ch["size"], f"{pkg}/norm_{idx}")
            f.seek(ch["offset"])
            f.write(packed.ljust(ch["size"], b"\x00"))
            toc_updates[ch["offset"]] = (ch["size"], len(packed))
        f.flush()

    _update_contentsb_toc(slot_info["toc_path"], toc_updates)


def restore_custom_logo(slot_info: dict) -> None:
    pkg = slot_info["pkg_name"]
    slot_bak_dir = os.path.join(BACKUP_DIR, pkg)
    if not os.path.exists(slot_bak_dir):
        raise RuntimeError(f"Бэкап для {pkg} не найден")

    with open(slot_info["cas02"], "r+b") as f:
        for key in ("xl_slot", "sm_slot"):
            sl = slot_info[key]
            bak = os.path.join(slot_bak_dir, f"{key}_orig.bin")
            if os.path.exists(bak):
                f.seek(sl["offset"])
                f.write(open(bak, "rb").read())
        f.flush()

    toc_updates = {}
    with open(slot_info["cas05"], "r+b") as f:
        for prefix, chunks in [
            ("main", slot_info["main_chunks"]),
            ("coeff", slot_info["coeff_chunks"]),
            ("norm", slot_info["norm_chunks"]),
        ]:
            for idx, ch in enumerate(chunks):
                bak = os.path.join(slot_bak_dir, f"{prefix}_{idx}_orig.bin")
                if os.path.exists(bak):
                    orig = open(bak, "rb").read()
                    f.seek(ch["offset"])
                    f.write(orig)
                    toc_updates[ch["offset"]] = (ch["size"], len(orig))
        f.flush()

    _update_contentsb_toc(slot_info["toc_path"], toc_updates)


def decode_ui_logo(slot_info: dict) -> Image.Image:
    sl = slot_info["xl_slot"]
    with open(slot_info["cas02"], "rb") as f:
        f.seek(sl["offset"])
        hdr = f.read(8)
        unc, fl, codec, c16 = struct.unpack(">IBBH", hdr)
        comp = ((codec & 0x0F) << 16) | c16
        comp_data = f.read(comp)
    raw = oodle_decompress(comp_data, unc)
    lin = pyswizzle.ps4_deswizzle(raw, (512, 512), (4, 4), 16)
    return decode_bc3_linear(lin, 512, 512)


def load_modified_logos() -> dict:
    if os.path.exists(META_PATH):
        try:
            return json.load(open(META_PATH, "r", encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_modified_logos(meta: dict) -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


class LogosTab(tk.Frame):
    """GUI tab for replacing Create-a-Team custom logos (UI + 3D/Jersey/Ice)."""

    def __init__(self, parent):
        super().__init__(parent, bg="#111622")
        self.logos: dict[str, dict] = {}
        self.keys_ordered: list[str] = []
        self.selected_key: str | None = None
        self.modified_meta: dict = load_modified_logos()

        self.source_img: Image.Image | None = None
        self.offset_x: float = 0.0
        self.offset_y: float = 0.0
        self.zoom_scale: float = 1.0
        self.drag_x: float = 0.0
        self.drag_y: float = 0.0
        self.is_dragging: bool = False

        self._build_ui()
        threading.Thread(target=self._init_scan, daemon=True).start()

    def _build_ui(self):
        left = tk.Frame(self, bg="#171E2E", width=350, padx=12, pady=12)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        left.pack_propagate(False)

        tk.Label(left, text="Слоты логотипов (где искать в игре):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(
            left,
            text="Примечание: в игре эти шаблоны красятся в 3 цвета клуба (настраиваются в «Стиль логотипа»).",
            bg="#171E2E",
            fg="#8FA1BD",
            font=("Segoe UI", 8),
            wraplength=325,
            justify="left",
        ).pack(anchor="w", pady=(2, 6))
        tk.Button(left, text="Обновить индекс логотипов", command=self._rescan, bg="#253047", fg="#E6EDF7", relief=tk.FLAT, padx=8, pady=4).pack(fill=tk.X, pady=(0, 8))

        lb_frame = tk.Frame(left, bg="#0F1420")
        lb_frame.pack(fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(lb_frame)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = tk.Listbox(lb_frame, bg="#0F1420", fg="#E6EDF7", selectbackground="#2E6F40", font=("Consolas", 9), borderwidth=0, highlightthickness=0, yscrollcommand=sb.set)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        right = tk.Frame(self, bg="#171E2E", padx=18, pady=16)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lbl_title = tk.Label(right, text="Выберите слот логотипа слева", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 15, "bold"))
        self.lbl_title.pack(anchor="w")
        self.lbl_hint = tk.Label(right, text="Где искать в игре: Создать команду → Логотипы и бренды → Пользовательские логотипы", bg="#171E2E", fg="#A3BE8C", font=("Segoe UI", 10, "bold"))
        self.lbl_hint.pack(anchor="w", pady=(4, 2))
        self.lbl_info = tk.Label(right, text="Замена обновляет и меню (cas_02), и 3D/форму/лёд (pkg05 + contentsb.toc)", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9))
        self.lbl_info.pack(anchor="w", pady=(0, 12))

        prev = tk.Frame(right, bg="#171E2E")
        prev.pack(anchor="w", pady=6)

        c1 = tk.Frame(prev, bg="#171E2E")
        c1.pack(side=tk.LEFT, padx=(0, 20))
        tk.Label(c1, text="Текущий логотип (512×512)", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.cur_canvas = tk.Canvas(c1, width=280, height=280, bg="#222938", highlightthickness=1, highlightbackground="#33415C")
        self.cur_canvas.pack()

        c2 = tk.Frame(prev, bg="#171E2E")
        c2.pack(side=tk.LEFT, padx=(0, 20))
        tk.Label(c2, text="Редактор (Drag & Zoom)", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.edit_canvas = tk.Canvas(c2, width=280, height=280, bg="#222938", highlightthickness=1, highlightbackground="#33415C", cursor="fleur")
        self.edit_canvas.pack()
        self.edit_canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.edit_canvas.bind("<B1-Motion>", self._on_drag_move)
        self.edit_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "is_dragging", False))
        self.edit_canvas.bind("<MouseWheel>", self._on_wheel)

        c3 = tk.Frame(prev, bg="#171E2E")
        c3.pack(side=tk.LEFT)
        self.lbl_mask = tk.Label(c3, text="Маска 3 цветов / Полноцвет", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold"))
        self.lbl_mask.pack(anchor="w", pady=(0, 4))
        self.mask_canvas = tk.Canvas(c3, width=280, height=280, bg="#0C1018", highlightthickness=1, highlightbackground="#33415C")
        self.mask_canvas.pack()

        self.swatch_frame = tk.Frame(c3, bg="#171E2E")
        self.swatch_frame.pack(fill=tk.X, pady=(6, 0))
        self.swatch_items = []
        for idx_lbl in ("Цвет 1 (R)", "Цвет 2 (G)", "Цвет 3 (B)"):
            row = tk.Frame(self.swatch_frame, bg="#171E2E")
            row.pack(fill=tk.X, pady=1)
            box = tk.Label(row, text="  ", bg="#222938", width=3, relief=tk.SOLID, borderwidth=1)
            box.pack(side=tk.LEFT, padx=(0, 6))
            txt = tk.Label(row, text=f"{idx_lbl}: —", bg="#171E2E", fg="#CBD5E1", font=("Consolas", 8))
            txt.pack(side=tk.LEFT, anchor="w")
            self.swatch_items.append((idx_lbl, box, txt))

        btns = tk.Frame(right, bg="#171E2E")
        btns.pack(anchor="w", pady=(14, 8))
        tk.Button(btns, text="1. Выбрать PNG", command=self._pick_png, bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=8).pack(side=tk.LEFT, padx=(0, 10))
        self.btn_install = tk.Button(btns, text="2. Установить логотип", command=self._install, bg="#16A34A", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=8, state=tk.DISABLED)
        self.btn_install.pack(side=tk.LEFT, padx=(0, 10))
        self.btn_restore = tk.Button(btns, text="Восстановить оригинал", command=self._restore_one, bg="#B91C1C", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=8, state=tk.DISABLED)
        self.btn_restore.pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(btns, text="Сбросить фрейм", command=self._reset_frame, bg="#253047", fg="#E6EDF7", font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=8).pack(side=tk.LEFT)

        self.lbl_status = tk.Label(right, text="Сканирование слотов...", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9))
        self.lbl_status.pack(anchor="w", pady=(6, 0))

    def _init_scan(self, force=False):
        try:
            self.logos = scan_custom_logos(force_refresh=force)
            self.after(0, self._populate_list)
        except Exception as e:
            self.after(0, lambda: self.lbl_status.config(text=f"Ошибка скана: {e}"))

    def _rescan(self):
        self.lbl_status.config(text="Пересканирование архивов...")
        threading.Thread(target=lambda: self._init_scan(True), daemon=True).start()

    def _populate_list(self):
        self.listbox.delete(0, tk.END)
        self.keys_ordered = []
        for _, _, pkg_name, _, _ in CUSTOM_LOGO_DEFS:
            if pkg_name not in self.logos:
                continue
            self.keys_ordered.append(pkg_name)
            tag = "[MOD] " if pkg_name in self.modified_meta else "      "
            self.listbox.insert(tk.END, f"{tag}{self.logos[pkg_name]['label']}")
        self.lbl_status.config(text=f"Готово: найдено {len(self.keys_ordered)} слотов (включая полноцветные без перекраски).")

    def _on_select(self, _ev):
        sel = self.listbox.curselection()
        if not sel:
            return
        key = self.keys_ordered[sel[0]]
        self.selected_key = key
        info = self.logos[key]
        mod_tag = " [ЗАМЕНЁН]" if key in self.modified_meta else ""
        self.lbl_title.config(text=f"{info['label']}{mod_tag}")
        self.lbl_hint.config(text=f"Где найти в игре: {info.get('hint', 'Пользовательские логотипы')}")
        mode_txt = "ОРИГИНАЛЬНЫЕ ЦВЕТА PNG (без перекраски)" if info.get("prefer_fullcolor") else "3 цвета клуба (recolor1)"
        self.lbl_info.config(text=f"Режим: {mode_txt} | UI ID: {info['ui_id']} | 3D: {info['pkg_name']}")
        self.lbl_mask.config(text="Полноцвет (как в PNG)" if info.get("prefer_fullcolor") else "Маска 3 цветов (R/G/B)")
        self.btn_restore.config(state=tk.NORMAL if key in self.modified_meta or os.path.exists(os.path.join(BACKUP_DIR, key)) else tk.DISABLED)
        try:
            cur = decode_ui_logo(info)
            self._show_on_canvas(self.cur_canvas, cur, "_cur_tk")
        except Exception as e:
            self.lbl_status.config(text=f"Ошибка декода UI: {e}")
        if self.source_img is not None:
            self._render_editor()

    def _show_on_canvas(self, canvas: tk.Canvas, img: Image.Image, attr: str):
        disp = img.resize((280, 280), Image.Resampling.BILINEAR)
        tk_im = ImageTk.PhotoImage(disp)
        setattr(self, attr, tk_im)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=tk_im)

    def _pick_png(self):
        p = filedialog.askopenfilename(title="Выберите PNG логотипа", filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All", "*.*")])
        if not p:
            return
        self.source_img = Image.open(p).convert("RGBA")
        self._reset_frame()
        self.btn_install.config(state=tk.NORMAL if self.selected_key else tk.DISABLED)

    def _reset_frame(self):
        if self.source_img is None:
            return
        w, h = self.source_img.size
        self.zoom_scale = min(460.0 / max(1, w), 460.0 / max(1, h))
        self.offset_x = 0.0
        self.offset_y = 0.0
        self._render_editor()

    def _compose(self, size: int = 512) -> Image.Image:
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        if self.source_img is None:
            return canvas
        mul = size / 512.0
        nw = max(1, int(round(self.source_img.width * self.zoom_scale * mul)))
        nh = max(1, int(round(self.source_img.height * self.zoom_scale * mul)))
        res = self.source_img.resize((nw, nh), Image.Resampling.LANCZOS)
        x = int(round(size / 2.0 - nw / 2.0 + self.offset_x * mul))
        y = int(round(size / 2.0 - nh / 2.0 + self.offset_y * mul))
        canvas.paste(res, (x, y), res)
        return canvas

    def _compose_512(self) -> Image.Image:
        return self._compose(512)

    def _render_editor(self):
        comp = self._compose_512()
        self._show_on_canvas(self.edit_canvas, comp, "_edit_tk")
        info = self.logos.get(self.selected_key or "", {})
        if info.get("prefer_fullcolor"):
            self._show_on_canvas(self.mask_canvas, comp, "_mask_tk")
            for idx_lbl, box, txt in self.swatch_items:
                box.config(bg="#222938")
                txt.config(text=f"{idx_lbl}: из PNG")
        else:
            _, rec1, centers = auto_split_3_colors(comp)
            self._show_on_canvas(self.mask_canvas, rec1, "_mask_tk")
            for i, (idx_lbl, box, txt) in enumerate(self.swatch_items):
                if i < len(centers):
                    r, g, b = [int(v) for v in centers[i]]
                    hx = f"#{r:02X}{g:02X}{b:02X}"
                    box.config(bg=hx)
                    txt.config(text=f"{idx_lbl}: {hx} ({r},{g},{b})")
                else:
                    box.config(bg="#222938")
                    txt.config(text=f"{idx_lbl}: —")

    def _on_drag_start(self, ev):
        if self.source_img is None:
            return
        self.is_dragging = True
        self.drag_x, self.drag_y = ev.x, ev.y

    def _on_drag_move(self, ev):
        if not self.is_dragging or self.source_img is None:
            return
        scale = 512.0 / 280.0
        self.offset_x += (ev.x - self.drag_x) * scale
        self.offset_y += (ev.y - self.drag_y) * scale
        self.drag_x, self.drag_y = ev.x, ev.y
        self._render_editor()

    def _on_wheel(self, ev):
        if self.source_img is None:
            return
        factor = 1.08 if ev.delta > 0 else 1.0 / 1.08
        self.zoom_scale = max(0.05, min(10.0, self.zoom_scale * factor))
        self._render_editor()

    def _install(self):
        if not self.selected_key or self.source_img is None:
            return
        info = self.logos[self.selected_key]
        framed = self._compose(512)
        framed_1024 = self._compose(1024)
        try:
            install_custom_logo(info, framed, framed_1024)
            self.modified_meta[self.selected_key] = {"label": info["label"]}
            save_modified_logos(self.modified_meta)
            self._populate_list()
            self._show_on_canvas(self.cur_canvas, framed, "_cur_tk")
            self.btn_restore.config(state=tk.NORMAL)
            self.lbl_status.config(text=f"Установлен {info['label']} (UI + 3D/Форма/Лёд)!")
            messagebox.showinfo("Готово!", f"Логотип {info['label']} успешно установлен!\n\n{info.get('hint', '')}")
        except Exception as e:
            messagebox.showerror("Ошибка установки", str(e))

    def _restore_one(self):
        if not self.selected_key:
            return
        info = self.logos[self.selected_key]
        try:
            restore_custom_logo(info)
            self.modified_meta.pop(self.selected_key, None)
            save_modified_logos(self.modified_meta)
            self._populate_list()
            cur = decode_ui_logo(info)
            self._show_on_canvas(self.cur_canvas, cur, "_cur_tk")
            self.lbl_status.config(text=f"Восстановлен оригинал {info['label']}.")
            messagebox.showinfo("Готово!", f"Оригинал {info['label']} восстановлен.")
        except Exception as e:
            messagebox.showerror("Ошибка восстановления", str(e))
