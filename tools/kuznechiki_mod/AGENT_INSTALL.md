# Инструкция по установке мода «Anchorage Kuznechiki» (NHL 24 PC)

Этот пакет полностью заменяет клуб **Arizona Coyotes** (`teamid=22`, `artid=22`, `arenaid=22`, `ahlaffiliate=64`) на **Anchorage Kuznechiki** (`KZK`, арена `Kuznechiki Arena`, `Anchorage, AK`).

Установщик работает динамически с локальными `.cas` / `.toc` файлами: **не перезаписывает** `mods.ps1`, портреты, геймфейсы и ростер, а перед любыми изменениями автоматически создаёт `.orig` бэкапы.

---

## 1. Структура файлов для переноса

Скопируй в папку `NHL24PC\tools\` следующие файлы и директории:

- `tools/kuznechiki_mod/` — весь каталог целиком (`assets/`, `team_config.json`, `install_kuznechiki.py`, `verify_kuznechiki.py`, `build_arena_assets.py`, `AGENT_INSTALL.md`)
- `tools/frostbite_tex.py`
- `tools/kit_manager.py`
- `tools/bc3_encoder.py`
- `tools/headshot_manager.py`
- `tools/logos_manager.py`
- `tools/savedata_sync.py`
- `tools/texconv.exe`

*(Предполагается, что в корне `NHL24PC` уже лежат базовые библиотеки, включая `oo2core_9_win64.dll` и Python-окружение с `numpy`, `Pillow`, `pyswizzle`, `texture2ddecoder`.)*

---

## 2. Быстрая установка «из коробки» (рекомендуется для слияния с модами на лица/портреты)

Единый установщик **не трогает** `eboot.bin`, геймфейсы, портреты и текстуры лиц игроков — он динамически дописывает ресурсы клуба `teamid=22` поверх текущей игры:

1. **Проверить окружение и привязки без изменения файлов (`--dry-run`):**
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki_full.py --dry-run
   ```

2. **Установить всё целиком в один запуск** (UI-логотипы, центральный круг, 13 текстур арены, базу `teamid=22` с `rbPR=PHX` / `xsnn=KZK` и порядком `RBK`-форм `UuZg`, русскую локализацию `rus_ru.db`, новые `RBK` свитеры/шорты/гамаши и `RBK`-шрифты):
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki_full.py
   ```
   *(Закройте игру / shadPS4 перед запуском. Для другого каталога игры передайте `--game-dir "D:\Games\NHL24PC"`.)*

---

## 3. Ручные команды модульного установщика (отладка / откат)

Запускай из корня игры (`NHL24PC`):

1. **Проверить текущее состояние клуба (`tid=22`) и наличие бэкапов:**
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki.py --status
   ```

2. **Установить мод полностью:**
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki.py --install
   ```
   Если игра лежит в другом каталоге, можно явно указать `--game-dir "D:\Games\NHL24PC"`.

3. **Выборочная установка отдельных модулей (`--only`):**
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki.py --install --only ui_logos,ice_logos,db,arena,jerseys,eboot
   ```
   Доступные модули:
   - `ui_logos` — 21 UI-слот `t22` (3D левый/правый, 2D, моно, HUT) в `pkg02/cas_01.cas`
   - `ice_logos` — логотипы на льду и форме (`arizona`, `arizona2`, `arizona3`: цвет, альфа, реколор, `BC5 normal`, `coeff`, строго in-place `< 1 GiB`)
   - `db` — таблицы `Chunk 185` (`kOtt`, `StEO`, `vzos`, `xjgw`, `hHbv`, `TPhA`) и активные сейвы/ростеры (`RosterCustom*`, `Franchise*` в `savedata`) с пересчётом T3DB CRC32
   - `arena` — 13 текстур арены строго in-place `< 1 GiB` (`banner_roof`, `banner_branding`, `cloth_tarp`, `logos_conference`, `scoreboard`, `wall_branding`, `entrance_logo`, `entrance_glow`, `metal_painted`)
   - `jerseys` — очистка рельефа кайота на `normal`/`coeff` свитеров + установка наклейки на выездной шлем и пользовательских форм
   - `eboot` — патчи в `game-UPDATE\eboot.bin` (`0x4DD4D3A` для `kOtt`, `0x832EEC4` и `0x8332428` для аббревиатуры `KZK` на табло матча)

4. **Проверить целостность после установки (round-trip декодирование и CRC32):**
   ```powershell
   python tools\kuznechiki_mod\verify_kuznechiki.py
   ```

5. **Полностью откатить мод к исходной Arizona Coyotes:**
   ```powershell
   python tools\kuznechiki_mod\install_kuznechiki.py --restore
   ```
   Откат восстанавливает только затронутые слоты и записи `tid=22` в `Chunk 185`, не затрагивая остальные моды и сохранения.

---

## 3. Свои формы (Home / Away)

- Готовые нарисованные PNG можно положить в `tools/kuznechiki_mod/assets/jerseys/` с именами:
  `home_jersey_color.png`, `away_jersey_color.png`, `home_pant_color.png`, `away_pant_color.png`, `home_sock_color.png`, `away_sock_color.png`, `home_helm_color.png`, `away_helm_color.png` — после чего снова выполнить `--install --only jerseys`.
- Либо открыть `Mod Manager.bat` → вкладка **«Форма (Клуб)»**, выгрузить UV-шаблоны с разметкой (`*_UV_GUIDE.png`), посмотреть 2D-превью спереди/сзади и загрузить текстуры прямо из интерфейса.

---

## 4. Игроки и режим карьеры (Franchise)

Скрипт не меняет состав игроков (`ROSTER`) автоматически. Перед началом новой карьеры в меню игры перенеси нужных игроков в заменённую команду (**Anchorage Kuznechiki**) вручную — контракты, драфт-пики и фарм-клуб (`Tucson Roadrunners`, `ahlaffiliate=64`) сохраняются корректно.
