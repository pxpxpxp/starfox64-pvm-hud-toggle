# Source layout

- `renderer-e01.patch`: recovered native E01 640×240 renderer changes for the Star Fox 64 decompilation, base revision `4235c59f00b04440e3fd5fec49f0bc80e48cf212`, original candidate `baf4a1e7779a6dd0e9a45f7e063c1df14e792c81`.
- `fox-work/build-hudless.py`: exact archived patch generator. The `pvm` configuration expects E01 base SHA-256 `d8bfb05df6c6c62e2a70a8d6242a081d2b41aff0d90ee69a65b667431199ea98`.
- `sm64-work/fox-hud.s`: Star Fox gameplay overlay/input assembly. `sm64-work/build-toggle.py` is the original shared archive dependency for its `assemble` helper, not needed for patch application.
- `n64mods.py`: shared BPS and CIC tools.

Prerequisites for rebuilding the renderer are the verified Rev 1 ROM, matching official IDO 5.3/Torch toolchain and original decompilation dependencies. The archived HUD generator expects big-endian GNU MIPS binutils (VR4300) under `sm64-work/toolchain/root/usr`. No tool binaries or game data are supplied. The archived command-line entry point builds both configurations; use the `pvm` function directly if you only have the verified E01 PVM base. These are source references, not a claim that every toolchain dependency is installed here.
