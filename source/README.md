# Renderer sources

The current 480i release is [v1.1](../v1.1/README.md). See its [renderer patch](../v1.1/source/renderer-e01-480i-v1.1.patch), [build instructions](../v1.1/BUILD.md) and [regression tests](../v1.1/tests/). The original HQ and R1 links are deprecated. This directory preserves the original PVM sources and historical HQ files.

## PVM and archived HQ sources

- `renderer-e01-hq480i.patch`: archived predecessor renderer delta for the separate experimental native 640×480 interlaced build; pinned to the same upstream commit.
- `renderer-e01.patch`: recovered native E01 640×240 renderer changes for the Star Fox 64 decompilation, base revision `4235c59f00b04440e3fd5fec49f0bc80e48cf212`, original candidate `baf4a1e7779a6dd0e9a45f7e063c1df14e792c81`.
- `fox-work/build-hudless.py`: exact archived patch generator. The `pvm` configuration expects E01 base SHA-256 `d8bfb05df6c6c62e2a70a8d6242a081d2b41aff0d90ee69a65b667431199ea98`.
- `sm64-work/fox-hud.s`: Star Fox gameplay overlay/input assembly. `sm64-work/build-toggle.py` is the original shared archive dependency for its `assemble` helper, not needed for patch application.
- `n64mods.py`: shared BPS and CIC tools.

Prerequisites for rebuilding the renderer are the verified Rev 1 ROM, matching official IDO 5.3/Torch toolchain and original decompilation dependencies. The archived HUD generator expects big-endian GNU MIPS binutils (VR4300) under `sm64-work/toolchain/root/usr`. No tool binaries or game data are supplied. The archived command-line entry point builds both configurations; use the `pvm` function directly if you only have the verified E01 PVM base. These are source references, not a claim that every toolchain dependency is installed here. The `hq` function expects the separately compiled HQ base SHA-256 `a628f97b529a710e68e39077fe8fed3f8e09fe5238573432e50bdfdd8b741375`.
