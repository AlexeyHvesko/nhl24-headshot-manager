"""Jersey & kit UV exporter/importer + 2D silhouette preview + KitTab for Mod Manager."""

import json
import os
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

from frostbite_tex import (
    decode_texture_rgba,
    install_texture_slot,
    open_and_unpack,
    resolve_asset_textures,
    restore_texture_slot,
)
from headshot_manager import ROOT_DIR, TOOLS_DIR

BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "kits")
META_PATH = os.path.join(BACKUP_DIR, "modified_kits.json")
TEMPLATES_DIR = os.path.join(ROOT_DIR, "user", "kuznechiki_templates")

# Kit definitions: kit_key -> Frostbite bundle paths
KIT_BUNDLES: dict[str, dict] = {
    "home_jersey": {
        "label": "Home (Домашняя) — Свитер",
        "kit": "home",
        "part": "jersey",
        "asset": "content/character/skater/league/nhl/arizona/adidas/home/jersey_adidas_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "home_pant": {
        "label": "Home (Домашняя) — Трусы",
        "kit": "home",
        "part": "pant",
        "asset": "content/character/skater/league/nhl/arizona/adidas/home/pant_adidas_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": None,
        "u_toc": None,
    },
    "home_sock": {
        "label": "Home (Домашняя) — Гамаши",
        "kit": "home",
        "part": "sock",
        "asset": "content/character/skater/league/nhl/arizona/adidas/home/sock_adidas_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": None,
        "u_toc": None,
    },
    "home_helm": {
        "label": "Home (Домашняя) — Лого на шлем",
        "kit": "home",
        "part": "helmetlogo",
        "asset": "content/character/skater/league/nhl/arizona/adidas/home/helmetlogo_adidas_arizona_home_0_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": None,
        "u_toc": None,
    },
    "away_jersey": {
        "label": "Away (Выездная) — Свитер",
        "kit": "away",
        "part": "jersey",
        "asset": "content/character/skater/league/nhl/arizona/adidas/away/jersey_adidas_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "g_toc": "contentlaunchsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "u_toc": "contentlaunchsb.toc",
    },
    "nineties_home_jersey": {
        "label": "90s Home (Kachina) — Свитер",
        "kit": "home",
        "part": "jersey",
        "asset": "content/character/skater/league/nhl/arizona/nineties/home/jersey_nineties_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_away_jersey": {
        "label": "90s Away (Kachina) — Свитер",
        "kit": "away",
        "part": "jersey",
        "asset": "content/character/skater/league/nhl/arizona/nineties/away/jersey_nineties_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_home_pant": {
        "label": "90s Home (Kachina) — Трусы",
        "kit": "home",
        "part": "pant",
        "asset": "content/character/skater/league/nhl/arizona/nineties/home/pant_nineties_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_away_pant": {
        "label": "90s Away (Kachina) — Трусы",
        "kit": "away",
        "part": "pant",
        "asset": "content/character/skater/league/nhl/arizona/nineties/away/pant_nineties_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_home_sock": {
        "label": "90s Home (Kachina) — Гамаши",
        "kit": "home",
        "part": "sock",
        "asset": "content/character/skater/league/nhl/arizona/nineties/home/sock_nineties_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_away_sock": {
        "label": "90s Away (Kachina) — Гамаши",
        "kit": "away",
        "part": "sock",
        "asset": "content/character/skater/league/nhl/arizona/nineties/away/sock_nineties_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_home_font": {
        "label": "90s Home (Kachina) — Шрифт/Номера",
        "kit": "home",
        "part": "font",
        "asset": "content/character/skater/league/nhl/arizona/nineties/home/font_nineties_arizona_home_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "nineties_away_font": {
        "label": "90s Away (Kachina) — Шрифт/Номера",
        "kit": "away",
        "part": "font",
        "asset": "content/character/skater/league/nhl/arizona/nineties/away/font_nineties_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
        "g_toc": "contentsb.toc",
        "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
        "u_toc": "contentsb.toc",
    },
    "away_pant": {
        "label": "Away (Выездная) — Трусы",
        "kit": "away",
        "part": "pant",
        "asset": "content/character/skater/league/nhl/arizona/adidas/away/pant_adidas_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "g_toc": "contentlaunchsb.toc",
        "u_cas": None,
        "u_toc": None,
    },
    "away_sock": {
        "label": "Away (Выездная) — Гамаши",
        "kit": "away",
        "part": "sock",
        "asset": "content/character/skater/league/nhl/arizona/adidas/away/sock_adidas_arizona_away_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "g_toc": "contentlaunchsb.toc",
        "u_cas": None,
        "u_toc": None,
    },
    "away_helm": {
        "label": "Away (Выездная) — Лого на шлем",
        "kit": "away",
        "part": "helmetlogo",
        "asset": "content/character/skater/league/nhl/arizona/adidas/away/helmetlogo_adidas_arizona_away_0_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "g_toc": "contentlaunchsb.toc",
        "u_cas": None,
        "u_toc": None,
    },
}

for _side in ("home", "away"):
    for _part in ("jersey", "pant", "sock"):
        KIT_BUNDLES[f"rbk_{_side}_{_part}"] = {
            "label": f"2014-15 {_side} — {_part}",
            "kit": _side,
            "part": _part,
            "asset": f"content/character/skater/league/nhl/arizona/rbk/{_side}/{_part}_rbk_arizona_{_side}_color",
            "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_05.cas"),
            "g_toc": "contentsb.toc",
            "u_cas": os.path.join("superbundlelayout", "nhl_installpackage_05", "cas_02.cas"),
            "u_toc": "contentsb.toc",
        }


# Arena textures belonging exclusively to Arizona Coyotes (tid=22 / arenaid=22)
ARIZONA_ARENA_DEFS: list[dict] = [
    {
        "key": "banner_roof",
        "label": "Баннеры под крышей (1024×512)",
        "asset": "content/worlds/textures/banner/banner_arizona_roof_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color",),
    },
    {
        "key": "banner_branding",
        "label": "Флаги и слоган арены (256×256)",
        "asset": "content/worlds/textures/banner/banner_coyotes_branding_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color",),
    },
    {
        "key": "cloth_tarp",
        "label": "Занавес / тент туннеля (512×512)",
        "asset": "content/worlds/textures/cloth/cloth_tarp_arizona_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color", "coeff", "normal"),
    },
    {
        "key": "logos_conference",
        "label": "Пресс-волл / стена логотипов (1024×1024)",
        "asset": "content/worlds/textures/logos/logos_conference_arizona_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color",),
    },
    {
        "key": "scoreboard",
        "label": "Табло и медиакуб ARIZONA ARENA (1024×1024)",
        "asset": "content/worlds/textures/scoreboard/scoreboard_scoredatascreen_arizona_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color",),
    },
    {
        "key": "wall_branding",
        "label": "Надпись на стене ARIZONA ARENA (512×128)",
        "asset": "content/worlds/textures/wall/wall_branding_arizona_black_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color", "coeff", "normal"),
    },
    {
        "key": "entrance_logo",
        "label": "Логотип выхода игроков (1024×1024)",
        "asset": "content/worlds/entrance/arizona/textures/entrance_arizona_logo_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "g_toc": "contentlaunchsb.toc",
        "group_idx": 0,
        "roles": ("color",),
    },
    {
        "key": "entrance_glow",
        "label": "Светящийся силуэт выхода (1024×1024)",
        "asset": "content/worlds/entrance/arizona/textures/entrance_arizona_logo_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_02", "cas_03.cas"),
        "g_toc": "contentlaunchsb.toc",
        "group_idx": 1,
        "roles": ("color",),
    },
    {
        "key": "metal_painted",
        "label": "Металл и надписи KUZNECHIKI ARENA (512×512)",
        "asset": "content/worlds/textures/metal/metal_painted_arizona_color",
        "g_cas": os.path.join("superbundlelayout", "nhl_installpackage_04", "cas_01.cas"),
        "g_toc": "worldssb.toc",
        "group_idx": 0,
        "roles": ("color",),
    },
]

# Calibrated UV regions on 2048x2048 Adidas NHL jersey texture
_JERSEY_UV_ZONES = [
    ("ГРУДЬ + ЛОГО", (750, 1230, 1298, 1715), (0, 220, 130, 210)),
    ("ПОДОЛ ПЕРЕДА", (540, 1720, 1508, 1855), (0, 180, 255, 200)),
    ("ВОРОТНИК", (880, 880, 1168, 1205), (255, 200, 40, 210)),
    ("ЛЕВ. ПЛЕЧО", (645, 920, 860, 1135), (170, 120, 255, 200)),
    ("ПРАВ. ПЛЕЧО", (1188, 920, 1403, 1135), (170, 120, 255, 200)),
    ("СПИНА (ВВЕРХ НОГАМИ)", (560, 230, 1488, 825), (255, 110, 90, 190)),
    ("ПОДОЛ СПИНЫ (ВВЕРХ НОГАМИ)", (160, 105, 1888, 225), (255, 80, 80, 210)),
    ("ЛЕВЫЙ РУКАВ", (165, 580, 620, 1390), (60, 200, 255, 190)),
    ("ПРАВЫЙ РУКАВ", (1428, 580, 1883, 1390), (60, 200, 255, 190)),
]


def _load_font(size: int) -> ImageFont.ImageFont:
    for path in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_jersey_uv_guide(base_uv: Image.Image) -> Image.Image:
    """Overlay clean zone rectangles and Russian labels over 2048x2048 jersey UV."""
    im = base_uv.convert("RGBA").resize((2048, 2048), Image.Resampling.BILINEAR)
    overlay = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    fnt = _load_font(32)
    for title, box, col in _JERSEY_UV_ZONES:
        x0, y0, x1, y1 = box
        fill_c = (col[0], col[1], col[2], 32)
        draw.rectangle([x0, y0, x1, y1], fill=fill_c, outline=col, width=5)
        tx, ty = x0 + 10, y0 + 8
        draw.rectangle([tx - 4, ty - 2, tx + len(title) * 18 + 8, ty + 40], fill=(10, 14, 20, 205))
        draw.text((tx, ty), title, fill=(col[0], col[1], col[2], 255), font=fnt)
    return Image.alpha_composite(im, overlay).convert("RGB")


def render_jersey_2d_preview(uv_img: Image.Image, out_w: int = 520, out_h: int = 270) -> Image.Image:
    """Assemble Front & Back 2D hockey jersey silhouettes directly from a 2048x2048 UV sheet."""
    uv = uv_img.convert("RGB").resize((1024, 1024), Image.Resampling.BILINEAR)
    canvas = Image.new("RGBA", (out_w, out_h), (24, 31, 46, 255))

    def _build_side(is_back: bool) -> Image.Image:
        sw, sh = 240, 250
        mask = Image.new("L", (sw, sh), 0)
        md = ImageDraw.Draw(mask)
        poly = [
            (86, 18), (154, 18),
            (194, 36), (232, 134),
            (204, 148), (182, 86),
            (184, 232), (56, 232),
            (58, 86), (36, 148),
            (8, 134), (46, 36),
        ]
        md.polygon(poly, fill=255)

        tex = Image.new("RGBA", (sw, sh), (20, 20, 20, 255))
        # Draw sleeves BEFORE torso so shoulder seam stays clean
        l_slv = uv.crop((100, 340, 310, 645)).rotate(30, expand=True, resample=Image.Resampling.BILINEAR).resize((68, 128), Image.Resampling.BILINEAR)
        r_slv = uv.crop((714, 340, 924, 645)).rotate(-30, expand=True, resample=Image.Resampling.BILINEAR).resize((68, 128), Image.Resampling.BILINEAR)
        tex.paste(l_slv, (4, 26))
        tex.paste(r_slv, (168, 26))

        if not is_back:
            torso = uv.crop((290, 595, 734, 935)).resize((128, 178), Image.Resampling.BILINEAR)
            tex.paste(torso, (56, 54))
            yoke = uv.crop((315, 440, 709, 595)).resize((132, 46), Image.Resampling.BILINEAR)
            tex.paste(yoke, (54, 16))
            collar = uv.crop((442, 450, 582, 588)).resize((56, 48), Image.Resampling.BILINEAR)
            tex.paste(collar, (92, 14))
        else:
            back = uv.crop((275, 55, 749, 425)).rotate(180).resize((128, 190), Image.Resampling.BILINEAR)
            tex.paste(back, (56, 42))
            yoke_b = uv.crop((315, 435, 709, 540)).rotate(180).resize((132, 34), Image.Resampling.BILINEAR)
            tex.paste(yoke_b, (54, 16))
            # Top collar trim cleanly centered at back neck
            neck_b = uv.crop((460, 425, 564, 462)).rotate(180).resize((54, 18), Image.Resampling.BILINEAR)
            tex.paste(neck_b, (93, 16))

        layer = Image.composite(tex, Image.new("RGBA", (sw, sh), (0, 0, 0, 0)), mask)
        edge = ImageDraw.Draw(layer)
        edge.line(poly + [poly[0]], fill=(200, 212, 230, 170), width=2)
        return layer

    canvas.alpha_composite(_build_side(False), (10, 12))
    canvas.alpha_composite(_build_side(True), (270, 12))

    fnt = _load_font(12)
    dr = ImageDraw.Draw(canvas)
    dr.text((98, 2), "СПЕРЕДИ", fill=(163, 190, 140, 255), font=fnt)
    dr.text((366, 2), "СЗАДИ", fill=(163, 190, 140, 255), font=fnt)
    return canvas.convert("RGB")


def auto_clean_jersey_relief(orig_map: Image.Image, target_role: str = "normal") -> Image.Image:
    """Clone clean chest/yoke knit fabric over Arizona Coyotes chest & shoulder crest relief."""
    w, h = orig_map.size
    arr = np.array(orig_map.convert("RGB"), dtype=np.uint8)
    out = arr.copy()

    def _tile_region(src_box: tuple[float, float, float, float], dst_box: tuple[float, float, float, float], feather: int = 24):
        sx0, sy0, sx1, sy1 = [int(w * v) for v in src_box]
        dx0, dy0, dx1, dy1 = [int(w * v) for v in dst_box]
        patch = arr[sy0:sy1, sx0:sx1]
        ph, pw, _ = patch.shape
        rh, rw = dy1 - dy0, dx1 - dx0
        tiled = np.tile(patch, ((rh // ph) + 1, (rw // pw) + 1, 1))[:rh, :rw]
        mask = Image.new("L", (rw, rh), 255)
        draw = ImageDraw.Draw(mask)
        draw.rectangle([0, 0, rw - 1, rh - 1], outline=0, width=max(2, feather // 2))
        mask = mask.filter(ImageFilter.GaussianBlur(feather / 2.0))
        a = (np.array(mask, dtype=np.float32) / 255.0)[:, :, None]
        out[dy0:dy1, dx0:dx1] = np.clip(out[dy0:dy1, dx0:dx1] * (1.0 - a) + tiled * a, 0, 255).astype(np.uint8)

    # 1. Chest logo + lower hem Kachina desert pattern: sample flat jersey knit fabric from mid-back
    _tile_region((0.44, 0.25, 0.56, 0.36), (0.340, 0.540, 0.660, 0.940), feather=24)
    _tile_region((0.44, 0.25, 0.56, 0.36), (0.200, 0.760, 0.800, 0.950), feather=20)
    # 2. Shoulder circular/flag patches: sample clean flat yoke directly above each patch
    _tile_region((0.355, 0.420, 0.405, 0.440), (0.265, 0.445, 0.410, 0.550), feather=14)
    _tile_region((0.595, 0.420, 0.645, 0.440), (0.590, 0.445, 0.735, 0.550), feather=14)

    return Image.fromarray(out, "RGB")


def scan_all_kit_slots(root_dir: str = ROOT_DIR) -> dict[str, dict]:
    """Resolve all Home & Away jersey/pant/sock/helmetlogo texture slots dynamically."""
    slots: dict[str, dict] = {}
    role_names = {"color": "Цвет (Color)", "coeff": "Блеск/Ткань (Coeff)", "normal": "Рельеф (Normal)"}
    for bkey, bdef in KIT_BUNDLES.items():
        found = resolve_asset_textures(
            bdef["asset"],
            bdef["g_cas"],
            bdef["g_toc"],
            bdef["u_cas"],
            bdef["u_toc"],
            root_dir=root_dir,
        )
        # Order cleanly: color first, then normal, then coeff
        order = {"color": 0, "normal": 1, "coeff": 2}
        found.sort(key=lambda r: order.get(r["role"], 9))
        for sl in found:
            skey = f"{bkey}_{sl['role']}"
            sl["key"] = skey
            sl["kit"] = bdef["kit"]
            sl["part"] = bdef["part"]
            sl["display_label"] = f"{bdef['label']} [{role_names.get(sl['role'], sl['role'])}]"
            slots[skey] = sl
    return slots


def export_all_kuznechiki_templates(out_dir: str = TEMPLATES_DIR, root_dir: str = ROOT_DIR) -> list[str]:
    """Export clean Home/Away UVs, UV_GUIDE, arena branding PNGs, and t22 refs for Photoshop editing."""
    j_dir = os.path.join(out_dir, "jerseys")
    a_dir = os.path.join(out_dir, "arena")
    l_dir = os.path.join(out_dir, "logos_reference")
    for d in (j_dir, a_dir, l_dir):
        os.makedirs(d, exist_ok=True)

    exported: list[str] = []

    # 1. Kits (Home & Away)
    kit_slots = scan_all_kit_slots(root_dir=root_dir)
    for skey, sl in kit_slots.items():
        raw = open_and_unpack(sl)
        im = decode_texture_rgba(raw, sl["w"], sl["h"], sl["fmt"])
        out_p = os.path.join(j_dir, f"{skey}.png")
        im.save(out_p, "PNG")
        exported.append(out_p)
        if sl["part"] == "jersey" and sl["role"] == "color":
            guide = make_jersey_uv_guide(im)
            gp = os.path.join(j_dir, f"{skey}_UV_GUIDE.png")
            guide.save(gp, "PNG")
            exported.append(gp)

    # 2. Arizona Arena textures
    for adef in ARIZONA_ARENA_DEFS:
        res = resolve_asset_textures(
            adef["asset"], adef["g_cas"], adef["g_toc"],
            root_dir=root_dir, group_idx=adef.get("group_idx", 0),
        )
        for sl in res:
            if sl["role"] not in adef["roles"]:
                continue
            raw = open_and_unpack(sl)
            im = decode_texture_rgba(raw, sl["w"], sl["h"], sl["fmt"])
            out_p = os.path.join(a_dir, f"arena_{adef['key']}_{sl['role']}.png")
            im.save(out_p, "PNG")
            exported.append(out_p)

    # 3. Logo size references from Arizona t22 UI
    from logos_manager import candidate_game_files, decode_bc3_linear
    from headshot_manager import oodle_decompress
    import pyswizzle, struct
    cas02_cands = candidate_game_files("superbundlelayout", "nhl_installpackage_02", "cas_01.cas")
    cas02 = cas02_cands[-1]
    buf02 = open(cas02, "rb").read()
    for tag, suffix, dim in [
        ("ref_t22_left_512", "ui/textures/common/teamlogos/largestylized/left/t22\x00", 512),
        ("ref_t22_right_512", "ui/textures/common/teamlogos/largestylized/right/t22\x00", 512),
        ("ref_t22_large_512", "ui/textures/common/teamlogos/large/t22\x00", 512),
    ]:
        pos = buf02.find(suffix.encode())
        if pos != -1:
            win = buf02[pos:pos + 1024]
            idx = 0
            hdr_ok = False
            while True:
                k = win.find(b"\x8c\x06", idx)
                if k == -1:
                    break
                idx = k + 2
                if k >= 8:
                    u, _fl, co, c16 = struct.unpack(">IBBH", win[k - 8:k])
                    c = ((co & 0x0F) << 16) | c16
                    if (co & 0xF0) == 0x70 and c > 4:
                        if u == 132:
                            hdr_ok = True
                        elif hdr_ok and u == dim * dim:
                            raw = oodle_decompress(buf02[pos + k:pos + k + c], u)
                            lin = pyswizzle.ps4_deswizzle(raw, (dim, dim), (4, 4), 16)
                            im = decode_bc3_linear(lin, dim, dim)
                            rp = os.path.join(l_dir, f"{tag}.png")
                            im.save(rp, "PNG")
                            exported.append(rp)
                            break

    return exported


def load_modified_kits() -> dict:
    if os.path.exists(META_PATH):
        try:
            with open(META_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_modified_kits(meta: dict) -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


class KitTab(tk.Frame):
    """GUI tab for exporting, previewing (UV + 2D Jersey Silhouette), and installing Home/Away kits."""

    def __init__(self, parent):
        super().__init__(parent, bg="#111622")
        self.slots: dict[str, dict] = {}
        self.keys_ordered: list[str] = []
        self.selected_key: str | None = None
        self.modified_meta: dict = load_modified_kits()

        self.cur_uv_img: Image.Image | None = None
        self.new_uv_img: Image.Image | None = None
        self._photo_refs: dict[str, ImageTk.PhotoImage] = {}

        self._build_ui()
        threading.Thread(target=self._init_scan, daemon=True).start()

    def _build_ui(self):
        left = tk.Frame(self, bg="#171E2E", width=360, padx=12, pady=12)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        left.pack_propagate(False)

        tk.Label(left, text="Элементы формы (Home / Away):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(
            left,
            text="Донор клуба: Arizona (tid=22 → Anchorage Kuznechiki). Выгрузите UV-шаблоны, нарисуйте в Фотошопе и загрузите обратно.",
            bg="#171E2E",
            fg="#8FA1BD",
            font=("Segoe UI", 8),
            wraplength=335,
            justify="left",
        ).pack(anchor="w", pady=(2, 8))

        tk.Button(
            left,
            text="Выгрузить все шаблоны (UV + Арена)",
            command=self._export_all,
            bg="#2E6F40",
            fg="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            padx=8,
            pady=6,
        ).pack(fill=tk.X, pady=(0, 8))

        lb_frame = tk.Frame(left, bg="#0F1420")
        lb_frame.pack(fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(lb_frame)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = tk.Listbox(
            lb_frame,
            bg="#0F1420",
            fg="#E6EDF7",
            selectbackground="#2E6F40",
            font=("Consolas", 9),
            borderwidth=0,
            highlightthickness=0,
            yscrollcommand=sb.set,
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        right = tk.Frame(self, bg="#171E2E", padx=18, pady=14)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lbl_title = tk.Label(right, text="Выберите часть формы слева", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 14, "bold"))
        self.lbl_title.pack(anchor="w")
        self.lbl_info = tk.Label(right, text="Загрузка слотов Home (pkg05) и Away (pkg02)...", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9))
        self.lbl_info.pack(anchor="w", pady=(2, 10))

        # Top row: Current UV <-> New UV
        uv_row = tk.Frame(right, bg="#171E2E")
        uv_row.pack(anchor="w", pady=(0, 10))

        f1 = tk.Frame(uv_row, bg="#171E2E")
        f1.pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(f1, text="Текущая UV в игре", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.cur_uv_canvas = tk.Canvas(f1, width=250, height=250, bg="#101521", highlightthickness=1, highlightbackground="#33415C")
        self.cur_uv_canvas.pack()

        f2 = tk.Frame(uv_row, bg="#171E2E")
        f2.pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(f2, text="Новая UV (загруженная / правка)", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.new_uv_canvas = tk.Canvas(f2, width=250, height=250, bg="#101521", highlightthickness=1, highlightbackground="#33415C")
        self.new_uv_canvas.pack()

        f3 = tk.Frame(uv_row, bg="#171E2E")
        f3.pack(side=tk.LEFT)
        tk.Label(f3, text="Силуэт свитера (Спереди / Сзади)", bg="#171E2E", fg="#A3BE8C", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.silhouette_canvas = tk.Canvas(f3, width=480, height=250, bg="#181F2E", highlightthickness=1, highlightbackground="#33415C")
        self.silhouette_canvas.pack()

        btns = tk.Frame(right, bg="#171E2E")
        btns.pack(anchor="w", pady=(8, 8))
        tk.Button(btns, text="Экспорт выбранной PNG", command=self._export_one, bg="#33415C", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=8).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btns, text="1. Загрузить PNG", command=self._pick_img, bg="#2563EB", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=8).pack(side=tk.LEFT, padx=(0, 8))
        self.btn_clean = tk.Button(btns, text="Авто-очистка койота (Normal/Coeff)", command=self._auto_clean, bg="#7C3AED", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=8, state=tk.DISABLED)
        self.btn_clean.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_install = tk.Button(btns, text="2. Установить в игру", command=self._install, bg="#16A34A", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=8, state=tk.DISABLED)
        self.btn_install.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_restore = tk.Button(btns, text="Восстановить", command=self._restore_one, bg="#B91C1C", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=8, state=tk.DISABLED)
        self.btn_restore.pack(side=tk.LEFT)

        self.lbl_status = tk.Label(right, text="Инициализация...", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9))
        self.lbl_status.pack(anchor="w", pady=(6, 0))

    def _init_scan(self):
        try:
            self.slots = scan_all_kit_slots()
            self.after(0, self._populate_list)
        except Exception as e:
            self.after(0, lambda: self.lbl_status.config(text=f"Ошибка скана: {e}"))

    def _populate_list(self):
        self.listbox.delete(0, tk.END)
        self.keys_ordered = list(self.slots.keys())
        for k in self.keys_ordered:
            tag = "[ИЗМ] " if k in self.modified_meta else ""
            self.listbox.insert(tk.END, f"{tag}{self.slots[k]['display_label']}")
        self.lbl_status.config(text=f"Готово. Найдено {len(self.keys_ordered)} текстур формы (Home + Away).")

    def _draw_on_canvas(self, canvas: tk.Canvas, tag: str, im: Image.Image, cw: int, ch: int):
        canvas.delete("all")
        scale = min(cw / max(1, im.width), ch / max(1, im.height))
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        disp = im.convert("RGBA").resize((nw, nh), Image.Resampling.BILINEAR)
        tk_im = ImageTk.PhotoImage(disp)
        self._photo_refs[tag] = tk_im
        canvas.create_image(cw // 2, ch // 2, image=tk_im, anchor="center")

    def _refresh_previews(self):
        if self.cur_uv_img is not None:
            self._draw_on_canvas(self.cur_uv_canvas, "cur", self.cur_uv_img, 250, 250)
        preview_src = self.new_uv_img if self.new_uv_img is not None else self.cur_uv_img
        if self.new_uv_img is not None:
            self._draw_on_canvas(self.new_uv_canvas, "new", self.new_uv_img, 250, 250)
        else:
            self.new_uv_canvas.delete("all")
            self.new_uv_canvas.create_text(125, 125, text="Загрузите PNG\nили нажмите\nАвто-очистку", fill="#64748B", font=("Segoe UI", 9), justify="center")

        sl = self.slots.get(self.selected_key or "")
        if preview_src is not None and sl and sl["part"] == "jersey":
            sil = render_jersey_2d_preview(preview_src, 480, 250)
            self._draw_on_canvas(self.silhouette_canvas, "sil", sil, 480, 250)
        else:
            self.silhouette_canvas.delete("all")
            self.silhouette_canvas.create_text(240, 125, text="2D-силуэт доступен для свитеров (2048×2048)", fill="#64748B", font=("Segoe UI", 9))

    def _on_select(self, _evt=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        key = self.keys_ordered[sel[0]]
        self.selected_key = key
        sl = self.slots[key]
        self.new_uv_img = None
        self.lbl_title.config(text=sl["display_label"])
        self.lbl_info.config(
            text=f"{sl['w']}×{sl['h']} | fmt=0x{sl['fmt']:02x} | CAS={os.path.basename(sl['cas_path'])} | лимит={sl['orig_full_sz']:,} Б (авто-append при росте)"
        )
        try:
            raw = open_and_unpack(sl)
            self.cur_uv_img = decode_texture_rgba(raw, sl["w"], sl["h"], sl["fmt"])
        except Exception as e:
            self.cur_uv_img = None
            self.lbl_status.config(text=f"Ошибка декода: {e}")

        is_relief = sl["part"] == "jersey" and sl["role"] in ("normal", "coeff")
        self.btn_clean.config(state=tk.NORMAL if (is_relief and self.cur_uv_img is not None) else tk.DISABLED)
        self.btn_install.config(state=tk.DISABLED)
        self.btn_restore.config(state=tk.NORMAL if key in self.modified_meta else tk.DISABLED)
        self._refresh_previews()

    def _auto_clean(self):
        if self.cur_uv_img is None or not self.selected_key:
            return
        sl = self.slots[self.selected_key]
        self.new_uv_img = auto_clean_jersey_relief(self.cur_uv_img, sl["role"])
        self.btn_install.config(state=tk.NORMAL)
        self._refresh_previews()
        self.lbl_status.config(text="Силуэт койота в зоне груди и плеч заменён чистой фактурой ткани. Можно устанавливать!")

    def _pick_img(self):
        if not self.selected_key:
            return
        p = filedialog.askopenfilename(title="Выберите PNG развёртки", filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp")])
        if not p:
            return
        try:
            sl = self.slots[self.selected_key]
            im = Image.open(p).convert("RGBA").resize((sl["w"], sl["h"]), Image.Resampling.LANCZOS)
            self.new_uv_img = im
            self.btn_install.config(state=tk.NORMAL)
            self._refresh_previews()
            self.lbl_status.config(text=f"Загружен {os.path.basename(p)} ({im.size[0]}×{im.size[1]}). Проверьте силуэт и нажмите Установить.")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def _export_one(self):
        if self.cur_uv_img is None or not self.selected_key:
            return
        p = filedialog.asksaveasfilename(
            title="Сохранить текстуру как PNG",
            initialfile=f"{self.selected_key}.png",
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
        )
        if not p:
            return
        self.cur_uv_img.save(p, "PNG")
        self.lbl_status.config(text=f"Сохранено: {p}")

    def _export_all(self):
        self.lbl_status.config(text="Выгружаю шаблоны Home/Away и арены в user/kuznechiki_templates/...")

        def _work():
            try:
                files = export_all_kuznechiki_templates(TEMPLATES_DIR)
                self.after(0, lambda: self._on_export_done(len(files)))
            except Exception as exc:
                self.after(0, lambda e=exc: messagebox.showerror("Ошибка экспорта", str(e)))

        threading.Thread(target=_work, daemon=True).start()

    def _on_export_done(self, count: int):
        self.lbl_status.config(text=f"Выгружено {count} PNG-файлов в {TEMPLATES_DIR}")
        messagebox.showinfo("Готово", f"Выгружено {count} файлов (формы Home/Away, гайды UV, арена, референсы логотипов) в:\n{TEMPLATES_DIR}")

    def _install(self):
        if not self.selected_key or self.new_uv_img is None:
            return
        key = self.selected_key
        sl = self.slots[key]
        img = self.new_uv_img
        self.lbl_status.config(text="Кодирование (BCn + PS4-swizzle + Kraken) и запись в архив...")

        def _work():
            try:
                new_off, new_sz = install_texture_slot(sl, img, BACKUP_DIR)
                self.modified_meta[key] = {"new_off": new_off, "new_sz": new_sz}
                save_modified_kits(self.modified_meta)
                self.after(0, lambda: self._after_install(key, new_off, new_sz))
            except Exception as exc:
                self.after(0, lambda e=exc: messagebox.showerror("Ошибка установки", str(e)))

        threading.Thread(target=_work, daemon=True).start()

    def _after_install(self, key: str, new_off: int, new_sz: int):
        self.cur_uv_img = decode_texture_rgba(open_and_unpack(self.slots[key]), self.slots[key]["w"], self.slots[key]["h"], self.slots[key]["fmt"]) if new_off == self.slots[key]["orig_full_off"] else self.new_uv_img
        self.new_uv_img = None
        self.btn_install.config(state=tk.DISABLED)
        self.btn_restore.config(state=tk.NORMAL)
        sel = self.listbox.curselection()
        self._populate_list()
        if sel:
            self.listbox.selection_set(sel[0])
        self._refresh_previews()
        self.lbl_status.config(text=f"Установлено! ({new_sz:,} Б @ 0x{new_off:x})")
        messagebox.showinfo("Готово", f"Текстура {self.slots[key]['display_label']} установлена в игру ({new_sz:,} байт)!")

    def _restore_one(self):
        if not self.selected_key:
            return
        key = self.selected_key
        if restore_texture_slot(self.slots[key], BACKUP_DIR):
            self.modified_meta.pop(key, None)
            save_modified_kits(self.modified_meta)
            sel = self.listbox.curselection()
            self._populate_list()
            if sel:
                self.listbox.selection_set(sel[0])
                self._on_select()
            self.lbl_status.config(text="Оригинал восстановлен из бэкапа.")
        else:
            messagebox.showwarning("Бэкап не найден", "Этот слот ещё не изменялся или бэкап отсутствует.")
