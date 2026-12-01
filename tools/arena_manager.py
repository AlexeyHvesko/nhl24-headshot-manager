import json
import os
import re
import struct
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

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
from logos_manager import candidate_game_files

CACHE_PATH = os.path.join(TOOLS_DIR, "arena_dashers_cache.json")
BACKUP_DIR = os.path.join(ROOT_DIR, "user", "mods_backup", "arena_dashers")
META_PATH = os.path.join(BACKUP_DIR, "modified_dashers.json")


def scan_dashers(force_refresh: bool = False) -> dict[str, dict]:
    """Scan nhl_installpackage_02/cas_03.cas for 2560x256 BC3 dasher board logos."""
    if not force_refresh and os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if len(data) >= 10:
                return data
        except Exception:
            pass

    cas03_cands = candidate_game_files("superbundlelayout", "nhl_installpackage_02", "cas_03.cas")
    cas03 = next((p for p in cas03_cands if b"dashers/graphics/logos/" in open(p, "rb").read()), cas03_cands[-1])
    with open(cas03, "rb") as f:
        buf = f.read()

    pat = re.compile(rb"content/worlds/dashers/graphics/logos/([a-z0-9_]+)\x00")
    dashers: dict[str, dict] = {}
    for m in pat.finditer(buf):
        name = m.group(1).decode("ascii", "ignore")
        if name.endswith("_brt") or name.endswith("_blueprint") or name in dashers:
            continue
        en = m.end()
        win = buf[en:en + 1024]
        idx = 0
        hdr_ok = False
        first_pix_off = -1
        while True:
            k = win.find(b"\x8c\x06", idx)
            if k == -1:
                break
            idx = k + 2
            if k >= 8:
                u, fl, co, c16 = struct.unpack(">IBBH", win[k - 8:k])
                c = ((co & 0xF) << 16) | c16
                if (co & 0xF0) == 0x70 and c > 10:
                    if u == 132:
                        try:
                            h132 = oodle_decompress(buf[en + k:en + k + c], 132)
                            w, h = struct.unpack("<HH", h132[22:26])
                            if (w, h) == (2560, 256) and h132[12] == 0x3C:
                                hdr_ok = True
                        except Exception:
                            pass
                    elif hdr_ok and u == 262144:
                        first_pix_off = en + k - 8
                        break
        if not hdr_ok or first_pix_off == -1:
            continue

        # Walk the 3 blocks (262144 + 262144 + 131072 = 655360)
        p = first_pix_off
        blk_sizes = []
        total_unc = 0
        for _ in range(4):
            u, fl, co, c16 = struct.unpack(">IBBH", buf[p:p + 8])
            c = ((co & 0xF) << 16) | c16
            if (co & 0xF0) != 0x70 or u not in (262144, 131072):
                break
            blk_sizes.append(8 + c)
            total_unc += u
            p += 8 + c
            if total_unc >= 655360:
                break

        if total_unc == 655360 and len(blk_sizes) == 3:
            dashers[name] = {
                "name": name,
                "cas": cas03,
                "offset": first_pix_off,
                "size": sum(blk_sizes),
                "blk_sizes": blk_sizes,
            }

    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(dashers, f, indent=2, ensure_ascii=False)
    return dashers


def decode_dasher_image(info: dict) -> Image.Image:
    with open(info["cas"], "rb") as f:
        f.seek(info["offset"])
        cdata = f.read(info["size"])
    raw = bytearray()
    p = 0
    while p < len(cdata) and len(raw) < 655360:
        u, fl, co, c16 = struct.unpack(">IBBH", cdata[p:p + 8])
        c = ((co & 0xF) << 16) | c16
        raw.extend(oodle_decompress(cdata[p + 8:p + 8 + c], u))
        p += 8 + c
    lin = pyswizzle.ps4_deswizzle(bytes(raw[:655360]), (2560, 256), (4, 4), 16)
    return decode_bc3_linear(lin, 2560, 256)


def _update_contentlaunchsb_toc(off: int, orig_sz: int, new_sz: int):
    toc_cands = candidate_game_files("contentlaunchsb.toc")
    needle_off = struct.pack(">I", off)
    toc_path = next((p for p in toc_cands if needle_off in open(p, "rb").read()), toc_cands[-1])
    bak_toc = os.path.join(BACKUP_DIR, "contentlaunchsb.toc.orig")
    if not os.path.exists(bak_toc):
        with open(toc_path, "rb") as src, open(bak_toc, "wb") as dst:
            dst.write(src.read())

    with open(toc_path, "rb") as f:
        toc = bytearray(f.read())

    h = struct.unpack(">16I", toc[0x22C:0x22C + 64])
    tbl = 0x22C + h[6]
    for i in range(h[5]):
        pos = tbl + i * 12
        fl, cas_idx, c_off, c_sz = struct.unpack_from(">HHII", toc, pos)
        if cas_idx == 0x0203 and c_off == off:
            struct.pack_into(">I", toc, pos + 8, new_sz)

    off_bytes = struct.pack(">I", off)
    p = 0x22C + h[8]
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


def install_dasher(info: dict, img_2560x256: Image.Image) -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    name = info["name"]
    bak = os.path.join(BACKUP_DIR, f"{name}_orig.bin")
    with open(info["cas"], "rb") as f:
        f.seek(info["offset"])
        orig_bytes = f.read(info["size"])
    if not os.path.exists(bak):
        open(bak, "wb").write(orig_bytes)

    import numpy as np
    arr0 = np.array(img_2560x256.convert("RGBA"))
    arr0[arr0[:, :, 3] < 24, 3] = 0
    clean = Image.fromarray(arr0, "RGBA")
    bin_a = np.where(arr0[:, :, 3] >= 128, 255, 0).astype(np.uint8)
    attempts = [img_2560x256.convert("RGBA")]
    for n_colors in (64, 32, 16, 8, 4):
        q_rgb = clean.convert("RGB").quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
        a_ch = arr0[:, :, 3] if n_colors >= 16 else bin_a
        attempts.append(Image.fromarray(np.dstack([np.array(q_rgb), a_ch]), "RGBA"))
    for div in (2, 4):
        sw, sh = 2560 // div, 256 // div
        small = clean.resize((sw, sh), Image.Resampling.BILINEAR)
        s_bin_a = np.where(np.array(small)[:, :, 3] >= 128, 255, 0).astype(np.uint8)
        for n_colors in (16, 4):
            q_rgb = small.convert("RGB").quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
            attempts.append(Image.fromarray(np.dstack([np.array(q_rgb), s_bin_a]), "RGBA").resize((2560, 256), Image.Resampling.NEAREST))

    packed = None
    best_len = None
    for cand in attempts:
        bc3 = encode_image_to_bc3(cand)
        swz = bytes(pyswizzle.ps4_swizzle(bc3, (2560, 256), (4, 4), 16))
        assert len(swz) == 655360
        parts = [swz[0:262144], swz[262144:524288], swz[524288:655360]]
        cur_packed = bytearray()
        for part in parts:
            best = None
            for lvl in (7, 8, 9):
                comp = oodle_compress_kraken(part, lvl)
                if best is None or len(comp) < len(best):
                    best = comp
            codec_byte = 0x70 | ((len(best) >> 16) & 0x0F)
            c16 = len(best) & 0xFFFF
            cur_packed.extend(struct.pack(">IBBH", len(part), 0x11, codec_byte, c16))
            cur_packed.extend(best)
        if best_len is None or len(cur_packed) < best_len:
            best_len = len(cur_packed)
        if len(cur_packed) <= info["size"]:
            packed = cur_packed
            break

    if packed is None:
        raise RuntimeError(
            f"Сжатый баннер {best_len} байт превышает лимит слота {info['size']} байт.\n"
            f"Уменьшите мелкий шум/детали или сделайте фон однотонным."
        )

    with open(info["cas"], "r+b") as f:
        f.seek(info["offset"])
        f.write(bytes(packed).ljust(info["size"], b"\x00"))
        f.flush()

    _update_contentlaunchsb_toc(info["offset"], info["size"], len(packed))


def restore_dasher(info: dict) -> None:
    bak = os.path.join(BACKUP_DIR, f"{info['name']}_orig.bin")
    if not os.path.exists(bak):
        raise RuntimeError(f"Бэкап для {info['name']} не найден")
    orig = open(bak, "rb").read()
    assert len(orig) == info["size"]
    with open(info["cas"], "r+b") as f:
        f.seek(info["offset"])
        f.write(orig)
        f.flush()
    _update_contentlaunchsb_toc(info["offset"], info["size"], info["size"])


def load_modified_dashers() -> dict:
    if os.path.exists(META_PATH):
        try:
            return json.load(open(META_PATH, "r", encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_modified_dashers(meta: dict) -> None:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)


class ArenaTab(tk.Frame):
    """GUI tab for replacing 2560x256 arena dasher board advertisements."""

    def __init__(self, parent):
        super().__init__(parent, bg="#111622")
        self.dashers: dict[str, dict] = {}
        self.filtered_keys: list[str] = []
        self.selected_key: str | None = None
        self.modified_meta: dict = load_modified_dashers()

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
        left = tk.Frame(self, bg="#171E2E", width=330, padx=12, pady=12)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        left.pack_propagate(False)

        tk.Label(left, text="Поиск слота на бортах:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._apply_filter())
        tk.Entry(left, textvariable=self.search_var, bg="#0F1420", fg="#FFFFFF", insertbackground="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 10)).pack(fill=tk.X, pady=(4, 6), ipady=4)
        tk.Button(left, text="Обновить индекс бортов", command=self._rescan, bg="#253047", fg="#E6EDF7", relief=tk.FLAT, padx=8, pady=4).pack(fill=tk.X, pady=(0, 8))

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

        self.lbl_title = tk.Label(right, text="Выберите рекламу на бортах слева", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 15, "bold"))
        self.lbl_title.pack(anchor="w")
        self.lbl_info = tk.Label(right, text="Формат борта: 2560×256 (широкий баннер, прозрачный фон или белый фон)", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 10))
        self.lbl_info.pack(anchor="w", pady=(2, 12))

        tk.Label(right, text="Текущая картинка на борту (2560×256):", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.cur_canvas = tk.Canvas(right, width=760, height=76, bg="#222938", highlightthickness=1, highlightbackground="#33415C")
        self.cur_canvas.pack(anchor="w", pady=(0, 16))

        tk.Label(right, text="Редактор баннера (Drag & Zoom):", bg="#171E2E", fg="#A7B5CC", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        self.edit_canvas = tk.Canvas(right, width=760, height=76, bg="#222938", highlightthickness=1, highlightbackground="#33415C", cursor="fleur")
        self.edit_canvas.pack(anchor="w", pady=(0, 14))
        self.edit_canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.edit_canvas.bind("<B1-Motion>", self._on_drag_move)
        self.edit_canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "is_dragging", False))
        self.edit_canvas.bind("<MouseWheel>", self._on_wheel)

        btns = tk.Frame(right, bg="#171E2E")
        btns.pack(anchor="w", pady=(6, 8))
        tk.Button(btns, text="1. Выбрать картинку", command=self._pick_img, bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=8).pack(side=tk.LEFT, padx=(0, 10))
        self.btn_install = tk.Button(btns, text="2. Установить на борт", command=self._install, bg="#16A34A", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=8, state=tk.DISABLED)
        self.btn_install.pack(side=tk.LEFT, padx=(0, 10))
        self.btn_restore = tk.Button(btns, text="Восстановить оригинал", command=self._restore_one, bg="#B91C1C", fg="white", font=("Segoe UI", 10, "bold"), relief=tk.FLAT, padx=14, pady=8, state=tk.DISABLED)
        self.btn_restore.pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(btns, text="Сбросить фрейм", command=self._reset_frame, bg="#253047", fg="#E6EDF7", font=("Segoe UI", 9), relief=tk.FLAT, padx=10, pady=8).pack(side=tk.LEFT)

        self.lbl_status = tk.Label(right, text="Сканирование бортов...", bg="#171E2E", fg="#8FA1BD", font=("Segoe UI", 9))
        self.lbl_status.pack(anchor="w", pady=(6, 0))

    def _init_scan(self, force=False):
        try:
            self.dashers = scan_dashers(force_refresh=force)
            self.after(0, self._apply_filter)
        except Exception as e:
            self.after(0, lambda: self.lbl_status.config(text=f"Ошибка скана: {e}"))

    def _rescan(self):
        self.lbl_status.config(text="Пересканирование cas_03.cas...")
        threading.Thread(target=lambda: self._init_scan(True), daemon=True).start()

    def _apply_filter(self):
        q = self.search_var.get().strip().lower()
        self.listbox.delete(0, tk.END)
        self.filtered_keys = []
        for k in sorted(self.dashers.keys()):
            if q and q not in k.lower():
                continue
            self.filtered_keys.append(k)
            tag = "[MOD] " if k in self.modified_meta else "      "
            self.listbox.insert(tk.END, f"{tag}{k}")
        self.lbl_status.config(text=f"Готово: найдено {len(self.dashers)} слотов на бортах (показано {len(self.filtered_keys)}).")

    def _on_select(self, _ev):
        sel = self.listbox.curselection()
        if not sel:
            return
        key = self.filtered_keys[sel[0]]
        self.selected_key = key
        info = self.dashers[key]
        mod_tag = " [ЗАМЕНЁН]" if key in self.modified_meta else ""
        self.lbl_title.config(text=f"{key}{mod_tag}")
        self.lbl_info.config(text=f"Слот: {info['size']} байт @ 0x{info['offset']:08X} (cas_03.cas)")
        self.btn_restore.config(state=tk.NORMAL if key in self.modified_meta or os.path.exists(os.path.join(BACKUP_DIR, f"{key}_orig.bin")) else tk.DISABLED)
        try:
            cur = decode_dasher_image(info)
            self._show_on_canvas(self.cur_canvas, cur, "_cur_tk")
        except Exception as e:
            self.lbl_status.config(text=f"Ошибка декода борта: {e}")

    def _show_on_canvas(self, canvas: tk.Canvas, img: Image.Image, attr: str):
        disp = img.resize((760, 76), Image.Resampling.BILINEAR)
        tk_im = ImageTk.PhotoImage(disp)
        setattr(self, attr, tk_im)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=tk_im)

    def _pick_img(self):
        p = filedialog.askopenfilename(title="Выберите картинку для борта", filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All", "*.*")])
        if not p:
            return
        self.source_img = Image.open(p).convert("RGBA")
        self._reset_frame()
        self.btn_install.config(state=tk.NORMAL if self.selected_key else tk.DISABLED)

    def _reset_frame(self):
        if self.source_img is None:
            return
        w, h = self.source_img.size
        self.zoom_scale = min(2400.0 / max(1, w), 230.0 / max(1, h))
        self.offset_x = 0.0
        self.offset_y = 0.0
        self._render_editor()

    def _compose_2560(self) -> Image.Image:
        canvas = Image.new("RGBA", (2560, 256), (0, 0, 0, 0))
        if self.source_img is None:
            return canvas
        nw = max(1, int(round(self.source_img.width * self.zoom_scale)))
        nh = max(1, int(round(self.source_img.height * self.zoom_scale)))
        res = self.source_img.resize((nw, nh), Image.Resampling.LANCZOS)
        x = int(round(1280 - nw / 2 + self.offset_x))
        y = int(round(128 - nh / 2 + self.offset_y))
        canvas.paste(res, (x, y), res)
        return canvas

    def _render_editor(self):
        self._show_on_canvas(self.edit_canvas, self._compose_2560(), "_edit_tk")

    def _on_drag_start(self, ev):
        if self.source_img is None:
            return
        self.is_dragging = True
        self.drag_x, self.drag_y = ev.x, ev.y

    def _on_drag_move(self, ev):
        if not self.is_dragging or self.source_img is None:
            return
        scale = 2560.0 / 760.0
        self.offset_x += (ev.x - self.drag_x) * scale
        self.offset_y += (ev.y - self.drag_y) * scale
        self.drag_x, self.drag_y = ev.x, ev.y
        self._render_editor()

    def _on_wheel(self, ev):
        if self.source_img is None:
            return
        factor = 1.08 if ev.delta > 0 else 1.0 / 1.08
        self.zoom_scale = max(0.05, min(20.0, self.zoom_scale * factor))
        self._render_editor()

    def _install(self):
        if not self.selected_key or self.source_img is None:
            return
        info = self.dashers[self.selected_key]
        framed = self._compose_2560()
        try:
            install_dasher(info, framed)
            self.modified_meta[self.selected_key] = True
            save_modified_dashers(self.modified_meta)
            self._apply_filter()
            self._show_on_canvas(self.cur_canvas, framed, "_cur_tk")
            self.btn_restore.config(state=tk.NORMAL)
            self.lbl_status.config(text=f"Борт {self.selected_key} успешно обновлён!")
            messagebox.showinfo("Готово!", f"Картинка для борта {self.selected_key} установлена!")
        except Exception as e:
            messagebox.showerror("Ошибка установки", str(e))

    def _restore_one(self):
        if not self.selected_key:
            return
        info = self.dashers[self.selected_key]
        try:
            restore_dasher(info)
            self.modified_meta.pop(self.selected_key, None)
            save_modified_dashers(self.modified_meta)
            self._apply_filter()
            cur = decode_dasher_image(info)
            self._show_on_canvas(self.cur_canvas, cur, "_cur_tk")
            self.lbl_status.config(text=f"Оригинал борта {self.selected_key} восстановлен.")
            messagebox.showinfo("Готово!", f"Оригинал {self.selected_key} восстановлен.")
        except Exception as e:
            messagebox.showerror("Ошибка восстановления", str(e))
