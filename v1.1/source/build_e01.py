#!/usr/bin/env python3
"""Link the archived E01 HUD assembly using the new map and write a clean-base BPS."""
from pathlib import Path
import argparse
import json
import os
import re
import struct
import subprocess
import tempfile
from n64mods import encode_bps, read_bps, set_rom_checksum, sha256, verify_diff, write_checked

HERE = Path(__file__).resolve().parent
CLEAN = '385bcf1901ed12fb1152f3c227d1968cc54ae41e8566da66695df71af40a573f'
OFFSET = 0x7ffff400
NAME = 'Star_Fox_64_E01_v1.1_480i_HUD_Toggle.bps'


def bundled_patch():
    # Standalone ZIP packages contain the BPS alongside the package README.
    # In a repository checkout the published file lives one directory higher.
    local = HERE.parent / NAME
    return local if local.is_file() else HERE.parent.parent / NAME


SYMBOLS = dict(display_cursor='gMasterDisp', single_update='HUD_SinglePlayer',
               vs_update='HUD_VS_Radar', boss_update='HUD_DrawBossHealth',
               countdown_update='AllRange_DrawCountdown', native_play_update='Play_Update',
               main_controller='gMainController', controller_hold='gControllerHold',
               controller_press='gControllerPress')
CALLS = [
    ('Play_Main', 'RCP_SetupDL', 'native_play_update', 'fox_input'),
    ('HUD_Draw', 'FoBase_Draw', 'single_update', 'fox_single_hud'),
    ('HUD_Draw', 'FoBase_Draw', 'vs_update', 'fox_vs_hud'),
    ('Game_Update', 'Game_SpawnActor', 'boss_update', 'fox_boss_hud'),
    ('Game_Update', 'Game_SpawnActor', 'countdown_update', 'fox_countdown_hud'),
]


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def read_map(path):
    return {name: int(addr, 16) for addr, name in
            re.findall(r'^\s*(0x[0-9a-fA-F]+)\s+(\w+)\s*$', path.read_text(), re.M)}


def assemble(space, refs):
    prefix = os.getenv('MIPS_PREFIX', 'mips-linux-gnu-')
    with tempfile.TemporaryDirectory() as temp:
        def tool(name, *args):
            return subprocess.check_output([prefix+name, *args], cwd=temp, text=True)
        definitions = ''.join(f'.equ {k}, {v:#x}\n' for k, v in refs.items())
        Path(temp, 'hud.s').write_text(definitions + (HERE / 'fox-hud.s').read_text())
        tool('as', '-EB', '-march=vr4300', '-mabi=32', '-G0', '-o', 'hud.o', 'hud.s')
        tool('ld', '-m', 'elf32btsmip', f'-Ttext={space:#x}', '-e', hex(space), '-o', 'hud.elf', 'hud.o')
        tool('objcopy', '-O', 'binary', '-j', '.text', 'hud.elf', 'hud.bin')
        names = {v[2]: int(v[0], 16) for line in tool('nm', '-n', 'hud.elf').splitlines()
                 if len(v := line.split()) == 3}
        return Path(temp, 'hud.bin').read_bytes(), names


def jump(addr, link=True):
    return struct.pack('>I', (0x0c000000 if link else 0x08000000) | ((addr & 0xfffffff) >> 2))


def install(base, sy):
    check(len(base) == 0xc00000 and base[:4].hex() == '80371240', 'Expected compressed US Rev 1 renderer')
    expected = {'gZBuffer': 0x80401000, 'gTaskOutputBuffer': 0x80497000,
                'gAudioHeap': 0x804c7000, 'gTextureRenderBuffer': 0x80577000,
                'gFillBuffer': 0x8057e880, 'gFrameBuffers': 0x8057f780}
    check(all(sy[k] == v for k, v in expected.items()), 'Unexpected buffers layout')
    check(sy['gFrameBuffers'] + 3 * 640 * 480 * 2 == 0x80741780, 'Bad triple buffer end')
    refs = {k: sy[v] for k, v in SYMBOLS.items()}
    space = sy['Pause_Update']
    pos = space - OFFSET
    check(base[pos:pos+8].hex() == '27bdffe83c068017', 'Unknown spare routine')
    for word in (jump(space), jump(space, False), struct.pack('>I', space)):
        check(not any(m.start() % 4 == 0 for m in re.finditer(re.escape(word), base)),
              'Pause_Update is referenced')
    hook, entries = assemble(space, refs)
    check(len(hook) <= min(0x150, sy['Play_CheckMedalStatus']-space), 'HUD hook too large')
    check(hook[entries['hud_visible']-space:entries['hud_visible']-space+4] == bytes(4), 'HUD default')
    out = bytearray(base)
    write_checked(out, pos, base[pos:pos+len(hook)], hook)
    changes = [(pos, pos+len(hook))]
    evidence = {}
    for lo, hi, dest, symbol in CALLS:
        before = jump(refs[dest])
        sites = [i for i in range(sy[lo]-OFFSET, sy[hi]-OFFSET, 4) if base[i:i+4] == before]
        check(len(sites) == 1, 'Expected a unique call to '+dest+' in '+lo)
        i, = sites
        write_checked(out, i, before, jump(entries[symbol]))
        evidence[symbol] = dict(site=hex(i+OFFSET), native=hex(refs[dest]), hook=hex(entries[symbol]))
        changes.append((i, i+4))
    set_rom_checksum(out, base, 6102)
    verify_diff(out, base, changes)
    return bytes(out), dict(sites=evidence, hud_visible=hex(entries['hud_visible']),
                            hook_bytes=len(hook), buffer_start=hex(sy['gFrameBuffers']),
                            buffer_end=hex(0x80741780))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path, help='built, patched sf64 checkout')
    parser.add_argument('output', type=Path, help='new output directory')
    args = parser.parse_args()
    clean = (args.tree / 'baserom.us.rev1.z64').read_bytes()
    check(sha256(clean) == CLEAN, 'Wrong source, use an unmodified big-endian USA Rev 1 dump')
    base = (args.tree / 'build/starfox64.us.rev1.z64').read_bytes()
    sy = read_map(args.tree / 'build/starfox64.us.rev1.map')
    check('E01_TextureRect' in sy, 'Missing v1.1 renderer')
    manifest = HERE / 'expected.json'
    if manifest.exists():
        expected = json.loads(manifest.read_text())
        check(sha256(base) == expected['renderer'], 'Renderer differs from tested build')
    out, report = install(base, sy)
    patch = encode_bps(clean, out, 'Star Fox 64 USA Rev 1 / E01 480i v1.1 / HUD toggle')
    check(read_bps(clean, patch) == out, 'Round trip failed')
    report.update(clean=CLEAN, renderer=sha256(base), target=sha256(out), patch=sha256(patch),
                  crc32=[f'{n:08x}' for n in struct.unpack('<III', patch[-12:])], cic6102=out[16:24].hex())
    if manifest.exists():
        check(report == expected, 'Build differs from test manifest')
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / NAME).write_bytes(patch)
    (args.output / 'build.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
