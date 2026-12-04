# NHL 24 — Anchorage Kuznechiki project handoff

## Purpose

This document records the NHL 24 PC mod work in `E:\NHL24PC` so another agent can audit it and prepare a careful GitHub commit. It describes current files and observed results; do not treat historical failed experiments as active changes.

## Current outcome

The former Arizona Coyotes (`teamid=22`, `artid=22`) now appear as **Anchorage Kuznechiki** (`KZK`) in the game. The user explicitly confirmed that the team name and abbreviation finally appeared. Main home and away uniforms use the custom designs, correct default selection/order, and the user confirmed the jersey lettering colors and final outline as ideal. The most recent user supplied replacement pant textures were installed to both main uniforms; files passed readback checks, but the latest in-game screenshot after that install has not yet been reported. Earlier pant experiments did not color the away shorts correctly; the current PNG installation is a fresh, separate attempt.

The manager now has a **Кузнечики — формы** tab with a uniform selector and three PNG inputs: jersey, pants, socks. It lists 16 discovered uniform packages. All 48 color-resource bindings were programmatically resolved. UI construction and installation/readback/byte-identical rollback were verified on representative resources. The root `Mod Manager.bat` continues to launch `tools\headshot_manager.py`, which imports and displays the added tab.

## Main project files changed or added

- `tools/headshot_manager.py` — integrates the custom uniforms tab into the existing notebook.
- `tools/kuznechiki_uniform_editor.py` — new Tkinter UI and GUID-based texture installer/rollback.
- `tools/frostbite_tex.py` — texture discovery, decode/encode, Kraken compression, TOC pointer helpers used by the manager (existing project module; verify its Git status before commit).
- `tools/kuznechiki_mod/` — club installer, assets, diagnostics, localization tools, texture scripts and experiments. Review the folder carefully: it contains production scripts as well as temporary probes and experiments.
- `tools/kuznechiki_mod/assets/jerseys/{home,away}_pant_color.png` — user-provided pant textures, now installed to the main home/away game color maps.
- `NHL24_KUZNECHIKI_HANDOFF.md` — this handoff.

`git status --short` at handoff time showed `tools/headshot_manager.py` modified, and `tools/kuznechiki_mod/`, `tools/frostbite_tex.py`, `tools/kit_manager.py`, `tools/kuznechiki_uniform_editor.py` untracked, along with launcher/export items excluded by `.gitignore`. The last visible commit was `9db055e` (player stats/OVR/bio/X-Factor editor). No commit was made during this task.

## In-game customization

- Main home and away jerseys, socks and pants are the RBK/Reebok uniform assets for the substituted Arizona team.
- Home lettering atlas: black letters/names/numbers with bronze outline.
- Away lettering atlas: gold letters/names/numbers with black outline.
- The user confirmed the colors and latest thicker outline looked right and said the jersey task was complete.
- Team selection order/autopick was repaired earlier by aligning uniform row flags/order (`UuZg` and related values) with the working default slots. User confirmed correct default choices and called the order ideal.
- Club arena/logo assets were customized; user screenshots showed Kuznechiki branding on the ice and arena presentation.
- The home/away pant PNGs are now newly installed separately. A rollback TOC snapshot from before this latest attempt is retained at `user/mods_backup/kuznechiki_mod/experiments/pants_new_design_20261204/rollback_good.toc`. This snapshot represents the prior known-good state before installing the new pant PNGs. The same directory also contains `before_attempt.toc`, `changes.json`, and decoded pant readbacks.
- New pant CAS color chunks: home `1081209680` (size `32379`), away `1081242059` (size `33570`), in `game/Data/Gen4b/superbundlelayout/nhl_installpackage_05/cas_10.cas`. TOC resources were verified by decompressing and comparing pixels to the encoded source. In-game visual confirmation is outstanding.

## Team name and abbreviation

The Russian localization is injected by the repack launcher (`ru_text=true`); the active game reads `rus_ru.db` in patched globals Chunk 90. A localization test changed common labels and the user saw the changed labels, confirming the language database was active. Team 22’s profile strings were updated so the player editor showed Anchorage Kuznechiki. Menu and match labels remained blank until the original internal art abbreviation was restored:

- Display abbreviation field (`xsnn`) remains `KZK`.
- Internal/art abbreviation (`rbPR`) was changed back from `KZK` to `PHX`, matching the original Arizona lookup key.
- Localization aliases for PHX/ARZ/ARI/22 map the team to Anchorage/Kuznechiki/KZK.
- User subsequently confirmed that the team name and abbreviation began appearing. Preserve this working key arrangement.

An earlier experiment replaced localization references in historical `TPhA` rows, but did not solve the UI. Current `fix_team_history_refs.py` is therefore not the confirmed solution. The successful user-confirmed change was `rbPR=PHX` while keeping display `xsnn=KZK` and localized strings.

## Uniform manager behavior

The new tab discovers 16 sets (RBK, nineties, adidas, alternate/season sets), each with jersey/pant/sock color resources. Primary RBK Home and Away are placed first. Each control accepts a PNG; blank inputs leave that element unchanged. Installation:

1. Checks that NHL 24/shadPS4 is closed.
2. Reads the selected image, scales/encodes it for the target map dimensions/format, and writes a new compressed CAS chunk.
3. Changes the matching GUID data pointer and any related bundle-stream pointer.
4. Saves the original TOC pointer ranges and source PNG in a timestamped folder under `user/mods_backup/kuznechiki_uniform_editor/`.
5. Decompresses the new chunk and checks that its pixel buffer matches the encoded input.

The rollback button restores the last individual element pointer. It checks that the current pointer still equals the recorded installed pointer before reverting, so it avoids overwriting later unrelated edits. CAS data is append-only; rollback restores TOC pointers and leaves unused appended bytes in CAS.

## Verification already performed

- `python -m py_compile tools/kuznechiki_uniform_editor.py tools/headshot_manager.py` passed.
- Catalog/asset binding audit: 48/48 color maps across 16 packages resolved.
- Tkinter tab instantiated programmatically; 16 choices and three input controls present.
- Sample RBK home pants installation/readback/rollback restored `contentsb.toc` byte-identically.
- Sample modern Adidas home jersey installation/readback/rollback restored `contentsb.toc` byte-identically.
- User-confirmed in-game outcomes across the longer project: main uniform ordering/autopick correct; jersey graphics and lettering colors correct; team name/abbreviation restored by the original PHX art key.
- Not verified in game yet: appearance of the latest replacement pant PNGs.

## Backups and safe handling

Most mod backups live under `user/mods_backup/kuznechiki_mod/experiments/`. Preserve them; do not overwrite or delete. In particular:

- `pants_new_design_20261204/rollback_good.toc` — known-good pre-new-pants TOC.
- `pants_both_png_20261204/` — earlier dual-PNG test and readbacks.
- `team_artabbr_phx_20261204/` — pre-change T3DB and rosters before restoring `rbPR=PHX`.
- `team_history_localization_refs_20261204/` — before historical localization-reference experiment.
- `rbk_outline_final_20261204/`, `rbk_outline_plus_third_20261204/`, `rbk_thicker_outline_20261204/`, `rbk_verified_colors_20261204/` — successive lettering atlas versions.
- `rbk_working_default_before_assets/`, `rbk_confirmed_before_font_pants/`, `rbk_before_replacement/`, `rbk_before_default_switch/` — uniform/order snapshots.
- `scorebug_kzk_hooks/`, `old_name_hud_hooks/` — failed/disabled eboot experiments and original ranges. Do not reapply the crashing HUD hooks without a new, independently validated method.

`game/`, `game-UPDATE/`, `user/`, saves, CAS/TOC binaries and backups are ignored by Git. They are user-specific runtime state and should not be force-added to GitHub. Do not run broad cleanup or reset commands.

## Next steps for Antigravity

1. Inspect the worktree and read this handoff, `tools/kuznechiki_mod/AGENT_INSTALL.md`, the editor module, and `.gitignore`.
2. Preserve active game files and all backups. Do not reset/checkout over the user’s changes.
3. Run only source-level checks needed to review the code. Avoid adding generated `.pyc`, caches, temporary PNGs or ignored game binaries.
4. Review the new manager for UI/runtime issues, especially texture resolution for alternate-format resources and rollback journals. The 48-resource audit verified discovery, while representative installs verified writing and rollback.
5. If the user later reports a visual issue, keep `rollback_good.toc` as the recovery point and compare game screenshots before changing more assets.
6. Prepare a focused Git commit containing the intended source and distributable asset files only. Inspect staged diff and repository ignore rules. Do not push to GitHub or publish without explicit user authorization in that later task.

## Important caveat

This folder is a game installation, not a clean source-only repository. The active runtime files contain extensive mod changes that are intentionally ignored by Git. A clean Git commit documents and distributes the manager/source assets; it does not by itself reproduce every active binary game modification on another NHL 24 installation.

## Latest jersey refresh — 2026-12-04

At the user's request, replaced the main RBK home/away jersey color textures using `Downloads/home_jersey_color_2048_new.png` (home) and `Downloads/Хоккейная UV-текстура «Кузнечики»_new.png` (away). Both installs passed compressed-buffer readback and TOC readback through `kuznechiki_uniform_editor.install`. Source asset PNGs in `tools/kuznechiki_mod/assets/jerseys/` were updated after successful installs. Prior asset PNGs and a manifest are in `user/mods_backup/kuznechiki_mod/experiments/jersey_refresh_20261204_104031_051838/`. Pointer rollback journals: home `user/mods_backup/kuznechiki_uniform_editor/20261204_104043_cec9b276`, away `user/mods_backup/kuznechiki_uniform_editor/20261204_104057_ae4a0aa4`. Visual confirmation in game is pending for these latest jerseys.
