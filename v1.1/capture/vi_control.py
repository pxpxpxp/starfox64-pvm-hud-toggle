"""Recreate the one-instruction diagnostic control from the published HQ image."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from n64mods import sha256, set_rom_checksum
src=Path(sys.argv[1]).read_bytes()
if sha256(src)!='bab87c4d5369c60f9251e9f8ac881383360714a4584df1de805442779f736535':
    raise SystemExit('Expected published HQ ROM')
tmp=bytearray(src)
tmp[0x4c62]=8
set_rom_checksum(tmp,src,6102)
if sha256(tmp)!='76c41e83c793290d9d77bfa06d5bbd096a191f530d4409431850127597974a7e':
    raise SystemExit('Unexpected control hash')
with Path(sys.argv[2]).open('xb') as f:
    f.write(tmp)
