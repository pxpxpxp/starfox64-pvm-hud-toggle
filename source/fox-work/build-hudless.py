from pathlib import Path
import hashlib
import re
import runpy
import struct
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from n64mods import encode_bps, set_rom_checksum, sha256, verify_diff, write_checked

assemble = runpy.run_path(str(ROOT.parent / "sm64-work/build-toggle.py"))["assemble"]
OFFSET = 0x7FFFF400
BUILDS = {
    "pvm": dict(_sha="d8bfb05df6c6c62e2a70a8d6242a081d2b41aff0d90ee69a65b667431199ea98",
                _mode="PVM_240p", _space=0x800A4090, _input=0x800B8C7C, _single=0x8008FF30,
                _versus=0x8008FF20, _boss=0x800A3660, _timer=0x800A37D4,
                display_cursor=0x80138144, single_update=0x8008FA4C, vs_update=0x8008FA2C,
                boss_update=0x8008DF48, countdown_update=0x8002E5E8,
                native_play_update=0x800B85BC, main_controller=0x80177DD8,
                controller_hold=0x800DDB10, controller_press=0x800DDB28),
    "hq": dict(_sha="a628f97b529a710e68e39077fe8fed3f8e09fe5238573432e50bdfdd8b741375",
               _mode="HQ_480i_Experimental", _space=0x800A3F20, _input=0x800B8B0C, _single=0x8008FF50,
               _versus=0x8008FF40, _boss=0x800A34F0, _timer=0x800A3664,
               display_cursor=0x80137FD4, single_update=0x8008FA6C, vs_update=0x8008FA4C,
               boss_update=0x8008DF68, countdown_update=0x8002E648,
               native_play_update=0x800B844C, main_controller=0x80177C68,
               controller_hold=0x800DD9A0, controller_press=0x800DD9B8),
}


def jump(target, link=False):
    return struct.pack(">I", (0x0C000000 if link else 0x08000000) | ((target & 0x0FFFFFFF) >> 2))


def build(key, symbols, clean, out_dir):
    original = (ROOT / f"{key}-base.z64").read_bytes()
    if sha256(original) != symbols["_sha"]:
        raise ValueError("Star Fox original is unrecognized")
    space = symbols["_space"]
    unused_references = (jump(space), jump(space, True), struct.pack(">I", space))
    if any(match.start() % 4 == 0 for word in unused_references
           for match in re.finditer(re.escape(word), original)):
        raise ValueError("Unexpected reference to the unused Pause_Update routine")

    work = ROOT / f"{key}-hook"
    work.mkdir(exist_ok=True)
    references = {name: address for name, address in symbols.items() if not name.startswith("_")}
    replacement, names = assemble("fox-hud.s", work, space, references)
    position = space - OFFSET
    if len(replacement) > 0x150 or original[position:position + 8].hex() != "27bdffe83c068017":
        raise ValueError("HUD hooks exceed verified Pause_Update bounds")
    result = bytearray(original)
    write_checked(result, position, original[position:position + len(replacement)], replacement)
    allowed = [(position, position + len(replacement))]
    for site, native, hook in [
        ("_input", "native_play_update", "fox_input"),
        ("_single", "single_update", "fox_single_hud"),
        ("_versus", "vs_update", "fox_vs_hud"),
        ("_boss", "boss_update", "fox_boss_hud"),
        ("_timer", "countdown_update", "fox_countdown_hud"),
    ]:
        index = symbols[site] - OFFSET
        write_checked(result, index, jump(symbols[native], True), jump(names[hook], True))
        allowed.append((index, index + 4))
    set_rom_checksum(result, original, 6102)
    verify_diff(result, original, allowed)
    (ROOT / f"{key}-toggle.z64").write_bytes(result)
    mode = symbols["_mode"]
    output = out_dir / f"Star_Fox_64_E01_{mode}_HUD_Toggle.bps"
    output.write_bytes(encode_bps(clean, result, f"Star Fox 64 E01 {mode} HUD toggle; clean USA Rev 1"))
    print(key, output.name, sha256(result), f"hud={names['hud_visible']:#x}", flush=True)


if __name__ == "__main__":
    source = (ROOT.parent / "game-input/Star Fox 64 (USA) (Rev 1).z64").read_bytes()
    if hashlib.md5(source).hexdigest() != "741a94eee093c4c8684e66b89f8685e8":
        raise ValueError("Expected clean Star Fox 64 USA Rev 1")
    release = ROOT / "release"
    release.mkdir(exist_ok=True)
    for key, configuration in BUILDS.items():
        build(key, configuration, source, release)
