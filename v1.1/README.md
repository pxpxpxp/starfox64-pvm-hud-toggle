# Star Fox 64 E01 480i v1.1

Version 1.1 promotes the tested R1 renderer. The BPS metadata and patch checksum changed, and the patched ROM is byte-identical to R1. Existing R1 players can keep their current ROM. Original HQ users should apply v1.1 to a clean dump.

This standalone patch restores the 4:3 composition of the original game at native 640×480 interlaced resolution. The corrected video output, targeting brackets, gauges, dialogue and pause page were checked on a scripted Corneria route under software emulation. Physical hardware remains unverified.

## Play

1. Use your own unmodified, big-endian **Star Fox 64 (USA) (Rev 1)** dump. Expected size is 12,582,912 bytes and MD5 is `741a94eee093c4c8684e66b89f8685e8`.
2. Apply `Star_Fox_64_E01_v1.1_480i_HUD_Toggle.bps` directly to that clean file with a BPS patcher. Do not stack it with the published PVM or HQ release. Alternatively run the included Python command below.
3. Set **NTSC, 8 MiB RDRAM and 4:3**. The renderer blanks the display on unsupported memory or TV configurations. Use an output chain that accepts 480i.
4. In flight, hold **Z** and tap **D-pad Left** to show the combat gauges. Repeat to hide them. They start hidden. Targeting, radio dialogue and the pause page remain available.

From the extracted folder, verify the BPS without writing a ROM or use the second command to create a new output file. Both use Python 3.10 or newer with no third-party packages.

```sh
python3 source/verify_480i.py /path/to/clean.z64
python3 source/verify_480i.py /path/to/clean.z64 --output /path/to/StarFox-E01-v1.1.z64
```

## Inspect the result

Open [compare.html](compare.html) after extracting the ZIP. Switch references or enable the wipe slider. The comparison PNG shows the exact HQ and v1.1 rasters for game frames 1747 and 2117. The original PNGs, raw register traces and [matched frame index](verification/matched.json) are included. Individual images link from the viewer.

| Run | Check | Result |
| --- | --- | --- |
| Early gauges | Game frame 1747, HQ and v1.1 VI 5601, stock VI 5605 | Equal level, game and play states, player state, XYZ position and cutscene count. The green targeting brackets and sampled gauge regions land within two display pixels of stock. |
| Main route | VI 5920 → 5990 → 6255 | Gauges hidden → shown → hidden. The aiming brackets remain. Radio text is visible at 6255. |
| Pause | VI 6416 and 6417 | Full pause card, three pilot panels, names and shield bars. |
| Resume | VI 6950 | Flight and radio resume with the gauges still hidden. |
| Field-step control | VI 480 and 700 | Changing only the vertical step repairs scanout but leaves 2D positions and sizes wrong. v1.1 also corrects the layout. |

The source, test and evidence bundle contains no ROMs, save data, emulator binaries or toolchains. Both published BPS files remain unchanged. This is an unofficial project based on the [Star Fox 64 decompilation](https://github.com/sonicdcer/sf64/tree/4235c59f00b04440e3fd5fec49f0bc80e48cf212) and the [E01 renderer and HUD work](https://github.com/pxpxpxp/starfox64-pvm-hud-toggle).

## What caused the crop

The [November 30 trace](https://github.com/pxpxpxp/starfox64-pvm-hud-toggle/blob/main/source/hq-runtime-verification.json) shows the serrate bit set and the correct width. The low 12 bits of VI Y scale were `0x200`, or half a source row per field line. The two fields kept sampling roughly the top quarter of the image. They stretched it across the display. At the same time the [HQ patch](https://github.com/pxpxpxp/starfox64-pvm-hud-toggle/blob/main/source/renderer-e01-hq480i.patch) globally changed the logical screen dimensions. Existing coordinates, glyph advances and texture sizes still assumed 320×240. The [PVM patch](https://github.com/pxpxpxp/starfox64-pvm-hud-toggle/blob/main/source/renderer-e01.patch) provided the working precedent for keeping a separate physical width.

| Layer | v1.1 behavior |
| --- | --- |
| Projection and layout | Retain 320×240 game coordinates, eight-unit logical margins, original orthographic bounds of ±160 and ±120 and the original 4:3 perspective. Keep the existing font assets, glyph widths and advances. |
| VI | Use NTSC HAF1 timings. `SCALE(0.5f, 0.5f)` encodes the reciprocal step and half-line phase as `0x02000800`. Each field advances two source rows and begins one row apart. Gamma and dither settings follow the game. |
| Raster | Map both axes to twice the logical resolution at the final viewport, scissor, fill or texture command. The RDP writes both row parities of a complete 640×480 image. The VI alternates the fields read from that image. |
| Typography and clipping | The 17 texture helpers, HUD subrectangles and message glyphs share one destination conversion. The logical 13×13 radio glyph becomes 26×26 with its original atlas offset. At unit scale the texture step is 512 on each physical axis. Flips exchange the axes. Negative edges advance S or T before packing to avoid unsigned wrap. |
| Viewports and clears | Scale the four versus viewports, main and reset viewports, divider bars, depth clears and starfield. Respect inclusive fill-cycle and exclusive one-cycle edges. Clear each buffer independently because a 1440-line rectangle exceeds the RDP coordinate range. Offscreen model textures keep their own dimensions. |
| Memory | Z starts at `0x80401000`. Three RGBA16 framebuffers start at `0x8057f780`, `0x80615780` and `0x806ab780`. Each occupies `0x96000` bytes. The exclusive end is `0x80741780`. CPU and fault display paths use the physical stride. |
| Timing and input | Retain the game scheduler and the existing HUD assembly. Relink all five call sites against the new map. Hidden routines still update game state and restore the display-list cursor. The chord is masked during flight input processing, then native samples are restored. |

## Validation and limits

Floating IPS independently applied the new BPS. The software emulator ran that applied image. An independent recompilation from the exported patch reused extracted assets and generated linker inputs and reproduced identical renderer and BPS hashes. The original HUD assembly also reproduced the published HQ target from the archived renderer and map.

For all 7,000 main-route samples, HQ and v1.1 matched on game and system counters, game and play states, player state and XYZ, level, cutscene count, input schedule, HUD flag and requested VIs per update. The field step changed as intended. At 23 callbacks before active flight the selected framebuffer origin also differed. All v1.1 origins after initial setup resolve to valid buffer bases and the expected parity-specific offsets. The comparison concerns recorded state, not bitwise equality of every game variable.

| Runtime check | Observed in v1.1 |
| --- | --- |
| Configured fields from VI 2 through 7000 | 6,999 samples with status `0x1304e`, width 640, VSYNC 524, X scale `0x400`, Y scale `0x02000800` |
| Parity 0 / 1 | Origin at base + 1,280 / 2,560 bytes, vertical starts 35–509 / 37–511 |
| Main-route HUD edges | Visible at 5963 and hidden at 6203, once each despite held input |
| Pause state | Entered at 6343, left at 6503. The game counter held at 2117 during the stable pause. |
| Active flight, VI 5500–6300 | 400 game updates over 800 callback intervals for stock, published HQ and v1.1 |
| Resumed flight, VI 6520–7000 | 240 updates over 480 intervals for all three |

These are guest counters in Mupen64Plus with cxd4 and Angrylion RDP Plus. The speed limiter was disabled and audio output was disconnected. These runs do not establish real-time performance, controller latency or audio synchronization. The new captures use a fresh route with the same milestone numbers as the archive. They are not presented as the original November pixels. The stock route omits the HUD chord and can diverge later in flight. Only the earlier position-matched stock sample is used in the three-way comparison. The stock VI emits 640×240 samples from a 320-wide guest buffer. The viewer presents those at 4:3. Both HQ and v1.1 captures are raw 640×480 RGB exports from the filtered VI. Interlaced motion may show alternating lines.

**Open hardware checks** include a cold boot and reset on an NTSC N64 with Expansion Pak or MiSTer, a 4:3 480i display or PVM, field stability and overscan during motion, repeated gauge toggles, radio, pause, boss and countdown transitions, four-player boundaries and sustained timing in demanding stages. The four quadrant display-list commands and non-Corneria HUD wrappers have unit coverage only. No full campaign, real multiplayer, audio or rumble test was performed.

See [BUILD.md](BUILD.md) for both source patch paths, test commands and emulator reproduction. [source/expected.json](source/expected.json) records checksums, hook addresses and build fingerprints. The separate checksums file covers the bundle contents. Internal capture keys such as `flight_r1` identify the recorded run used for v1.1.
