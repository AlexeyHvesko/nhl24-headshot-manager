"""Generate clean Anchorage Kuznechiki arena replacement textures (PNG) into assets/arena/."""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

MOD_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(MOD_DIR, "assets")
ARENA_OUT_DIR = os.path.join(ASSETS_DIR, "arena")

TOOLS_DIR = os.path.dirname(MOD_DIR)
ROOT_DIR = os.path.dirname(TOOLS_DIR)
TEMPLATES_ARENA_DIR = os.path.join(ROOT_DIR, "user", "kuznechiki_templates", "arena")

EMERALD = (11, 143, 89)       # #0B8F59
DARK_EMERALD = (13, 100, 59)  # #0D643B
DEEP_EMERALD = (8, 56, 35)    # #083823
BRONZE = (176, 151, 95)       # #B0975F
AMBER = (200, 145, 36)        # #C89124
OBSIDIAN = (12, 15, 13)       # #0C0F0D
IVORY = (234, 232, 226)       # #EAE8E2


def _font(name: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        os.path.join(r"C:\Windows\Fonts", name),
        os.path.join(r"C:\Windows\Fonts", "impact.ttf"),
        os.path.join(r"C:\Windows\Fonts", "ARIALNB.TTF"),
        os.path.join(r"C:\Windows\Fonts", "arialbd.ttf"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fit_contain(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    im = img.convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    w, h = im.size
    scale = min(max_w / max(1, w), max_h / max(1, h))
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, ...],
    stroke_width: int = 0,
    stroke_fill: tuple[int, ...] = (0, 0, 0),
) -> None:
    draw.text(
        xy,
        text,
        font=font,
        fill=fill,
        anchor="mm",
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def _load_tpl(filename: str) -> Image.Image | None:
    p = os.path.join(TEMPLATES_ARENA_DIR, filename)
    if os.path.exists(p):
        return Image.open(p).convert("RGBA")
    return None


def _build_banner_roof(logo: Image.Image) -> Image.Image:
    """1024x512 roof & retired banners texture matching original UV regions."""
    w, h = 1024, 512
    img = Image.new("RGBA", (w, h), (*IVORY, 255))
    d = ImageDraw.Draw(img)

    # 1. Left Division Champions banner (x=0..280, y=0..512)
    d.rectangle((0, 0, 280, 512), fill=(*DARK_EMERALD, 255))
    # Double crisp white + bronze championship border (matching original geometry)
    d.rectangle((10, 12, 269, 499), outline=(232, 236, 233, 255), width=6)
    d.rectangle((20, 22, 259, 489), outline=(*BRONZE, 255), width=3)
    d.rectangle((26, 28, 253, 483), outline=(232, 236, 233, 255), width=2)

    f_hdr = _font("impact.ttf", 43)
    f_hdr_sm = _font("impact.ttf", 41)
    _draw_centered_text(d, (140, 72), "ANCHORAGE", f_hdr, IVORY, 2, OBSIDIAN)
    _draw_centered_text(d, (140, 124), "KUZNECHIKI", f_hdr_sm, BRONZE, 2, OBSIDIAN)

    crest = _fit_contain(logo, 196, 200)
    # Subtle dark medallion glow behind crest for contrast against emerald cloth
    cx, cy = 140 - crest.width // 2, 268 - crest.height // 2
    img.paste(crest, (cx, cy), crest)

    f_sub = _font("ARIALNB.TTF", 27)
    f_yr = _font("impact.ttf", 31)
    _draw_centered_text(d, (140, 400), "PACIFIC DIVISION", f_sub, IVORY)
    _draw_centered_text(d, (140, 430), "CHAMPIONS", f_sub, IVORY)
    _draw_centered_text(d, (140, 462), "2024", f_yr, BRONZE, 1, OBSIDIAN)

    # 2. Center Retired #19 banner (x=282..586, y=0..386)
    d.rectangle((282, 0, 586, 386), fill=(*DARK_EMERALD, 255))
    d.rectangle((282, 287, 586, 343), fill=(*OBSIDIAN, 255))
    d.rectangle((282, 283, 586, 287), fill=(*BRONZE, 255))
    d.rectangle((282, 343, 586, 347), fill=(*BRONZE, 255))
    d.rectangle((282, 376, 586, 382), fill=(*IVORY, 255))
    d.rectangle((282, 382, 586, 388), fill=(*DARK_EMERALD, 255))

    f_num19 = _font("impact.ttf", 195)
    _draw_centered_text(d, (434, 185), "19", f_num19, IVORY, 5, BRONZE)

    # Lower center footer (x=282..586, y=388..512)
    d.rectangle((282, 388, 586, 512), fill=(230, 233, 231, 255))
    sm_crest = _fit_contain(logo, 108, 108)
    img.paste(sm_crest, (434 - sm_crest.width // 2, 450 - sm_crest.height // 2), sm_crest)
    f_foot = _font("ARIALNB.TTF", 26)
    _draw_centered_text(d, (336, 450), "1996", f_foot, DARK_EMERALD)
    _draw_centered_text(d, (532, 450), "2024", f_foot, DARK_EMERALD)

    # 3. Right section: #99 horizontal band (x=586..694, y=0..158) + Ring of Honor
    d.rectangle((586, 0, 694, 158), fill=(*EMERALD, 255))
    d.rectangle((586, 22, 694, 30), fill=(*BRONZE, 255))
    d.rectangle((586, 128, 694, 136), fill=(*BRONZE, 255))
    f_99 = _font("impact.ttf", 64)
    _draw_centered_text(d, (640, 79), "99", f_99, IVORY, 2, OBSIDIAN)

    # Upper right retired numbers 27 7 97 (x=694..1024, y=0..158)
    d.rectangle((694, 0, 1024, 158), fill=(232, 235, 233, 255))
    d.rectangle((694, 126, 1024, 158), fill=(*DARK_EMERALD, 255))
    d.rectangle((694, 122, 1024, 126), fill=(*BRONZE, 255))
    for rx in range(700, 1020, 12):
        d.rectangle((rx, 127, rx + 5, 133), fill=(*IVORY, 255))
    f_roh = _font("impact.ttf", 72)
    for nx, txt in [(756, "27"), (848, "7"), (944, "97")]:
        _draw_centered_text(d, (nx, 68), txt, f_roh, OBSIDIAN)

    # Middle right 9 10 25 (x=730..1024, y=158..315)
    d.rectangle((730, 158, 1024, 184), fill=(*OBSIDIAN, 255))
    d.rectangle((730, 184, 1024, 192), fill=(*EMERALD, 255))
    d.rectangle((730, 192, 1024, 279), fill=(232, 235, 233, 255))
    d.rectangle((730, 279, 1024, 287), fill=(*EMERALD, 255))
    d.rectangle((730, 287, 1024, 314), fill=(*OBSIDIAN, 255))
    for nx, txt in [(792, "9"), (872, "10"), (962, "25")]:
        _draw_centered_text(d, (nx, 235), txt, f_roh, DARK_EMERALD)

    return img


def _build_banner_branding(logo: Image.Image, logo_3d_l: Image.Image) -> Image.Image:
    """256x256 arena branding banners/flags texture preserving UV layout."""
    w, h = 256, 256
    tpl = _load_tpl("arena_banner_branding_color.png")
    img = Image.new("RGBA", (w, h), (24, 26, 25, 255))
    d = ImageDraw.Draw(img)

    # Band 1: Welcome strip (y=0..33)
    d.rectangle((0, 0, 256, 33), fill=(26, 28, 27, 255))
    mini1 = _fit_contain(logo, 24, 24)
    img.paste(mini1, (6, 4), mini1)
    f_ban1 = _font("georgiab.ttf", 17)
    _draw_centered_text(d, (143, 16), "Kuznechiki Country", f_ban1, BRONZE)

    # Band 2: City & abbreviation strip (y=33..66)
    d.rectangle((0, 33, 256, 66), fill=(26, 28, 27, 255))
    mini2 = _fit_contain(logo, 20, 20)
    img.paste(mini2, (44, 40), mini2)
    f_ban2 = _font("georgiab.ttf", 15)
    _draw_centered_text(d, (135, 49), "Anchorage, AK", f_ban2, IVORY)
    d.ellipse((212, 37, 238, 63), fill=(*DARK_EMERALD, 255), outline=(*BRONZE, 255), width=2)
    _draw_centered_text(d, (225, 50), "KZK", _font("ARIALNB.TTF", 11), IVORY)

    # Metallic emerald gradient helper
    def _emerald_col_grad(bw: int, bh: int) -> Image.Image:
        xs = np.linspace(-1.0, 1.0, bw)[None, :]
        # Cylindrical metallic highlight slightly off-center (matching original sheen)
        lum = np.clip(1.0 - 0.52 * np.abs(xs + 0.12) ** 1.15, 0.35, 1.05)
        r = np.clip(EMERALD[0] * lum + 24 * np.maximum(0, 1 - np.abs(xs * 2.5)), 0, 255)
        g = np.clip(EMERALD[1] * lum + 38 * np.maximum(0, 1 - np.abs(xs * 2.5)), 0, 255)
        b = np.clip(EMERALD[2] * lum + 24 * np.maximum(0, 1 - np.abs(xs * 2.5)), 0, 255)
        arr = np.dstack([r, g, b, np.full((bw,), 255)]).astype(np.uint8)
        strip = Image.fromarray(arr, "RGBA")
        return strip.resize((bw, bh), Image.Resampling.BILINEAR)

    # Mid-left header block (x=0..128, y=67..129)
    hdr_grad = _emerald_col_grad(128, 62)
    img.paste(hdr_grad, (0, 67))
    d.rectangle((0, 94, 128, 129), fill=(*DEEP_EMERALD, 255))
    d.line((0, 94, 128, 94), fill=(*BRONZE, 255), width=1)
    m_crest = _fit_contain(logo, 26, 26)
    img.paste(m_crest, (5, 68), m_crest)
    m_3d = _fit_contain(logo_3d_l, 24, 24)
    img.paste(m_3d, (92, 69), m_3d)
    _draw_centered_text(d, (64, 102), "ANCHORAGE", _font("ARIALNB.TTF", 10), BRONZE)
    _draw_centered_text(d, (64, 117), "KUZNECHIKI", _font("impact.ttf", 20), IVORY, 1, OBSIDIAN)

    # Lower-left (y=129..256, x=0..128): preserve US & Canada flags from template + recolor #99 strip
    if tpl is not None:
        flags_crop = tpl.crop((0, 129, 85, 256))
        img.paste(flags_crop, (0, 129))
    else:
        d.rectangle((0, 129, 85, 192), fill=(30, 55, 120, 255))
        d.rectangle((0, 192, 85, 256), fill=(160, 20, 25, 255))
    # #99 banner beside flags (x=85..128, y=129..256)
    d.rectangle((85, 129, 128, 256), fill=(*DARK_EMERALD, 255))
    d.rectangle((85, 210, 128, 222), fill=(*BRONZE, 255))
    d.rectangle((85, 232, 128, 242), fill=(*IVORY, 255))
    _draw_centered_text(d, (106, 168), "99", _font("impact.ttf", 30), IVORY, 1, OBSIDIAN)

    # Two right hanging columns (x=128..192 and x=192..256, y=67..256)
    col1 = _emerald_col_grad(64, 189)
    col2 = _emerald_col_grad(64, 189)
    img.paste(col1, (128, 67))
    img.paste(col2, (192, 67))

    f_col = _font("impact.ttf", 12)
    f_col_sm = _font("ARIALNB.TTF", 8)
    for cx_mid, badge in [(160, logo_3d_l), (224, logo)]:
        d.rectangle((cx_mid - 28, 76, cx_mid + 28, 102), fill=(*OBSIDIAN, 210), outline=(*BRONZE, 255))
        _draw_centered_text(d, (cx_mid, 83), "ANCHORAGE", f_col_sm, BRONZE)
        _draw_centered_text(d, (cx_mid, 94), "KUZNECHIKI", f_col, IVORY)
        big = _fit_contain(badge, 52, 80)
        img.paste(big, (cx_mid - big.width // 2, 178 - big.height // 2), big)

    return img


def _build_cloth_tarp(logo: Image.Image) -> tuple[Image.Image, Image.Image, Image.Image]:
    """512x512 tunnel cloth tarp color + coeff + normal (coyote cleaned)."""
    tpl_col = _load_tpl("arena_cloth_tarp_color.png")
    tpl_nrm = _load_tpl("arena_cloth_tarp_normal.png")
    tpl_cof = _load_tpl("arena_cloth_tarp_coeff.png")

    # Fallback base if templates absent
    if tpl_col is None:
        color = Image.new("RGBA", (512, 512), (225, 225, 222, 255))
        d = ImageDraw.Draw(color)
        d.rectangle((25, 42, 402, 485), fill=(30, 31, 30, 255))
    else:
        col_arr = np.array(tpl_col).astype(np.float32)
        # Black curtain interior: x=25..402, y=42..485
        # Preserve subtle vertical lighting folds sampled from dark border strips (x=28..60, y=50..470)
        strip_l = col_arr[42:486, 26:62].mean(axis=1, keepdims=True)
        strip_r = col_arr[42:486, 365:402].mean(axis=1, keepdims=True)
        prof_y = 0.5 * (strip_l + strip_r)  # (444, 1, 4)
        clean_blk = np.broadcast_to(prof_y, (444, 378, 4)).copy()
        rng = np.random.default_rng(24)
        noise = rng.normal(0.0, 1.4, (444, 378, 3))
        clean_blk[..., :3] = np.clip(clean_blk[..., :3] + noise, 24, 48)
        clean_blk[..., 3] = 255
        # Soft feather into outer tarp edge (2px)
        col_arr[45:482, 28:400] = clean_blk[3:-4, 3:-3]
        color = Image.fromarray(col_arr.astype(np.uint8), "RGBA")

    crest = _fit_contain(logo, 250, 275)
    # Apply subtle fabric matte blend (0.93 brightness) so it looks printed on heavy tarp
    c_arr = np.array(crest).astype(np.float32)
    c_arr[..., :3] *= 0.94
    crest_m = Image.fromarray(np.clip(c_arr, 0, 255).astype(np.uint8), "RGBA")
    cx, cy = (25 + 402) // 2 - crest_m.width // 2, (42 + 485) // 2 - crest_m.height // 2
    color.paste(crest_m, (cx, cy), crest_m)

    # Normal: copy template and fill center coyote patch with clean curtain border folds
    if tpl_nrm is None:
        normal = Image.new("RGBA", (512, 512), (128, 128, 0, 255))
    else:
        n_arr = np.array(tpl_nrm).astype(np.float32)
        border_strip = n_arr[55:470, 32:80]  # clean cloth folds without coyote
        tiled = np.tile(border_strip, (1, 7, 1))[:, :290, :]
        n_arr[75:435, 70:360] = 0.35 * n_arr[75:435, 70:360] + 0.65 * tiled[:360, :290, :]
        # Smooth fully over the old Kachina logo bbox [90:415, 80:355]
        bg_row = n_arr[75:435, 362:392].mean(axis=1, keepdims=True)
        n_arr[90:415, 80:355] = np.clip(tiled[15:340, :275, :] * 0.4 + bg_row[15:340] * 0.6, 0, 255)
        n_arr[..., 2] = 0
        n_arr[..., 3] = 255
        normal = Image.fromarray(n_arr.astype(np.uint8), "RGBA")

    # Coeff already has zero coyote, preserve intact or synthesize neutral tarp coeff
    if tpl_cof is None:
        coeff = Image.new("RGBA", (512, 512), (96, 71, 0, 255))
    else:
        coeff = tpl_cof.copy()

    return color, coeff, normal


def _build_logos_conference(logo: Image.Image, logo_3d_l: Image.Image) -> Image.Image:
    """1024x1024 4x4 conference press backdrop alternating 2D + 3D Kuznechiki crests."""
    w, h = 1024, 1024
    bg_col = (35, 38, 36, 255)
    img = Image.new("RGBA", (w, h), bg_col)
    d = ImageDraw.Draw(img)

    crest_2d = _fit_contain(logo, 185, 195)
    crest_3d = _fit_contain(logo_3d_l, 188, 198)

    for row in range(4):
        for col in range(4):
            cx = col * 256 + 128
            cy = row * 256 + 128
            badge = crest_2d if (row + col) % 2 == 0 else crest_3d
            img.paste(badge, (cx - badge.width // 2, cy - badge.height // 2), badge)
            # Subtle hairline team label under alternating tiles
            if (row + col) % 2 == 1:
                _draw_centered_text(d, (cx, row * 256 + 236), "KUZNECHIKI", _font("ARIALNB.TTF", 17), BRONZE)

    return img


def _build_scoreboard(logo: Image.Image) -> Image.Image:
    """1024x1024 Kuznechiki Arena scoreboard fascia and main cube graphics."""
    w, h = 1024, 1024
    img = Image.new("RGBA", (w, h), (16, 17, 17, 255))
    d = ImageDraw.Draw(img)

    # Top title banner (y=0..125): "KUZNECHIKI" (emerald) + "ARENA" (champagne bronze)
    f_title = _font("georgiab.ttf", 80)
    k_txt = "KUZNECHIKI "
    a_txt = "ARENA"
    kw = d.textlength(k_txt, font=f_title)
    aw = d.textlength(a_txt, font=f_title)
    total_w = kw + aw
    start_x = (w - total_w) / 2
    y_mid = 60
    d.text((start_x, y_mid), k_txt, font=f_title, fill=(*EMERALD, 255), anchor="lm", stroke_width=3, stroke_fill=(*BRONZE, 255))
    d.text((start_x + kw, y_mid), a_txt, font=f_title, fill=(226, 214, 186, 255), anchor="lm", stroke_width=3, stroke_fill=(40, 36, 28, 255))

    def _glow_card(cw: int, ch: int, top_col: tuple[int, int, int], center_col: tuple[int, int, int]) -> Image.Image:
        yy = np.linspace(-1.0, 1.0, ch)[:, None]
        xx = np.linspace(-1.0, 1.0, cw)[None, :]
        rad = np.clip(1.0 - 0.72 * (xx ** 2 + 0.65 * (yy - 0.15) ** 2), 0.0, 1.0)
        vfade = np.clip((yy + 1.0) * 0.55, 0.08, 1.0)
        w_mix = rad * vfade
        arr = np.zeros((ch, cw, 4), dtype=np.uint8)
        for c in range(3):
            arr[..., c] = np.clip(top_col[c] * (1 - w_mix) + center_col[c] * w_mix, 0, 255)
        arr[..., 3] = 255
        return Image.fromarray(arr, "RGBA")

    # Upper-left glow panel (45..568, 204..537)
    card_top = _glow_card(523, 333, (14, 16, 15), DARK_EMERALD)
    img.paste(card_top, (45, 204))

    # Lower-left main logo card (46..566, 548..1010)
    card_bot = _glow_card(520, 462, (12, 26, 19), EMERALD)
    img.paste(card_bot, (46, 548))
    big_logo = _fit_contain(logo, 390, 390)
    img.paste(big_logo, (306 - big_logo.width // 2, 779 - big_logo.height // 2), big_logo)

    # Right vertical strip (694..944, 473..1024)
    card_r = _glow_card(250, 551, (12, 26, 19), DARK_EMERALD)
    img.paste(card_r, (694, 473))
    # Vertical rotated CCMHOCKEY.COM sponsor mark preserving arena placement
    txt_strip = Image.new("RGBA", (540, 120), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_strip)
    _draw_centered_text(td, (270, 60), "CCMHOCKEY.COM", _font("ARIALNB.TTF", 54), (218, 222, 220), 2, OBSIDIAN)
    rot_strip = txt_strip.rotate(-90, expand=True)
    img.paste(rot_strip, (819 - rot_strip.width // 2, 748 - rot_strip.height // 2), rot_strip)

    return img


def _build_wall_branding() -> tuple[Image.Image, Image.Image, Image.Image]:
    """512x128 wall branding 'KUZNECHIKI ARENA' color + coeff + concrete normal."""
    w, h = 512, 128
    tpl_col = _load_tpl("arena_wall_branding_color.png")
    tpl_nrm = _load_tpl("arena_wall_branding_normal.png")

    if tpl_col is not None:
        base_arr = np.array(tpl_col).astype(np.float32)
        bg_band = np.tile(base_arr[72:128, :], (3, 1, 1))[:h, :w, :]
    else:
        bg_band = np.full((h, w, 4), (35, 35, 35, 255), dtype=np.float32)

    # Render crisp stone-white letters at top half (y=6..58) matching ARIZONA ARENA placement
    text_mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(text_mask)
    _draw_centered_text(md, (256, 33), "KUZNECHIKI ARENA", _font("georgiab.ttf", 41), (255,))
    m_arr = np.array(text_mask).astype(np.float32) / 255.0

    # Light stone concrete variation inside letters
    col_arr = bg_band.copy()
    letter_rgb = np.array([232.0, 232.0, 228.0])[None, None, :]
    # Subtle stone speckle
    speckle = (bg_band[..., :3] - 35.0) * 0.45
    letter_textured = np.clip(letter_rgb + speckle, 190, 245)
    for c in range(3):
        col_arr[..., c] = col_arr[..., c] * (1.0 - m_arr) + letter_textured[..., c] * m_arr
    col_arr[..., 3] = 255
    color = Image.fromarray(col_arr.astype(np.uint8), "RGBA")

    # Coeff: base (127, 219, 0), letters raise G channel to 243
    cof_arr = np.zeros((h, w, 4), dtype=np.uint8)
    cof_arr[..., 0] = 127
    cof_arr[..., 1] = np.clip(219.0 + 24.0 * m_arr, 0, 255).astype(np.uint8)
    cof_arr[..., 2] = 0
    cof_arr[..., 3] = 255
    coeff = Image.fromarray(cof_arr, "RGBA")

    # Normal: concrete grain normal (tpl already clean, fallback flat RG neutral)
    if tpl_nrm is not None:
        normal = tpl_nrm.copy()
    else:
        normal = Image.new("RGBA", (w, h), (128, 128, 0, 255))

    return color, coeff, normal


def _build_entrance_pair(logo: Image.Image) -> tuple[Image.Image, Image.Image]:
    """1024x1024 entrance_logo (g0) + entrance_glow alpha mask (g1)."""
    w, h = 1024, 1024
    # 1. Entrance medallion (g0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt((yy - 512.0) ** 2 + (xx - 512.0) ** 2)
    # Match clean circular bevel vignette: outer corners ~226, ring shadow trough around r=418 (~172), inner disc ~224
    bevel = 224.0 - 52.0 * np.exp(-((r - 418.0) / 56.0) ** 2)
    # Slight emerald metallic rim tint inside disc
    rim_emerald = np.exp(-((r - 408.0) / 14.0) ** 2)
    base_arr = np.zeros((h, w, 4), dtype=np.uint8)
    base_arr[..., 0] = np.clip(bevel - 28.0 * rim_emerald, 140, 240).astype(np.uint8)
    base_arr[..., 1] = np.clip(bevel + 10.0 * rim_emerald, 140, 242).astype(np.uint8)
    base_arr[..., 2] = np.clip(bevel - 18.0 * rim_emerald, 140, 240).astype(np.uint8)
    base_arr[..., 3] = 255
    ent_logo = Image.fromarray(base_arr, "RGBA")

    crest = _fit_contain(logo, 670, 690)
    cx, cy = 512 - crest.width // 2, 512 - crest.height // 2
    # Soft drop shadow matching original 3D floor/wall relief
    alpha_mask = crest.split()[3]
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh_fill = Image.new("RGBA", crest.size, (18, 22, 20, 120))
    shadow.paste(sh_fill, (cx, cy + 8), alpha_mask)
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    ent_logo = Image.alpha_composite(ent_logo, shadow)
    ent_logo.paste(crest, (cx, cy), crest)

    # 2. Entrance glow mask (g1): RGB=(117, 117, 0) everywhere, shape in Alpha!
    # Solid circle A=255 out to r~466 fading to 0 at r~482; crest interior dimmed to A~152 with soft edge glow.
    disc_a = np.clip((482.0 - r) / (482.0 - 465.0), 0.0, 1.0)
    disc_a = (disc_a ** 1.2) * 255.0

    # Place exact same scaled crest alpha to carve glowing silhouette
    sil_canvas = Image.new("L", (w, h), 0)
    sil_canvas.paste(alpha_mask, (cx, cy))
    sil_f = np.array(sil_canvas).astype(np.float32) / 255.0
    halo_blur = np.array(sil_canvas.filter(ImageFilter.GaussianBlur(20))).astype(np.float32) / 255.0
    # Bright backlit rim outside/on silhouette edge dips A down to ~62 (matching original glow mask)
    rim_band = np.clip(halo_blur * (1.0 - 0.55 * sil_f) * 2.2, 0.0, 1.0)
    base_glow = 255.0 * (1.0 - sil_f) + 150.0 * sil_f
    inner_cut = np.clip(base_glow - 175.0 * rim_band * (1.0 - 0.65 * sil_f), 55.0, 255.0)
    combined_a = np.minimum(disc_a, inner_cut)

    glow_arr = np.zeros((h, w, 4), dtype=np.uint8)
    glow_arr[..., 0] = 117
    glow_arr[..., 1] = 117
    glow_arr[..., 2] = 0
    glow_arr[..., 3] = np.clip(combined_a, 0, 255).astype(np.uint8)
    ent_glow = Image.fromarray(glow_arr, "RGBA")

    return ent_logo, ent_glow


def _build_metal_painted(logo: Image.Image) -> Image.Image:
    """512x512 painted arena metal texture (replaces ARIZONA ARENA decals)."""
    img = Image.new("RGBA", (512, 512), (34, 36, 35, 255))
    d = ImageDraw.Draw(img)
    # Bottom emerald accent strip matching original red triangle UV region
    d.polygon([(220, 512), (256, 456), (392, 456), (368, 512)], fill=(*EMERALD, 255))
    d.rectangle((25, 42, 385, 452), fill=(28, 30, 29, 255))
    mini = _fit_contain(logo, 92, 92)
    img.paste(mini, (198 - mini.width // 2, 275 - mini.height // 2), mini)
    f_lg = _font("impact.ttf", 38)
    f_sm = _font("impact.ttf", 22)
    _draw_centered_text(d, (198, 360), "KUZNECHIKI", f_lg, IVORY, 2, OBSIDIAN)
    _draw_centered_text(d, (198, 396), "ARENA", f_sm, BRONZE, 1, OBSIDIAN)
    _draw_centered_text(d, (198, 428), "ANCHORAGE KUZNECHIKI", _font("ARIALNB.TTF", 20), IVORY)
    return img


def _build_away_helmet_sticker(logo: Image.Image) -> Image.Image:
    """1024x512 transparent-background KUZNECHIKI helmet wordmark + crest decal."""
    w, h = 1024, 512
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    crest = _fit_contain(logo, 185, 195)
    # Sticker die-cut white outline + obsidian stroke + emerald fill
    f_word = _font("impact.ttf", 132)
    _draw_centered_text(d, (625, 256), "KUZNECHIKI", f_word, (238, 240, 238, 255), 18, (238, 240, 238, 255))
    _draw_centered_text(d, (625, 256), "KUZNECHIKI", f_word, DARK_EMERALD, 10, BRONZE)
    img.paste(crest, (86, 256 - crest.height // 2), crest)
    return img


def build_all_arena_assets() -> list[str]:
    os.makedirs(ARENA_OUT_DIR, exist_ok=True)
    logo = Image.open(os.path.join(ASSETS_DIR, "logo.png")).convert("RGBA")
    logo_3d_l = Image.open(os.path.join(ASSETS_DIR, "logo_3d_L.png")).convert("RGBA")

    written: list[str] = []

    def _save(filename: str, im: Image.Image) -> None:
        out_p = os.path.join(ARENA_OUT_DIR, filename)
        im.save(out_p, "PNG")
        written.append(out_p)

    _save("arena_banner_roof_color.png", _build_banner_roof(logo))
    _save("arena_banner_branding_color.png", _build_banner_branding(logo, logo_3d_l))

    tarp_c, tarp_k, tarp_n = _build_cloth_tarp(logo)
    _save("arena_cloth_tarp_color.png", tarp_c)
    _save("arena_cloth_tarp_coeff.png", tarp_k)
    _save("arena_cloth_tarp_normal.png", tarp_n)

    _save("arena_logos_conference_color.png", _build_logos_conference(logo, logo_3d_l))
    _save("arena_scoreboard_color.png", _build_scoreboard(logo))

    wall_c, wall_k, wall_n = _build_wall_branding()
    _save("arena_wall_branding_color.png", wall_c)
    _save("arena_wall_branding_coeff.png", wall_k)
    _save("arena_wall_branding_normal.png", wall_n)

    ent_logo, ent_glow = _build_entrance_pair(logo)
    _save("arena_entrance_logo_color.png", ent_logo)
    _save("arena_entrance_glow_color.png", ent_glow)
    _save("arena_metal_painted_color.png", _build_metal_painted(logo))

    jerseys_out = os.path.join(ASSETS_DIR, "jerseys")
    os.makedirs(jerseys_out, exist_ok=True)
    helm_p = os.path.join(jerseys_out, "away_helm_color.png")
    _build_away_helmet_sticker(logo).save(helm_p, "PNG")
    written.append(helm_p)

    return written


if __name__ == "__main__":
    paths = build_all_arena_assets()
    print(f"Generated {len(paths)} arena assets in {ARENA_OUT_DIR}:")
    for p in paths:
        im = Image.open(p)
        print(f"  {os.path.basename(p)}: {im.size} {im.mode}")
