> This R1 build guide is archived. See the [current v1.1 instructions](../../v1.1/BUILD.md).

# Building and testing E01 R1

## Source paths

Use an expendable, fresh checkout. The upstream initialization job cleans generated directories. The patch applies to the [sf64 project](https://github.com/sonicdcer/sf64) at commit `4235c59f00b04440e3fd5fec49f0bc80e48cf212`.

- For clean upstream, use **source/renderer-e01-480i-r1.patch**. This is the complete renderer delta.
- If the archived `renderer-e01-hq480i.patch` is already applied to that revision, use **source/hq-to-r1.patch** instead. Both paths were checked to produce the same source. Do not apply both R1 source files.
- The PVM branch stays separate. The sole BPS in this bundle always starts from a clean USA Rev 1 image regardless of the chosen source path.

The archived HQ source patch used for the incremental diff has SHA-256 `8be44f306c99f7603031100f3f231fe9b2d36230d4f4788e337eb77a530aeb9f`. The comparison PVM source patch has SHA-256 `e2db76a80d96675eb88c756c52c0aa7eb7e6351f6b3ac95594d6fbac23c7d149`.

## Rebuild on Linux

The tested host was x86-64 Debian 13 with GCC 14.2, GNU MIPS binutils 2.44, Python 3.12, CMake 3.31.10 and Ninja. Install git, GNU make, build-essential, wget, binutils-mips-linux-gnu, Python development headers and venv support. The pinned submodules include Torch `6ca699d508d2b62ab51d290e6a38a1a24f7d83cf` and splat `441af8f682454154aae6d593d0938f23c747a1bc`. The upstream recomp target fetches decompals IDO 5.3 v1.0. The Linux tarball used here has SHA-256 `87fc6e0e5ccf7154b48efdfe15462b1b7e1be561a2abdad36585fa88f8c91909`. Dependencies and compiler binaries are external.

Run from the extracted package and set CLEAN to your own verified dump. Choose an unused work directory. The commands below use the complete patch.

```bash
set -eu
PKG="$PWD"
CLEAN=/absolute/path/to/clean.z64
WORK="$(mktemp -d)"
python3 "$PKG/source/verify_r1.py" "$CLEAN"
cd "$WORK"
git clone https://github.com/sonicdcer/sf64.git sf64
cd sf64
git checkout --detach 4235c59f00b04440e3fd5fec49f0bc80e48cf212
git submodule update --init --recursive
git apply --check "$PKG/source/renderer-e01-480i-r1.patch"
git apply "$PKG/source/renderer-e01-480i-r1.patch"
cp "$CLEAN" baserom.us.rev1.z64
python3 -m venv "$WORK/env"
source "$WORK/env/bin/activate"
python3 -m pip install -r tools/requirements-python.txt 'cmake==3.31.10' ninja
make -C tools recomp mio0
cmake -S tools/Torch -B tools/Torch/cmake-build-release -GNinja \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_MK64=OFF -DBUILD_FZERO=OFF -DBUILD_SM64=OFF
cmake --build tools/Torch/cmake-build-release -j4
make init VERSION=us REV=rev1 COMPARE=0 N_THREADS=4
python3 "$PKG/tests/test_dma.py" "$PWD"
python3 "$PKG/source/build_e01.py" "$PWD" "$WORK/output"
cmp "$WORK/output/"*.bps "$PKG/"*.bps
```

The standard stock hash comparison is disabled for the modified renderer. The replacement checks pin the clean input, renderer, HUD hook layout, target SHA-256, BPS hashes and CRCs. The HUD builder resolves the five call sites within their caller ranges, verifies a unique match per site, checks the unused pause slot and inserts the 304-byte assembly. It preserves the header and IPL3 apart from CIC6102 checksums, checks allowed byte ranges, then round-trips the BPS in memory. The output directory must be new. The builder emits a BPS and JSON manifest only. Its strict hashes identify this revision and will reject further source revisions until intentionally updated.

The compressor warns about an unknown table at `0xDDD00`. Stock US 1.1 uses `0xDE480`. The changed executable moves this table. The DMA test compares the linker symbol and all 64 contiguous ranges and compression modes, checks the terminator, independently decodes all 51 MIO0 entries and compares bytes against the linked image, accounting for the header checksum and table relocation. The original toolchain also emitted a ucode MIPS3 warning and a linker warning about an RWX segment in the intermediate ELF. Those warnings did not prevent reproducible builds or the recorded emulator boot.

## Regression suite

Run the following from the package root. The runtime tests use the included evidence without requiring a game file. The machine tests apply the bundled BPS in memory. The final test needs a built renderer checkout from the previous section.

```bash
python3 -m pip install 'unicorn==2.1.4' 'Pillow>=10'
python3 tests/test_runtime.py
python3 tests/test_machine.py /path/to/clean.z64
python3 tests/test_dma.py /path/to/built/sf64
```

The 17 Unicorn tests run the big-endian ROM instructions at the recorded symbols. They inspect generated RDP and RSP commands, calibration of texture sampling, the HAF1 structure passed to the OS, matrix arguments, stride and bounds, and input masking and restoration. Native draw callbacks are stubbed only where needed to observe the wrapper’s cursor behavior. The eight runtime checks cover the two field origins, game counters, HUD transitions, pause, matched state, RGB integrity and visual landmarks. Together with the DMA check, 26 tests passed. See [results.txt](verification/results.txt).

At game frame 1747, with stock rows repeated for 4:3 presentation, the green bracket bounds were (291,158)–(349,215) in stock and (290,157)–(348,215) in R1. The R1 result is 59×59 pixels with inclusive endpoints. The tests also measure the red bomb icons and yellow shield bar. The old HQ frame fails all three region checks. This is a landmark comparison in a specific scene. It does not imply pixel identity between a progressive and an interlaced renderer.

## Reproduce the software captures

[Capture sources](capture/) include the headless VI output adapter, controller script, symbol subsets, CSV writer and PNG exporter. The capture program targets little-endian x86-64 Linux and the pinned API layouts. It disables the speed limiter, opens a new save/configuration directory for each run and uses one controller without a pak. The input schedule is in `run.c`. There is no audio output plugin. The adapter copies the filtered Angrylion VI output without window scaling, post-processing or hidden overscan. The RDP and RSP internals are unchanged.

The published HQ BPS SHA-256 is `c41d728204ab26de873a569d3acd00faee9c6492a6261625ddfcd3df0f0415f7`. For historical comparison, use a local copy of the deprecated HQ patch and apply it separately to a clean dump. The commands assume Floating IPS is available as `flips`. The independent check used revision `ff216a75df0987047a67d7923567dc4482ce07ac`. Use absolute paths to the two inputs and a new output directory.

```bash
set -eu
CLEAN=/absolute/path/to/clean.z64
HQPATCH=/absolute/path/to/published-HQ.bps
OUT="$(mktemp -d)"
flips --apply "$HQPATCH" "$CLEAN" "$OUT/hq.z64"
flips --apply Star_Fox_64_E01_480i_R1_Experimental_HUD_Toggle.bps "$CLEAN" "$OUT/r1.z64"
cd capture
bash bootstrap.sh
python3 vi_control.py "$OUT/hq.z64" "$OUT/control.z64"
unset EARLY_GAUGES
python3 route.py "$CLEAN" "$OUT/reference" stock.map 0 7000
python3 route.py "$OUT/hq.z64" "$OUT/before" hq.map 0x800a4048 7000
python3 route.py "$OUT/r1.z64" "$OUT/after" r1.map 0x800a37b8 7000
python3 route.py "$OUT/control.z64" "$OUT/vi_only" hq.map 0x800a4048 700
export EARLY_GAUGES=1
python3 route.py "$CLEAN" "$OUT/flight_stock" stock.map 0 5684
python3 route.py "$OUT/hq.z64" "$OUT/flight_hq" hq.map 0x800a4048 5684
python3 route.py "$OUT/r1.z64" "$OUT/flight_r1" r1.map 0x800a37b8 5684
python3 export.py "$OUT" "$OUT/evidence" 5601 5601 5605
```

The bootstrap script lists native dependencies and upstream commits. For this run the same core was linked against the available SDL2 and libpng libraries using explicit include and library paths. The included bootstrap uses pkg-config. The diagnostic control changes one byte of the published HQ instruction at ROM offset `0x4C62` from 02 to 08 and recalculates the checksum. Its trace is truncated to the common first 700 callbacks. No control BPS is distributed.

Reruns can shift by a game update around scene changes. The final three exporter arguments are HQ, R1 and stock callback numbers for the early-gauges run. Choose captured samples with matching game frame and player XYZ and a same-buffer field pair for both interlaced images. The exporter rejects unmatched states. Do not force mismatched frames into a comparison. Preserve the archived fixtures and compare reruns in a separate directory.

CSV columns before `status` are decimal except for raw IEEE-754 player position words `x`, `y` and `z` in hexadecimal. The 14 VI registers starting at `status` are hexadecimal. Stock has no toggle byte, so its `hud` column is always a sentinel zero. `keys` records the next scripted poll. The state tuple in the JSON index is ordered as state, play, game, level, player, x, y, z and cs. PNGs discard the unused alpha byte. The index includes both raw RGBA and exported RGB SHA-256 hashes.
