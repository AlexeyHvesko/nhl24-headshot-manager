import math
import tkinter as tk
from tkinter import messagebox, ttk

SKATER_POSITIONS = [
    ("C (Центр)", (0, 0)),
    ("LW (Левый край)", (1, 1)),
    ("RW (Правый край)", (2, 2)),
    ("LD (Левый защитник)", (3, 3)),
    ("RD (Правый защитник)", (3, 4)),
]
ALL_POSITION_LABELS = SKATER_POSITIONS + [("G (Вратарь)", (4, 5))]
POS_PAIR_TO_LABEL = {pair: lbl for lbl, pair in ALL_POSITION_LABELS}

SECONDARY_POS_OPTIONS = [
    (-1, "-1 (Нет)"),
    (0, "0 (C)"),
    (1, "1 (LW)"),
    (2, "2 (RW)"),
    (3, "3 (LD)"),
    (4, "4 (RD)"),
]

HAND_OPTIONS = [
    (0, "0 (Левый хват)"),
    (1, "1 (Правый хват)"),
]

SKATER_STYLE_NAMES = {
    1: "1 (Домосед-защитник / DFD)",
    2: "2 (Атакующий защитник / OFD)",
    3: "3 (Тафгай-защитник / ENF D)",
    4: "4 (Универсальный защитник / TWD)",
    5: "5 (Тафгай-нападающий / ENF)",
    6: "6 (Плеймейкер / PLY)",
    7: "7 (Снайпер / SNP)",
    8: "8 (Силовой форвард / PWF)",
    9: "9 (Универсальный форвард / TWF)",
    10: "10 (Чернорабочий / GRN)",
}

GOALIE_STYLE_NAMES = {
    0: "0 (Стойка / Standup)",
    1: "1 (Баттерфляй / Butterfly)",
    2: "2 (Гибрид / Hybrid)",
}

GROWTH_TIERS = {
    0: "0 (Franchise)",
    1: "1 (Elite)",
    2: "2 (Top 6 F / Top 4 D / Starter)",
    3: "3 (Top 9 F / Top 6 D / Backup)",
    4: "4 (Bottom 6 F / 7th D / Fringe)",
    5: "5 (AHL Top 6 / AHL Starter)",
    6: "6 (AHL Top 9 / AHL Backup)",
    7: "7 (AHL Bottom 6 / Depth)",
    8: "8 (ECHL)",
    9: "9 (Минимальный)",
}

GROWTH_LETTERS = {
    0: "0 (Точный / Exact)",
    1: "1 (Высокий / High)",
    2: "2 (Средний / Med)",
    3: "3 (Низкий / Low)",
    4: "4 (Оч. низкий)",
    5: "5 (Неизв.)",
}

GROWTH_SPEEDS = {
    0: "0 (Мгновенно / Готовый)",
    1: "1 (Быстрое развитие)",
    2: "2 (Стандартное)",
    3: "3 (Медленное)",
    4: "4 (Поздний пик)",
}

FIGHTING_FREQ = {
    0: "0 (Никогда)",
    1: "1 (Редко)",
    2: "2 (Иногда)",
    3: "3 (Часто)",
}

XF_COLS = ("JGFa", "tPzs", "sWCm", "ndGk", "RRDb", "uSTl")
XF_LABELS = [
    ("JGFa", "Zone Ability (Золотой):"),
    ("tPzs", "Superstar #1:"),
    ("sWCm", "Superstar #2:"),
    ("ndGk", "Superstar #3:"),
    ("RRDb", "Superstar #4:"),
    ("uSTl", "Superstar #5:"),
]

SKATER_XF_NAMES = {
    0: "Нет",
    1: "Ankle Breaker (Финты на скорости)",
    2: "Puck On A String (Быстрые руки / Дриблинг)",
    3: "Big Rig (Прорыв на пятак)",
    4: "Unstoppable Force (Неудержимая сила)",
    5: "Elite Edges (Острые виражи)",
    6: "Wheels (Скорость с шайбой)",
    8: "Shutdown (Персональная опека / Защита 1-в-1)",
    10: "Spin-O-Rama (Разворот спин-о-рама)",
    11: "Back At Ya (Обратный силовой приём)",
    12: "Close Quarters (Мастер ближнего боя)",
    13: "Heatseeker (Прицельный кистевой)",
    14: "One Tee (Бросок в касание / Вантаймер)",
    15: "Thunder Clap (Пушечный щелчок с синей)",
    16: "Make It Snappy (Быстрый бросок в движении)",
    18: "Off The Rush (Мощный щелчок с ходу)",
    20: "Shnipe (Обработка и бросок)",
    21: "It's Tricky (Трюковые броски)",
    22: "Shock and Awe (Бросок из-под себя / Toe Drag)",
    23: "Seeing Eye (Бросок сквозь трафик)",
    24: "Beauty Backhand (Бросок с неудобной руки)",
    25: "Third Eye (Периферийный пас)",
    26: "Send It (Длинный первый пас)",
    27: "Tape To Tape (Точный пас в крюк)",
    28: "Bounce Back (Быстрое восстановление)",
    29: "Magnetic (Магнитный приём шайбы)",
    31: "Total Eclipse (Закрытие вратаря на пятаке)",
    32: "Shrug It Off (Устойчивость к хитам)",
    33: "Big Tipper (Мастер подправлений)",
    34: "Crease Crasher (Добивание на пятаке)",
    35: "Truculence (Жёсткие силовые приёмы)",
    36: "Stick 'Em Up (Выбивание клюшкой)",
    37: "Yoink! (Подбитие клюшки)",
    38: "No Contest (Борьба за шайбу у борта)",
    39: "Quick Draw (Мастер вбрасываний)",
    40: "Bouncer (Зачистка пятака)",
    41: "Ice Pack (Блокировка бросков)",
    44: "Born Leader (Прирождённый лидер — энергия)",
    45: "In Reverse (Катание спиной вперёд)",
    46: "Quick Pick (Перехваты шайбы)",
    47: "All Alone (Мастер буллитов / 1-на-1)",
    48: "Skilled Up (Лакросс-финт / Мичиган)",
    49: "Relentless (Броски и пасы в падении)",
}

GOALIE_XF_NAMES = {
    0: "Нет",
    200: "Last Stand (Сейвы при выходах 1-на-1)",
    201: "Dialed In (Кураж после серии сейвов)",
    202: "Post To Post (От штанги до штанги)",
    206: "Light Work (Сейвы кистевых бросков)",
    207: "Extra Padding (Сейвы мощных щелчков)",
    208: "No-Timer (Сейвы бросков в касание)",
    209: "Tip Jar (Сейвы после подправлений)",
    211: "Whirlwind (Серия сейвов даёт энергию)",
    212: "Adventurer (Быстрое катание вратаря)",
    213: "Butterfly Effect (Мастер баттерфляя)",
    216: "Handled It (Энергия за сейв 1-на-1)",
    217: "Sponge (Гашение отскоков)",
    218: "X-Ray (Рентген — обзор сквозь трафик)",
    219: "All or Nothing (Агрессивный выпад клюшкой)",
    220: "Contortionist (Акробатические сейвы)",
    222: "Show Stopper (Сейвы при усталости)",
    223: "Energizer (Энергия за отчаянный сейв)",
    224: "Instincts (Инстинкт — чтение броска)",
}

# Category key -> (Russian title, list[(stat_key, label, weight)])
SKATER_STAT_GROUPS = [
    (
        "hzGi",
        "Катание",
        [
            ("AdEb", "Скорость", 0.30),
            ("Fxkc", "Ускорение", 0.25),
            ("qYyp", "Ловкость", 0.20),
            ("XOqY", "Баланс", 0.15),
            ("DjIk", "Выносливость", 0.10),
        ],
    ),
    (
        "yqvu",
        "Бросок",
        [
            ("EebO", "Точность кистевого", 0.30),
            ("ejvH", "Сила кистевого", 0.25),
            ("BBQK", "Точность щелчка", 0.22),
            ("JvCD", "Сила щелчка", 0.23),
        ],
    ),
    (
        "sWRi",
        "Владение шайбой",
        [
            ("dURo", "Пас", 0.35),
            ("zXqY", "Контроль шайбы", 0.30),
            ("NvCi", "Дриблинг (Deking)", 0.20),
            ("Wcju", "Игра клюшкой (Hand-Eye)", 0.15),
        ],
    ),
    (
        "VREL",
        "Чутьё / IQ",
        [
            ("dLlV", "Видение атаки (Off. Awar.)", 0.50),
            ("VwrK", "Вбрасывания", 0.15),
            ("XqhS", "Дисциплина", 0.15),
            ("ZaRf", "Хладнокровие (Poise)", 0.20),
        ],
    ),
    (
        "rEzf",
        "Оборона",
        [
            ("pvTO", "Видение защиты (Def. Awar.)", 0.45),
            ("ytUT", "Отбор клюшкой", 0.35),
            ("SrRz", "Блокировка бросков", 0.20),
        ],
    ),
    (
        "Ttmh",
        "Физика",
        [
            ("wsio", "Силовые приёмы", 0.30),
            ("rYOP", "Сила (Strength)", 0.35),
            ("Okso", "Агрессивность", 0.15),
            ("BUes", "Живучесть (Durability)", 0.10),
            ("yBUg", "Навык драки", 0.10),
        ],
    ),
]

GOALIE_STAT_GROUPS = [
    (
        "dhJI",
        "Атлетизм",
        [
            ("AdEb", "Скорость", 0.28),
            ("qYyp", "Ловкость", 0.28),
            ("DjIk", "Выносливость", 0.16),
            ("BUes", "Живучесть", 0.14),
            ("Okso", "Агрессивность", 0.14),
        ],
    ),
    (
        "NSSF",
        "Контроль шайбы",
        [
            ("HKiS", "Контроль отскока", 0.32),
            ("jxLo", "Восстановление (Recover)", 0.32),
            ("dURo", "Пас", 0.14),
            ("xNML", "Частота игры клюшкой", 0.10),
            ("ZaRf", "Хладнокровие (Poise)", 0.12),
        ],
    ),
    (
        "vkBe",
        "Рефлексы и углы",
        [
            ("lIcv", "Верх блином (Stick High)", 0.12),
            ("mhsm", "Низ блином (Stick Low)", 0.12),
            ("qrTD", "Верх ловушкой (Glove High)", 0.12),
            ("xuje", "Низ ловушкой (Glove Low)", 0.12),
            ("RNMn", "Домик (5-Hole)", 0.12),
            ("Bgdf", "Позиция и углы", 0.15),
            ("HXim", "Видение шайбы", 0.12),
            ("quhN", "Выходы 1-на-1 (Breakaway)", 0.08),
            ("PhqU", "Выбивание клюшкой (Poke)", 0.05),
        ],
    ),
]

SKATER_ATTR_KEYS = [k for _ck, _title, cols in SKATER_STAT_GROUPS for k, _lbl, _w in cols]
SKATER_CAT_KEYS = [ck for ck, _title, _cols in SKATER_STAT_GROUPS]
GOALIE_ATTR_KEYS = [k for _ck, _title, cols in GOALIE_STAT_GROUPS for k, _lbl, _w in cols]
GOALIE_CAT_KEYS = [ck for ck, _title, _cols in GOALIE_STAT_GROUPS]


def ypbq_to_cm(ypbq: int) -> int:
    """Convert ubPc ypBQ (0..31 -> 54..85 inches) to centimeters."""
    return int(round((54 + int(ypbq)) * 2.54))


def cm_to_ypbq(cm: float) -> int:
    """Convert centimeters to ubPc ypBQ (0..31)."""
    inches = round(float(cm) / 2.54)
    return max(0, min(31, inches - 54))


def snzw_to_kg(snzw: int) -> int:
    """Convert ubPc sNZW (0..255 -> 120..375 lbs) to kilograms."""
    return int(round((120 + int(snzw)) * 0.45359237))


def kg_to_snzw(kg: float) -> int:
    """Convert kilograms to ubPc sNZW (0..255)."""
    lbs = round(float(kg) / 0.45359237)
    return max(0, min(255, lbs - 120))


def compute_ovr_from_cats(cats: dict[str, int], is_goalie: bool, playerstyle: int) -> int:
    """Exact NHL 24 OVR weights calibrated from Chunk 185 (MAE ~0.1)."""
    if is_goalie:
        val = 0.20 * cats.get("dhJI", 70) + 0.20 * cats.get("NSSF", 70) + 0.60 * cats.get("vkBe", 70)
    elif int(playerstyle) in (1, 2, 3, 4):
        val = (
            0.11 * cats.get("hzGi", 70)
            + 0.08 * cats.get("yqvu", 70)
            + 0.11 * cats.get("sWRi", 70)
            + 0.10 * cats.get("VREL", 70)
            + 0.50 * cats.get("rEzf", 70)
            + 0.10 * cats.get("Ttmh", 70)
        )
    else:
        val = (
            0.20 * cats.get("hzGi", 70)
            + 0.16 * cats.get("yqvu", 70)
            + 0.15 * cats.get("sWRi", 70)
            + 0.17 * cats.get("VREL", 70)
            + 0.22 * cats.get("rEzf", 70)
            + 0.10 * cats.get("Ttmh", 70)
        )
    return max(36, min(99, int(round(val))))


def compute_cats_from_attrs(
    attrs: dict[str, int],
    is_goalie: bool,
    base_attrs: dict[str, int] | None = None,
    base_cats: dict[str, int] | None = None,
) -> dict[str, int]:
    """Compute category ratings from detailed stats, preserving baseline offset if provided."""
    groups = GOALIE_STAT_GROUPS if is_goalie else SKATER_STAT_GROUPS
    out: dict[str, int] = {}
    for cat_key, _title, cols in groups:
        cur_w = sum(attrs.get(k, 70) * w for k, _lbl, w in cols)
        if base_attrs is not None and base_cats is not None and cat_key in base_cats:
            old_w = sum(base_attrs.get(k, 70) * w for k, _lbl, w in cols)
            val = base_cats[cat_key] + (cur_w - old_w)
        else:
            val = cur_w
        out[cat_key] = max(36, min(99, int(round(val))))
    return out


def scale_stats_to_target_ovr(
    stats: dict[str, int],
    is_goalie: bool,
    target_ovr: int,
) -> dict[str, int]:
    """Scale detailed stats & categories smoothly towards 99 (or 36) so OVR matches target_ovr."""
    target_ovr = max(40, min(99, int(target_ovr)))
    attr_keys = GOALIE_ATTR_KEYS if is_goalie else SKATER_ATTR_KEYS
    cat_keys = GOALIE_CAT_KEYS if is_goalie else SKATER_CAT_KEYS
    style = int(stats.get("QgFs", 1 if is_goalie else 6))

    orig_attrs = {k: int(stats.get(k, 75)) for k in attr_keys}
    orig_cats = {k: int(stats.get(k, 75)) for k in cat_keys}
    cur_ovr = compute_ovr_from_cats(orig_cats, is_goalie, style)

    if target_ovr == cur_ovr:
        res = dict(stats)
        res["hFLF"] = target_ovr
        return res

    up = target_ovr > cur_ovr
    bound = 99.0 if up else 36.0

    def eval_t(t: float) -> tuple[int, dict[str, int], dict[str, int]]:
        new_attrs = {
            k: max(36, min(99, int(round(v + t * (bound - v)))))
            for k, v in orig_attrs.items()
        }
        new_cats = {
            k: max(36, min(99, int(round(c + t * (bound - c)))))
            for k, c in orig_cats.items()
        }
        ovr = compute_ovr_from_cats(new_cats, is_goalie, style)
        return ovr, new_cats, new_attrs

    lo, hi = 0.0, 1.0
    best = None
    for _ in range(32):
        mid = (lo + hi) * 0.5
        ovr, cats, attrs = eval_t(mid)
        diff = abs(ovr - target_ovr)
        if best is None or diff < best[0]:
            best = (diff, ovr, cats, attrs)
        if (up and ovr < target_ovr) or (not up and ovr > target_ovr):
            lo = mid
        elif (up and ovr > target_ovr) or (not up and ovr < target_ovr):
            hi = mid
        else:
            best = (0, ovr, cats, attrs)
            break

    _diff, _ovr, best_cats, best_attrs = best
    res = dict(stats)
    res.update(best_attrs)
    res.update(best_cats)
    res["hFLF"] = target_ovr
    return res


class CopyStatsDialog(tk.Toplevel):
    """Modal picker to search any player and copy their stat profile onto the current player."""

    def __init__(self, parent, players: list[dict], teams: dict, is_goalie: bool, on_pick):
        super().__init__(parent)
        self.title("Скопировать статы у игрока")
        self.geometry("620x520")
        self.configure(bg="#111622")
        self.transient(parent)
        self.grab_set()

        self.players = [p for p in players if bool(p.get("is_goalie")) == is_goalie and p.get("stats")]
        self.players.sort(key=lambda p: (-p.get("ovr", 0), p["lname"].lower(), p["fname"].lower()))
        self.teams = teams
        self.on_pick = on_pick
        self.filtered: list[dict] = []

        top = tk.Frame(self, bg="#171E2E", padx=12, pady=10)
        top.pack(fill=tk.X)
        role_txt = "вратарей" if is_goalie else "полевых игроков"
        tk.Label(
            top,
            text=f"Выберите эталонного игрока ({role_txt}):",
            bg="#171E2E",
            fg="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self.q_var = tk.StringVar()
        self.q_var.trace_add("write", lambda *_: self._refresh())
        ent = tk.Entry(
            top,
            textvariable=self.q_var,
            bg="#0D111A",
            fg="#FFFFFF",
            insertbackground="#FFFFFF",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        )
        ent.pack(fill=tk.X, pady=(6, 6), ipady=4)
        ent.focus_set()

        opt_row = tk.Frame(top, bg="#171E2E")
        opt_row.pack(fill=tk.X)
        self.copy_xf_var = tk.BooleanVar(value=True)
        self.copy_phys_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            opt_row,
            text="Копировать X-Factors и стиль",
            variable=self.copy_xf_var,
            bg="#171E2E",
            fg="#D8DEE9",
            selectcolor="#0D111A",
            activebackground="#171E2E",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT, padx=(0, 12))
        tk.Checkbutton(
            opt_row,
            text="Копировать рост/вес/хват",
            variable=self.copy_phys_var,
            bg="#171E2E",
            fg="#D8DEE9",
            selectcolor="#0D111A",
            activebackground="#171E2E",
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT)

        lb_fr = tk.Frame(self, bg="#0D111A")
        lb_fr.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)
        sb = tk.Scrollbar(lb_fr)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.lb = tk.Listbox(
            lb_fr,
            bg="#0D111A",
            fg="#E5E9F0",
            selectbackground="#2E6F40",
            font=("Consolas", 9),
            borderwidth=0,
            highlightthickness=0,
            yscrollcommand=sb.set,
        )
        self.lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.lb.yview)
        self.lb.bind("<Double-Button-1>", lambda _e: self._confirm())

        btns = tk.Frame(self, bg="#111622", padx=12, pady=10)
        btns.pack(fill=tk.X)
        tk.Button(
            btns,
            text="Скопировать профиль",
            command=self._confirm,
            bg="#2E6F40",
            fg="white",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(8, 0))
        tk.Button(
            btns,
            text="Отмена",
            command=self.destroy,
            bg="#253047",
            fg="#E5E9F0",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=12,
            pady=6,
        ).pack(side=tk.RIGHT)

        self._refresh()

    def _refresh(self):
        q = self.q_var.get().strip().lower()
        self.lb.delete(0, tk.END)
        self.filtered = []
        for p in self.players:
            if q and q not in p["full_name"].lower() and q not in str(p["pid"]):
                continue
            self.filtered.append(p)
            pos = POS_PAIR_TO_LABEL.get(
                (p["bio"].get("vjla", 0), p["bio"].get("gkKW", 0)), "?"
            ).split()[0]
            team = p["team_names"][0] if p.get("team_names") else "Free Agent"
            self.lb.insert(tk.END, f"OVR {p.get('ovr', 0):<2d} | {pos:<2s} | {p['full_name']:<26s} | {team}")
            if len(self.filtered) >= 400:
                break

    def _confirm(self):
        sel = self.lb.curselection()
        if not sel:
            return
        src = self.filtered[sel[0]]
        self.on_pick(src, copy_xf=self.copy_xf_var.get(), copy_phys=self.copy_phys_var.get())
        self.destroy()


class StatsTab(tk.Frame):
    """GUI tab for editing NHL 24 player ratings (OVR), stats, bio, potential, and X-Factors."""

    def __init__(self, parent, on_jump_to_portrait=None, on_player_bio_updated=None):
        super().__init__(parent, bg="#111622")
        self.on_jump_to_portrait = on_jump_to_portrait
        self.on_player_bio_updated = on_player_bio_updated

        self.players: list[dict] = []
        self.players_by_pid: dict[int, dict] = {}
        self.leagues: dict[int, dict] = {}
        self.teams: dict[int, dict] = {}
        self.xfactor_examples: dict[int, list[str]] = {}
        self.league_options: list[dict] = []
        self.teams_by_league: dict[int | None, list[dict]] = {}
        self.team_options: list[dict] = []
        self.filtered_players: list[dict] = []
        self.selected_player: dict | None = None

        self._base_attrs: dict[str, int] = {}
        self._base_cats: dict[str, int] = {}
        self._suppress_recalc = False
        self._recalc_pending = False

        self.stat_vars: dict[str, tk.IntVar] = {}
        self.cat_vars: dict[str, tk.IntVar] = {}
        self.xf_vars: dict[str, tk.StringVar] = {}
        self.xf_combos: dict[str, ttk.Combobox] = {}
        self._xf_label_to_id: dict[str, int] = {"Нет": 0}

        self._build_ui()

    def _build_ui(self):
        # Left filter + list panel
        left = tk.Frame(self, bg="#171E2E", width=330, padx=12, pady=12)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)

        tk.Label(left, text="Поиск игрока:", bg="#171E2E", fg="#E5E9F0", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._apply_filter())
        tk.Entry(
            left, textvariable=self.search_var, bg="#0D111A", fg="#FFFFFF",
            insertbackground="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 10)
        ).pack(fill=tk.X, pady=(4, 8), ipady=4)

        tk.Label(left, text="Лига:", bg="#171E2E", fg="#E5E9F0", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.league_var = tk.StringVar(value="Все")
        self.league_combo = ttk.Combobox(left, textvariable=self.league_var, state="readonly", style="Dark.TCombobox")
        self.league_combo.pack(fill=tk.X, pady=(3, 8))
        self.league_combo.bind("<<ComboboxSelected>>", self._on_league_changed)

        tk.Label(left, text="Команда:", bg="#171E2E", fg="#E5E9F0", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.team_var = tk.StringVar(value="Все")
        self.team_combo = ttk.Combobox(left, textvariable=self.team_var, state="readonly", style="Dark.TCombobox")
        self.team_combo.pack(fill=tk.X, pady=(3, 8))
        self.team_combo.bind("<<ComboboxSelected>>", lambda _e: self._apply_filter())

        role_row = tk.Frame(left, bg="#171E2E")
        role_row.pack(fill=tk.X, pady=(0, 6))
        self.role_filter_var = tk.StringVar(value="all")
        for r_lbl, r_val in [("Все", "all"), ("Полевые", "skater"), ("Вратари", "goalie")]:
            tk.Radiobutton(
                role_row, text=r_lbl, variable=self.role_filter_var, value=r_val,
                command=self._apply_filter, bg="#171E2E", fg="#D8DEE9", selectcolor="#0D111A",
                activebackground="#171E2E", activeforeground="#FFFFFF", font=("Segoe UI", 8, "bold")
            ).pack(side=tk.LEFT, padx=(0, 8))

        self.only_edited_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            left, text="Только с правленными статами", variable=self.only_edited_var,
            command=self._apply_filter, bg="#171E2E", fg="#D8DEE9", selectcolor="#0D111A",
            activebackground="#171E2E", activeforeground="#FFFFFF", font=("Segoe UI", 8)
        ).pack(anchor="w", pady=(0, 8))

        lb_fr = tk.Frame(left, bg="#0D111A")
        lb_fr.pack(fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(lb_fr)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox = tk.Listbox(
            lb_fr, bg="#0D111A", fg="#E5E9F0", selectbackground="#2E6F40",
            font=("Consolas", 9), borderwidth=0, highlightthickness=0, yscrollcommand=sb.set
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select_player)

        # Right panel: fixed header + scrollable body
        right = tk.Frame(self, bg="#111622")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        hdr = tk.Frame(right, bg="#171E2E", padx=16, pady=12)
        hdr.pack(fill=tk.X, padx=12, pady=(12, 6))

        hdr_top = tk.Frame(hdr, bg="#171E2E")
        hdr_top.pack(fill=tk.X)

        self.ovr_badge = tk.Label(
            hdr_top, text="—", bg="#2E6F40", fg="#FFFFFF",
            font=("Segoe UI", 18, "bold"), width=4, padx=6, pady=4
        )
        self.ovr_badge.pack(side=tk.LEFT, padx=(0, 12))

        title_col = tk.Frame(hdr_top, bg="#171E2E")
        title_col.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.lbl_player = tk.Label(
            title_col, text="Выберите игрока слева", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 14, "bold")
        )
        self.lbl_player.pack(anchor="w")
        self.lbl_sub = tk.Label(
            title_col, text="Команда / Позиция / Возраст", bg="#171E2E", fg="#8F9BB3", font=("Segoe UI", 9)
        )
        self.lbl_sub.pack(anchor="w")

        hdr_btns = tk.Frame(hdr_top, bg="#171E2E")
        hdr_btns.pack(side=tk.RIGHT)
        self.btn_back_portrait = tk.Button(
            hdr_btns, text="← К портрету", command=self._jump_to_portrait,
            bg="#253047", fg="#E5E9F0", relief=tk.FLAT, font=("Segoe UI", 9, "bold"), padx=10, pady=6, state=tk.DISABLED
        )
        self.btn_back_portrait.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_copy = tk.Button(
            hdr_btns, text="Скопировать у игрока...", command=self._open_copy_dialog,
            bg="#2563EB", fg="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 9, "bold"), padx=10, pady=6, state=tk.DISABLED
        )
        self.btn_copy.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_restore = tk.Button(
            hdr_btns, text="Сбросить к оригиналу", command=self._restore_stats,
            bg="#B91C1C", fg="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 9, "bold"), padx=10, pady=6, state=tk.DISABLED
        )
        self.btn_restore.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_save = tk.Button(
            hdr_btns, text="Сохранить в игру и сейвы", command=self._save_all,
            bg="#16A34A", fg="#FFFFFF", relief=tk.FLAT, font=("Segoe UI", 9, "bold"), padx=12, pady=6, state=tk.DISABLED
        )
        self.btn_save.pack(side=tk.LEFT)

        # Toolbar: target OVR scaler + manual OVR + Auto-recalc toggle
        ovr_bar = tk.Frame(hdr, bg="#111622", padx=10, pady=8)
        ovr_bar.pack(fill=tk.X, pady=(10, 0))

        tk.Label(ovr_bar, text="Общий рейтинг (OVR):", bg="#111622", fg="#E5E9F0", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        self.ovr_var = tk.IntVar(value=80)
        self.ovr_spin = tk.Spinbox(
            ovr_bar, from_=40, to=99, textvariable=self.ovr_var, width=4,
            bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"), command=self._on_manual_ovr_edit
        )
        self.ovr_spin.pack(side=tk.LEFT, padx=(6, 16))
        self.ovr_spin.bind("<KeyRelease>", lambda _e: self._on_manual_ovr_edit())

        tk.Label(ovr_bar, text="Подогнать все статы под OVR =", bg="#111622", fg="#C8D3E6", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.target_ovr_var = tk.IntVar(value=85)
        tk.Spinbox(
            ovr_bar, from_=45, to=99, textvariable=self.target_ovr_var, width=4,
            bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT, padx=(6, 6))
        self.btn_scale = tk.Button(
            ovr_bar, text="Подогнать", command=self._scale_to_target_ovr,
            bg="#7C3AED", fg="white", relief=tk.FLAT, font=("Segoe UI", 9, "bold"), padx=10, pady=3, state=tk.DISABLED
        )
        self.btn_scale.pack(side=tk.LEFT, padx=(0, 16))

        self.auto_recalc_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            ovr_bar, text="Автопересчёт категорий и OVR при правке статов",
            variable=self.auto_recalc_var, bg="#111622", fg="#A3BE8C",
            selectcolor="#0D111A", activebackground="#111622", activeforeground="#FFFFFF",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT)

        self.lbl_status = tk.Label(
            hdr, text="Ожидание загрузки базы игроков...", bg="#171E2E", fg="#8F9BB3", font=("Segoe UI", 9)
        )
        self.lbl_status.pack(anchor="w", pady=(6, 0))

        # Scrollable workspace below header
        scroll_wrap = tk.Frame(right, bg="#111622")
        scroll_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self.canvas = tk.Canvas(scroll_wrap, bg="#111622", highlightthickness=0)
        vsb = tk.Scrollbar(scroll_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.body = tk.Frame(self.canvas, bg="#111622")
        self._body_win = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self._body_win, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel, add="+")

        self._build_bio_section()
        self._build_style_potential_xf_section()
        self.cats_frame = tk.Frame(self.body, bg="#171E2E", padx=12, pady=10)
        self.cats_frame.pack(fill=tk.X, pady=(0, 8))
        self.attrs_frame = tk.Frame(self.body, bg="#111622")
        self.attrs_frame.pack(fill=tk.BOTH, expand=True)

    def _on_mousewheel(self, event):
        # Scroll only when this tab is currently visible
        try:
            if str(self.winfo_ismapped()) != "1":
                return
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def _build_bio_section(self):
        fr = tk.Frame(self.body, bg="#171E2E", padx=12, pady=10)
        fr.pack(fill=tk.X, pady=(0, 8))
        tk.Label(fr, text="Анкета и физические данные", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 6))

        g = tk.Frame(fr, bg="#171E2E")
        g.pack(fill=tk.X)

        self.pos_var = tk.StringVar()
        self.pos2_var = tk.StringVar()
        self.hand_var = tk.StringVar()
        self.jersey_var = tk.IntVar(value=0)
        self.height_cm_var = tk.IntVar(value=183)
        self.weight_kg_var = tk.IntVar(value=86)
        self.birth_year_var = tk.IntVar(value=1998)
        self.birth_month_var = tk.IntVar(value=1)
        self.birth_day_var = tk.IntVar(value=1)

        tk.Label(g, text="Позиция:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 4), pady=3)
        self.pos_combo = ttk.Combobox(g, textvariable=self.pos_var, state="readonly", width=21, style="Dark.TCombobox")
        self.pos_combo.grid(row=0, column=1, sticky="w", padx=(0, 12), pady=3)

        tk.Label(g, text="2-я поз.:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=2, sticky="w", padx=(0, 4), pady=3)
        self.pos2_combo = ttk.Combobox(
            g, textvariable=self.pos2_var, values=[lbl for _v, lbl in SECONDARY_POS_OPTIONS],
            state="readonly", width=11, style="Dark.TCombobox"
        )
        self.pos2_combo.grid(row=0, column=3, sticky="w", padx=(0, 12), pady=3)

        tk.Label(g, text="Хват:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=4, sticky="w", padx=(0, 4), pady=3)
        self.hand_combo = ttk.Combobox(
            g, textvariable=self.hand_var, values=[lbl for _v, lbl in HAND_OPTIONS],
            state="readonly", width=17, style="Dark.TCombobox"
        )
        self.hand_combo.grid(row=0, column=5, sticky="w", padx=(0, 12), pady=3)

        tk.Label(g, text="Номер (#):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=6, sticky="w", padx=(0, 4), pady=3)
        tk.Spinbox(
            g, from_=0, to=99, textvariable=self.jersey_var, width=4,
            bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9, "bold")
        ).grid(row=0, column=7, sticky="w", pady=3)

        tk.Label(g, text="Рост (см):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=1, column=0, sticky="w", padx=(0, 4), pady=3)
        tk.Spinbox(
            g, from_=137, to=216, textvariable=self.height_cm_var, width=6,
            bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9, "bold")
        ).grid(row=1, column=1, sticky="w", padx=(0, 12), pady=3)

        tk.Label(g, text="Вес (кг):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=1, column=2, sticky="w", padx=(0, 4), pady=3)
        tk.Spinbox(
            g, from_=54, to=150, textvariable=self.weight_kg_var, width=6,
            bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9, "bold")
        ).grid(row=1, column=3, sticky="w", padx=(0, 12), pady=3)

        tk.Label(g, text="Дата рожд. (Г / М / Д):", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=1, column=4, sticky="w", padx=(0, 4), pady=3)
        dob_fr = tk.Frame(g, bg="#171E2E")
        dob_fr.grid(row=1, column=5, columnspan=3, sticky="w", pady=3)
        tk.Spinbox(dob_fr, from_=1920, to=2020, textvariable=self.birth_year_var, width=5, bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 4))
        tk.Spinbox(dob_fr, from_=1, to=12, textvariable=self.birth_month_var, width=3, bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 4))
        tk.Spinbox(dob_fr, from_=1, to=31, textvariable=self.birth_day_var, width=3, bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT, font=("Segoe UI", 9)).pack(side=tk.LEFT)

    def _build_style_potential_xf_section(self):
        fr = tk.Frame(self.body, bg="#171E2E", padx=12, pady=10)
        fr.pack(fill=tk.X, pady=(0, 8))
        tk.Label(fr, text="Стиль игры, потенциал и X-Factors", bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 6))

        top_g = tk.Frame(fr, bg="#171E2E")
        top_g.pack(fill=tk.X, pady=(0, 6))

        self.style_var = tk.StringVar()
        self.tier_var = tk.StringVar()
        self.letter_var = tk.StringVar()
        self.gspd_var = tk.StringVar()
        self.fight_var = tk.StringVar()

        tk.Label(top_g, text="Стиль игры:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 4), pady=3)
        self.style_combo = ttk.Combobox(top_g, textvariable=self.style_var, state="readonly", width=29, style="Dark.TCombobox")
        self.style_combo.grid(row=0, column=1, sticky="w", padx=(0, 12), pady=3)
        self.style_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_attr_changed())

        tk.Label(top_g, text="Потенциал:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=2, sticky="w", padx=(0, 4), pady=3)
        self.tier_combo = ttk.Combobox(
            top_g, textvariable=self.tier_var, values=[GROWTH_TIERS[k] for k in sorted(GROWTH_TIERS)],
            state="readonly", width=27, style="Dark.TCombobox"
        )
        self.tier_combo.grid(row=0, column=3, sticky="w", padx=(0, 12), pady=3)

        tk.Label(top_g, text="Точность:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=0, column=4, sticky="w", padx=(0, 4), pady=3)
        self.letter_combo = ttk.Combobox(
            top_g, textvariable=self.letter_var, values=[GROWTH_LETTERS[k] for k in sorted(GROWTH_LETTERS)],
            state="readonly", width=18, style="Dark.TCombobox"
        )
        self.letter_combo.grid(row=0, column=5, sticky="w", pady=3)

        tk.Label(top_g, text="Скорость развития:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=1, column=0, sticky="w", padx=(0, 4), pady=3)
        self.gspd_combo = ttk.Combobox(
            top_g, textvariable=self.gspd_var, values=[GROWTH_SPEEDS[k] for k in sorted(GROWTH_SPEEDS)],
            state="readonly", width=29, style="Dark.TCombobox"
        )
        self.gspd_combo.grid(row=1, column=1, sticky="w", padx=(0, 12), pady=3)

        tk.Label(top_g, text="Драки:", bg="#171E2E", fg="#C8D3E6", font=("Segoe UI", 8, "bold")).grid(row=1, column=2, sticky="w", padx=(0, 4), pady=3)
        self.fight_combo = ttk.Combobox(
            top_g, textvariable=self.fight_var, values=[FIGHTING_FREQ[k] for k in sorted(FIGHTING_FREQ)],
            state="readonly", width=16, style="Dark.TCombobox"
        )
        self.fight_combo.grid(row=1, column=3, sticky="w", pady=3)

        xf_g = tk.Frame(fr, bg="#171E2E")
        xf_g.pack(fill=tk.X, pady=(4, 0))
        for idx, (col, lbl) in enumerate(XF_LABELS):
            r_i, c_i = idx // 3, (idx % 3) * 2
            fg_col = "#EBCB8B" if col == "JGFa" else "#C8D3E6"
            tk.Label(xf_g, text=lbl, bg="#171E2E", fg=fg_col, font=("Segoe UI", 8, "bold")).grid(row=r_i, column=c_i, sticky="w", padx=(0, 4), pady=2)
            v = tk.StringVar(value="Нет")
            cb = ttk.Combobox(xf_g, textvariable=v, state="readonly", width=36, style="Dark.TCombobox")
            cb.grid(row=r_i, column=c_i + 1, sticky="w", padx=(0, 10), pady=2)
            self.xf_vars[col] = v
            self.xf_combos[col] = cb

    def _rebuild_stat_widgets(self, is_goalie: bool):
        for w in self.cats_frame.winfo_children():
            w.destroy()
        for w in self.attrs_frame.winfo_children():
            w.destroy()
        self.stat_vars.clear()
        self.cat_vars.clear()

        groups = GOALIE_STAT_GROUPS if is_goalie else SKATER_STAT_GROUPS

        # Categories row
        tk.Label(
            self.cats_frame, text="Итоговые категории (0–99)",
            bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(0, 6))
        cat_row = tk.Frame(self.cats_frame, bg="#171E2E")
        cat_row.pack(fill=tk.X)
        for cat_key, cat_title, _cols in groups:
            box = tk.Frame(cat_row, bg="#111622", padx=10, pady=6)
            box.pack(side=tk.LEFT, padx=(0, 8), fill=tk.X, expand=True)
            tk.Label(box, text=cat_title, bg="#111622", fg="#8F9BB3", font=("Segoe UI", 8, "bold")).pack(anchor="w")
            v = tk.IntVar(value=75)
            self.cat_vars[cat_key] = v
            sp = tk.Spinbox(
                box, from_=36, to=99, textvariable=v, width=4,
                bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT,
                font=("Segoe UI", 12, "bold"), command=self._on_category_changed
            )
            sp.pack(anchor="w", pady=(2, 0))
            sp.bind("<KeyRelease>", lambda _e: self._on_category_changed())

        # Detailed attribute groups (3 columns x 2 rows for skaters; 3 columns x 1 row for goalies)
        cols_per_row = 3
        for idx, (_cat_key, group_title, fields) in enumerate(groups):
            r_i, c_i = idx // cols_per_row, idx % cols_per_row
            card = tk.Frame(self.attrs_frame, bg="#171E2E", padx=12, pady=10)
            card.grid(row=r_i, column=c_i, sticky="nsew", padx=(0 if c_i == 0 else 6, 0), pady=(0, 8))
            self.attrs_frame.grid_columnconfigure(c_i, weight=1)

            tk.Label(card, text=group_title, bg="#171E2E", fg="#FFFFFF", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 6))
            for fkey, flabel, _w in fields:
                row = tk.Frame(card, bg="#171E2E")
                row.pack(fill=tk.X, pady=2)
                tk.Label(row, text=flabel, bg="#171E2E", fg="#D8DEE9", font=("Segoe UI", 8), width=23, anchor="w").pack(side=tk.LEFT)
                v = tk.IntVar(value=75)
                self.stat_vars[fkey] = v
                sp = tk.Spinbox(
                    row, from_=36, to=99, textvariable=v, width=4,
                    bg="#0D111A", fg="#FFFFFF", buttonbackground="#253047", relief=tk.FLAT,
                    font=("Segoe UI", 9, "bold"), command=self._on_attr_changed
                )
                sp.pack(side=tk.RIGHT, padx=(6, 0))
                sp.bind("<KeyRelease>", lambda _e: self._on_attr_changed())
                tk.Scale(
                    row, variable=v, from_=36, to=99, orient=tk.HORIZONTAL, showvalue=False,
                    length=110, bg="#171E2E", highlightthickness=0, troughcolor="#0D111A", sliderlength=12,
                    command=lambda _val: self._on_attr_changed()
                ).pack(side=tk.RIGHT)

    def set_database(self, db: dict, league_options: list[dict], teams_by_league: dict[int | None, list[dict]]):
        """Populate roster data once Chunk 185 has finished loading."""
        self.players = db.get("players", [])
        self.players_by_pid = {p["pid"]: p for p in self.players}
        self.leagues = db.get("leagues", {})
        self.teams = db.get("teams", {})
        self.xfactor_examples = db.get("xfactor_examples", {})

        from headshot_manager import build_filter_options
        self.league_options, self.teams_by_league = build_filter_options(
            self.leagues, self.teams, self.players
        )
        self.league_combo["values"] = [o["label"] for o in self.league_options]
        if self.league_options:
            self.league_combo.current(0)
        self._update_team_combobox()
        self._apply_filter()
        self.lbl_status.config(
            text=f"Загружено {len(self.players)} игроков. Выберите игрока слева или перейдите с 1-й вкладки.",
            fg="#A3BE8C",
        )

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

    def _update_team_combobox(self):
        lid = self._get_selected_league_id()
        self.team_options = self.teams_by_league.get(lid, [{"team_id": None, "label": "Все"}])
        self.team_combo["values"] = [o["label"] for o in self.team_options]
        if self.team_options:
            self.team_combo.current(0)

    def _on_league_changed(self, _e=None):
        self._update_team_combobox()
        self._apply_filter()

    def _apply_filter(self):
        from headshot_manager import filter_players
        from savedata_sync import load_ubpc_edits

        edits = load_ubpc_edits()
        stats_edited = {
            pid_s: meta
            for pid_s, meta in edits.items()
            if any(k in meta for k in ("bio", "skater_stats", "goalie_stats"))
        }
        q = self.search_var.get()
        lid = self._get_selected_league_id()
        tid = self._get_selected_team_id()
        only_ed = self.only_edited_var.get()
        role_f = self.role_filter_var.get()

        base = filter_players(self.players, stats_edited, lid, tid, q, only_ed)
        if role_f == "skater":
            self.filtered_players = [p for p in base if not p.get("is_goalie")]
        elif role_f == "goalie":
            self.filtered_players = [p for p in base if p.get("is_goalie")]
        else:
            self.filtered_players = base

        self.listbox.delete(0, tk.END)
        for p in self.filtered_players:
            mark = "[STAT] " if str(p["pid"]) in stats_edited else "       "
            ovr = p.get("ovr", 0)
            pos = POS_PAIR_TO_LABEL.get((p.get("bio", {}).get("vjla", 0), p.get("bio", {}).get("gkKW", 0)), "?").split()[0]
            self.listbox.insert(tk.END, f"{mark}{ovr:<2d} | {pos:<2s} | {p['full_name']}")

    def select_player_by_pid(self, pid: int):
        p = self.players_by_pid.get(pid)
        if not p:
            messagebox.showwarning("Игрок не найден", f"Игрок p{pid} не найден в базе Chunk 185.")
            return
        self._load_player_into_editor(p)

    def _on_select_player(self, _e=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        self._load_player_into_editor(self.filtered_players[sel[0]])

    def _populate_xf_options(self, is_goalie: bool, cur_stats: dict):
        names_map = GOALIE_XF_NAMES if is_goalie else SKATER_XF_NAMES
        all_ids = sorted(
            {k for k in names_map if k > 0}
            | {
                k for k in self.xfactor_examples.keys()
                if (k >= 200 if is_goalie else 0 < k < 200)
            }
            | {int(cur_stats.get(col, 0)) for col in XF_COLS if int(cur_stats.get(col, 0)) > 0}
        )
        id_to_lbl = {0: "Нет"}
        named_opts = []
        for xid in all_ids:
            lbl = names_map.get(xid, f"Способность #{xid}")
            id_to_lbl[xid] = lbl
            named_opts.append((lbl.lower(), lbl))
        named_opts.sort(key=lambda x: x[0])
        opts = ["Нет"] + [lbl for _, lbl in named_opts]
        self._xf_label_to_id = {lbl: xid for xid, lbl in id_to_lbl.items()}

        for col in XF_COLS:
            self.xf_combos[col]["values"] = opts
            cur_v = int(cur_stats.get(col, 0))
            self.xf_vars[col].set(id_to_lbl.get(cur_v, f"Способность #{cur_v}"))

    def _load_player_into_editor(self, p: dict):
        self.selected_player = p
        is_g = bool(p.get("is_goalie"))
        stats = dict(p.get("stats") or {})
        bio = dict(p.get("bio") or {})

        self._suppress_recalc = True
        try:
            self._rebuild_stat_widgets(is_g)

            team_txt = ", ".join(p.get("team_names") or []) or "Без команды"
            birth_y = 1900 + int(bio.get("qFnd", 98))
            self.lbl_player.config(text=f"{p['full_name']} (p{p['pid']}, gid={p['gid']})")
            self.lbl_sub.config(text=f"Команда: {team_txt} | {'Вратарь (mHuy)' if is_g else 'Полевой (dSvy)'} | {birth_y} г.р.")

            # Bio controls
            if is_g:
                self.pos_combo["values"] = ["G (Вратарь)"]
                self.pos_var.set("G (Вратарь)")
                self.pos2_combo.config(state=tk.DISABLED)
            else:
                self.pos_combo["values"] = [lbl for lbl, _pair in SKATER_POSITIONS]
                pair = (int(bio.get("vjla", 0)), int(bio.get("gkKW", 0)))
                self.pos_var.set(POS_PAIR_TO_LABEL.get(pair, SKATER_POSITIONS[0][0]))
                self.pos2_combo.config(state="readonly")

            p2 = int(bio.get("AQdN", -1))
            self.pos2_var.set(dict(SECONDARY_POS_OPTIONS).get(p2, "-1 (Нет)"))
            hand = int(bio.get("GRkp", 0))
            self.hand_var.set(dict(HAND_OPTIONS).get(hand, HAND_OPTIONS[0][1]))
            self.jersey_var.set(int(bio.get("sVRt", 0)))
            self.height_cm_var.set(ypbq_to_cm(bio.get("ypBQ", 18)))
            self.weight_kg_var.set(snzw_to_kg(bio.get("sNZW", 70)))
            self.birth_year_var.set(birth_y)
            self.birth_month_var.set(int(bio.get("JKLp", 0)) + 1)
            self.birth_day_var.set(int(bio.get("Kswi", 0)) + 1)

            # Style, Potential, Fighting, X-Factors
            style_map = GOALIE_STYLE_NAMES if is_g else SKATER_STYLE_NAMES
            self.style_combo["values"] = [style_map[k] for k in sorted(style_map)]
            st_val = int(stats.get("QgFs", 1 if is_g else 6))
            self.style_var.set(style_map.get(st_val, str(st_val)))
            self.tier_var.set(GROWTH_TIERS.get(int(stats.get("QoMA", 2)), str(stats.get("QoMA", 2))))
            self.letter_var.set(GROWTH_LETTERS.get(int(stats.get("mBef", 2)), str(stats.get("mBef", 2))))
            self.gspd_var.set(GROWTH_SPEEDS.get(int(stats.get("wZsE", 2)), str(stats.get("wZsE", 2))))
            self.fight_var.set(FIGHTING_FREQ.get(int(stats.get("HJqY", 0)), "0 (Никогда)"))
            self._populate_xf_options(is_g, stats)

            # Stats & Categories
            self._base_attrs = {}
            for k, v in self.stat_vars.items():
                val = int(stats.get(k, 75))
                v.set(val)
                self._base_attrs[k] = val
            self._base_cats = {}
            for ck, cv in self.cat_vars.items():
                val = int(stats.get(ck, 75))
                cv.set(val)
                self._base_cats[ck] = val

            ovr = int(stats.get("hFLF", 75))
            self.ovr_var.set(ovr)
            self.target_ovr_var.set(ovr)
            self.ovr_badge.config(text=str(ovr))

            for b in (self.btn_back_portrait, self.btn_copy, self.btn_restore, self.btn_save, self.btn_scale):
                b.config(state=tk.NORMAL)
            self.lbl_status.config(text=f"Открыт профиль {p['full_name']} (p{p['pid']}).", fg="#A3BE8C")
        finally:
            self._suppress_recalc = False

    def _parse_int_prefix(self, s: str, default: int = 0) -> int:
        part = (s or "").strip().split()[0]
        try:
            return int(part)
        except Exception:
            return default

    def _on_attr_changed(self):
        if self._suppress_recalc or not self.auto_recalc_var.get() or not self.selected_player:
            return
        is_g = bool(self.selected_player.get("is_goalie"))
        cur_attrs = {}
        for k, v in self.stat_vars.items():
            try:
                cur_attrs[k] = max(36, min(99, int(v.get())))
            except Exception:
                cur_attrs[k] = 75
        new_cats = compute_cats_from_attrs(cur_attrs, is_g, base_attrs=self._base_attrs, base_cats=self._base_cats)
        style_id = self._parse_int_prefix(self.style_var.get(), 1 if is_g else 6)
        new_ovr = compute_ovr_from_cats(new_cats, is_g, style_id)

        self._suppress_recalc = True
        try:
            for ck, cval in new_cats.items():
                if ck in self.cat_vars:
                    self.cat_vars[ck].set(cval)
            self.ovr_var.set(new_ovr)
            self.ovr_badge.config(text=str(new_ovr))
        finally:
            self._suppress_recalc = False

    def _on_category_changed(self):
        if self._suppress_recalc or not self.auto_recalc_var.get() or not self.selected_player:
            return
        is_g = bool(self.selected_player.get("is_goalie"))
        cats = {}
        for ck, cv in self.cat_vars.items():
            try:
                cats[ck] = max(36, min(99, int(cv.get())))
            except Exception:
                cats[ck] = 75
        style_id = self._parse_int_prefix(self.style_var.get(), 1 if is_g else 6)
        new_ovr = compute_ovr_from_cats(cats, is_g, style_id)
        self._suppress_recalc = True
        try:
            self.ovr_var.set(new_ovr)
            self.ovr_badge.config(text=str(new_ovr))
        finally:
            self._suppress_recalc = False

    def _on_manual_ovr_edit(self):
        if self._suppress_recalc:
            return
        try:
            v = max(40, min(99, int(self.ovr_var.get())))
            self.ovr_badge.config(text=str(v))
        except Exception:
            pass

    def _scale_to_target_ovr(self):
        if not self.selected_player:
            return
        is_g = bool(self.selected_player.get("is_goalie"))
        try:
            target = max(45, min(99, int(self.target_ovr_var.get())))
        except Exception:
            return

        cur_stats = self._collect_stats_dict(is_g)
        scaled = scale_stats_to_target_ovr(cur_stats, is_g, target)
        self._suppress_recalc = True
        try:
            for k, v in self.stat_vars.items():
                if k in scaled:
                    v.set(scaled[k])
            for ck, cv in self.cat_vars.items():
                if ck in scaled:
                    cv.set(scaled[ck])
            self.ovr_var.set(target)
            self.ovr_badge.config(text=str(target))
        finally:
            self._suppress_recalc = False
        self.lbl_status.config(text=f"Все статы масштабированы под OVR = {target}. Нажмите «Сохранить в игру и сейвы».", fg="#EBCB8B")

    def _open_copy_dialog(self):
        if not self.selected_player:
            return
        is_g = bool(self.selected_player.get("is_goalie"))

        def apply_copied(src_p: dict, copy_xf: bool, copy_phys: bool):
            src_st = dict(src_p.get("stats") or {})
            src_bio = dict(src_p.get("bio") or {})
            self._suppress_recalc = True
            try:
                for k, v in self.stat_vars.items():
                    if k in src_st:
                        v.set(int(src_st[k]))
                for ck, cv in self.cat_vars.items():
                    if ck in src_st:
                        cv.set(int(src_st[ck]))
                ovr = int(src_st.get("hFLF", 75))
                self.ovr_var.set(ovr)
                self.target_ovr_var.set(ovr)
                self.ovr_badge.config(text=str(ovr))
                if copy_xf:
                    style_map = GOALIE_STYLE_NAMES if is_g else SKATER_STYLE_NAMES
                    st_val = int(src_st.get("QgFs", 1 if is_g else 6))
                    self.style_var.set(style_map.get(st_val, str(st_val)))
                    self.tier_var.set(GROWTH_TIERS.get(int(src_st.get("QoMA", 2)), str(src_st.get("QoMA", 2))))
                    self.letter_var.set(GROWTH_LETTERS.get(int(src_st.get("mBef", 2)), str(src_st.get("mBef", 2))))
                    self.gspd_var.set(GROWTH_SPEEDS.get(int(src_st.get("wZsE", 2)), str(src_st.get("wZsE", 2))))
                    self.fight_var.set(FIGHTING_FREQ.get(int(src_st.get("HJqY", 0)), "0 (Никогда)"))
                    self._populate_xf_options(is_g, src_st)
                if copy_phys:
                    self.hand_var.set(dict(HAND_OPTIONS).get(int(src_bio.get("GRkp", 0)), HAND_OPTIONS[0][1]))
                    self.height_cm_var.set(ypbq_to_cm(src_bio.get("ypBQ", 18)))
                    self.weight_kg_var.set(snzw_to_kg(src_bio.get("sNZW", 70)))
            finally:
                self._suppress_recalc = False
            self.lbl_status.config(
                text=f"Скопирован профиль статов с {src_p['full_name']} (OVR {src_p.get('ovr', 0)}). Не забудьте сохранить!",
                fg="#EBCB8B",
            )

        CopyStatsDialog(self, self.players, self.teams, is_g, apply_copied)

    def _collect_bio_dict(self, is_goalie: bool) -> dict[str, int]:
        pos_lbl = self.pos_var.get()
        pos_pair = dict(ALL_POSITION_LABELS).get(pos_lbl, (4, 5) if is_goalie else (0, 0))
        return {
            "vjla": int(pos_pair[0]),
            "gkKW": int(pos_pair[1]),
            "AQdN": -1 if is_goalie else self._parse_int_prefix(self.pos2_var.get(), -1),
            "GRkp": self._parse_int_prefix(self.hand_var.get(), 0),
            "sVRt": max(0, min(99, int(self.jersey_var.get()))),
            "ypBQ": cm_to_ypbq(self.height_cm_var.get()),
            "sNZW": kg_to_snzw(self.weight_kg_var.get()),
            "qFnd": max(0, min(255, int(self.birth_year_var.get()) - 1900)),
            "JKLp": max(0, min(11, int(self.birth_month_var.get()) - 1)),
            "Kswi": max(0, min(30, int(self.birth_day_var.get()) - 1)),
        }

    def _collect_stats_dict(self, is_goalie: bool) -> dict[str, int]:
        out: dict[str, int] = {
            "hFLF": max(40, min(99, int(self.ovr_var.get()))),
            "QgFs": self._parse_int_prefix(self.style_var.get(), 1 if is_goalie else 6),
            "QoMA": self._parse_int_prefix(self.tier_var.get(), 2),
            "mBef": self._parse_int_prefix(self.letter_var.get(), 2),
            "wZsE": self._parse_int_prefix(self.gspd_var.get(), 2),
            "HJqY": self._parse_int_prefix(self.fight_var.get(), 0),
        }
        for col in XF_COLS:
            lbl_val = self.xf_vars[col].get()
            xf_id = self._xf_label_to_id.get(lbl_val)
            if xf_id is None:
                xf_id = self._parse_int_prefix(lbl_val, 0)
            out[col] = max(0, min(255, int(xf_id)))
        for ck, cv in self.cat_vars.items():
            out[ck] = max(36, min(99, int(cv.get())))
        for k, v in self.stat_vars.items():
            out[k] = max(36, min(99, int(v.get())))
        return out

    def _save_all(self):
        if not self.selected_player:
            return
        p = self.selected_player
        is_g = bool(p.get("is_goalie"))
        bio_upd = self._collect_bio_dict(is_g)
        stats_upd = self._collect_stats_dict(is_g)
        stat_key = "goalie_stats" if is_g else "skater_stats"

        try:
            from headshot_manager import update_player_ubpc_in_chunk185
            from savedata_sync import record_ubpc_edit, sync_edits_to_all_saves

            self.lbl_status.config(text=f"Сохранение характеристик и OVR для p{p['pid']}...", fg="#EBCB8B")
            self.update_idletasks()

            cnt = update_player_ubpc_in_chunk185(
                pid=p["pid"],
                bio_updates=bio_upd,
                skater_stats=None if is_g else stats_upd,
                goalie_stats=stats_upd if is_g else None,
                game_ids=p.get("game_ids"),
            )
            record_ubpc_edit(
                pid=p["pid"],
                bio=bio_upd,
                skater_stats=None if is_g else stats_upd,
                goalie_stats=stats_upd if is_g else None,
                game_ids=p.get("game_ids"),
            )
            sv_rep = sync_edits_to_all_saves({
                p["pid"]: {
                    "bio": bio_upd,
                    stat_key: stats_upd,
                    "game_ids": list(p.get("game_ids") or []),
                }
            })

            p.setdefault("bio", {}).update(bio_upd)
            p.setdefault("stats", {}).update(stats_upd)
            p["ovr"] = stats_upd["hFLF"]
            self._base_attrs = {k: stats_upd[k] for k in self.stat_vars if k in stats_upd}
            self._base_cats = {k: stats_upd[k] for k in self.cat_vars if k in stats_upd}
            self._apply_filter()
            if self.on_player_bio_updated:
                self.on_player_bio_updated(p)

            sv_cnt = sum(1 for x in sv_rep if x["updated"] > 0)
            self.lbl_status.config(
                text=f"Характеристики {p['full_name']} (OVR {p['ovr']}) сохранены ({cnt} зап., сейвов: {sv_cnt})!",
                fg="#A3BE8C",
            )
            messagebox.showinfo(
                "Готово!",
                f"Анкета и характеристики игрока {p['full_name']} (OVR {p['ovr']}) сохранены в игру!\n"
                f"Обновлено сохранений (RosterCustom / Карьера): {sv_cnt}",
            )
        except Exception as e:
            self.lbl_status.config(text=f"Ошибка сохранения: {e}", fg="#BF616A")
            messagebox.showerror("Ошибка сохранения", str(e))

    def _restore_stats(self):
        if not self.selected_player:
            return
        p = self.selected_player
        if not messagebox.askyesno(
            "Восстановить оригинал",
            f"Сбросить все статы, рейтинг (OVR), X-Factors и анкету игрока {p['full_name']} к заводским значениям из бэкапа?",
        ):
            return
        try:
            from headshot_manager import restore_player_stats_from_backup

            orig_p = restore_player_stats_from_backup(
                pid=p["pid"],
                is_goalie=bool(p.get("is_goalie")),
                game_ids=list(p.get("game_ids") or []),
            )
            p["bio"] = dict(orig_p.get("bio") or {})
            p["stats"] = dict(orig_p.get("stats") or {})
            p["ovr"] = int(p["stats"].get("hFLF", 0))
            self._load_player_into_editor(p)
            self._apply_filter()
            self.lbl_status.config(text=f"Характеристики {p['full_name']} восстановлены к оригиналу.", fg="#A3BE8C")
            messagebox.showinfo("Готово", f"Заводские характеристики и анкета {p['full_name']} восстановлены!")
        except Exception as e:
            self.lbl_status.config(text=f"Ошибка отката: {e}", fg="#BF616A")
            messagebox.showerror("Ошибка восстановления", str(e))

    def _jump_to_portrait(self):
        if self.selected_player and self.on_jump_to_portrait:
            self.on_jump_to_portrait(self.selected_player["pid"])
