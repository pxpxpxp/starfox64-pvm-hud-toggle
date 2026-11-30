# Star Fox 64 // E01 PVM HUD Toggle
Two standalone E01 BPS patches with a reversible gameplay HUD: native 640×240 progressive PVM, and an experimental 640×480 interlaced branch. No ROM, save, BIOS, or emulator binaries are distributed.

## Play
1. Supply your own unmodified **Star Fox 64 (USA) (Rev 1)**, big-endian `.z64` (12,582,912 bytes). Its MD5 is `741a94eee093c4c8684e66b89f8685e8`.
2. Apply either [240p PVM](Star_Fox_64_E01_PVM_240p_HUD_Toggle.bps) or [480i HQ experimental](Star_Fox_64_E01_HQ_480i_Experimental_HUD_Toggle.bps) directly to that ROM with a BPS-compatible patcher. Do not stack patches.
3. Use **8 MiB Expansion RAM**, NTSC and **4:3**. On MiSTer, use a compatible stock N64 core; no MiSTer Main modification is needed.
4. In flight, hold **Z** and tap **D-pad Left**. The game starts with combat gauges hidden; repeat the chord to turn them on or off. Targeting, radio dialogue and pause are retained.

| Artifact | SHA-256 |
| --- | --- |
| Clean input | `385bcf1901ed12fb1152f3c227d1968cc54ae41e8566da66695df71af40a573f` |
| 240p BPS patch | `01e94974c4047796d41a6c1a3d49cba9049b04b6b84b8ab65823f6c0d0ece21c` |
| 240p patched ROM | `48878525e2ade774c401f5463957e141ad21c975485f0b475b22ac0c3d6e4e6e` |
| 480i BPS patch | `c41d728204ab26de873a569d3acd00faee9c6492a6261625ddfcd3df0f0415f7` |
| 480i patched ROM | `bab87c4d5369c60f9251e9f8ac881383360714a4584df1de805442779f736535` |

## What changes
The original presents a 320×240 gameplay sample grid. E01 PVM doubles the horizontal sampling to 640 while retaining 240 progressive lines and a 4:3 display aspect. It is not a widescreen patch, does not add frames, and does not replace raster art. The HUD hook leaves gameplay updates active and suppresses only the selected overlay draw commands while hidden. No changes to MiSTer Main.

## Evidence and scope
The exact BPS applied to the verified USA Rev 1 source; the source, target and patch CRCs and patched CIC6102 header checksum passed. Gameplay evidence is silent software capture from Mupen64Plus with Angrylion and cxd4, using a disposable save directory. This is not physical MiSTer, N64 or PVM verification, and does not establish hardware timing, surround/audio, rumble, or full campaign/multiplayer coverage.

The 240p comparison PNG was checked pixel-for-pixel against progressive frame 5920 after nearest-neighbor row doubling. Its 640×480 file size is for 4:3 presentation, not native timing. The Arwing art in the header is a separate illustration. The HQ build is genuinely 480i, not 480p. Its legacy layouts and effects may still crop or stretch. See [HQ evidence](source/hq-runtime-verification.json).

Run `python3 source/verify-pvm.py /path/to/your-clean.z64` to verify the 240p patch or append `--hq` for 480i, without saving a ROM.

## Source
The source folder contains the recovered E01 renderer delta and exact HUD patch-generation sources. Source usage and dependencies are documented in [source/README.md](source/README.md). The E01 rendering work is based on the [Star Fox 64 decompilation](https://github.com/sonicdcer/sf64). Star Fox 64 and its assets belong to their respective rights holders; this is an unofficial project.
