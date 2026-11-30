import ctypes, struct, os, re

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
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

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
cas_f.seek(112323145)

xml_data = bytearray()
for b in range(6):
    hdr = cas_f.read(8)
    uncomp = struct.unpack('>I', hdr[:4])[0]
    comp = struct.unpack('>H', hdr[6:8])[0]
    payload = cas_f.read(comp)
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(payload, len(payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r > 0: xml_data.extend(bytes(out[:r]))

xml_text = xml_data.decode('latin-1', errors='replace')

# Look for table containing hasportrait
m = re.search(r'<table[^>]+name="([^"]*)"[^>]*>.*?hasportrait.*?</table>', xml_text, re.DOTALL)
if m:
    print("Found table with hasportrait:", m.group(1))
    print(m.group(0)[:2500])
else:
    print("Direct search for hasportrait in xml:")
    pos = xml_text.find('hasportrait')
    if pos != -1:
        start = xml_text.rfind('<table', 0, pos)
        end = xml_text.find('</table>', pos)
        print(xml_text[start:end+8])
    else:
        print("hasportrait not found in first 6 blocks")
