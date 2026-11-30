from pathlib import Path
import os
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from n64mods import encode_bps, read_u32, set_rom_checksum, sha256, verify_diff, write_checked

TOOLS = ROOT / "toolchain/root/usr"
OVERLAY = 0x807FF000
TAIL = 0x7FF000
STAGE = ROOT / "release"
BIG = 0x80000000

VARIANTS = {
    "pvm": {
        "sha": "bd03a84dbd9371ed0f5dab1d9af27415cbffeac53d882bb55daf2561e34330fb",
        "name": "SM64_Shindou_Plus_v3_3_PVM_240p",
        "start": 0x8018278C, "end": 0x80182940, "input_site": 0x3CC4,
        "native_pool_init": 0x80116424, "native_dma_read": 0x801168B4, "invalidate_icache": 0x801C3CF0,
        "native_read_inputs": 0x800E5718, "player1_controller": 0x801CD9D4,
        "hud_display": 0x801DBB20, "menu_mode": 0x801D1908, "dialog_id": 0x801D1894,
        "mario_state": 0x801CDD54, "vi_count": 0x801CD970,
        "power_layout": 0x801D2A00, "power_previous": 0x80201D00, "power_timer": 0x801D2A0C,
        "ortho_matrix": 0x80175B44, "draw_power": 0x80181C74,
    },
    "hq": {
        "sha": "38faecd487f51a6c499e8c22d216707209d6536caaafd18bde707aa615be986f",
        "name": "SM64_H480_E06_LRZ_HQ_480i",
        "start": 0x801C56AC, "end": 0x801C57D0, "input_site": 0x3CD4,
        "native_pool_init": 0x8015A394, "native_dma_read": 0x8015A824, "invalidate_icache": 0x80206A60,
        "native_read_inputs": 0x80129728, "player1_controller": 0x80210744,
        "hud_display": 0x8021E770, "menu_mode": 0x80214678, "dialog_id": 0x80214604,
        "mario_state": 0x80210ABC, "vi_count": 0x802106E0,
        "power_layout": 0x80215770, "power_previous": 0x80244950, "power_timer": 0x8021577C,
        "ortho_matrix": 0x801B8C74, "draw_power": 0x801C4B94,
    },
}


def mips_tool(tool, args, cwd, capture=False):
    env = os.environ | {"LD_LIBRARY_PATH": str(TOOLS / "lib/x86_64-linux-gnu")}
    return subprocess.run([TOOLS / f"bin/mips-linux-gnu-{tool}", *args], cwd=cwd, env=env,
                          check=True, capture_output=capture, text=capture)


def assemble(file, folder, address, symbols):
    name = Path(file).stem
    header = "".join(f".equ {key}, {value:#x}\n" for key, value in symbols.items())
    (folder / f"{name}.s").write_text(header + (ROOT / file).read_text())
    mips_tool("as", ["-EB", "-march=vr4300", "-mabi=32", "-G0", "-o", f"{name}.o", f"{name}.s"], folder)
    mips_tool("ld", ["-m", "elf32btsmip", f"-Ttext={address:#x}", "-e", f"{address:#x}",
                     "-o", f"{name}.elf", f"{name}.o"], folder)
    mips_tool("objcopy", ["-O", "binary", "-j", ".text", f"{name}.elf", f"{name}.bin"], folder)
    names = {}
    table = mips_tool("nm", ["-n", f"{name}.elf"], folder, True).stdout
    for line in table.splitlines():
        if len(fields := line.split()) == 3:
            names[fields[2]] = int(fields[0], 16)
    return (folder / f"{name}.bin").read_bytes(), names


def insn(address, link=False):
    return struct.pack(">I", (0x0C000000 if link else 0x08000000) | ((address & 0x0FFFFFFF) >> 2))


def build(key, v, clean):
    baseline = (ROOT / f"{key}-base.z64").read_bytes()
    if sha256(baseline) != v["sha"] or baseline[TAIL:] != b"\xff" * 4096:
        raise ValueError(f"{key}: original ROM or cartridge padding mismatch")
    delta = read_u32(baseline, 8) - 0x1000
    start, end = v["start"] - delta, v["end"] - delta
    native_hud = baseline[start:end]
    if native_hud[:8].hex() != "27bdffe0afbf0014" or native_hud[-16:].hex() != "8fbf001427bd002003e0000800000000":
        raise ValueError(f"{key}: native renderer boundaries changed")

    work = ROOT / f"hook-{key}"
    work.mkdir(exist_ok=True)
    (work / "native-hud.bin").write_bytes(native_hud)
    syms = {k: a for k, a in v.items() if isinstance(a, int)}
    overlay, entries = assemble("hud-overlay.s", work, OVERLAY, syms)
    loader, _ = assemble("hud-loader.s", work, v["start"] + 8, syms)
    if len(overlay) > 4096 or len(loader) + 8 > len(native_hud):
        raise ValueError(f"{key}: loader or HUD overlay exceeds its space")
    result = bytearray(baseline)
    entry = insn(entries["overlay_draw"]) + b"\0" * 4 + loader
    write_checked(result, start, native_hud[:len(entry)], entry)
    write_checked(result, 0x1318, insn(v["native_pool_init"], True), insn(v["start"] + 8, True))
    write_checked(result, v["input_site"], insn(v["native_read_inputs"], True), insn(entries["overlay_input"], True))
    write_checked(result, TAIL, b"\xff" * len(overlay), overlay)
    set_rom_checksum(result, baseline, 6102)
    verify_diff(result, baseline, [(start, start + len(entry)), (0x1318, 0x131C),
                                  (v["input_site"], v["input_site"] + 4), (TAIL, TAIL + len(overlay))])
    (ROOT / f"{key}-toggle.z64").write_bytes(result)
    filename = f'{v["name"]}_HUD_Toggle.bps'
    patch = encode_bps(clean, result, f'{v["name"]} HUD toggle and three-second damage meter, clean USA base')
    (STAGE / filename).write_bytes(patch)
    print(key, filename, sha256(result), f"state={entries['hud_state']:#x}", f"code={len(overlay)}", flush=True)


if __name__ == "__main__":
    clean = (ROOT.parent / "sm64-input/Super Mario 64 (USA).z64").read_bytes()
    STAGE.mkdir(exist_ok=True)
    for key, variant in VARIANTS.items():
        build(key, variant, clean)
