# Star Fox 64 E01 · v1.1

**Version 1.1** brings the original 4:3 view to native 640×480 interlaced output. It corrects the severe vertical stretch, cropped scene, and misplaced HUD and text seen in the original HQ build.

| Video mode | Download | Use with |
| --- | --- | --- |
| **v1.1 · 640×480i** | [Download v1.1 BPS](https://pxpxpxp.github.io/starfox64-pvm-hud-toggle/Star_Fox_64_E01_v1.1_480i_HUD_Toggle.bps) | NTSC displays and scalers that accept 480i |
| PVM · 640×240p | [Download PVM BPS](https://pxpxpxp.github.io/starfox64-pvm-hud-toggle/Star_Fox_64_E01_PVM_240p_HUD_Toggle.bps) | Progressive CRT setups. The PVM patch is unchanged. |

[Compare gameplay](https://pxpxpxp.github.io/starfox64-pvm-hud-toggle/v1.1/compare.html) · [Source and tests ZIP](https://pxpxpxp.github.io/starfox64-pvm-hud-toggle/Star_Fox_64_E01_v1.1_Source_Tests.zip) · [Build instructions](v1.1/BUILD.md) · [Checksums](SHA256SUMS)

## Upgrading

The previous HQ and experimental R1 download links are **deprecated**. Use the versioned downloads above.

- **Original HQ** users should apply v1.1 to a clean ROM.
- **R1** users already have the same patched game. Version 1.1 updates BPS metadata and package names, and produces the same ROM byte for byte.
- **PVM** users can continue using the 240p build.

## Play

1. Supply a clean, big-endian **Star Fox 64 (USA) (Rev 1)** dump of 12,582,912 bytes. Its MD5 is `741a94eee093c4c8684e66b89f8685e8`.
2. Apply one BPS directly to the clean dump. Do not stack patches.
3. Use **NTSC, 8 MiB Expansion RAM and 4:3**.
4. Combat gauges start hidden. In flight, hold **Z** and tap **D-pad Left** to show them. Repeat to hide them. Targeting, radio and pause remain available.

## Verification

The v1.1 BPS was reproduced from two builds and independently applied with Floating IPS. All 26 regression tests passed. In the matched Corneria capture the targeting brackets and sampled gauges aligned with stock within two display pixels. Gameplay counters matched the original HQ run over 7,000 emulator callbacks. The capture and timing evidence comes from Mupen64Plus, cxd4 and Angrylion. Hardware performance on N64, MiSTer and PVM remains unverified.

[![Original HQ and v1.1 in flight and on the pause screen](v1.1/Star_Fox_64_E01_v1.1_Comparison.png)](https://pxpxpxp.github.io/starfox64-pvm-hud-toggle/v1.1/compare.html)

| File | SHA-256 |
| --- | --- |
| Clean input | `385bcf1901ed12fb1152f3c227d1968cc54ae41e8566da66695df71af40a573f` |
| v1.1 BPS | `bb23b3aeacfdc2e87dfad7c9ce7276ce8a250f36f7a6899b322c60446871e72d` |
| v1.1 patched ROM | `be6d240ad415dbfc4e7fba5fc639a1267bd0461c175fd1ae26103a23f57003ea` |
| PVM BPS | `01e94974c4047796d41a6c1a3d49cba9049b04b6b84b8ab65823f6c0d0ece21c` |
| PVM patched ROM | `48878525e2ade774c401f5463957e141ad21c975485f0b475b22ac0c3d6e4e6e` |

Verify the desired patch in memory from a repository checkout.

```sh
python3 v1.1/source/verify_480i.py /path/to/clean.z64
python3 source/verify-pvm.py /path/to/clean.z64
```

[Renderer changes and emulator evidence](v1.1/) · [PVM source](source/README.md) · [Project site](https://pxpxpxp.github.io/starfox64-pvm-hud-toggle/)

An unofficial project based on the [Star Fox 64 decompilation](https://github.com/sonicdcer/sf64). No ROMs or save files are distributed.
