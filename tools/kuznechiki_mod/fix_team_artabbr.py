"""Reversible team-22 nickname probe across globals and both active rosters."""
import argparse
import json
import os
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frostbite_tex import compress_kraken_blocks
from headshot_manager import CHUNK185_GUID, _t3db_mpeg2_crc32, decompress_chunk185, resolve_cas_path, resolve_chunk185_location
from savedata_sync import _extract_lz4_t3db, find_t3db_saves
from install_kuznechiki import _active_globals_toc, _parse_t3db_layout, _read_field, _set_str_field, _rewrite_lz4_save_t3db

ROOT = Path(__file__).resolve().parents[2]
BACKUP = ROOT / 'user/mods_backup/kuznechiki_mod/experiments/team_artabbr_phx_20261204'
TOC = Path(_active_globals_toc(str(ROOT)))
NAME = 'PHX'


def patch_db(data, fallback=None):
    db = bytearray(data)
    bounds, maps, _ = _parse_t3db_layout(db, fallback_rlow=fallback)
    start, end = bounds['kOtt']
    hdr = struct.unpack_from('<10I', db, start)
    width, count, field_count = hdr[2], hdr[5] >> 16, hdr[7]
    base = start + 40 + field_count * 16
    found = []
    for i in range(count):
        pos = base + i * width
        row = bytes(db[pos:pos + width])
        if _read_field(row, int.from_bytes(row, 'little'), maps['kOtt']['vfEq']) != 22:
            continue
        old = _read_field(row, int.from_bytes(row, 'little'), maps['kOtt']['rbPR'])
        _set_str_field(db, pos, maps['kOtt']['rbPR'], NAME)
        found.append((i, old))
    if len(found) != 1:
        raise RuntimeError(f'Expected one team-22 row, got {found}')
    struct.pack_into('<I', db, end, _t3db_mpeg2_crc32(db[start + 40:end]))
    row = bytes(db[base + found[0][0] * width:base + (found[0][0] + 1) * width])
    assert _read_field(row, int.from_bytes(row, 'little'), maps['kOtt']['rbPR']) == NAME
    return db, found[0][1]


def apply():
    if BACKUP.exists():
        raise RuntimeError('Probe backup already exists; restore or inspect it first')
    patched, cas_id, old_off, old_size = resolve_chunk185_location(str(TOC))
    cas = Path(resolve_cas_path(patched, cas_id, root_dir=str(ROOT)))
    toc = TOC.read_bytes()
    hdr = struct.unpack_from('>16I', toc, 0x22c)
    guid_off, data_off = 0x22c + hdr[4], 0x22c + hdr[6]
    matches = [i for i in range(hdr[5]) if toc[guid_off + i * 20:guid_off + i * 20 + 16] == CHUNK185_GUID]
    if len(matches) != 1:
        raise RuntimeError(f'Chunk185 GUID matches: {matches}')
    rec = data_off + matches[0] * 12
    if struct.unpack_from('>HHII', toc, rec) != (patched, cas_id, old_off, old_size):
        raise RuntimeError('TOC pointer mismatch')
    original = decompress_chunk185(str(cas), old_off, old_size)
    db, previous = patch_db(original)
    _, _, schema = _parse_t3db_layout(original)
    saves = []
    for save in find_t3db_saves(str(ROOT)):
        path = Path(save['path'])
        raw = path.read_bytes()
        extracted = _extract_lz4_t3db(raw)
        if not extracted:
            continue
        lz_off, plain = extracted
        changed, old_name = patch_db(plain, fallback=schema)
        saves.append((save['folder'], path, raw, lz_off, changed, old_name))
    if len(saves) != 2:
        raise RuntimeError(f'Expected two active rosters, got {len(saves)}')
    packed, _ = compress_kraken_blocks(bytes(db))
    with cas.open('rb') as f:
        f.seek(old_off)
        original_chunk = f.read(old_size)
    BACKUP.mkdir(parents=True)
    (BACKUP / 'globals.toc').write_bytes(toc)
    (BACKUP / 'chunk185.bin').write_bytes(original_chunk)
    for folder, path, raw, _, _, _ in saves:
        (BACKUP / f'{folder}_DATA').write_bytes(raw)
        (BACKUP / f'{folder}_INDEX').write_bytes(path.with_name('INDEX').read_bytes())
    with cas.open('ab') as f:
        new_off = f.tell()
        f.write(packed)
        f.flush()
        os.fsync(f.fileno())
    if new_off + len(packed) >= 0xffffffff:
        raise RuntimeError('CAS offset overflow')
    new_toc = bytearray(toc)
    struct.pack_into('>HHII', new_toc, rec, patched, cas_id, new_off, len(packed))
    TOC.write_bytes(new_toc)
    if decompress_chunk185(str(cas), new_off, len(packed)) != db:
        raise RuntimeError('Globals readback mismatch')
    for folder, path, raw, lz_off, changed, _ in saves:
        _rewrite_lz4_save_t3db(str(path), raw, lz_off, changed, str(BACKUP / 'internal'))
        check = _extract_lz4_t3db(path.read_bytes())
        if check is None or bytes(check[1]) != bytes(changed):
            raise RuntimeError(f'Roster readback mismatch: {folder}')
    (BACKUP / 'pointer.json').write_text(json.dumps({'old_off': old_off, 'old_size': old_size, 'new_off': new_off, 'new_size': len(packed)}))
    print('installed nickname probe', previous, '->', NAME, 'in globals and', len(saves), 'rosters')


def restore():
    original = (BACKUP / 'globals.toc').read_bytes()
    current = TOC.read_bytes()
    diffs = [i for i, (a, b) in enumerate(zip(current, original)) if a != b]
    if len(current) != len(original) or not diffs or max(diffs) - min(diffs) > 11:
        raise RuntimeError('TOC changed outside nickname probe')
    TOC.write_bytes(original)
    for folder in ('RosterCustom0', 'RosterCustom1'):
        path = ROOT / f'user/home/1000/savedata/CUSA37934/{folder}'
        (path / 'DATA').write_bytes((BACKUP / f'{folder}_DATA').read_bytes())
        (path / 'INDEX').write_bytes((BACKUP / f'{folder}_INDEX').read_bytes())
    print('nickname probe restored')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--apply', action='store_true')
    modes.add_argument('--restore', action='store_true')
    args = parser.parse_args()
    restore() if args.restore else apply()
