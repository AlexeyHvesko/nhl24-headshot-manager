"""
decode_ebx.py — декомпрессирует Frostbite EBX чанки и ищет в них
данные игроков NHL 24 (имена, PlayerID, PortraitId, texture GUIDs).
"""
import ctypes, struct, os, sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_DIR  = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b"
CAS01     = os.path.join(GAME_DIR, "superbundlelayout", "nhl_installpackage_00", "cas_01.cas")
TOC_PATH  = os.path.join(GAME_DIR, "globals.toc")
OO_DLL    = os.path.join(TOOLS_DIR, "oo2core_9_win64.dll")
OUT_DIR   = os.path.join(TOOLS_DIR, "texture_scan")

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

def decomp_chunk_from_cas(cas_path, offset, size):
    with open(cas_path, "rb") as f:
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
    chunks.append({"idx": len(chunks), "cas": cas_idx, "offset": offset, "size": size, "toc_off": pos})
    pos += 12

print(f"TOC: {len(chunks)} чанков")

# Декомпрессируем все небольшие чанки и ищем EBX (magic EB 00) или строки с "Murray"
# Также ищем строки вида "HeadScan", "PortraitId", числовые ID
SEARCH_TERMS = [
    b"Murray", b"murray", b"MURRAY",
    b"Dallas", b"HeadScan", b"PortraitId", b"portraitId",
    b"headshot", b"HeadShot", b"portrait",
    b"1013131",  # возможный PlayerID Мюррея
    b"matth",   # Matthew
]

for c in chunks:
    if c["cas"] != 1 or c["size"] > 10_000_000:
        continue
    try:
        data = decomp_chunk_from_cas(CAS01, c["offset"], c["size"])
        if not data:
            continue
        
        # Проверяем на EBX magic
        is_ebx = data[:2] == b'\x45\x42'  # 'EB'
        
        # Ищем нужные строки
        hits = [t for t in SEARCH_TERMS if t in data]
        
        if hits or is_ebx:
            print(f"\n=== Chunk {c['idx']:3d} (cas=1, off=0x{c['offset']:08X}, sz={c['size']:,}, decomp={len(data):,})")
            print(f"    EBX: {is_ebx} | HITS: {[h.decode('latin-1') for h in hits]}")
            
            if hits:
                for term in hits:
                    idx = data.find(term)
                    while idx != -1 and idx < len(data) - 10:
                        ctx_start = max(0, idx - 50)
                        ctx_end   = min(len(data), idx + 150)
                        ctx = data[ctx_start:ctx_end]
                        # Показываем как строку (non-printable → '.')
                        ctx_str = ''.join(chr(b) if 32 <= b < 127 else '.' for b in ctx)
                        print(f"    [{term.decode()}] @ 0x{idx:06X}: {ctx_str}")
                        idx = data.find(term, idx + len(term))
                        if idx > ctx_end + 10000:
                            break  # следующее вхождение далеко, пропускаем
            
            # Если EBX, сохраняем для детального анализа
            if is_ebx:
                out_path = os.path.join(OUT_DIR, f"chunk_{c['idx']:03d}_ebx.bin")
                with open(out_path, "wb") as f:
                    f.write(data)
                print(f"    → Сохранён: {out_path}")
    
    except Exception as e:
        pass  # пропускаем проблемные чанки

print("\nГотово!")
