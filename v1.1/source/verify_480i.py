#!/usr/bin/env python3
"""Check the bundled BPS in memory and optionally write a new patched file."""
import argparse
import json
import struct
from pathlib import Path
from build_e01 import bundled_patch, check
from n64mods import read_bps, sha256, cic_checksums

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path,help='clean big-endian USA Rev 1 .z64')
parser.add_argument('--output',type=Path,help='optional destination that does not yet exist')
args = parser.parse_args()
expected = json.loads((root/'source/expected.json').read_text())
source = args.source.read_bytes()
check(sha256(source)==expected['clean'],'Clean ROM SHA-256 mismatch')
patch = bundled_patch().read_bytes()
check(sha256(patch)==expected['patch'],'BPS SHA-256 mismatch')
target = read_bps(source,patch)
check(sha256(target)==expected['target'],'Unexpected image')
check(struct.unpack_from('>II',target,16)==cic_checksums(target,6102),'CIC6102 mismatch')
if args.output:
    with args.output.open('xb') as f:
        f.write(target)
print('Verified clean source, patch, all BPS CRCs, target and CIC6102.')
print('Target SHA-256',sha256(target))
