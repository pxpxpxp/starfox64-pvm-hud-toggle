"""Verify and apply the archived E01 PVM patch to a caller-provided clean ROM."""
import argparse
import hashlib
from pathlib import Path
from n64mods import cic_checksums, read_bps, sha256
from struct import unpack_from

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("clean_rom", type=Path)
p.add_argument("--write", type=Path, help="Optional path for a local patched ROM")
p.add_argument("--hq", action="store_true", help="Verify the experimental 480i build instead")
a=p.parse_args()
raw=a.clean_rom.read_bytes()
assert len(raw)==12582912
assert hashlib.md5(raw).hexdigest()=="741a94eee093c4c8684e66b89f8685e8"
if a.hq:
    patch_name="Star_Fox_64_E01_HQ_480i_Experimental_HUD_Toggle.bps"
    patch_sha="c41d728204ab26de873a569d3acd00faee9c6492a6261625ddfcd3df0f0415f7"
    target_sha="bab87c4d5369c60f9251e9f8ac881383360714a4584df1de805442779f736535"
else:
    patch_name="Star_Fox_64_E01_PVM_240p_HUD_Toggle.bps"
    patch_sha="01e94974c4047796d41a6c1a3d49cba9049b04b6b84b8ab65823f6c0d0ece21c"
    target_sha="48878525e2ade774c401f5463957e141ad21c975485f0b475b22ac0c3d6e4e6e"
patch=Path(__file__).resolve().parents[1]/patch_name
bps=patch.read_bytes()
assert sha256(bps)==patch_sha
out=read_bps(raw,bps)
digest=sha256(out)
assert digest==target_sha
assert cic_checksums(out,6102)==unpack_from(">II",out,16)
if a.write:
    with a.write.open("xb") as f:
        f.write(out)
print(digest)
