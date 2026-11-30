"""
decode_urns.py — декодирует JSON-чанки из globals.toc / cas_01.cas,
ищет URN связанные с Мэттом Мюрреем / Dallas Stars / headshot / portrait.
"""
import ctypes, struct, os, json, re

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_DIR  = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b"
CAS01     = os.path.join(GAME_DIR, "superbundlelayout", "nhl_installpackage_00", "cas_01.cas")
TOC_PATH  = os.path.join(GAME_DIR, "globals.toc")
OO_DLL    = os.path.join(TOOLS_DIR, "oo2core_9_win64.dll")
OUT_DIR   = os.path.join(TOOLS_DIR, "texture_scan")

# Загрузка Oodle
oo = ctypes.CDLL(OO_DLL)
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

def oodle_decomp(data, uncomp_sz):
    out = ctypes.create_string_buffer(uncomp_sz)
    r = oo.OodleLZ_Decompress(data, len(data), out, uncomp_sz,
                               1, 0, 0, None, 0, None, None, None, 0, 3)
    if r <= 0: raise RuntimeError(f"Oodle error: {r}")
    return bytes(out[:r])

def decomp_chunk(offset, size):
    with open(CAS01, "rb") as f:
        f.seek(offset); raw = f.read(size)
    result = bytearray(); p = 0
    while p + 8 <= len(raw):
        uncomp_sz = struct.unpack_from(">I", raw, p)[0]
        codec     = raw[p+5]
        comp_sz   = struct.unpack_from(">H", raw, p+6)[0]
        p += 8
        payload = raw[p:p+comp_sz]; p += comp_sz
        if uncomp_sz == 0: break
        if codec in (0x70, 0x71):
            result.extend(oodle_decomp(payload, uncomp_sz))
        elif codec == 0x00:
            result.extend(payload[:uncomp_sz])
        else:
            result.extend(payload)
    return bytes(result)

# Парсинг globals.toc
with open(TOC_PATH, "rb") as f: toc_data = f.read()
TOC_ENTRY_START = 0x1444
chunks = []
pos = TOC_ENTRY_START
while pos + 12 <= len(toc_data):
    flags, cas_idx, offset, size = struct.unpack_from(">HHII", toc_data, pos)
    if cas_idx == 0 and offset == 0 and size == 0: break
    chunks.append({"idx": len(chunks), "cas": cas_idx, "offset": offset, "size": size})
    pos += 12

# Декодируем только небольшие JSON-чанки из cas_01
KEYWORDS = ["murray", "dallas", "headshot", "portrait", "player", "head", "face",
            "texture", "CUSA37934", "jersey", "nhl:pl"]

all_matches = []
print(f"Всего чанков: {len(chunks)}, сканируем JSON-чанки из cas_01...")

for c in chunks:
    if c["cas"] != 1 or c["size"] > 7_000_000:
        continue
    try:
        data = decomp_chunk(c["offset"], c["size"])
        # Пробуем как UTF-8 / latin-1
        try:
            text = data.decode("utf-8", errors="replace")
        except:
            text = data.decode("latin-1", errors="replace")
        
        # Только JSON-подобные (начинаются с '[{' или '{')
        if not (text.startswith('[{') or text.startswith('{')):
            continue
        
        lower = text.lower()
        hits = [kw for kw in KEYWORDS if kw.lower() in lower]
        
        if hits:
            print(f"\n=== Chunk {c['idx']} (size={c['size']:,}, decomp={len(data):,}) === HITS: {hits}")
            # Извлекаем строки с ключевыми словами
            for line in text.splitlines():
                if any(kw.lower() in line.lower() for kw in hits):
                    print(f"  {line.strip()[:200]}")
            # Сохраняем полный текст
            out = os.path.join(OUT_DIR, f"chunk_{c['idx']:03d}_text.json")
            with open(out, "w", encoding="utf-8", errors="replace") as f:
                f.write(text)
            all_matches.append({"chunk": c["idx"], "hits": hits, "file": out})
        else:
            # Показываем первые 150 символов для понимания структуры
            print(f"  Chunk {c['idx']:3d} (cas=1, sz={c['size']:>8,}): {text[:100].strip()}")
    except Exception as e:
        print(f"  Chunk {c['idx']:3d}: ERROR {e}")

print(f"\n\nВсего совпадений: {len(all_matches)}")
for m in all_matches:
    print(f"  Chunk {m['chunk']}: {m['hits']} → {m['file']}")
