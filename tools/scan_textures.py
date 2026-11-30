"""
scan_textures.py — сканирует globals.toc + cas_01.cas, декомпрессирует каждый чанк через Oodle,
ищет Frostbite-текстуры (magic CBLK / RES/ header), сохраняет найденные текстуры как PNG/DDS.
"""
import ctypes, struct, os, sys, json, hashlib

TOOLS_DIR   = os.path.dirname(os.path.abspath(__file__))
GAME_DIR    = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b"
CAS01       = os.path.join(GAME_DIR, "superbundlelayout", "nhl_installpackage_00", "cas_01.cas")
TOC_PATH    = os.path.join(GAME_DIR, "globals.toc")
OUT_DIR     = os.path.join(TOOLS_DIR, "texture_scan")
OO_DLL      = os.path.join(TOOLS_DIR, "oo2core_9_win64.dll")

os.makedirs(OUT_DIR, exist_ok=True)

# --- Загрузка Oodle ---
oo = ctypes.CDLL(OO_DLL)
# OodleLZ_Decompress(src, srcLen, dst, dstLen, fuzzSafe, checkCRC, verbosity,
#                    decBufBase, decBufSize, fpCallback, callbackUserData,
#                    decoderMemory, decoderMemorySize, threadPhase) -> int
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_int
]

def oodle_decomp(data: bytes, uncompressed_size: int) -> bytes:
    out = ctypes.create_string_buffer(uncompressed_size)
    r = oo.OodleLZ_Decompress(data, len(data), out, uncompressed_size,
                               1, 0, 0, None, 0, None, None, None, 0, 3)
    if r <= 0:
        raise RuntimeError(f"Oodle error: {r}")
    return bytes(out[:r])

# --- Парсинг globals.toc ---
# TOC magic 00d1ce01, chunk-entries начинаются с 0x1444 (5188)
# Каждый entry: 2+2+4+4 = 12 bytes (flags, cas_index, offset, size) big-endian
TOC_ENTRY_START = 0x1444

with open(TOC_PATH, "rb") as f:
    toc_data = f.read()

toc_size = len(toc_data)
print(f"TOC size: {toc_size} bytes")

chunks = []
pos = TOC_ENTRY_START
while pos + 12 <= toc_size:
    flags, cas_idx, offset, size = struct.unpack_from(">HHII", toc_data, pos)
    # Стоп: если все нули — достигли конца таблицы
    if cas_idx == 0 and offset == 0 and size == 0:
        break
    chunks.append({"idx": len(chunks), "toc_off": pos, "cas": cas_idx, "offset": offset, "size": size})
    pos += 12

print(f"Найдено чанков: {len(chunks)}")
# Только cas=1 (cas_01.cas)
cas1_chunks = [c for c in chunks if c["cas"] == 1]
print(f"Чанков в cas_01: {len(cas1_chunks)}")

# Frostbite block header: [4B uncomp_size BE][1B flags][1B codec][2B comp_size BE]
# codec 0x71 = Oodle Leviathan, 0x70 = Oodle Kraken, 0x00 = uncompressed
BLOCK_HDR = 8

def decomp_chunk(cas_path: str, offset: int, size: int) -> bytes | None:
    """Декомпрессирует весь чанк из CAS файла."""
    with open(cas_path, "rb") as f:
        f.seek(offset)
        raw = f.read(size)
    result = bytearray()
    p = 0
    while p + BLOCK_HDR <= len(raw):
        uncomp_sz = struct.unpack_from(">I", raw, p)[0]
        flags      = raw[p+4]
        codec      = raw[p+5]
        comp_sz    = struct.unpack_from(">H", raw, p+6)[0]
        p += BLOCK_HDR
        payload = raw[p:p+comp_sz]
        p += comp_sz
        if uncomp_sz == 0:
            break
        if codec in (0x70, 0x71):
            try:
                block_data = oodle_decomp(payload, uncomp_sz)
            except Exception as e:
                print(f"  Oodle fail @ block: {e}")
                return None
        elif codec == 0x00:
            block_data = payload[:uncomp_sz]
        else:
            # Неизвестный кодек — пропускаем
            block_data = payload
        result.extend(block_data)
    return bytes(result)

# Frostbite texture resource header magic
# Обычно начинается с GUID или специального тега. В Frostbite 2/3 (sports titles)
# текстурный ресурс (Texture2D) внутри чанка имеет заголовок:
#   bytes 0..3: resource type hash (например 0x6BDE20BA для Texture2D)
#   bytes 4..7: flags
#   bytes 8..11: data offset
#   ...
# DDS raw data имеет magic "DDS " (0x20534444)
# BC7/DXT5 блок 4x4 пикселей = 16 байт (BC7) или 16 байт (DXT5)
# Для 256x256 DXT5: (256/4)*(256/4)*16 = 65536 байт
# Для 512x512 DXT5: (512/4)*(512/4)*16 = 262144 байт = ровно 1 Frostbite block!

# Ищем DDS magic или Frostbite texture header
DDS_MAGIC = b'DDS '

def find_textures_in_data(data: bytes, chunk_idx: int, chunk_offset: int) -> list:
    """Ищет DDS-сигнатуры или BC7/DXT5 паттерны в декомпрессированных данных."""
    found = []
    p = 0
    while p < len(data) - 128:
        if data[p:p+4] == DDS_MAGIC:
            found.append(("DDS", p))
        # Frostbite 3 Texture2D resource type: 0x6BDE20BA (little-endian: BA 20 DE 6B)
        if data[p:p+4] == b'\xba\x20\xde\x6b':
            found.append(("FB_TEX", p))
        # EA Frostbite texture header variant
        if data[p:p+4] == b'\x00\x00\x00\x01' and data[p+4:p+8] == b'\x00\x00\x00\x02':
            found.append(("FB_HDR", p))
        p += 1 if p % 1000 != 0 else 4  # быстро через 4 байта
    return found

results = []
print("\nСканирование чанков cas_01.cas...")
print("-" * 60)

for c in cas1_chunks:
    ci     = c["idx"]
    off    = c["offset"]
    sz     = c["size"]
    toc_o  = c["toc_off"]
    
    # Пропускаем очень большие чанки (> 5MB) на первом проходе
    if sz > 5_000_000:
        print(f"  Chunk {ci:3d} | size={sz:>8,} | SKIP (too large)")
        continue
    
    print(f"  Chunk {ci:3d} | toc_off=0x{toc_o:04X} | cas_off=0x{off:08X} | size={sz:>8,} bytes", end="", flush=True)
    
    try:
        data = decomp_chunk(CAS01, off, sz)
        if data is None:
            print(" | DECOMP_FAIL")
            continue
        
        decomp_len = len(data)
        
        # Поиск текстурных сигнатур
        tex_hits = find_textures_in_data(data, ci, off)
        
        # Дополнительно: SHA1 первых 64 байт для идентификации
        prefix_hex = data[:32].hex()
        
        print(f" | decomp={decomp_len:>8,} | textures={len(tex_hits)}", end="")
        
        if tex_hits:
            print(f" | FOUND: {tex_hits[:3]}")
            # Сохраняем чанк для анализа
            out_path = os.path.join(OUT_DIR, f"chunk_{ci:03d}_decomp.bin")
            with open(out_path, "wb") as f:
                f.write(data)
            results.append({"chunk": ci, "size": sz, "decomp": decomp_len, "hits": tex_hits, "file": out_path})
        else:
            print(f" | prefix={prefix_hex[:32]}...")
        
    except Exception as e:
        print(f" | ERROR: {e}")

print("\n" + "=" * 60)
print(f"Итого чанков с текстурами: {len(results)}")
for r in results:
    print(f"  Chunk {r['chunk']:3d}: {r['hits']}")

# Сохраняем результаты
with open(os.path.join(OUT_DIR, "scan_results.json"), "w") as f:
    json.dump(results, f, indent=2)
print(f"\nРезультаты сохранены в {OUT_DIR}")
