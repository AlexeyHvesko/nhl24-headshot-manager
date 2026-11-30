# NHL 24 Headshot Manager

Инструмент для замены портретов игроков в **NHL 24 PC** (формат EA Sports `.cas`/`.toc`).

## Возможности

- 🖼 **Редактор кадрирования** — drag & zoom, карточка-оверлей (512×352)
- 🏒 **Фильтр по лиге и команде** — два каскадных дропдауна + поиск по имени
- 📦 **Установка портрета** — BC3 + PS4-свизл + Kraken-сжатие → патч в `.cas`
- 💾 **Авто-бэкап и восстановление** — на игрока или полный rollback
- ✅ **Self-test** — проверка парсинга 9048 игроков, 531 команды, 33 лиги

## Быстрый старт

### Требования

- Python 3.11+
- Пакеты: `Pillow`, `pyswizzle`, `oodle` (или `oo2core_9_win64.dll` в `tools/`)
- NHL 24 PC — установленная игра (`E:\NHL24PC\game\...` по умолчанию)

### Установка зависимостей

```bash
pip install Pillow
# pyswizzle и oodle-обёртка — см. tools/setup.ps1
```

### Запуск

```bat
NHL24 Headshot Manager.bat
```

или напрямую:

```bash
python tools/headshot_manager.py
```

### Self-test

```bash
python tools/headshot_manager.py --self-test
# → SELF-TEST PASSED!
```

## Структура репозитория

```
NHL24PC/
├── tools/
│   ├── headshot_manager.py        # Основное приложение (Tkinter)
│   ├── bc3_encoder.py             # Кодировщик BC3/DXT5
│   ├── bio_table_schema.xml       # Схема полей ubPc/eGlu/kOtt/fsLK
│   ├── config_default.json        # Дефолтные пути к .cas/.toc
│   ├── oo2core_9_win64.dll        # Oodle Kraken (Leviathan) runtime
│   ├── build_512x352_headshot.py  # Утилита подготовки фото
│   └── setup.ps1                  # Скрипт установки зависимостей
├── NHL24 Headshot Manager.bat     # Лаунчер
└── README.md
```

## Как работает парсинг данных

Игра хранит данные игроков в **Chunk 185** внутри `.cas`-архива (Frostbite Engine).

| Таблица | Тег   | Содержимое |
|---------|-------|------------|
| `ubPc`  | игроки | имя, pid, gid, место рождения |
| `kOtt`  | команды | название, аббревиатура, leagueid |
| `fsLK`  | лиги | leagueid, название (NHL/AHL/KHL…) |
| `eGlu`  | ростер | playerindex ↔ team (bit-packed, 146 бит/запись) |

Chunk 185 Kraken-сжат (10+ блоков по ~1.5 MB) → разжимается через `oo2core_9_win64.dll`.

## Путь к файлам (по умолчанию)

```
E:\NHL24PC\game\Data\Gen4b\superbundlelayout\
  nhl_installpackage_02\cas_01.cas   # оригинальные портреты
  nhl_installpackage_02\cas_02.cas   # мод (Россия/Беларусь)
E:\NHL24PC\globals.toc               # определяет активный .cas
```

Настраивается в `tools/config_default.json`.

## Формат портрета

- Размер: **512 × 352** px, RGBA
- Кодировка: **BC3 (DXT5)** linear
- Свизл: **PS4 tile** (4×4 блок, 16 байт/блок)
- Сжатие: **Oodle Kraken** Level 6
- Итог: ~29 500 байт в слоте `.cas`

## Лицензия

Инструмент создан для личного использования и модинга. Файлы игры принадлежат EA Sports.
