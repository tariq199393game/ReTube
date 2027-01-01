#!/usr/bin/env python3
"""Set versionCode / versionName in a binary AndroidManifest.xml, in place.
The new name must be as long as the old one (the string is overwritten in the string pool).
usage: python3 tools/set_version.py AndroidManifest.xml 95 10.7"""
import struct, sys
path, code, name = sys.argv[1], int(sys.argv[2]), sys.argv[3]
b = bytearray(open(path, 'rb').read())
assert struct.unpack_from('<HHI', b, 0)[0] == 0x0003, 'not a binary XML'
pos, strings, sp_off, utf8, offs, resmap = 8, [], 0, False, [], []
def read_str(i):
    o = sp_off + str_start + offs[i]
    if utf8:
        n = b[o]; o += 2 if n & 0x80 else 1
        n = b[o]; o2 = o + (2 if n & 0x80 else 1); ln = ((b[o] & 0x7f) << 8 | b[o+1]) if n & 0x80 else n
        return o2, ln, 'u8'
    ln = struct.unpack_from('<H', b, o)[0]; return o + 2, ln, 'u16'
done = {}
while pos < len(b):
    typ, hsz, size = struct.unpack_from('<HHI', b, pos)
    if typ == 0x0001:                                    # string pool
        sp_off = pos
        count, _, flags, str_start, _ = struct.unpack_from('<IIIII', b, pos + 8)
        utf8 = bool(flags & 0x100)
        offs = list(struct.unpack_from('<%dI' % count, b, pos + hsz))
    elif typ == 0x0180:                                  # resource ids of attribute names
        resmap = list(struct.unpack_from('<%dI' % ((size - hsz) // 4), b, pos + hsz))
    elif typ == 0x0102:                                  # start element
        ns, nm, a_start, a_size, a_count = struct.unpack_from('<iiHHH', b, pos + 16)
        for k in range(a_count):
            ao = pos + 16 + a_start + k * a_size
            a_ns, a_name, a_raw, v_size, _, v_type, v_data = struct.unpack_from('<iiiHBBI', b, ao)
            rid = resmap[a_name] if 0 <= a_name < len(resmap) else 0
            if rid == 0x0101021b:                        # versionCode
                done['code'] = v_data; struct.pack_into('<I', b, ao + 16, code)
            elif rid == 0x0101021c:                      # versionName
                so, ln, enc = read_str(a_raw)
                old = bytes(b[so:so + (ln if enc == 'u8' else ln * 2)]).decode('utf-8' if enc == 'u8' else 'utf-16-le')
                assert len(name) == len(old), f'new name must have {len(old)} characters (old: {old})'
                new = name.encode('utf-8' if enc == 'u8' else 'utf-16-le'); b[so:so + len(new)] = new
                done['name'] = old
        if done.keys() >= {'code', 'name'}: break
    pos += size
assert done.keys() >= {'code', 'name'}, 'version attributes not found'
open(path, 'wb').write(b)
print(f"versionCode {done['code']} -> {code}, versionName {done['name']} -> {name}")
