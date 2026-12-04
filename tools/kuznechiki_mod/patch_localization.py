"""Patch team 22 labels in the Russian T3DB without moving its string pool."""
import argparse
import json
import os
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_localization import decode, load
from headshot_manager import _t3db_mpeg2_crc32, decompress_chunk185
from frostbite_tex import compress_kraken_blocks

ROOT = Path(__file__).resolve().parents[2]
TOC = ROOT / 'game-UPDATE/Patch/Gen4b/globals.toc'
CAS = ROOT / 'game-UPDATE/Patch/Gen4b/superbundlelayout/nhl_installpackage_00/cas_02.cas'
BACKUP = ROOT / 'user/mods_backup/kuznechiki_mod/experiments/russian_team_labels'
REPLACE = {
    'NHLTeamName_22': 'Anchorage Kuznechiki',
    'NHLCityName_22': 'Anchorage',
    'NHLTeamName_Abbr3_22': 'KZK',
    'NHLTeamName_ARZ': 'Anchorage Kuznechiki',
    'NHLTeamName_PHX': 'Anchorage Kuznechiki',
    'NHLCityName_PHX': 'Anchorage',
    'NHLTeamName_Abbr3_PHX': 'KZK',
    'NHLTeamName_Abbr3_ARI': 'KZK',
    'X_XLA_TEAM_PHX': 'KZK',
    'TEAMLINE1_PHX': 'Anchorage',
    'TEAMLINE2_PHX': 'Kuznechiki',
    'CITYLINE1_22': 'Anchorage',
    'NICKLINE2_22': 'Kuznechiki',
    'NICKLINE2_PHX': 'Kuznechiki',
    'TXT_NICKNAME_PHX': 'Kuznechiki',
    'TXT_NICKNAME_ALT_PHX': 'Kuznechiki',
    'Logo46': 'Anchorage Kuznechiki',
}


def build():
    toc = TOC.read_bytes()
    hdr = struct.unpack_from('>16I', toc, 0x22c)
    rec = 0x22c + hdr[6] + 90 * 12
    cas_id, old_off, old_size = struct.unpack_from('>III', toc, rec)
    if cas_id != 65538:
        raise RuntimeError(f'Unexpected localization CAS ID {cas_id}')
    original = decompress_chunk185(str(CAS), old_off, old_size)
    table = 32
    thdr = struct.unpack_from('<10I', original, table)
    count = thdr[5] >> 16
    records = table + 40 + thdr[7] * 16
    strings = records + count * thdr[2]
    tree = struct.unpack_from('<336H', original, strings)
    codes = {}

    def walk(node, bits):
        for bit in (0, 1):
            value = tree[node * 2 + bit]
            if value >= 256:
                codes[value >> 8] = bits + str(bit)
            else:
                walk(value, bits + str(bit))
    walk(0, '')
    db = bytearray(original)
    # Find the end of non-zero bytes in the string pool before the trailing 4-byte CRC32.
    end_idx = len(db) - 4
    cursor = end_idx
    while cursor > strings and db[cursor - 1] == 0:
        cursor -= 1
    # Align cursor slightly forward if needed to keep 1 zero byte separator
    if cursor < end_idx:
        cursor = min(end_idx, cursor + 1)
    changes = []
    found_keys = set()
    for row in range(count):
        pos = records + row * 16
        key_off = struct.unpack_from('<I', db, pos + 8)[0]
        key = decode(db, strings, tree, key_off, True)
        if key not in REPLACE:
            continue
        found_keys.add(key)
        old_off_value = struct.unpack_from('<I', db, pos)[0]
        old = decode(db, strings, tree, old_off_value, False)
        new = REPLACE[key]
        if old == new:
            continue
        data = new.encode('utf-8')
        bits = ''.join(codes[byte] for byte in data)
        encoded = len(data).to_bytes(2, 'big') + bytes(
            int(bits[i:i+8].ljust(8, '0'), 2) for i in range(0, len(bits), 8)
        )
        if cursor + len(encoded) > len(db) - 4:
            raise RuntimeError('String pool padding exhausted')
        new_off = cursor - strings
        db[cursor:cursor + len(encoded)] = encoded
        struct.pack_into('<I', db, pos, new_off)
        if decode(db, strings, tree, new_off, False) != new:
            raise RuntimeError(f'Huffman round-trip failed for {key}')
        changes.append((key, old, new, old_off_value, new_off))
        cursor += len(encoded)
    if found_keys != set(REPLACE):
        missing = sorted(set(REPLACE) - found_keys)
        raise RuntimeError(f'One or more localization keys missing: {missing}')
    crc = _t3db_mpeg2_crc32(db[72:-4])
    struct.pack_into('<I', db, len(db) - 4, crc)
    if _t3db_mpeg2_crc32(db[72:-4]) != struct.unpack_from('<I', db, len(db)-4)[0]:
        raise RuntimeError('CRC mismatch')
    packed, _ = compress_kraken_blocks(bytes(db))
    return toc, rec, cas_id, old_off, old_size, packed, changes, cursor


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    toc, rec, cas_id, old_off, old_size, packed, changes, cursor = build()
    print(json.dumps({'changes': changes, 'packed_size': len(packed), 'padding_left': 5940988 - 4 - cursor}, ensure_ascii=False))
    if not args.apply:
        return
    if not changes:
        print('localization already up to date')
        return
    BACKUP.mkdir(parents=True, exist_ok=True)
    if not (BACKUP / 'globals.toc').exists():
        shutil.copy2(TOC, BACKUP / 'globals.toc')
        with CAS.open('rb') as f:
            f.seek(old_off)
            (BACKUP / 'rus_ru.chunk').write_bytes(f.read(old_size))
        (BACKUP / 'pointer.json').write_text(json.dumps({'offset': old_off, 'size': old_size}), encoding='utf-8')
    with CAS.open('ab') as f:
        new_off = f.tell()
        f.write(packed)
        f.flush()
        os.fsync(f.fileno())
    if new_off + len(packed) >= 0xffffffff:
        raise RuntimeError('CAS offset overflow')
    updated = bytearray(toc)
    struct.pack_into('>III', updated, rec, cas_id, new_off, len(packed))
    TOC.write_bytes(updated)
    if decompress_chunk185(str(CAS), new_off, len(packed))[:4] != b'DB\x00\x08':
        raise RuntimeError('Installed localization readback failed')
    print('installed', new_off, len(packed))


if __name__ == '__main__':
    main()
