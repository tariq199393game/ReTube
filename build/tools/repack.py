#!/usr/bin/env python3
"""Builds a ReTube APK from a base APK + this folder's assets/ (index.html, seed.js, subs.json …):
plus ./native/ (patched classes.dex / AndroidManifest.xml); every other part of the base APK (code, VLC libraries, resources) is kept byte for byte, each entry with its own
compression, the old signature is dropped; then zipalign + apksigner with the new key in keys/.
usage: python3 tools/repack.py BASE.apk OUT.apk"""
import os, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BT = Path(os.environ.get('BUILD_TOOLS', '/home/user/android-sdk/android-14'))
base, out = Path(sys.argv[1]), Path(sys.argv[2])
tmp = out.with_suffix('.unsigned.apk'); aligned = out.with_suffix('.aligned.apk')

local = {f'assets/{p.relative_to(ROOT / "assets").as_posix()}': p for p in (ROOT / 'assets').rglob('*') if p.is_file()}
# native/: patched code and manifest (classes.dex, AndroidManifest.xml) replace the base APK's entries of the same name
local.update({p.name: p for p in (ROOT / 'native').glob('*') if p.is_file()} if (ROOT / 'native').is_dir() else {})
with zipfile.ZipFile(base) as zin, zipfile.ZipFile(tmp, 'w') as zout:
    seen = set()
    for info in zin.infolist():
        if info.filename.startswith('META-INF/'):
            continue                                            # old signature
        data = local[info.filename].read_bytes() if info.filename in local else zin.read(info)
        ni = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        ni.compress_type, ni.external_attr = info.compress_type, info.external_attr
        zout.writestr(ni, data); seen.add(info.filename)
    for name, path in local.items():                            # a new asset file
        if name not in seen:
            ni = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)); ni.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(ni, path.read_bytes())

subprocess.run([str(BT / 'zipalign'), '-p', '-f', '4', str(tmp), str(aligned)], check=True)
pw = (ROOT / 'keys' / 'password.txt').read_text().strip()
subprocess.run([str(BT / 'apksigner'), 'sign', '--ks', str(ROOT / 'keys' / 'retube-release.jks'), '--ks-key-alias', 'retube',
                '--ks-pass', f'pass:{pw}', '--key-pass', f'pass:{pw}', '--out', str(out), str(aligned)], check=True)
subprocess.run([str(BT / 'apksigner'), 'verify', str(out)], check=True)
tmp.unlink(); aligned.unlink(); Path(str(out) + '.idsig').unlink(missing_ok=True)
print('built', out, out.stat().st_size, 'bytes')
