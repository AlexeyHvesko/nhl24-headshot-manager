import json
import os
import re
import struct
import threading
import tkinter as tk
import unicodedata
from tkinter import filedialog, messagebox

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import numpy as np
import pyswizzle
import texture2ddecoder
from PIL import Image, ImageTk

from headshot_manager import ROOT_DIR, TOOLS_DIR, oodle_compress_kraken, oodle_decompress
from logos_manager import (
    BACKUP_DIR as LOGO_BACKUP_DIR,
    _find_hdr132_offsets,
    candidate_game_files,
    encode_bc1_linear,
)

CACHE_PATH = os.path.join(TOOLS_DIR, "gamefaces_index_cache.json")
BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "gamefaces")
META_PATH = os.path.join(BACKUP_DIR, "modified_gamefaces.json")
LANDMARKER_PATH = os.path.join(TOOLS_DIR, "face_landmarker.task")

_FACE_OVAL_IDX = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
    397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
    172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109,
]
_LEFT_EYE_IDX = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
_RIGHT_EYE_IDX = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]

_LANDMARKER = None


def _get_landmarker():
    global _LANDMARKER
    if _LANDMARKER is None:
        if not os.path.exists(LANDMARKER_PATH):
            import urllib.request
            url = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
            urllib.request.urlretrieve(url, LANDMARKER_PATH)
        base_opts = mp_python.BaseOptions(model_asset_path=LANDMARKER_PATH)
        opts = mp_vision.FaceLandmarkerOptions(
            base_options=base_opts,
            num_faces=1,
            min_face_detection_confidence=0.15,
            min_face_presence_confidence=0.15,
        )
        _LANDMARKER = mp_vision.FaceLandmarker.create_from_options(opts)
    return _LANDMARKER


def _norm_slug(text: str) -> str:
    s = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _cas_path_for_id(base_gen4b_dir: str, cas_id: int) -> str:
    pkg = (cas_id >> 8) & 0xFF
    num = cas_id & 0xFF
    return os.path.join(base_gen4b_dir, "superbundlelayout", f"nhl_installpackage_{pkg:02d}", f"cas_{num:02d}.cas")


def _resolve_head_color_chunk_via_toc(
    toc: bytes,
    hdr132_offs: list[int],
    cas_bufs: dict[int, bytes],
    base_gen4b_dir: str,
) -> dict | None:
    """Resolve active 1024x1024 BC1 color chunk (524288B or 701440B) for generic or licensed head."""
    if not hdr132_offs:
        return None

    needle = struct.pack(">I", hdr132_offs[0])
    pos = 0
    tp = -1
    while True:
        idx = toc.find(needle, pos)
        if idx == -1:
            break
        if idx + 8 <= len(toc):
            fl = struct.unpack_from(">I", toc, idx + 4)[0]
            if 16 <= fl <= 256:
                tp = idx
                break
        pos = idx + 1
    if tp == -1:
        return None

    cur = tp + len(hdr132_offs) * 8
    for _ in range(len(hdr132_offs)):
        if cur + 8 > len(toc):
            break
        w0 = struct.unpack_from(">I", toc, cur)[0]
        if w0 < 0x10000:
            if cur + 12 > len(toc):
                break
            cas_id, o, s = struct.unpack_from(">III", toc, cur)
            size_pos = cur + 8
            cur += 12
        else:
            cas_id = 0x0501
            o, s = struct.unpack_from(">II", toc, cur)
            size_pos = cur + 4
            cur += 8

        if cas_id not in cas_bufs:
            cp = _cas_path_for_id(base_gen4b_dir, cas_id)
            if not os.path.exists(cp):
                continue
            with open(cp, "rb") as cf:
                cas_bufs[cas_id] = cf.read()

        cbuf = cas_bufs[cas_id]
        if o >= len(cbuf) or s == 0 or s > 2_000_000:
            continue

        p = o
        blk_sizes = []
        blk_uncs = []
        while p < o + s and len(blk_sizes) < 4:
            u, _fl, co, c16 = struct.unpack(">IBBH", cbuf[p:p + 8])
            c = ((co & 0xF) << 16) | c16
            if (co & 0xF0) != 0x70 or u not in (262144, 177152):
                break
            blk_sizes.append(8 + c)
            blk_uncs.append(u)
            p += 8 + c
        total_unc = sum(blk_uncs)
        if total_unc in (524288, 701440) and blk_uncs[:2] == [262144, 262144]:
            return {
                "cas_id": cas_id,
                "cas": _cas_path_for_id(base_gen4b_dir, cas_id),
                "offset": o,
                "size": s,
                "toc_size_pos": size_pos,
                "total_unc": total_unc,
                "blk_sizes": blk_sizes,
            }
    return None


def scan_all_head_slots(force_refresh: bool = False) -> dict[str, dict]:
    """Scan all generic (male_60xxx) and licensed (licensed/*) 1024x1024 head color textures."""
    if not force_refresh and os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict) and raw.get("version") == 2 and len(raw.get("slots", {})) >= 300:
                return raw["slots"]
        except Exception:
            pass

    cas05_cands = candidate_game_files("superbundlelayout", "nhl_installpackage_05", "cas_01.cas")
    toc_cands = candidate_game_files("contentsb.toc")
    if not cas05_cands or not toc_cands:
        raise FileNotFoundError("Не найдены архивы nhl_installpackage_05/cas_01.cas или contentsb.toc")

    slots: dict[str, dict] = {}
    pat_gen = re.compile(rb"content/character/skater/shared/head/generic/male_(\d+)/textures/head_male_\1_color\x00")
    pat_lic = re.compile(rb"content/character/skater/shared/head/licensed/([a-z0-9_]+)/textures/head_\1_color\x00")

    for cas05, toc_path in zip(reversed(cas05_cands), reversed(toc_cands)):
        base_dir = os.path.dirname(toc_path)
        with open(cas05, "rb") as f:
            buf05 = f.read()
        with open(toc_path, "rb") as f:
            toc = f.read()
        cas_bufs: dict[int, bytes] = {0x0501: buf05}

        for m in pat_gen.finditer(buf05):
            hid = int(m.group(1))
            key = f"male_{hid}"
            hdr_offs = _find_hdr132_offsets(buf05, m.start(), 4096)
            ch = _resolve_head_color_chunk_via_toc(toc, hdr_offs, cas_bufs, base_dir)
            if not ch:
                continue
            bak = os.path.join(BACKUP_DIR, f"{key}_orig.bin")
            if os.path.exists(bak):
                ch["size"] = max(ch["size"], os.path.getsize(bak))
            slots[key] = {
                "key": key,
                "kind": "generic",
                "headid": hid,
                "slug": "",
                "toc_path": toc_path,
                **ch,
            }

        for m in pat_lic.finditer(buf05):
            slug = m.group(1).decode("ascii")
            key = f"lic_{slug}"
            hdr_offs = _find_hdr132_offsets(buf05, m.start(), 4096)
            ch = _resolve_head_color_chunk_via_toc(toc, hdr_offs, cas_bufs, base_dir)
            if not ch:
                continue
            bak = os.path.join(BACKUP_DIR, f"{key}_orig.bin")
            if os.path.exists(bak):
                ch["size"] = max(ch["size"], os.path.getsize(bak))
            slots[key] = {
                "key": key,
                "kind": "licensed",
                "headid": None,
                "slug": slug,
                "toc_path": toc_path,
                **ch,
            }

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump({"version": 2, "slots": slots}, f, indent=2)
    return slots


def scan_generic_head_slots(force_refresh: bool = False) -> dict[int, dict]:
    """Backward-compatible wrapper returning generic male_60xxx slots keyed by int headid."""
    all_slots = scan_all_head_slots(force_refresh=force_refresh)
    return {v["headid"]: v for v in all_slots.values() if v["kind"] == "generic" and v["headid"] is not None}


def _decompress_oodle_blocks(cdata: bytes, expected_unc: int) -> bytes:
    raw = bytearray()
    p = 0
    while p + 8 <= len(cdata) and len(raw) < expected_unc:
        u, _fl, co, c16 = struct.unpack(">IBBH", cdata[p:p + 8])
        c = ((co & 0x0F) << 16) | c16
        raw.extend(oodle_decompress(cdata[p + 8:p + 8 + c], u))
        p += 8 + c
    return bytes(raw[:expected_unc])


def _read_chunk_decompressed(cas_path: str, offset: int, size: int, expected_unc: int) -> bytes:
    with open(cas_path, "rb") as f:
        f.seek(offset)
        cdata = f.read(size)
    return _decompress_oodle_blocks(cdata, expected_unc)


def decode_head_uv(slot: dict, from_backup: bool = False) -> Image.Image:
    """Decode top 1024x1024 BC1 PS4-swizzled head color texture to RGB PIL Image."""
    total_unc = slot.get("total_unc", 524288)
    bak_path = os.path.join(BACKUP_DIR, f"{slot['key']}_orig.bin")
    if from_backup and os.path.exists(bak_path):
        with open(bak_path, "rb") as f:
            raw = _decompress_oodle_blocks(f.read(), total_unc)
    else:
        raw = _read_chunk_decompressed(slot["cas"], slot["offset"], slot["size"], total_unc)
    lin = pyswizzle.ps4_deswizzle(raw[:524288], (1024, 1024), (4, 4), 8)
    bgra = texture2ddecoder.decode_bc1(lin, 1024, 1024)
    return Image.frombytes("RGBA", (1024, 1024), bgra, "raw", "BGRA").convert("RGB")


def _detect_landmarks_rgb(rgb: np.ndarray) -> np.ndarray | None:
    lmkr = _get_landmarker()
    mp_im = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
    res = lmkr.detect(mp_im)
    if not res.face_landmarks:
        return None
    h, w = rgb.shape[:2]
    return np.array([[p.x * w, p.y * h] for p in res.face_landmarks[0]], dtype=np.float32)


def _warp_triangle(src: np.ndarray, dst: np.ndarray, t_src: np.ndarray, t_dst: np.ndarray) -> None:
    r1 = cv2.boundingRect(np.float32([t_src]))
    r2 = cv2.boundingRect(np.float32([t_dst]))
    if r1[2] <= 0 or r1[3] <= 0 or r2[2] <= 0 or r2[3] <= 0:
        return

    t1_rect = [((t_src[i][0] - r1[0]), (t_src[i][1] - r1[1])) for i in range(3)]
    t2_rect = [((t_dst[i][0] - r2[0]), (t_dst[i][1] - r2[1])) for i in range(3)]

    src_crop = src[r1[1]:r1[1] + r1[3], r1[0]:r1[0] + r1[2]]
    if src_crop.size == 0:
        return

    mat = cv2.getAffineTransform(np.float32(t1_rect), np.float32(t2_rect))
    warped = cv2.warpAffine(
        src_crop, mat, (r2[2], r2[3]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
    )

    mask = np.zeros((r2[3], r2[2], 3), dtype=np.float32)
    cv2.fillConvexPoly(mask, np.int32(t2_rect), (1.0, 1.0, 1.0), 16, 0)

    y0, y1 = r2[1], r2[1] + r2[3]
    x0, x1 = r2[0], r2[0] + r2[2]
    if y0 < 0 or x0 < 0 or y1 > dst.shape[0] or x1 > dst.shape[1]:
        return
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1.0 - mask) + warped.astype(np.float32) * mask


def _match_skin_tone_lab(src_rgb: np.ndarray, dst_rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    m = mask > 0
    if np.sum(m) < 50:
        return src_rgb
    src_lab = cv2.cvtColor(src_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    dst_lab = cv2.cvtColor(dst_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    out_lab = src_lab.copy()
    for ch in range(3):
        s_vals = src_lab[:, :, ch][m]
        d_vals = dst_lab[:, :, ch][m]
        s_mean, s_std = float(np.mean(s_vals)), max(1.0, float(np.std(s_vals)))
        d_mean, d_std = float(np.mean(d_vals)), max(1.0, float(np.std(d_vals)))
        ratio = np.clip(d_std / s_std, 0.6, 1.4)
        out_lab[:, :, ch] = (src_lab[:, :, ch] - s_mean) * ratio + d_mean
    return cv2.cvtColor(np.clip(out_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def auto_transfer_face(
    base_uv_rgb: Image.Image,
    photo_rgb: Image.Image,
    brightness: float = 0.0,
    contrast: float = 1.0,
    warmth: float = 0.0,
    blend_strength: float = 0.92,
    keep_original_eyes: bool = True,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    offset_y: float = 0.0,
    dst_lm: np.ndarray | None = None,
    src_lm: np.ndarray | None = None,
) -> Image.Image:
    """Warp face from a normal front-facing photo onto NHL 24 1024x1024 head UV texture."""
    dst_u8 = np.array(base_uv_rgb.convert("RGB"), dtype=np.uint8)
    src_u8 = np.array(photo_rgb.convert("RGB"), dtype=np.uint8)

    if src_lm is None:
        src_lm = _detect_landmarks_rgb(src_u8)
    if dst_lm is None:
        dst_lm = _detect_landmarks_rgb(dst_u8)

    if brightness != 0.0 or contrast != 1.0 or warmth != 0.0:
        f = src_u8.astype(np.float32)
        f = (f - 127.5) * contrast + 127.5 + brightness
        f[:, :, 0] += warmth
        f[:, :, 2] -= warmth * 0.7
        src_u8 = np.clip(f, 0, 255).astype(np.uint8)
    if src_lm is None:
        raise RuntimeError("Не удалось распознать лицо на фотографии. Выберите чёткое фото анфас.")
    if dst_lm is None:
        raise RuntimeError("Не удалось распознать разметку на игровой UV-развёртке.")

    dst_adj = dst_lm.copy()
    anchor = dst_adj[1].copy()
    dst_adj[:, 0] = anchor[0] + (dst_adj[:, 0] - anchor[0]) * scale_x
    dst_adj[:, 1] = anchor[1] + (dst_adj[:, 1] - anchor[1]) * scale_y + offset_y

    use_idx = list(range(468))
    pts2 = dst_adj[use_idx]
    pts1 = src_lm[use_idx]

    hull_idx = cv2.convexHull(np.int32(pts2[_FACE_OVAL_IDX]), returnPoints=False).flatten()
    hull_pts2 = pts2[_FACE_OVAL_IDX][hull_idx]

    subdiv = cv2.Subdiv2D((0, 0, 1024, 1024))
    pt_lookup: dict[tuple[int, int], int] = {}
    for idx_i, p in enumerate(pts2):
        ix, iy = int(round(p[0])), int(round(p[1]))
        if 0 <= ix < 1024 and 0 <= iy < 1024:
            subdiv.insert((float(ix), float(iy)))
            pt_lookup[(ix, iy)] = idx_i

    tri_indices = []
    for t in subdiv.getTriangleList():
        ia = pt_lookup.get((int(round(t[0])), int(round(t[1]))))
        ib = pt_lookup.get((int(round(t[2])), int(round(t[3]))))
        ic = pt_lookup.get((int(round(t[4])), int(round(t[5]))))
        if ia is not None and ib is not None and ic is not None:
            tri_indices.append((ia, ib, ic))

    warped_face = dst_u8.astype(np.float32)
    for ia, ib, ic in tri_indices:
        _warp_triangle(src_u8, warped_face, pts1[[ia, ib, ic]], pts2[[ia, ib, ic]])
    warped_u8 = np.clip(warped_face, 0, 255).astype(np.uint8)

    mask = np.zeros((1024, 1024), dtype=np.uint8)
    cv2.fillConvexPoly(mask, np.int32(hull_pts2), 255)
    mask = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (33, 33)), iterations=1)

    toned_u8 = _match_skin_tone_lab(warped_u8, dst_u8, mask)
    soft_mask = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (51, 51), 0)
    if keep_original_eyes:
        eye_cut = np.zeros((1024, 1024), dtype=np.float32)
        for eye_pts_idx in (_LEFT_EYE_IDX, _RIGHT_EYE_IDX):
            eye_hull = cv2.convexHull(np.int32(pts2[eye_pts_idx]))
            cv2.fillConvexPoly(eye_cut, eye_hull, 1.0)
        eye_cut = cv2.GaussianBlur(eye_cut, (15, 15), 0)
        soft_mask = np.clip(soft_mask * (1.0 - eye_cut), 0.0, 1.0)

    alpha = (soft_mask * blend_strength)[:, :, None]
    blended = toned_u8.astype(np.float32) * alpha + dst_u8.astype(np.float32) * (1.0 - alpha)
    return Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), "RGB")


def _update_contentsb_toc_exact(
    toc_path: str,
    cas_id: int,
    off: int,
    toc_size_pos: int | None,
    new_sz: int,
    orig_sz: int | None = None,
) -> None:
    os.makedirs(LOGO_BACKUP_DIR, exist_ok=True)
    targets = [toc_path]
    for cand in candidate_game_files("contentsb.toc"):
        if os.path.normcase(os.path.abspath(cand)) not in {os.path.normcase(os.path.abspath(t)) for t in targets}:
            targets.append(cand)

    off_be = struct.pack(">I", off)
    known_old = {sz for sz in (orig_sz,) if sz and sz > 0}

    for cur_toc in targets:
        if not os.path.exists(cur_toc):
            continue
        is_update = "game-UPDATE" in cur_toc or os.path.sep + "Patch" + os.path.sep in cur_toc
        bak_name = "contentsb_update.toc.orig" if is_update else "contentsb.toc.orig"
        bak_toc = os.path.join(LOGO_BACKUP_DIR, bak_name)
        if not os.path.exists(bak_toc):
            with open(cur_toc, "rb") as src, open(bak_toc, "wb") as dst:
                dst.write(src.read())

        with open(cur_toc, "rb") as f:
            toc = bytearray(f.read())

        changed = False
        h = struct.unpack(">16I", toc[0x22C:0x22C + 64])
        tbl = 0x22C + h[6]
        tbl_end = tbl + h[5] * 12
        for i in range(h[5]):
            pos = tbl + i * 12
            _fl, cas_idx, c_off, c_sz = struct.unpack_from(">HHII", toc, pos)
            if cas_idx == cas_id and c_off == off:
                if c_sz > 0:
                    known_old.add(c_sz)
                if c_sz != new_sz:
                    struct.pack_into(">I", toc, pos + 8, new_sz)
                    changed = True

        if cur_toc == toc_path and toc_size_pos is not None and toc_size_pos + 4 <= len(toc):
            prev_sz = struct.unpack_from(">I", toc, toc_size_pos)[0]
            if prev_sz > 0:
                known_old.add(prev_sz)
            if prev_sz != new_sz:
                struct.pack_into(">I", toc, toc_size_pos, new_sz)
                changed = True

        # Update ALL bundle references (including duplicate bundles & game-UPDATE patch bundles)
        scan_pos = tbl_end
        while True:
            hit = toc.find(off_be, scan_pos)
            if hit == -1 or hit + 8 > len(toc):
                break
            cur_sz = struct.unpack_from(">I", toc, hit + 4)[0]
            prev_word = struct.unpack_from(">I", toc, hit - 4)[0] if hit >= 4 else None
            prev_pair = struct.unpack_from(">II", toc, hit - 8) if hit >= 8 else (0, 0)
            is_chunk_ref = (
                (cur_sz in known_old)
                or (prev_word == cas_id)
                or (prev_pair[0] + prev_pair[1] == off and 1024 <= cur_sz <= 2_000_000)
            )
            if is_chunk_ref and 1024 <= cur_sz <= 2_000_000 and cur_sz != new_sz:
                struct.pack_into(">I", toc, hit + 4, new_sz)
                changed = True
            scan_pos = hit + 1

        if changed:
            with open(cur_toc, "wb") as f:
                f.write(toc)
                f.flush()


def _pack_head_uv_autofit(img_1024: Image.Image, slot: dict, orig_raw_tail: bytes) -> bytes:
    """Pack 1024x1024 BC1 (+ mipmaps if total_unc == 701440) with Kraken to fit slot['size']."""
    base_rgb = img_1024.convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    attempts = [base_rgb]
    for n_colors in (64, 32, 16):
        attempts.append(base_rgb.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB"))
    for work_dim in (512, 256):
        sm = base_rgb.resize((work_dim, work_dim), Image.Resampling.BILINEAR)
        for n_colors in (32, 16, 8):
            q = sm.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
            attempts.append(q.resize((1024, 1024), Image.Resampling.BILINEAR))

    total_unc = slot.get("total_unc", 524288)
    best_len = None
    for cand in attempts:
        swz1024 = bytes(pyswizzle.ps4_swizzle(encode_bc1_linear(cand), (1024, 1024), (4, 4), 8))
        parts = [swz1024[:262144], swz1024[262144:]]
        if total_unc == 701440:
            mip_buf = bytearray()
            for dim in (512, 256, 128, 64):
                im_m = cand.resize((dim, dim), Image.Resampling.BILINEAR)
                mip_buf.extend(pyswizzle.ps4_swizzle(encode_bc1_linear(im_m), (dim, dim), (4, 4), 8))
            tail_needed = 177152 - len(mip_buf)
            if len(orig_raw_tail) >= tail_needed:
                mip_buf.extend(orig_raw_tail[-tail_needed:])
            else:
                mip_buf.extend(b"\x00" * tail_needed)
            assert len(mip_buf) == 177152
            parts.append(bytes(mip_buf))

        cur_packed = bytearray()
        for part in parts:
            best_c = None
            for lvl in (7, 8, 9):
                comp = oodle_compress_kraken(part, lvl)
                if best_c is None or len(comp) < len(best_c):
                    best_c = comp
            codec_byte = 0x70 | ((len(best_c) >> 16) & 0x0F)
            c16 = len(best_c) & 0xFFFF
            cur_packed.extend(struct.pack(">IBBH", len(part), 0x11, codec_byte, c16))
            cur_packed.extend(best_c)

        if best_len is None or len(cur_packed) < best_len:
            best_len = len(cur_packed)
        if len(cur_packed) <= slot["size"]:
            return bytes(cur_packed)

    raise RuntimeError(f"{slot['key']}: сжатый чанк {best_len} > лимита слота {slot['size']}")


def install_gameface(slot: dict, img_1024_rgb: Image.Image) -> None:
    """Pack 1024x1024 RGB head UV into BC1+PS4-swizzle+Kraken and patch CAS + contentsb.toc."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    key = slot["key"]
    bak = os.path.join(BACKUP_DIR, f"{key}_orig.bin")
    with open(slot["cas"], "rb") as f:
        f.seek(slot["offset"])
        orig = f.read(slot["size"])
    if not os.path.exists(bak):
        with open(bak, "wb") as bf:
            bf.write(orig)

    orig_tail = b""
    if slot.get("total_unc", 524288) == 701440:
        orig_raw = _read_chunk_decompressed(slot["cas"], slot["offset"], slot["size"], 701440)
        orig_tail = orig_raw[-3072:]

    packed = _pack_head_uv_autofit(img_1024_rgb, slot, orig_tail)
    with open(slot["cas"], "r+b") as f:
        f.seek(slot["offset"])
        f.write(packed.ljust(slot["size"], b"\x00"))
        f.flush()

    _update_contentsb_toc_exact(slot["toc_path"], slot["cas_id"], slot["offset"], slot.get("toc_size_pos"), len(packed), orig_sz=len(orig))


def restore_gameface(slot: dict) -> None:
    key = slot["key"]
    bak = os.path.join(BACKUP_DIR, f"{key}_orig.bin")
    if not os.path.exists(bak):
        raise RuntimeError(f"Бэкап для {key} не найден")
    with open(bak, "rb") as bf:
        orig = bf.read()
    with open(slot["cas"], "r+b") as f:
        f.seek(slot["offset"])
        f.write(orig)
        f.flush()
    _update_contentsb_toc_exact(slot["toc_path"], slot["cas_id"], slot["offset"], slot.get("toc_size_pos"), len(orig), orig_sz=slot.get("size"))


def load_modified_gamefaces() -> dict:
    if os.path.exists(META_PATH):
        try:
            with open(META_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_modified_gamefaces(meta: dict) -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


class GamefaceTab(tk.Frame):
    """GUI tab for auto-transferring real photos onto generic (60xxx) and licensed (1-to-1) 3D heads."""

    def __init__(self, parent, on_select_headid=None):
        super().__init__(parent, bg="#111622")
        self.on_select_headid = on_select_headid
        self.slots: dict[str, dict] = {}
        self.head_owners: dict[int, list[dict]] = {}
        self.slug_to_player: dict[str, dict] = {}
        self.filtered_keys: list[str] = []
        self.selected_key: str | None = None
        self.modified_meta: dict = load_modified_gamefaces()

        self.base_uv_img: Image.Image | None = None
        self.photo_img: Image.Image | None = None
        self.result_uv_img: Image.Image | None = None
        self._dst_lm_cache: np.ndarray | None = None
        self._src_lm_cache: np.ndarray | None = None
        self._preview_after_id = None

        self._build_ui()
        threading.Thread(target=self._init_scan, daemon=True).start()

    def set_head_owners(self, players: list[dict]) -> None:
        owners: dict[int, list[dict]] = {}
        slug_map: dict[str, dict] = {}
        for p in players:
            hid = p.get("headid", 0)
            if hid >= 50000:
                owners.setdefault(hid, []).append(p)
            elif hid > 0:
                slug = _norm_slug(f"{p.get('fname', '')} {p.get('lname', '')}")
                if slug:
                    slug_map[slug] = p
        self.head_owners = owners
        self.slug_to_player = slug_map
        if self.slots:
            self._apply_filter()

    def _build_ui(self):
        left = tk.Frame(self, bg="#171E2E", width=370, padx=12, pady=12)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        left.pack_propagate(False)

        tk.Label(left, text="Слоты 3D-голов (Генерики + Геймфейсы):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(
            left,
            text="Генерики (60xxx) позволяют менять причёску/бороду; геймфейсы [ГФ] идут строго 1-в-1 на игрока. Перенесите фото и пропишите headid донору на 1-й вкладке.",
            bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 8), wraplength=345, justify="left"
        ).pack(anchor="w", pady=(2, 6))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._apply_filter())
        tk.Entry(left, textvariable=self.search_var, bg="#0F1420", fg="#FFFFFF", insertbackground="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 10)).pack(fill=tk.X, pady=(0, 6), ipady=4)

        type_row = tk.Frame(left, bg="#171E2E")
        type_row.pack(fill=tk.X, pady=(0, 4))
        self.kind_var = tk.StringVar(value="all")
        for lbl_k, val_k in [("Все", "all"), ("Генерики", "generic"), ("Геймфейсы", "licensed")]:
            tk.Radiobutton(
                type_row, text=lbl_k, variable=self.kind_var, value=val_k, command=self._apply_filter,
                bg="#171E2E", fg="#E5E9F0", selectcolor="#0F1420", activebackground="#171E2E", activeforeground="#FFFFFF", font=("Segoe UI", 8, "bold")
            ).pack(side=tk.LEFT, padx=(0, 8))

        rare_row = tk.Frame(left, bg="#171E2E")
        rare_row.pack(fill=tk.X, pady=(0, 6))
        self.rare_mode_var = tk.StringVar(value="10")
        for lbl_r, val_r in [("Редкие <=3", "3"), ("<=10", "10"), ("Все", "all")]:
            tk.Radiobutton(
                rare_row, text=lbl_r, variable=self.rare_mode_var, value=val_r, command=self._apply_filter,
                bg="#171E2E", fg="#E5E9F0", selectcolor="#0F1420", activebackground="#171E2E", activeforeground="#FFFFFF", font=("Segoe UI", 8)
            ).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(
            rare_row, text="↻ Индекс", command=self._rescan, bg="#253047", fg="#E6EDF7",
            relief=tk.FLAT, padx=6, pady=2, font=("Segoe UI", 8)
        ).pack(side=tk.RIGHT)

        lb_frame = tk.Frame(left, bg="#0F1420")
        lb_frame.pack(fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(lb_frame)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = tk.Listbox(
            lb_frame, bg="#0F1420", fg="#E6EDF7", selectbackground="#2E6F40",
            font=("Consolas", 9), borderwidth=0, highlightthickness=0, yscrollcommand=sb.set
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        right = tk.Frame(self, bg="#171E2E", padx=18, pady=14)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lbl_title = tk.Label(right, text="Выберите слот головы слева", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 14, "bold"))
        self.lbl_title.pack(anchor="w")
        self.lbl_owners = tk.Label(right, text="Носители в базе: —", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9), wraplength=950, justify="left")
        self.lbl_owners.pack(anchor="w", pady=(2, 10))

        prev = tk.Frame(right, bg="#171E2E")
        prev.pack(anchor="w", pady=4)

        for title_txt, attr_c in [
            ("Исходная развёртка в игре (1024×1024)", "cur_canvas"),
            ("Ваше фото (анфас)", "photo_canvas"),
            ("Готовая развёртка лица (Результат)", "res_canvas"),
        ]:
            box = tk.Frame(prev, bg="#111622", padx=8, pady=8)
            box.pack(side=tk.LEFT, padx=(0, 12))
            tk.Label(box, text=title_txt, bg="#111622", fg="#C8D3E6", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
            cv = tk.Canvas(box, width=290, height=290, bg="#0C1018", highlightthickness=1, highlightbackground="#33415C")
            cv.pack()
            setattr(self, attr_c, cv)

        adj = tk.Frame(right, bg="#111622", padx=10, pady=8)
        adj.pack(fill=tk.X, pady=(10, 8))

        self.var_bright = tk.DoubleVar(value=0.0)
        self.var_contrast = tk.DoubleVar(value=1.0)
        self.var_warmth = tk.DoubleVar(value=0.0)
        self.var_blend = tk.DoubleVar(value=0.92)
        self.var_scale = tk.DoubleVar(value=1.0)
        self.var_offset_y = tk.DoubleVar(value=0.0)
        self.var_keep_eyes = tk.BooleanVar(value=True)

        sliders = [
            ("Яркость:", self.var_bright, -50, 50, 1, 0, 0),
            ("Контраст:", self.var_contrast, 0.7, 1.4, 0.05, 0, 2),
            ("Теплота:", self.var_warmth, -30, 30, 1, 0, 4),
            ("Смешивание:", self.var_blend, 0.3, 1.0, 0.05, 1, 0),
            ("Масштаб лица:", self.var_scale, 0.85, 1.15, 0.01, 1, 2),
            ("Сдвиг Y:", self.var_offset_y, -25, 25, 1, 1, 4),
        ]
        for lbl, var, f_v, t_v, res_v, r_i, c_i in sliders:
            tk.Label(adj, text=lbl, bg="#111622", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=r_i, column=c_i, sticky="w", padx=(0, 4))
            tk.Scale(
                adj, variable=var, from_=f_v, to=t_v, resolution=res_v, orient=tk.HORIZONTAL, length=130,
                bg="#111622", fg="#E5E9F0", highlightthickness=0, troughcolor="#0C1018", sliderlength=12,
                command=lambda _v: self._schedule_preview()
            ).grid(row=r_i, column=c_i + 1, sticky="w", padx=(0, 14))

        adj_right = tk.Frame(adj, bg="#111622")
        adj_right.grid(row=0, column=6, rowspan=2, sticky="w", padx=(6, 0))
        tk.Checkbutton(
            adj_right, text="Сохранять веки оригинала (рек.)", variable=self.var_keep_eyes,
            command=self._schedule_preview, bg="#111622", fg="#A3BE8C", selectcolor="#0C1018",
            activebackground="#111622", activeforeground="#FFFFFF", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")
        tk.Button(
            adj_right, text="Сбросить ползунки", command=self._reset_sliders, bg="#253047", fg="#E6EDF7",
            font=("Segoe UI", 8), relief=tk.FLAT, padx=8, pady=3
        ).pack(anchor="w", pady=(4, 0))

        btns = tk.Frame(right, bg="#171E2E")
        btns.pack(anchor="w", pady=(4, 8))
        tk.Button(btns, text="1. Выбрать фото (анфас)", command=self._pick_photo, bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=12, pady=8).pack(side=tk.LEFT, padx=(0, 8))
        self.btn_install = tk.Button(btns, text="2. Установить геймфейс в игру", command=self._install, bg="#16A34A", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=12, pady=8, state=tk.DISABLED)
        self.btn_install.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_restore = tk.Button(btns, text="Восстановить оригинал", command=self._restore_one, bg="#B91C1C", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=12, pady=8, state=tk.DISABLED)
        self.btn_restore.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_jump_donor = tk.Button(btns, text="К донору в Портретах →", command=self._jump_to_donor, bg="#7C3AED", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=8, state=tk.DISABLED)
        self.btn_jump_donor.pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(btns, text="Экспорт PNG", command=self._export_png, bg="#253047", fg="#E6EDF7", font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=8).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(btns, text="Импорт PNG", command=self._import_png, bg="#253047", fg="#E6EDF7", font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=8).pack(side=tk.LEFT)

        self.lbl_status = tk.Label(right, text="Сканирование слотов 3D-голов...", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9))
        self.lbl_status.pack(anchor="w", pady=(4, 0))

    def _init_scan(self, force=False):
        try:
            self.slots = scan_all_head_slots(force_refresh=force)
            self.after(0, self._apply_filter)
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda msg=err_msg: self.lbl_status.config(text=f"Ошибка скана: {msg}"))

    def _slot_owners(self, slot: dict) -> tuple[int | None, list[dict]]:
        if slot["kind"] == "generic":
            hid = slot["headid"]
            return hid, self.head_owners.get(hid, [])
        p = self.slug_to_player.get(slot.get("slug", ""))
        if p:
            return p["headid"], [p]
        return None, []

    def _rescan(self):
        self.lbl_status.config(text="Пересканирование 3D-голов...")
        threading.Thread(target=lambda: self._init_scan(True), daemon=True).start()

    def _apply_filter(self):
        q = self.search_var.get().strip().lower()
        rare_mode = self.rare_mode_var.get()
        kind_f = self.kind_var.get()
        self.listbox.delete(0, tk.END)

        items = []
        for key, sl in self.slots.items():
            if kind_f != "all" and sl["kind"] != kind_f:
                continue
            hid, owners = self._slot_owners(sl)
            cnt = len(owners)
            if rare_mode == "3" and cnt > 3:
                continue
            if rare_mode == "10" and cnt > 10:
                continue
            sample = owners[0]["full_name"] if owners else (sl.get("slug") or "—")
            if q and q not in key.lower() and (hid is None or q not in str(hid)) and not any(q in o["full_name"].lower() for o in owners):
                continue
            sort_grp = 0 if sl["kind"] == "generic" else 1
            items.append((sort_grp, cnt == 0, cnt, hid or 99999, key, sl, sample))

        items.sort(key=lambda x: (x[0], x[1], x[2], x[3], x[4]))
        self.filtered_keys = []
        for _g, _z, cnt, hid, key, sl, sample in items:
            self.filtered_keys.append(key)
            tag = "[MOD] " if key in self.modified_meta else "      "
            if sl["kind"] == "generic":
                self.listbox.insert(tk.END, f"{tag}male_{sl['headid']} (x{cnt:<3d}) | {sample}")
            else:
                id_txt = f"id={hid}" if hid != 99999 else sl["slug"]
                self.listbox.insert(tk.END, f"{tag}[ГФ] {sample} ({id_txt})")

        self.lbl_status.config(text=f"Найдено {len(self.slots)} слотов (показано {len(self.filtered_keys)}).")

    def _show_canvas(self, canvas: tk.Canvas, img: Image.Image | None, attr: str):
        canvas.delete("all")
        if img is None:
            return
        disp = img.copy()
        disp.thumbnail((290, 290), Image.Resampling.BILINEAR)
        bg = Image.new("RGB", (290, 290), (12, 16, 24))
        bg.paste(disp, ((290 - disp.width) // 2, (290 - disp.height) // 2))
        tk_im = ImageTk.PhotoImage(bg)
        setattr(self, attr, tk_im)
        canvas.create_image(0, 0, anchor="nw", image=tk_im)

    def _on_select(self, _ev=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        key = self.filtered_keys[sel[0]]
        self.selected_key = key
        slot = self.slots[key]
        hid, owners = self._slot_owners(slot)
        if owners:
            owners_str = ", ".join(
                f"{o['full_name']} ({o['team_names'][0] if o.get('team_names') else 'Free Agent'})"
                for o in owners[:5]
            ) + (f" (+{len(owners) - 5})" if len(owners) > 5 else "")
        else:
            owners_str = "нет в текущей базе ubPc (скрыт/удалён)"

        mod_tag = " [ЗАМЕНЁН]" if key in self.modified_meta else ""
        hid_txt = f" | headid={hid}" if hid is not None else ""
        self.lbl_title.config(text=f"Слот {key}{hid_txt}{mod_tag} | Лимит: {slot['size']} Б ({os.path.basename(slot['cas'])})")
        self.lbl_owners.config(text=f"Носители ({len(owners)}): {owners_str}")

        has_bak = os.path.exists(os.path.join(BACKUP_DIR, f"{key}_orig.bin"))
        self.btn_restore.config(state=tk.NORMAL if (key in self.modified_meta or has_bak) else tk.DISABLED)
        self.btn_jump_donor.config(state=tk.NORMAL if (self.on_select_headid and hid is not None) else tk.DISABLED)
        try:
            cur_uv = decode_head_uv(slot, from_backup=False)
            self._show_canvas(self.cur_canvas, cur_uv, "_cur_tk")
            self.base_uv_img = decode_head_uv(slot, from_backup=True) if has_bak else cur_uv
            self._dst_lm_cache = None
            if self.photo_img is not None:
                self._recompute_preview()
            elif self.result_uv_img is not None:
                self.btn_install.config(state=tk.NORMAL)
        except Exception as e:
            self.lbl_status.config(text=f"Ошибка декода {key}: {e}")

    def _pick_photo(self):
        p = filedialog.askopenfilename(title="Выберите фото лица (анфас)", filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All", "*.*")])
        if not p:
            return
        self.photo_img = Image.open(p).convert("RGB")
        self._src_lm_cache = None
        self._show_canvas(self.photo_canvas, self.photo_img, "_photo_tk")
        self._recompute_preview()

    def _schedule_preview(self):
        if self._preview_after_id is not None:
            try:
                self.after_cancel(self._preview_after_id)
            except Exception:
                pass
        self._preview_after_id = self.after(60, self._recompute_preview)

    def _reset_sliders(self):
        self.var_bright.set(0.0)
        self.var_contrast.set(1.0)
        self.var_warmth.set(0.0)
        self.var_blend.set(0.92)
        self.var_scale.set(1.0)
        self.var_offset_y.set(0.0)
        self.var_keep_eyes.set(True)
        self._recompute_preview()

    def _jump_to_donor(self):
        if not self.selected_key or not self.on_select_headid:
            return
        hid, _owners = self._slot_owners(self.slots[self.selected_key])
        if hid is not None:
            self.on_select_headid(hid)

    def _recompute_preview(self):
        self._preview_after_id = None
        if self.base_uv_img is None or self.photo_img is None:
            return
        try:
            if self._dst_lm_cache is None:
                self._dst_lm_cache = _detect_landmarks_rgb(np.array(self.base_uv_img.convert("RGB"), dtype=np.uint8))
            if self._src_lm_cache is None:
                self._src_lm_cache = _detect_landmarks_rgb(np.array(self.photo_img.convert("RGB"), dtype=np.uint8))
            self.result_uv_img = auto_transfer_face(
                self.base_uv_img,
                self.photo_img,
                brightness=self.var_bright.get(),
                contrast=self.var_contrast.get(),
                warmth=self.var_warmth.get(),
                blend_strength=self.var_blend.get(),
                keep_original_eyes=self.var_keep_eyes.get(),
                scale_x=self.var_scale.get(),
                scale_y=self.var_scale.get(),
                offset_y=self.var_offset_y.get(),
                dst_lm=self._dst_lm_cache,
                src_lm=self._src_lm_cache,
            )
            self._show_canvas(self.res_canvas, self.result_uv_img, "_res_tk")
            self.btn_install.config(state=tk.NORMAL if self.selected_key is not None else tk.DISABLED)
            self.lbl_status.config(text="Лицо автоматически перенесено на развёртку 1024×1024!")
        except Exception as e:
            self.lbl_status.config(text=f"Ошибка авто-переноса: {e}")

    def _export_png(self):
        if self.base_uv_img is None:
            messagebox.showwarning("Внимание", "Сначала выберите слот головы слева.")
            return
        img_to_save = self.result_uv_img if self.result_uv_img is not None else self.base_uv_img
        p = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"head_{self.selected_key}.png", filetypes=[("PNG", "*.png")])
        if p:
            img_to_save.save(p)
            self.lbl_status.config(text=f"Сохранено в {os.path.basename(p)}")

    def _import_png(self):
        if self.selected_key is None:
            messagebox.showwarning("Внимание", "Сначала выберите слот головы слева.")
            return
        p = filedialog.askopenfilename(title="Выберите готовую развёртку 1024×1024", filetypes=[("PNG/Images", "*.png *.jpg *.jpeg")])
        if not p:
            return
        self.result_uv_img = Image.open(p).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
        self._show_canvas(self.res_canvas, self.result_uv_img, "_res_tk")
        self.btn_install.config(state=tk.NORMAL)
        self.lbl_status.config(text="Загружена готовая развёртка PNG — можно устанавливать!")

    def _install(self):
        if self.selected_key is None or self.result_uv_img is None:
            return
        slot = self.slots[self.selected_key]
        hid, _owners = self._slot_owners(slot)
        try:
            self.lbl_status.config(text=f"Упаковка BC1+Kraken для {self.selected_key}...")
            self.update_idletasks()
            install_gameface(slot, self.result_uv_img)
            self.modified_meta[self.selected_key] = True
            save_modified_gamefaces(self.modified_meta)
            self._apply_filter()
            self._show_canvas(self.cur_canvas, self.result_uv_img, "_cur_tk")
            self.btn_restore.config(state=tk.NORMAL)
            self.lbl_status.config(text=f"Геймфейс {self.selected_key} успешно установлен в игру!")
            hint_id = f"поставьте ему 3D-голову: {hid}" if hid is not None else "назначьте этого игрока в качестве донора"
            messagebox.showinfo(
                "Готово!",
                f"Текстура лица {self.selected_key} обновлена!\n\n"
                f"Теперь на вкладке «Портреты игроков» выберите своего донора и {hint_id}."
            )
        except Exception as e:
            messagebox.showerror("Ошибка установки", str(e))

    def _restore_one(self):
        if self.selected_key is None:
            return
        slot = self.slots[self.selected_key]
        try:
            restore_gameface(slot)
            self.modified_meta.pop(self.selected_key, None)
            save_modified_gamefaces(self.modified_meta)
            self._apply_filter()
            self.base_uv_img = decode_head_uv(slot)
            self._dst_lm_cache = None
            self._show_canvas(self.cur_canvas, self.base_uv_img, "_cur_tk")
            if self.photo_img is not None:
                self._recompute_preview()
            else:
                self.result_uv_img = None
                self._show_canvas(self.res_canvas, None, "_res_tk")
                self.btn_install.config(state=tk.DISABLED)
            self.btn_restore.config(state=tk.DISABLED)
            self.lbl_status.config(text=f"Оригинал {self.selected_key} восстановлен.")
            messagebox.showinfo("Готово!", f"Оригинал {self.selected_key} восстановлен.")
        except Exception as e:
            messagebox.showerror("Ошибка восстановления", str(e))
