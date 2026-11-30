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

# Test Kraken (8) across levels 4..9
for lvl in range(4, 10):
    r_k = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, lvl, None, None, None, None, 0)
    print(f"Kraken level {lvl}: size = {r_k} (diff from 56436: {r_k - 56436})")

# Let's also check OodleLZ_CompressOptions if available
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

if hasattr(oo, 'OodleLZ_CompressOptions_GetDefault'):
    oo.OodleLZ_CompressOptions_GetDefault.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(OodleLZ_CompressOptions)]
    opts = OodleLZ_CompressOptions()
    oo.OodleLZ_CompressOptions_GetDefault(8, 8, ctypes.byref(opts))
    print(f"Default Kraken options: spaceSpeedTradeoff={opts.spaceSpeedTradeoffBytes}, seekChunkReset={opts.seekChunkReset}, seekChunkLen={opts.seekChunkLen}")
