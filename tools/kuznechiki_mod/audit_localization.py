"""Read NHL 24 Russian localization keys from the patch legacy T3DB."""
import struct
import sys

sys.path.insert(0, 'tools')
from headshot_manager import decompress_chunk185, resolve_cas_path


def load():
    db = decompress_chunk185(resolve_cas_path(1, 2, root_dir='.'), 0, 3599191)
    table = 32
    hdr = struct.unpack_from('<10I', db, table)
    count = hdr[5] >> 16
    records = table + 40 + hdr[7] * 16
    strings = records + count * hdr[2]
    tree = struct.unpack_from('<336H', db, strings)
    return db, records, count, strings, tree


def decode(db, strings, tree, offset, short):
    if offset == 0xffffffff:
        return ''
    pos = strings + offset
    length = db[pos] if short else struct.unpack_from('>H', db, pos)[0]
    pos += 1 if short else 2
    out = bytearray()
    node = 0
    while len(out) < length:
        byte = db[pos]
        pos += 1
        for bit in range(7, -1, -1):
            value = tree[node * 2 + ((byte >> bit) & 1)]
            if value >= 256:
                out.append(value >> 8)
                node = 0
            else:
                node = value
            if len(out) == length:
                break
    return out.decode('utf-8', 'replace')


def main():
    db, records, count, strings, tree = load()
    wanted = ('NHLTeamName_', 'NHLCityName_', 'Arizona', 'Coyotes', 'ARZ', 'KZK')
    hits = []
    for row in range(count):
        value_off, number, key_off = struct.unpack_from('<III', db, records + row * 16)
        key = decode(db, strings, tree, key_off, True)
        if any(term in key for term in wanted):
            value = decode(db, strings, tree, value_off, False)
            hits.append((row, key, value, value_off, key_off))
    for hit in hits[:200]:
        print(repr(hit))
    print('hits', len(hits), 'records', count)


if __name__ == '__main__':
    main()
