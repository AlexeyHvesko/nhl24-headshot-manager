"""Reusable Frostbite PS4 texture / TOC / CAS utilities for NHL 24 PC."""

import hashlib
import os
import shutil
import struct
import subprocess
import tempfile

import numpy as np
import pyswizzle
import texture2ddecoder
from PIL import Image

from bc3_encoder import encode_image_to_bc3
from headshot_manager import ROOT_DIR, TOOLS_DIR, decode_bc3_linear, oodle_compress_kraken, oodle_decompress
from logos_manager import _find_hdr132_offsets, encode_bc1_linear

TEXCONV_PATH = os.path.join(TOOLS_DIR, "texconv.exe")

# Frostbite PS4 texture format byte (hdec[12]) -> (bpb, kind, dxgi_name, is_srgb)
FMT_INFO: dict[int, tuple[int, str, str, bool]] = {
    0x36: (8, "bc1", "BC1_UNORM", False),
    0x37: (8, "bc1", "BC1_UNORM_SRGB", True),
    0x3C: (16, "bc3", "BC3_UNORM", False),
    0x3D: (16, "bc3", "BC3_UNORM_SRGB", True),
    0x3F: (16, "bc5", "BC5_UNORM", False),
    0x42: (16, "bc7", "BC7_UNORM", False),
    0x43: (16, "bc7", "BC7_UNORM_SRGB", True),
}


def resolve_gen4b_dir(is_patch: bool, root_dir: str = ROOT_DIR) -> str:
    if is_patch:
        return os.path.join(root_dir, "game-UPDATE", "Patch", "Gen4b")
    return os.path.join(root_dir, "game", "Data", "Gen4b")


def cas_path_for_id(cas_id: int, base_dir: str, fallback_dir: str | None = None) -> str:
    pkg = (cas_id >> 8) & 0xFF
    num = cas_id & 0xFF
    rel = os.path.join("superbundlelayout", f"nhl_installpackage_{pkg:02d}", f"cas_{num:02d}.cas")
    p = os.path.join(base_dir, rel)
    if os.path.exists(p):
        return p
    if fallback_dir:
        p2 = os.path.join(fallback_dir, rel)
        if os.path.exists(p2):
            return p2
    return p


def unpack_kraken_chunk(buf: bytes, off: int, sz: int) -> tuple[bytes, list[tuple[int, int]]]:
    """Decompress a Frostbite chunk and return (raw_bytes, [(unc_len, disk_len), ...])."""
    p = off
    end = min(len(buf), off + sz)
    raw = bytearray()
    blocks: list[tuple[int, int]] = []
    while p + 8 <= end:
        unc, _fl, codec, c16 = struct.unpack(">IBBH", buf[p:p + 8])
        comp = ((codec & 0x0F) << 16) | c16
        if (codec & 0xF0) == 0x70 and comp > 0 and p + 8 + comp <= end:
            raw.extend(oodle_decompress(buf[p + 8:p + 8 + comp], unc))
            blocks.append((unc, 8 + comp))
            p += 8 + comp
        elif (codec & 0xF0) == 0x00 and unc > 0 and p + 8 + unc <= end:
            raw.extend(buf[p + 8:p + 8 + unc])
            blocks.append((unc, 8 + unc))
            p += 8 + unc
        else:
            break
    return bytes(raw), blocks


def compress_kraken_blocks(raw: bytes, block_size: int = 262144, level: int = 8) -> tuple[bytes, list[int]]:
    """Split raw swizzled buffer into 262144B (+ tail) Kraken blocks and return (bytes, block_disk_sizes)."""
    out = bytearray()
    blk_sizes: list[int] = []
    for pos in range(0, len(raw), block_size):
        part = raw[pos:pos + block_size]
        best = oodle_compress_kraken(part, level)
        if level != 9:
            c9 = oodle_compress_kraken(part, 9)
            if len(c9) < len(best):
                best = c9
        codec_byte = 0x70 | ((len(best) >> 16) & 0x0F)
        c16 = len(best) & 0xFFFF
        blk = struct.pack(">IBBH", len(part), 0x11, codec_byte, c16) + best
        out.extend(blk)
        blk_sizes.append(len(blk))
    return bytes(out), blk_sizes


def effective_dims_for_raw(w: int, h: int, fmt: int, raw_len: int) -> tuple[int, int]:
    """Return top mip dimensions actually present inside raw_len (handles streamed mip1+ bundles)."""
    bpb = FMT_INFO[fmt][0]
    cw, ch = w, h
    while cw >= 32 and ch >= 32:
        need = (cw * ch * bpb) // 16
        if raw_len >= need:
            return cw, ch
        cw //= 2
        ch //= 2
    return w, h


def decode_texture_rgba(raw: bytes, w: int, h: int, fmt: int) -> Image.Image:
    """Deswizzle PS4 mip0 (or top present mip) and decode BC1/BC3/BC5/BC7 into RGBA PIL Image."""
    bpb, kind, _dxgi, _srgb = FMT_INFO[fmt]
    ew, eh = effective_dims_for_raw(w, h, fmt, len(raw))
    need = (ew * eh * bpb) // 16
    if len(raw) < need:
        raise ValueError(f"Буфер пикселей слишком мал: {len(raw)} < {need} ({w}x{h}, fmt=0x{fmt:02x})")
    lin = pyswizzle.ps4_deswizzle(bytes(raw[:need]), (ew, eh), (4, 4), bpb)
    if kind == "bc1":
        im = Image.frombytes("RGBA", (ew, eh), texture2ddecoder.decode_bc1(lin, ew, eh), "raw", "BGRA")
    elif kind == "bc3":
        im = decode_bc3_linear(lin, ew, eh)
    elif kind == "bc5":
        dec = texture2ddecoder.decode_bc5(lin, ew, eh)
        arr = np.frombuffer(dec, dtype=np.uint8)
        if len(dec) == ew * eh * 4:
            im = Image.frombytes("RGBA", (ew, eh), dec, "raw", "BGRA")
        else:
            rg = arr.reshape(eh, ew, 2)
            rgba = np.empty((eh, ew, 4), dtype=np.uint8)
            rgba[:, :, 0] = rg[:, :, 0]
            rgba[:, :, 1] = rg[:, :, 1]
            nx = (rg[:, :, 0].astype(np.float32) / 127.5) - 1.0
            ny = (rg[:, :, 1].astype(np.float32) / 127.5) - 1.0
            nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.0, 1.0))
            rgba[:, :, 2] = np.clip((nz + 1.0) * 127.5, 0, 255).astype(np.uint8)
            rgba[:, :, 3] = 255
            im = Image.fromarray(rgba, "RGBA")
    elif kind == "bc7":
        im = Image.frombytes("RGBA", (ew, eh), texture2ddecoder.decode_bc7(lin, ew, eh), "raw", "BGRA")
    else:
        raise ValueError(f"Неподдерживаемый формат 0x{fmt:02x}")
    return im.resize((w, h), Image.Resampling.BICUBIC) if (ew, eh) != (w, h) else im


def _encode_via_texconv(img: Image.Image, dxgi_fmt: str) -> bytes | None:
    if not os.path.exists(TEXCONV_PATH):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src_png = os.path.join(tmp, "src.png")
        img.convert("RGBA").save(src_png, "PNG")
        cmd = [
            TEXCONV_PATH, "-nologo", "-y", "-m", "1",
            "-f", dxgi_fmt, "-o", tmp,
        ]
        if dxgi_fmt.endswith("_SRGB"):
            cmd.append("-srgbi")
        cmd.append(src_png)
        res = subprocess.run(cmd, capture_output=True, text=True)
        dds_path = os.path.join(tmp, "src.dds")
        if res.returncode != 0 or not os.path.exists(dds_path):
            return None
        with open(dds_path, "rb") as f:
            dds = f.read()
        if dds[:4] != b"DDS ":
            return None
        fourcc = dds[84:88]
        hdr_len = 148 if fourcc == b"DX10" else 128
        return dds[hdr_len:]


def encode_linear_blocks(img: Image.Image, fmt: int) -> bytes:
    """Encode single mip level PIL image to linear BCn blocks."""
    _bpb, kind, dxgi, _srgb = FMT_INFO[fmt]
    # For texconv, UNORM/SRGB distinction only affects BC7/BC1/BC3 error metric slightly;
    # for BC1 linear fallback matches fast encoding, texconv gives crispest BC5/BC7/BC1.
    enc = _encode_via_texconv(img, dxgi)
    if enc is not None:
        return enc
    if kind == "bc1":
        return encode_bc1_linear(img.convert("RGB"))
    if kind == "bc3":
        return encode_image_to_bc3(img.convert("RGBA"))
    if kind == "bc5":
        return _encode_bc5_linear(img.convert("RGB"))
    raise RuntimeError(f"Не удалось закодировать формат 0x{fmt:02x} (нет texconv.exe)")


def _encode_bc4_channel(ch: np.ndarray) -> bytes:
    """Vectorized BC4 8-byte block encoder for a single uint8 channel (H x W, multiples of 4)."""
    h, w = ch.shape
    bh, bw = h // 4, w // 4
    blocks = ch.reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).reshape(bh * bw, 16)
    c0 = blocks.max(axis=1).astype(np.uint8)
    c1 = blocks.min(axis=1).astype(np.uint8)
    # Ensure c0 > c1 when c0 != c1 for 8-value linear ramp
    same = c0 == c1
    c0_f = c0.astype(np.float32)
    c1_f = c1.astype(np.float32)
    span = np.where(same, 1.0, c0_f - c1_f)
    # Map values to 0..7 ramp, then convert to BC4 palette indices (0=c0, 1=c1, 2..7=(6..1)/7*c0 + (1..6)/7*c1)
    q = np.rint(np.clip((c0_f[:, None] - blocks.astype(np.float32)) / span[:, None], 0.0, 1.0) * 7.0).astype(np.uint64)
    idx_lut = np.array([0, 2, 3, 4, 5, 6, 7, 1], dtype=np.uint64)
    idx = np.where(same[:, None], np.uint64(0), idx_lut[q])
    packed = np.zeros(len(blocks), dtype=np.uint64)
    for pi in range(16):
        packed |= idx[:, pi] << np.uint64(pi * 3)
    out = np.empty((len(blocks), 8), dtype=np.uint8)
    out[:, 0] = c0
    out[:, 1] = c1
    for b_i in range(6):
        out[:, 2 + b_i] = ((packed >> np.uint64(b_i * 8)) & np.uint64(0xFF)).astype(np.uint8)
    return out.tobytes()


def _encode_bc5_linear(img: Image.Image) -> bytes:
    """Encode RGB PIL image to linear BC5_UNORM (R-BC4 + G-BC4 per 4x4 block)."""
    arr = np.asarray(img.convert("RGB"), dtype=np.uint8)
    r_blk = np.frombuffer(_encode_bc4_channel(arr[:, :, 0]), dtype=np.uint8).reshape(-1, 8)
    g_blk = np.frombuffer(_encode_bc4_channel(arr[:, :, 1]), dtype=np.uint8).reshape(-1, 8)
    return np.hstack([r_blk, g_blk]).tobytes()


def build_swizzled_mipchain(
    img: Image.Image,
    w: int,
    h: int,
    fmt: int,
    target_unc: int,
    orig_raw_tail: bytes = b"",
) -> bytes:
    """Build exact PS4 swizzled mipmap buffer matching target_unc length."""
    bpb, _kind, _dxgi, _srgb = FMT_INFO[fmt]
    ew, eh = effective_dims_for_raw(w, h, fmt, target_unc)
    base_im = img.convert("RGBA").resize((ew, eh), Image.Resampling.LANCZOS)
    mip_buf = bytearray()

    cw, ch = ew, eh
    while cw >= 32 and ch >= 32 and len(mip_buf) < target_unc:
        lvl_im = base_im if (cw, ch) == (ew, eh) else base_im.resize((cw, ch), Image.Resampling.BILINEAR)
        lin = encode_linear_blocks(lvl_im, fmt)
        swz = bytes(pyswizzle.ps4_swizzle(lin, (cw, ch), (4, 4), bpb))
        if len(mip_buf) + len(swz) > target_unc:
            break
        mip_buf.extend(swz)
        cw //= 2
        ch //= 2

    tail_needed = target_unc - len(mip_buf)
    if tail_needed > 0:
        if len(orig_raw_tail) >= tail_needed:
            # Fill tiny <32px mips with solid mean-color tile if no orig wanted, or orig tail
            mip_buf.extend(orig_raw_tail[-tail_needed:])
        else:
            # Synthesize neutral/solid small mip tiles
            tile_sz = 512 if bpb == 8 else 1024
            tiny = base_im.resize((4, 4), Image.Resampling.BOX)
            tiny_blk = encode_linear_blocks(tiny, fmt)[:bpb]
            tile = (tiny_blk * (tile_sz // bpb))[:tile_sz]
            while len(mip_buf) < target_unc:
                take = min(tile_sz, target_unc - len(mip_buf))
                mip_buf.extend(tile[:take])
    elif tail_needed < 0:
        del mip_buf[target_unc:]

    if len(mip_buf) != target_unc:
        raise RuntimeError(f"Несовпадение размера мип-цепи: {len(mip_buf)} != {target_unc}")
    return bytes(mip_buf)


def parse_toc_header(toc_bytes: bytes) -> tuple[int, int, int]:
    """Return (num_chunks, chunk_tbl_off, bundle_tbl_off)."""
    h = struct.unpack(">16I", toc_bytes[0x22C:0x22C + 64])
    return h[5], 0x22C + h[6], 0x22C + h[8]


_BYTES_CACHE: dict[tuple[str, float], bytes] = {}
_TOC_INDEX_CACHE: dict[tuple[str, float], tuple[int, int, int, dict[tuple[int, int], tuple[int, int, int]]]] = {}


def _read_cached_bytes(path: str) -> bytes:
    mt = os.path.getmtime(path)
    key = (path, mt)
    if key not in _BYTES_CACHE:
        # Keep memory bounded if many big cas files are queried
        if len(_BYTES_CACHE) > 8:
            _BYTES_CACHE.clear()
        with open(path, "rb") as f:
            _BYTES_CACHE[key] = f.read()
    return _BYTES_CACHE[key]


def _get_toc_indexed(toc_path: str) -> tuple[bytes, int, int, int, dict[tuple[int, int], tuple[int, int, int]]]:
    """Return (toc_bytes, n_chk, chk_tbl, after_off, {(cas_id, chunk_end): (off, sz, tpos)})."""
    toc_bytes = _read_cached_bytes(toc_path)
    key = (toc_path, os.path.getmtime(toc_path))
    if key not in _TOC_INDEX_CACHE:
        n_chk, chk_tbl, after_off = parse_toc_header(toc_bytes)
        by_end: dict[tuple[int, int], tuple[int, int, int]] = {}
        for i in range(n_chk):
            tpos = chk_tbl + i * 12
            _fl, c_id, off, sz = struct.unpack_from(">HHII", toc_bytes, tpos)
            # Keep smallest offset (= full chunk covering tail) if duplicates exist
            ek = (c_id, off + sz)
            if ek not in by_end or off < by_end[ek][0]:
                by_end[ek] = (off, sz, tpos)
        _TOC_INDEX_CACHE[key] = (n_chk, chk_tbl, after_off, by_end)
    n_chk, chk_tbl, after_off, by_end = _TOC_INDEX_CACHE[key]
    return toc_bytes, n_chk, chk_tbl, after_off, by_end


def expected_mipchain_unc(w: int, h: int, bpb: int) -> int:
    """Compute exact Frostbite PS4 total uncompressed mip-chain byte count."""
    total = 0
    cw, ch = w, h
    tile_min = 512 if bpb == 8 else 1024
    while True:
        if cw >= 32 and ch >= 32:
            total += (cw * ch * bpb) // 16
        else:
            # Mips smaller than 32x32 align to PS4 8x8 block micro-tile (512B/1024B)
            total += max(tile_min, ((max(4, cw) * max(4, ch) * bpb) // 16))
        if cw == 1 and ch == 1:
            break
        cw = max(1, cw // 2)
        ch = max(1, ch // 2)
    return total


def _read_hdec(cas_buf: bytes, ho: int) -> tuple[int, int, int, int]:
    u, _fl, co, c16 = struct.unpack(">IBBH", cas_buf[ho:ho + 8])
    csz = 8 + (((co & 0x0F) << 16) | c16)
    hdec = oodle_decompress(cas_buf[ho + 8:ho + csz], 132)
    w, h = struct.unpack("<HH", hdec[22:26])
    return csz, w, h, hdec[12]


def _classify_tex_role(w: int, h: int, fmt: int, raw: bytes) -> str:
    if fmt == 0x3F:
        return "normal"
    if fmt == 0x43 or fmt == 0x42:
        return "color"
    # BC1 (0x36 / 0x37) or BC3 (0x3c / 0x3d)
    if fmt == 0x36:
        # Check if normal RGB distribution looks likeFrostbite coeff map (heavy dark-red/orange/purple, zero blue>green>red grey fabric)
        im = decode_texture_rgba(raw, w, h, fmt).resize((64, 64), Image.Resampling.NEAREST)
        arr = np.array(im)[:, :, :3].astype(np.float32)
        mean_r, mean_g, mean_b = arr[:, :, 0].mean(), arr[:, :, 1].mean(), arr[:, :, 2].mean()
        # Coeff maps in Frostbite NHL always have strong Red > Blue and low saturation variance vs jersey color/logos
        if mean_r > mean_g * 1.45 and mean_r > mean_b * 1.6 and mean_r > 70 and mean_b < 55:
            return "coeff"
        return "color"
    if fmt == 0x37:
        im = decode_texture_rgba(raw, w, h, fmt).resize((64, 64), Image.Resampling.NEAREST)
        arr = np.array(im)[:, :, :3].astype(np.float32)
        mean_r, mean_g, mean_b = arr[:, :, 0].mean(), arr[:, :, 1].mean(), arr[:, :, 2].mean()
        if mean_r > mean_g * 1.45 and mean_r > mean_b * 1.6 and mean_r > 70 and mean_b < 55:
            return "coeff"
        return "color"
    return "color"


def resolve_asset_textures(
    asset_path: str,
    game_cas_rel: str,
    game_toc_rel: str,
    upd_cas_rel: str | None = None,
    upd_toc_rel: str | None = None,
    root_dir: str = ROOT_DIR,
    group_idx: int = 0,
) -> list[dict]:
    """Find active texture slots (header + pixel chunk + game/upd TOC locations) for a Frostbite asset."""
    game_dir = resolve_gen4b_dir(False, root_dir)
    upd_dir = resolve_gen4b_dir(True, root_dir)

    g_cas_path = os.path.join(game_dir, game_cas_rel)
    g_toc_path = os.path.join(game_dir, game_toc_rel)
    u_cas_path = os.path.join(upd_dir, upd_cas_rel) if upd_cas_rel else None
    u_toc_rel = upd_toc_rel or game_toc_rel
    u_toc_path = os.path.join(upd_dir, u_toc_rel) if u_toc_rel else None

    g_toc, gn, gtbl, gafter, g_by_end = _get_toc_indexed(g_toc_path)

    u_toc = None
    un, utbl, uafter, u_by_end = 0, 0, 0, {}
    if u_toc_path and os.path.exists(u_toc_path):
        u_toc, un, utbl, uafter, u_by_end = _get_toc_indexed(u_toc_path)

    use_upd = False
    bundle_cas_path = g_cas_path
    if u_cas_path and os.path.exists(u_cas_path) and u_toc is not None:
        u_buf = _read_cached_bytes(u_cas_path)
        if asset_path.encode() + b"\x00" in u_buf:
            use_upd = True
            bundle_cas_path = u_cas_path

    buf = _read_cached_bytes(bundle_cas_path)
    needle = asset_path.encode() + b"\x00"
    pos = buf.find(needle)
    if pos == -1:
        raise FileNotFoundError(f"Ассет не найден: {asset_path} в {bundle_cas_path}")

    hdrs = []
    while pos != -1:
        hdrs = _find_hdr132_offsets(buf, pos, 4096)
        if hdrs:
            break
        pos = buf.find(needle, pos + len(needle))
    if not hdrs:
        raise RuntimeError(f"Заголовки hdr132 не найдены для {asset_path}")

    all_hinfos = []
    for ho in hdrs:
        csz, w, h, fmt = _read_hdec(buf, ho)
        all_hinfos.append((ho, csz, w, h, fmt))

    pkg_num = int(os.path.basename(os.path.dirname(bundle_cas_path)).split("_")[-1])
    cas_num = int(os.path.splitext(os.path.basename(bundle_cas_path))[0].split("_")[1])
    default_cid = (pkg_num << 8) | cas_num

    def _parse_bundle_group(
        toc_bytes: bytes,
        by_end: dict[tuple[int, int], tuple[int, int, int]],
        after_off: int,
        candidate_hdrs: list[tuple],
        g_idx: int,
    ):
        # Select g_idx-th header or group if multiple standalone assets sit within 4KB
        start_hi = candidate_hdrs[min(g_idx, len(candidate_hdrs) - 1)]
        tp = toc_bytes.find(struct.pack(">II", start_hi[0], start_hi[1]), after_off)
        if tp == -1:
            return [], []
        # Detect consecutive headers matching candidate_hdrs
        grp_hdrs = []
        for k_i in range(min(g_idx, len(candidate_hdrs) - 1), len(candidate_hdrs)):
            hi = candidate_hdrs[k_i]
            pair_off, pair_sz = struct.unpack_from(">II", toc_bytes, tp + len(grp_hdrs) * 8)
            if (pair_off, pair_sz) == (hi[0], hi[1]):
                grp_hdrs.append(hi)
            else:
                break
        if not grp_hdrs:
            grp_hdrs = [start_hi]

        cur = tp + len(grp_hdrs) * 8
        cur_cid = default_cid
        slots = []
        while len(slots) < len(grp_hdrs) and cur + 8 <= len(toc_bytes):
            v = struct.unpack_from(">I", toc_bytes, cur)[0]
            if v < 0x10000:
                cur_cid = v
                cur += 4
                continue
            po, ps = struct.unpack_from(">II", toc_bytes, cur)
            bundle_entry_pos = cur
            cur += 8
            fo, fs, chunk_entry_pos = po, ps, None
            match = by_end.get((cur_cid, po + ps))
            if match and match[0] <= po:
                fo, fs, chunk_entry_pos = match
            slots.append({
                "cas_id": cur_cid,
                "bundle_off": po,
                "bundle_sz": ps,
                "bundle_toc_pos": bundle_entry_pos,
                "full_off": fo,
                "full_sz": fs,
                "chunk_toc_pos": chunk_entry_pos,
            })
        return grp_hdrs, slots

    active_toc = u_toc if use_upd else g_toc
    active_by_end = u_by_end if use_upd else g_by_end
    active_after = uafter if use_upd else gafter
    hinfos, active_slots = _parse_bundle_group(active_toc, active_by_end, active_after, all_hinfos, group_idx)

    g_chunk_positions: dict[tuple[int, int], tuple[int, int]] = {}
    for (c_id, _end), (off, sz, tpos) in g_by_end.items():
        g_chunk_positions[(c_id, off)] = (sz, tpos)
    u_chunk_positions: dict[tuple[int, int], tuple[int, int]] = {}
    for (c_id, _end), (off, sz, tpos) in u_by_end.items():
        u_chunk_positions[(c_id, off)] = (sz, tpos)

    parsed_pix = []
    for sl in active_slots:
        pcas = cas_path_for_id(sl["cas_id"], game_dir, upd_dir)
        pbuf = _read_cached_bytes(pcas)
        raw, blocks = unpack_kraken_chunk(pbuf, sl["full_off"], sl["full_sz"])
        tail_rel = sl["bundle_off"] - sl["full_off"]
        tail_blk_idx = None
        acc = 0
        for bi, (_bu, bdisk) in enumerate(blocks):
            if acc == tail_rel:
                tail_blk_idx = bi
                break
            acc += bdisk
        sl["cas_path"] = pcas
        sl["raw"] = raw
        sl["unc_sum"] = sum(b[0] for b in blocks)
        sl["blocks"] = blocks
        sl["tail_blk_idx"] = tail_blk_idx
        parsed_pix.append(sl)

    # Match each hdrinfo (w, h, fmt) with its exact pixel chunk via exact mipchain unc math!
    results: list[dict] = []
    if len(hinfos) == 1 and len(parsed_pix) == 1:
        pairs = [(hinfos[0], parsed_pix[0])]
    else:
        unused_pix = list(parsed_pix)
        pairs = []
        # Compute (score, role_match, p) for every header against unused_pix
        # Sort headers so 16-bpb / unique dimensions lock first!
        def _score(hi, sl):
            bpb = FMT_INFO[hi[4]][0]
            full_u = expected_mipchain_unc(hi[2], hi[3], bpb)
            mip0_u = (hi[2] * hi[3] * bpb) // 16
            stream_u = full_u - mip0_u
            us = sl["unc_sum"]
            if us == full_u:
                return 0
            if us == stream_u:
                return 1
            if us >= mip0_u:
                return 2
            return 3

        rem_hdrs = list(hinfos)
        # First lock unambiguous matches (only 1 candidate with score <= 1)
        changed = True
        while changed and rem_hdrs:
            changed = False
            for hi in list(rem_hdrs):
                best_sc = min(_score(hi, p) for p in unused_pix)
                cands = [p for p in unused_pix if _score(hi, p) == best_sc]
                if len(cands) == 1 and best_sc <= 1:
                    pairs.append((hi, cands[0]))
                    unused_pix.remove(cands[0])
                    rem_hdrs.remove(hi)
                    changed = True

        # Remaining tied candidates (e.g., same-dimension 8bpb color vs coeff): tie-break by color heuristic
        for hi in rem_hdrs:
            best_sc = min(_score(hi, p) for p in unused_pix)
            cands = [p for p in unused_pix if _score(hi, p) == best_sc]
            if len(cands) == 1:
                best = cands[0]
            else:
                target_role = "coeff" if hi[4] == 0x37 and any(h2[4] == 0x36 for h2 in rem_hdrs) else "color"
                cands_sorted = sorted(
                    cands,
                    key=lambda p: 0 if _classify_tex_role(hi[2], hi[3], hi[4], p["raw"]) == target_role else 1,
                )
                best = cands_sorted[0]
            pairs.append((hi, best))
            unused_pix.remove(best)

    for hi, sl in pairs:
        ho, hsz, w, h, fmt = hi
        role = _classify_tex_role(w, h, fmt, sl["raw"])
        # If there are multiple slots in a bundle with different sizes (e.g. scoreboard 1024 vs 512),
        # the largest unique BC1 color/sRGB texture is always color, not coeff.
        if len(pairs) > 1 and fmt in (0x36, 0x37):
            max_area = max(p[0][2] * p[0][3] for p in pairs)
            smaller_exists = any(p[0][2] * p[0][3] < max_area for p in pairs)
            if smaller_exists and (w * h) == max_area:
                role = "color"
        toc_targets = []
        if use_upd and u_toc_path:
            toc_targets.append({
                "toc_path": u_toc_path,
                "cas_id": sl["cas_id"],
                "orig_full_off": sl["full_off"],
                "orig_full_sz": sl["full_sz"],
                "chunk_toc_pos": sl["chunk_toc_pos"],
                "orig_bundle_off": sl["bundle_off"],
                "orig_bundle_sz": sl["bundle_sz"],
                "bundle_toc_pos": sl["bundle_toc_pos"],
                "tail_blk_idx": sl["tail_blk_idx"],
            })
            gc_info = g_chunk_positions.get((sl["cas_id"], sl["full_off"]))
            if gc_info is not None:
                gc_sz, gc_pos = gc_info
                gb_pos = g_toc.find(struct.pack(">II", sl["full_off"], gc_sz), gafter)
                toc_targets.append({
                    "toc_path": g_toc_path,
                    "cas_id": sl["cas_id"],
                    "orig_full_off": sl["full_off"],
                    "orig_full_sz": gc_sz,
                    "chunk_toc_pos": gc_pos,
                    "orig_bundle_off": sl["full_off"] if gb_pos != -1 else None,
                    "orig_bundle_sz": gc_sz if gb_pos != -1 else None,
                    "bundle_toc_pos": gb_pos if gb_pos != -1 else None,
                    "tail_blk_idx": 0 if gb_pos != -1 else None,
                })
        else:
            toc_targets.append({
                "toc_path": g_toc_path,
                "cas_id": sl["cas_id"],
                "orig_full_off": sl["full_off"],
                "orig_full_sz": sl["full_sz"],
                "chunk_toc_pos": sl["chunk_toc_pos"],
                "orig_bundle_off": sl["bundle_off"],
                "orig_bundle_sz": sl["bundle_sz"],
                "bundle_toc_pos": sl["bundle_toc_pos"],
                "tail_blk_idx": sl["tail_blk_idx"],
            })
            uc_info = u_chunk_positions.get((sl["cas_id"], sl["full_off"]))
            if uc_info is not None and u_toc_path:
                uc_sz, uc_pos = uc_info
                toc_targets.append({
                    "toc_path": u_toc_path,
                    "cas_id": sl["cas_id"],
                    "orig_full_off": sl["full_off"],
                    "orig_full_sz": uc_sz,
                    "chunk_toc_pos": uc_pos,
                    "orig_bundle_off": None,
                    "orig_bundle_sz": None,
                    "bundle_toc_pos": None,
                    "tail_blk_idx": None,
                })

        results.append({
            "asset_path": asset_path,
            "role": role,
            "w": w,
            "h": h,
            "fmt": fmt,
            "cas_path": sl["cas_path"],
            "cas_id": sl["cas_id"],
            "orig_full_off": sl["full_off"],
            "orig_full_sz": sl["full_sz"],
            "unc_sum": sl["unc_sum"],
            "tail_blk_idx": sl["tail_blk_idx"],
            "toc_targets": toc_targets,
        })

    # Disambiguate jersey/pant roles when color/coeff look similar visually (e.g. uniform black)
    if len(results) == 3 and {r["fmt"] for r in results} >= {0x3F}:
        non_norm = [r for r in results if r["role"] != "normal"]
        if len(non_norm) == 2 and non_norm[0]["role"] == non_norm[1]["role"]:
            # 0x37 in 3-tex jersey set is color/coeff depending on away/home -> inspect saturation/variance
            var0 = float(np.array(decode_texture_rgba(open_and_unpack(non_norm[0]), non_norm[0]["w"], non_norm[0]["h"], non_norm[0]["fmt"]).resize((64, 64)))[:, :, :3].std())
            var1 = float(np.array(decode_texture_rgba(open_and_unpack(non_norm[1]), non_norm[1]["w"], non_norm[1]["h"], non_norm[1]["fmt"]).resize((64, 64)))[:, :, :3].std())
            # Coeff on uniforms has characteristic orange/green/purple mask or higher contrast on stitches;
            # check blue-channel lack for coeff
            def _red_dom(r_slot):
                arr = np.array(decode_texture_rgba(open_and_unpack(r_slot), r_slot["w"], r_slot["h"], r_slot["fmt"]).resize((64, 64)))[:, :, :3].astype(np.float32)
                return float((arr[:, :, 0] - arr[:, :, 2]).mean())
            if _red_dom(non_norm[0]) > _red_dom(non_norm[1]) + 15:
                non_norm[0]["role"] = "coeff"
                non_norm[1]["role"] = "color"
            elif _red_dom(non_norm[1]) > _red_dom(non_norm[0]) + 15:
                non_norm[1]["role"] = "coeff"
                non_norm[0]["role"] = "color"
            elif "/pant_" in asset_path and abs(var0 - var1) > 5:
                # Neutralised pant coefficients lose their usual red channel.
                # The near-flat material map has lower variance than the
                # striped colour map, so keep both roles addressable.
                coeff, color = (non_norm[0], non_norm[1]) if var0 < var1 else (non_norm[1], non_norm[0])
                coeff["role"] = "coeff"
                color["role"] = "color"

    return results


def open_and_unpack(slot: dict) -> bytes:
    with open(slot["cas_path"], "rb") as f:
        f.seek(slot["orig_full_off"])
        chunk = f.read(slot["orig_full_sz"])
    raw, _ = unpack_kraken_chunk(chunk, 0, len(chunk))
    return raw


def _slot_id(slot: dict) -> str:
    base = f"{os.path.basename(slot['asset_path'])}_{slot['role']}_{slot['w']}x{slot['h']}_{slot['cas_id']:04x}_{slot['orig_full_off']:08x}"
    return hashlib.sha1(base.encode()).hexdigest()[:12]


def _backup_toc_once(toc_path: str, backup_dir: str) -> None:
    os.makedirs(backup_dir, exist_ok=True)
    tag = "upd_" if "game-UPDATE" in toc_path else "game_"
    bak = os.path.join(backup_dir, tag + os.path.basename(toc_path) + ".orig")
    if not os.path.exists(bak):
        shutil.copy2(toc_path, bak)


def _apply_toc_updates(slot: dict, new_off: int, new_sz: int, new_blk_sizes: list[int], backup_dir: str) -> None:
    t_idx = slot.get("tail_blk_idx")
    if t_idx is not None and 0 < t_idx < len(new_blk_sizes):
        tail_rel = sum(new_blk_sizes[:t_idx])
        tail_off = new_off + tail_rel
        tail_sz = new_sz - tail_rel
    else:
        tail_off = new_off
        tail_sz = new_sz

    for tgt in slot["toc_targets"]:
        toc_path = tgt["toc_path"]
        _backup_toc_once(toc_path, backup_dir)
        with open(toc_path, "rb") as f:
            toc = bytearray(f.read())

        if tgt["chunk_toc_pos"] is not None:
            pos = tgt["chunk_toc_pos"]
            struct.pack_into(">II", toc, pos + 4, new_off, new_sz)

        if tgt["bundle_toc_pos"] is not None:
            bpos = tgt["bundle_toc_pos"]
            struct.pack_into(">II", toc, bpos, tail_off, tail_sz)

        # Replace any duplicate references to the exact same chunk or bundle pair in this TOC
        old_full_pair = struct.pack(">II", tgt["orig_full_off"], tgt["orig_full_sz"])
        new_full_pair = struct.pack(">II", new_off, new_sz)
        _n_chk, _chk_tbl, after_off = parse_toc_header(toc)
        head_part = bytes(toc[:after_off]).replace(old_full_pair, new_full_pair)
        tail_part = bytes(toc[after_off:])
        if tgt.get("orig_bundle_off") is not None and tgt.get("orig_bundle_sz") is not None:
            old_b_pair = struct.pack(">II", tgt["orig_bundle_off"], tgt["orig_bundle_sz"])
            new_b_pair = struct.pack(">II", tail_off, tail_sz)
            tail_part = tail_part.replace(old_b_pair, new_b_pair)
        else:
            tail_part = tail_part.replace(old_full_pair, new_full_pair)

        with open(toc_path, "wb") as f:
            f.write(head_part + tail_part)
            f.flush()


def install_texture_slot(slot: dict, img: Image.Image, backup_dir: str) -> tuple[int, int]:
    """Encode, PS4-swizzle, Kraken-compress and patch CAS + TOCs (in-place or safe append)."""
    os.makedirs(backup_dir, exist_ok=True)
    sid = _slot_id(slot)
    bak_bin = os.path.join(backup_dir, f"{sid}_orig.bin")
    bak_meta = os.path.join(backup_dir, f"{sid}_meta.txt")

    if not os.path.exists(bak_bin):
        with open(slot["cas_path"], "rb") as f:
            f.seek(slot["orig_full_off"])
            orig = f.read(slot["orig_full_sz"])
        open(bak_bin, "wb").write(orig)
        open(bak_meta, "w").write(f"{slot['orig_full_off']},{slot['orig_full_sz']}\n")
    else:
        orig = open(bak_bin, "rb").read()

    orig_raw, orig_blks = unpack_kraken_chunk(orig, 0, len(orig))
    tail_bytes = orig_raw[-6144:] if len(orig_raw) >= 6144 else orig_raw
    swz_mips = build_swizzled_mipchain(img, slot["w"], slot["h"], slot["fmt"], slot["unc_sum"], tail_bytes)
    packed, blk_sizes = compress_kraken_blocks(swz_mips)

    cas_path = slot["cas_path"]
    if len(packed) <= slot["orig_full_sz"]:
        new_off = slot["orig_full_off"]
        with open(cas_path, "r+b") as f:
            f.seek(new_off)
            f.write(packed.ljust(slot["orig_full_sz"], b"\x00"))
            f.flush()
    else:
        # Append safely at end of CAS (within uint32 CAS offset limit)
        cur_len = os.path.getsize(cas_path)
        if cur_len + len(packed) >= 0xFFFFFFFF:
            raise RuntimeError(f"Файл {cas_path} слишком велик для дозаписи в 32-бит TOC")
        with open(cas_path, "r+b") as f:
            f.seek(0, os.SEEK_END)
            new_off = f.tell()
            f.write(packed)
            f.flush()

    _apply_toc_updates(slot, new_off, len(packed), blk_sizes, backup_dir)
    return new_off, len(packed)


def restore_texture_slot(slot: dict, backup_dir: str) -> bool:
    sid = _slot_id(slot)
    bak_bin = os.path.join(backup_dir, f"{sid}_orig.bin")
    if not os.path.exists(bak_bin):
        return False
    orig = open(bak_bin, "rb").read()
    _raw, blocks = unpack_kraken_chunk(orig, 0, len(orig))
    blk_sizes = [b[1] for b in blocks]
    with open(slot["cas_path"], "r+b") as f:
        f.seek(slot["orig_full_off"])
        f.write(orig)
        f.flush()
    _apply_toc_updates(slot, slot["orig_full_off"], len(orig), blk_sizes, backup_dir)
    return True
