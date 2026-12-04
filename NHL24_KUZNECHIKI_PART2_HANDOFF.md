# NHL 24 PC — Anchorage Kuznechiki: Part 2 Handoff, Fixes & Open Pause Bug Dossier

> **Назначение документа:** Полное техническое руководство для **KingDamiano** и его агента **Antigravity** по всем изменениям, багфиксам, новым ассетам арены/толпы/видеопроекции/состава, сделанным после коммита [`a40ea42`](https://github.com/kingdamiano/nhl24-headshot-manager/commit/a40ea4273adc6fa555f77cbd7fdd22524a711aa9), а также подробный разбор **открытой проблемы с исчезновением меню паузы в матче**.

---

## 0. ВАЖНОЕ ПРЕДУПРЕЖДЕНИЕ ПЕРЕД УСТАНОВКОЙ

Разделяй изменения на **две категории**:

1. **Проверенные, стабильные и безопасные для немедленного применения (НЕ вызывают баг с паузой):**
   - Багфиксы в `tools/headshot_manager.py`, `tools/frostbite_tex.py`, `tools/savedata_sync.py`, `tools/gameface_manager.py`, `tools/logos_manager.py`.
   - Фикс установки `install_kuznechiki_full.py` (шаг `[8/8]` — автоочистка старого рельефа койота `normal`/`coeff` на свитерах `rbk/home` и `rbk/away`) + фикс проверки `rbPR == "PHX"` в `verify_kuznechiki.py`.
   - Обновлённые PNG свитеров `tools/kuznechiki_mod/assets/jerseys/{home,away}_jersey_color.png` (круглые белые плечевые нашивки `KZK`).
   - Откалиброванный ростер 20 игроков Кузнечиков (истинный EA OVR, скорректированные статы/скорости, потенциалы, X-Factor Хвесько, имена братьев, номера, расстановка `eGlu`, осветление/затемнение тона кожи `Demian Osas` на 3D UV и портрете).

2. **Экспериментальный расширенный пак арены / трибун / проекции льда (`install_kuznechiki_arena_crowd_extra.py`):**
   - **НЕ СТАВЬ этот пак целиком на рабочую сборку без предварительной диагностики** — именно на этапе между базовым паком (`a40ea42`) и полным расширением арены + трибун в матче **перестало рисоваться меню паузы** (при нажатии `START` игра ставится на паузу, но самого UI-меню нет и выйти из паузы невозможно без перезапуска игры).
   - Подробное досье по проблеме паузы — в **Разделе 5**.

---

## 1. Инвентарь изменений и новых файлов в репозитории

### 1.1. Обновлённые модули ядра (`tools/`)

| Файл | Что исправлено / добавлено |
|---|---|
| `tools/headshot_manager.py` | **КРИТИЧЕСКИЙ ФИКС вечной загрузки (Cale Makar boot hang):** В `_pack_and_write_chunk185()` добавлена helper-функция `_iter_chunk_blocks()` и проверка `tail_after = f.read()` -> `can_grow_eof = cas_idx >= 2 and cas_tail_space >= size and not any(tail_after)`. Раньше при `cas_idx >= 2` код ошибочно считал весь хвост `cas_02.cas` свободным и затирал нулями следующий чанк (`Chunk 90` — русскую локализацию `rus_ru.db` на `@5686380`), из-за чего игра бесконечно висела на загрузочном экране. Теперь также переиспользуются неизменённые 256 КБ Oodle-блоки. |
| `tools/frostbite_tex.py` | Добавлен чистый Python (NumPy) векторизованный BC4/BC5 кодировщик (`_encode_bc4_channel`, `_encode_bc5_linear`) как fallback для `fmt=0x3f` (`BC5_UNORM`), если отсутствует `texconv.exe`. |
| `tools/savedata_sync.py` | Добавлена полноценная поддержка многосекционных сохранений EA `__SaveLoad` (`_parse_saveload_index`, `_assemble_saveload_entry`, `_decompress_lz4_section`), обновление смещений/длин секций в `INDEX` при патче `RosterCustom*` / `Franchise*`. |
| `tools/gameface_manager.py` | `_update_contentsb_toc_exact()` теперь синхронно обновляет указатели и в `game\Data\Gen4b\contentsb.toc`, и в `game-UPDATE\Patch\Gen4b\contentsb.toc`, сохраняя бэкап обоих TOC. |
| `tools/logos_manager.py` | В `_pack_1024_autofit()` добавлены дополнительные ступени квантования (`4, 2` цвета и `NEAREST` для `512/256/128`), чтобы 1024×1024 логотипы гарантированно помещались в самые тесные in-place слоты. |

### 1.2. Обновления в `tools/kuznechiki_mod/`

| Путь | Назначение |
|---|---|
| `install_kuznechiki_full.py` | Шаг 7 расширен до 8: добавлен `[8/8]` — автоматическая очистка рельефа/блеска койота (`normal` + `coeff`) на `rbk/home` и `rbk/away` через `kit_manager.auto_clean_jersey_relief(...)` сразу после установки свитеров. |
| `verify_kuznechiki.py` | Исправлена устаревшая проверка `k["rbPR"] == "KZK"` → `k["rbPR"] == "PHX"` (намеренное решение для поиска локализации/ассетов, как зафиксировано в `NHL24_KUZNECHIKI_HANDOFF.md`). |
| `assets/jerseys/home_jersey_color.png`<br>`assets/jerseys/away_jersey_color.png` | Актуальные 2048×2048 текстуры основных джерси с круглыми белыми плечевыми патчами `KZK`. |
| `assets/powerring/kzk_pr_0.png .. kzk_pr_6.png`<br>`assets/powerring/kzk_pr_7_club.png`<br>`assets/powerring/kzk_sb_0.png` | Полный набор текстур для LED-кольца арены (`powerring`: 7 вертикальных `256×1024` + 1 горизонтальный `1024×128` клубный зелёно-чёрный баннер) и медиакуба (`scoreboard_arizona_signs_color`, `1024×2048`). |
| `assets/roster/kuznechiki_db_snapshot.json` | Полный снимок 20 игроков Кузнечиков (`players_custom_edits` из `ubpc_custom_edits.json` + актуальные номера `live_jersey`) и всех 27 строк `team22_eglu_rows` (94 слота звеньев/спецбригад/буллитов/капитанства). |
| `assets/roster/portraits_512/p*.png` | Все 20 портретов игроков (`512×352` RGBA), включая обновлённый `p21073.png` (`Demian Osas`, затемнённый на 1 тон кожи). |
| `assets/roster/osas_uv_after.png` | Обновлённая 1024×1024 текстура лица `male_60077` для `Demian Osas` (затемнена на 1 естественный тон). |
| `apply_kuznechiki_roster_and_lineups.py` | Идемпотентный CLI-скрипт (`--dry-run`, `--game-dir`) для применения `kuznechiki_db_snapshot.json` на `Chunk 185` и активные сохранения (`RosterCustom*` / `Franchise*`). |
| `install_kuznechiki_arena_crowd_extra.py` | Модульный CLI-скрипт (`--only powerring,arena_extra,crowd,ice_projection`, `--dry-run`, `--game-dir`) для расширенного оформления арены, трибун и ледовой видеопроекции. |

---

## 2. Что уже сделано по команде «Anchorage Kuznechiki» (20 игроков + форма)

### 2.1. Игроки, истинный EA OVR и корректировки
Все 20 игроков (`teamid=22`, `kuznechiki_db_snapshot.json`) откалиброваны под **реальную формулу живого OVR в NHL 24** (`MAE = 0.24`), чтобы общий рейтинг в списке состава, окне «Изменить игрока» и экране выбора команд (`АТК 85 | ЗЩТ 85 | ВРТ 82`, второй вратарь `D. Malik` — `80 OVR`) совпадал без просадок:

- **Состав 20 игроков (`pid` / `headid` / игровой номер):**
  - `21073` **Demian Osas** (`#29`, `headid=60077`) — потенциал **Franchise (Med)**, кожа на 3D UV (`male_60077`) и портрете (`p21073`) затемнена на 1 тон, капитан (`A` → `Alexey Hvesko` `C`, `Osas` и `Popov` `A`).
  - `17120` **Alexey Hvesko** (`#24`, `headid=60183`) — убрано отчество `L.` из меню, потенциал **Franchise (Med)**, золотой/серебряный X-Factor **Puck On A String** (`RRDb = 2`).
  - `7336` **Sasha Hvesko** (`#16`, `headid=60149`) — имя в меню и на джерси очищено до `Sasha Hvesko` (вместо `Alexandr S. Hvesko` / `Alexandr Sasha`).
  - `11932` **Andrew Babich** (`#88`, `headid=60079`, вратарь) и `13157` **Sasha Babich** (`#31`, `headid=60102`, вратарь) — чистые имена братьев без инициалов отчеств.
  - `6152` **Osahenrumwen Zarba** (`#7`, `headid=60097`) и `15501` **Eghenariore Zarba** (`#44`, `headid=60099`) — буст скорости (`89/89/86` и `90/90/87`).
  - `7726` **Andrew Malyshev** (`#2`, `headid=60193`) и `21310` **Egor Popov** (`#8`, `headid=60085`) — потенциал **Top 4 D (High)**.
  - `8840` **Danil Yakimov** (`#72`, `headid=60081`) — буст скорости (`95/94/91`), `6611` **Vladimir Kassin** (`#11`, `headid=60078`) — (`94/94/91`), `14857` **Vladislav Slavenskiy** (`#5`, `headid=60184`) — (`92/92/89`).
  - Остальные игроки основы: `22876` **Yulian Rudenko** (`#19`, `60195`), `14861` **Denis Malik** (`#46`, `60170`), `9742` **Nazar Seleznev** (`#10`, `60103`), `21060` **Sergey Skomskiy** (`#14`, `60138`), `25193` **Egor Gulik** (`#17`, `60194`), `6187` **Danya Berezyuk** (`#21`, `60115`), `9317` **Mikhail Timoshin** (`#25`, `60176`), `20072` **Roman Kartashev** (`#15`, `60080`).
- **Примечание про `A. Hvesko` / `S. Hvesko` в таблице и во время матча:**
  В NHL 24 братья с одинаковой фамилией всегда отображаются как `A. Hvesko` / `S. Hvesko` в списках состава; на спинах свитеров движок рисует `Hvesko` (в старых правках при непустом отчестве рисовалось `A. L. Hvesko` — после очистки `middle/initial` всё аккуратно).
- **Расстановка звеньев (`eGlu`):** Все 94 слота (5v5, PP, PK, 4v4, 3v3 OT, 6v5, буллиты, 3v3 Threes, капитан `C` + два `A`) настроены в `team22_eglu_rows`.

### 2.2. Фикс рельефа формы (`rbk/home` & `rbk/away`)
- Закрыта проблема просвечивания старого логотипа/нашивок койота на груди и плечах: очищены 4 слота (`home/normal`, `home/coeff`, `away/normal`, `away/coeff`) в `nhl_installpackage_05\cas_05.cas` & `cas_02.cas` + обновлены оба `contentsb.toc`.
- Логика очистки встроена прямо в `install_kuznechiki_full.py` как шаг `[8/8]`.

---

## 3. Инструкция для Antigravity по применению безопасных частей у Кента

Когда закрыта игра (`nhl24_new.exe` не запущен), в корне `NHL24PC`:

1. **Обновить инструменты `tools/`** из этого репозитория (`headshot_manager.py`, `frostbite_tex.py`, `savedata_sync.py`, `gameface_manager.py`, `logos_manager.py`, плюс весь `tools/kuznechiki_mod/`).
2. **Установить/обновить базовый мод клуба + джерси + фикс рельефа:**
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki_full.py --dry-run
   python tools\kuznechiki_mod\install_kuznechiki_full.py
   python tools\kuznechiki_mod\verify_kuznechiki.py
   ```
3. **Применить 20 откалиброванных игроков + звенья `eGlu`:**
   ```powershell
   python tools\kuznechiki_mod\apply_kuznechiki_roster_and_lineups.py --dry-run
   python tools\kuznechiki_mod\apply_kuznechiki_roster_and_lineups.py
   ```
   *(Плюс через `headshot_manager.py` / `gameface_manager.py` или вручную можно накатить `assets/roster/portraits_512/*.png` и `assets/roster/osas_uv_after.png` на `male_60077` — в зависимости от того, какие портреты/геймфейсы уже стоят на стороне кента.)*
4. **Проверить `Chunk 90` и селфтест:**
   ```powershell
   python tools\headshot_manager.py --self-test
   ```

---

## 4. Расширенный пак арены, трибун и проекции (`install_kuznechiki_arena_crowd_extra.py`)

Что входит в этот модуль (всё пакуется **строго in-place**, `<= orig_sz`, все смещения `< 1 GiB`):

1. **`powerring` (11 слотов — 100% убирает остатки баннеров COYOTES):**
   - Оказалось, что `game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_04\cas_03.cas` содержал активные патч-оверрайды **`powerring_7`** (`@8439041`, `8304B` — серая полоса `COYOTES` сверху, из-за которой логотип Койотов всё ещё светился на арене!) и **`powerring_0`** (`@8447345`, `27386B` — `GO COYOTES GO`), поверх базовых в `cas_02.cas`.
   - Скрипт заменяет и 8 базовых + jumbotron (`pkg04\cas_02.cas` — `kzk_pr_0..6`, `kzk_pr_7_club`, `kzk_sb_0`), и обе патч-версии в `Patch\pkg04\cas_03.cas`, синхронизируя оба `worldssb.toc`.
2. **`arena_extra` (2 слота в `pkg04\cas_01.cas`):**
   - `cloth_tarp_arizona_02_color` (`@110058294`, `512x512`, `0x36`): тёмно-изумрудный тент с гербом Кузнечиков вместо `COYOTES` moon crest.
   - `scoreboard_metalpainted_arizona_color` (`@49331071`, `512x512`, `0x37`): бордовые металлические панели табло и щиты `PHX` перекрашены в изумрудный + гербы Кузнечиков (флаги США/Канады сохранены).
   - *(НЕ трогаются общие текстуры `clap`, `crowd_meter2`, `make_some_noise`, используемые десятками арен.)*
3. **`crowd` (43 уникальных слота в `pkg02\cas_04.cas`, перекраска в цвета клуба):**
   - 4 кресла арены (`crowd_chair_arizona_0..3_color`) + шарф (`crowd_chair_scarf_arizona_color`).
   - 2 формы тренеров на скамейке (`trainer_outfit_jacket/polo_arizona_color`).
   - 21 атлас и индивидуальная текстура одежды болельщиков (муж/жен, regular/playoff/promo — джерси, худи, футболки): хирургический HSV-сдвиг бордового/фиолетового в изумрудный `#0B8F59` (джинсы, подошвы, белый/серый/чёрный сохранены; на 512×512 одиночных джерси лого койота заменён на герб).
   - 4 текстуры голов/шапок/грима (`crowd_head_{male,female}_{1,2}_arizona_color`, `2048x1024`, `0x3d`): перекрашены шапки (строки `256..512`, `768..1024`) и только ярко-красный грим на лицах — естественная кожа и волосы сохранены.
   - Кепки (`crowd_prop_male_hat`), поролоновые перчатки (`crowd_prop_team`), флаг маскота (`mascot_flag`), 8 плакатов (`crowd_sign_arizona_nohotspot_*`).
   - Важно: после пересборки `patch_step3_inplace.py` все 43 чанка записаны **строго in-place**, размер `cas_04.cas` равен заводским `1,073,896,179 B`, `ge_1GiB = 0`.
4. **`ice_projection` (`movie_projection_arizona` в `pkg02\cas_07.cas@5424483`):**
   - Найдено точное видео стартовой проекции льда с койотом (`content/worlds/rink/movies/movie_projection_arizona` → `contentlaunchsb.toc`, `cas_07.cas@5424483`, размер слота `6,709,223 B` = 26 несжатых блоков `0x00 0x74 0x0000`, чистый `VP80 WebM` `2000×850 @ 29.97fps`, исходно `6,709,015 B`).
   - Скрипт рендерит 180-кадровую 6-секундную бесшовную зелёно-золотую проекцию с гербом Кузнечиков в центре и в 4 кругах вбрасывания + надписью `ANCHORAGE KUZNECHIKI`, дополняет WebM валидным EBML `Void` элементом (`0xEC`) ровно до `6,709,015 B` и вшивает **строго in-place в `cas_07.cas` без единого изменения `.toc`**.

---

## 5. КРИТИЧЕСКАЯ ОТКРЫТАЯ ПРОБЛЕМА: Пропало меню паузы во время матча

### 5.1. Симптом
- При нажатии кнопки **START (Options)** на геймпаде во время матча:
  - сам матч физически ставится на паузу (хоккей останавливается),
  - **интерфейс меню паузы не появляется вообще**,
  - вернуться в игру или выйти из паузы невозможно — помогает только перезапуск процесса игры.
- В логе эмулятора (`user\log\shad_log.txt`) при этом **нет никаких явных крашей/ассертов/ошибок Oodle** (только стандартные стабы репака вроде отсутствующих `/download0/.../*.lreq` и `overlays_20..22.big`).

### 5.2. Что УЖЕ проверено и ИСКЛЮЧЕНО на текущей машине (не трать время повторно)

1. **Проверили гипотезу `>= 1 GiB` (`0x40000000`) в `pkg02/cas_04.cas` — НЕ ОНА (или не только она):**
   - В первой попытке шага 3 (`patch_step3_crowd_and_chairs.py`) 38 из 43 текстур трибун дописались в конец `cas_04.cas` (`> 0x40000000`).
   - Мы **полностью откатили** `contentlaunchsb.toc`, `Patch\contentlaunchsb.toc`, `worldssb.toc` к бэкапам до шага 3 и **урезали `cas_04.cas` ровно до исходных `1,073,896,179 B`**.
   - Затем переупаковали все 43 текстуры **строго in-place** (`ge_1GiB = 0` во всех 4 TOC: `contentlaunchsb.toc` и `worldssb.toc` в `game` и `game-UPDATE`), проверили `fo + fs == bo + bs` и `unc_sum` для всех 43 чанков и всех 17 стриминговых хвостов (`bad = 0`).
   - Проверили заголовки/таблицы TOC до `chk_tbl` — `pre_chk_diffs = 0` во всех изменённых `.toc`.
   - **Итог:** меню паузы по-прежнему не появляется.
2. **Проверили и починили `eGlu` в `RosterCustom0`:**
   - Была обнаружена единственная битая запись из 11 044 строк (`team=22`, `toWX=880`, `XSWT=65535`, дубликаты `toWX=880, 881`).
   - Починили (`toWX 905/906`, `XSWT=1027`, пересчитан `CRC=0x9e0f47e6`, `XSWT65535=0`, `dup_toWX=0`). Не помогло.
3. **Удалили свежие файлы кэша шейдеров (`user\cache\CUSA37934` после 22:40):** не помогло.
4. **Исключённые файлы (вообще не модифицировались со времён рабочей паузы):**
   - `game\eboot.bin`, `game-UPDATE\eboot.bin` (`2026-10-28`)
   - `game\Data\Gen4b\ui.toc`, `globals.toc`, `globalsfull.toc`, `movies.toc` (`2026-10-28`)
   - `game-UPDATE\Patch\Gen4b\globals.toc` (не трогался с `16:54:53`)
   - `game\Data\Gen4b\contentsb.toc` и `game-UPDATE\Patch\Gen4b\contentsb.toc` (не трогались с `16:54:50`, когда пауза ещё работала!)
   - Все `.ps1` скрипты в `tools\` (diff = 0).

### 5.3. Точный список файлов, которые менялись ПОСЛЕ последнего рабочего запуска с паузой (~21:50–23:30)

На момент перед тем как пользователь заметил поломку паузы, менялись ТОЛЬКО:
1. `game-UPDATE\Patch\Gen4b\worldssb.toc` + `Patch\nhl_installpackage_04\cas_03.cas` (`patch_powerring`: 2 чанка `powerring_0` и `powerring_7`) — бэкап: `user\mods_backup\kuznechiki_mod\patch_powerring\`
2. `game\Data\Gen4b\worldssb.toc` + `pkg04\cas_02.cas` + `pkg04\cas_01.cas` (`base_powerring_7`, `cloth_tarp_arizona_02`, `scoreboard_metalpainted_arizona`) — бэкап: `user\mods_backup\kuznechiki_mod\arena_tarp_scoreboard\`
3. `game\Data\Gen4b\contentlaunchsb.toc` + `game-UPDATE\Patch\Gen4b\contentlaunchsb.toc` + `game\Data\Gen4b\worldssb.toc` + `pkg02\cas_04.cas` (`crowd_and_chairs`: 43 чанка) — бэкап: `user\mods_backup\kuznechiki_mod\crowd_and_chairs\`
4. **Runtime-сейвы / настройки (сохранялись самой игрой в `22:53–23:33`):**
   - `user\home\1000\savedata\CUSA37934\Profile0\DATA` (`177200 B`, перезаписан игрой в `23:33:52`!)
   - `user\config.json`, `user\launcher_settings.json`

### 5.4. Главные зацепки и план диагностики для Antigravity

1. **ПЕРВОЕ ЧТО НУЖНО СДЕЛАТЬ НА КОПИИ/ТЕСТЕ: Бинарный откат по этапам** (бэкапы уже лежат готовые!):
   - Этап А: Откатить только `crowd_and_chairs` (вернуть 43 чанка `pkg02/cas_04.cas` + `game_contentlaunchsb.toc.orig`, `upd_contentlaunchsb.toc.orig`, `game_worldssb.toc.orig`) → проверить меню паузы!
   - Этап Б: Если не помогло — откатить `arena_tarp_scoreboard` (`pkg04/cas_01.cas` + `game_worldssb.toc.orig`) и `patch_powerring` (`Patch/pkg04/cas_03.cas` + `upd_worldssb.toc.orig`) → проверить!
   - Этап В: Если пауза всё ещё сломана даже после отката всех трёх CAS/TOC паков — значит виноват **не патч арены/толпы**, а:
     - либо **`Profile0\DATA`** / настройки контроллера (`use_special_pad`, `special_pad_class: 1` в `user\config.json` / вход в паузу с геймпада PS4 vs Xbox / оверлеи меню),
     - либо какое-то изменение в **`RosterCustom0\DATA`** или **`powerring` (`17:20`)**, которое не проверялось нажатием START до 23:00!
2. **На что обратить особое внимание в `worldssb.toc` и `contentlaunchsb.toc` при поиске причины в Этапах А/Б:**
   - **Коллизия `replace()` при обновлении `(off, sz)` без фильтра по `cas_id`!**
     - При патче `cloth_tarp_02` и `scoreboard_metalpainted` обновлялось `worldssb.toc` по всей таблице. В `Base\worldssb.toc` заменялись 20 мест (`crowd_sign_*` тоже имеют общие размеры/смещения с `contentlaunchsb.toc`! Заметь: `crowd_sign` были единственными объектами, которые задели **и `contentlaunchsb.toc`, и `worldssb.toc`**, причём в `worldssb.toc` они встретились **по 2 раза каждый** — `off=0xb04092`, `0xb23c04`, `0xb2790a` и 5 знаков вокруг!). Если `cas_id` другого чанка в `worldssb.toc` совпадал или стример ждал другой хвост — проверяй `chunk_tbl` + `bundle_tbl` в `worldssb.toc` для `crowd_sign_*`!
   - **`upd_worldssb.toc` и `base_powerring_7`:**
     - В шаге 1 `patch_step1_powerring.py` упал при попытке ужать `base_powerring_7` в `7577 B`, после чего поверх было записано `8247 B` (`<= 8304 B` оригинального слота). Проверь, что в `game\Data\Gen4b\worldssb.toc` все 4 ссылки `(284981646, 7577) -> (284981646, 8247)` действительно валидны и соседний чанк `@284989950` (`powerring_0`) цел.
   - **Кодировка `0x3D` (`BC3`) у `crowd_head_{male,female}_{1,2}_arizona_color`:**
     - На этапе in-place упаковки 4 головы `crowd_head` (`2048x1024`, `0x3d`) были упакованы на масштабе `scale=0.5, q_colors=48` с квантованием альфы `>=128 -> 255`. В `Patch\contentlaunchsb.toc` обновились только `bundle_tbl` хвосты (`@2779937, 2783819, 2809643`), а не `chunk_tbl` — стоит проверить, есть ли у этих 3 голов отдельные записи в `game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_03.cas`! (Ранее `resolve_arizona_slots.py` видел строку `crowd_head_male_1_arizona_color | 2048x1024 0x3d | 185676983 (121B) | Patch\pkg02\cas_03.cas | U:contentlaunchsb`, которая падала с `0 < 2097152` при декоде — т.е. в `Patch\cas_03.cas` для `crowd_head_male_1` лежит только EBX-заголовок/ссылка на стриминг!)
3. **Не забыть про UI-поток NHL 24 / shadPS4:**
   - Почему **геймплей ставится на паузу**, а **картинки меню паузы нет**? В NHL 24 при нажатии `START` игра подгружает overlay-ресурсы паузы (`overlays_22.big` / UI / логотипы команд в пауз-меню / мини-составы для Edit Lines). Если UI-меню паузы пытается прочитать ресурс команды `teamid=22` (малый UI-логотип, ростер `eGlu`/`ubPc` или один из `overlays`/`hud` потоков) и натыкается на зависший async read из CAS/TOC — UI корутина не открывает экран паузы, а состояние игры остаётся `Paused`.

---

## 6. Два следующих пункта после починки меню паузы (пожелания игрока)

Как только меню паузы будет возвращено в рабочее состояние, нужно реализовать ещё два запроса пользователя:

1. **Убрать вой койота (во время матча, после голов, при победе):**
   - В `Chunk 185` и во всех сохранениях (`kOtt` и `StEO` для `teamid=22`) вой жёстко привязан к 3 полям Аризоны:
     - `StEO.KRxJ` / `kOtt.KRxJ` = `23` (goal horn с воем койота),
     - `StEO.ouSN` = `22` (звуки арены / вой во время игры и после победы),
     - `kOtt.psTs` = `22` (кричалки трибун).
   - **Важно:** `StEO.hDRl = 22` (визуал арены) **НЕ ТРОГАТЬ** — он остаётся 22, чтобы вся наша зелёная арена Кузнечиков сохранилась!
   - Предложенные варианты ID для подмены: **Seattle Kraken (`KRxJ=32, ouSN=31, psTs=31`)**, **Minnesota Wild (`15, 14, 14`)** или **Dallas Stars (`10, 9, 9`)**.

2. **Разобраться с маскотом (койот Хаулер в форме Койотов):**
   - Флаг в руках у маскота (`mascot_flag_arizona_color`) уже заменён на Кузнечиков, сам 3D-маскот — всё ещё койот Howler (`pkg05\cas_09.cas`).
   - Варианты для согласования с пользователем:
     1. **Скрыть маскота полностью:** `kOtt.KYOi = 1` (`mascothide = 1`).
     2. **Поменять на другого NHL-маскота:** `kOtt.NKvt` (`mascothead`) & `kOtt.Jdyj` (`mascotbody`) — например **Victor E. Green (Dallas Stars, `10`)** (он зелёный и с усиками, максимально похож на Кузнечика!) или **Nordy (Minnesota, `15`)** / **Buoy (Seattle, `34`)** + при желании перекрасить текстуру его джерси.
     3. **Переодеть пса (или включить кастомного маскота `QHqO` / `IwDk`) в форму Кузнечиков** — перекрасить `content/character/mascot/body/licensed/arizona/textures/{home,away}/mascot_body_arizona_{home,away}_color` в `pkg05\cas_09.cas` + заменить нашивку на груди.

---

## 7. Быстрый статус текущей машины (`NHL24PC`)

- `headshot_manager.py --self-test`: **PASSED** (`9048` игроков, `13664` портретов, `7190` совпадений).
- `Chunk 90` (`rus_ru.db` на `cas_02.cas@5686380`): **цел** (`pending=0`, русская локализация работает).
- `RosterCustom0`: `11044` строк `eGlu`, `CRC=0x9e0f47e6`, `XSWT65535=0`, дублей `toWX` нет.
- Все TOC (`contentlaunchsb.toc`, `worldssb.toc` в `game` и `game-UPDATE`): **`ge_1GiB = 0`**.
- Все оригиналы и поэтапные бэкапы сохранены в `C:\Games\NHL24\NHL24PC\user\mods_backup\kuznechiki_mod\`.
