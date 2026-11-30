import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]
oo.OodleLZ_Compress.restype = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64
]

class OodleLZ_CompressOptions(ctypes.Structure):
    _fields_ = [
        ("verbosity", ctypes.c_int),
        ("minRawChunkSize", ctypes.c_int),
        ("spaceSpeedTradeoffBytes", ctypes.c_int),
        ("maxLocalDictionarySize", ctypes.c_int),
        ("makeLongRangeMatcher", ctypes.c_int),
        ("matchTableSizeLog2", ctypes.c_int),
        ("seekChunkReset", ctypes.c_int),
        ("seekChunkLen", ctypes.c_int),
        ("profile", ctypes.c_int),
        ("dictionarySize", ctypes.c_int),
    ]

oo.OodleLZ_CompressOptions_GetDefault.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(OodleLZ_CompressOptions)]

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(56444)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytearray(out[:r])

rec_start = 209030
dec[rec_start+14] = 0x81
dec[rec_start+15] = 0xbd
dec[rec_start+23] = 0x20

comp_buf = ctypes.create_string_buffer(uncomp * 2)

opts = OodleLZ_CompressOptions()
oo.OodleLZ_CompressOptions_GetDefault(8, 8, ctypes.byref(opts))

found = []
# Try spaceSpeedTradeoffBytes from -2000 to +2000
for sst in range(-2000, 2000, 10):
    opts.spaceSpeedTradeoffBytes = sst
    r_k = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, 8, ctypes.byref(opts), None, None, None, 0)
    if r_k == 56436:
        print(f"FOUND EXACT MATCH! sst = {sst}, size = {r_k}")
        found.append(sst)
        break
    elif abs(r_k - 56436) < 20:
        found.append((sst, r_k))

if not any(x == 56436 for x in found if isinstance(x, int)):
    print(f"Closest results: {found[:10]}")
