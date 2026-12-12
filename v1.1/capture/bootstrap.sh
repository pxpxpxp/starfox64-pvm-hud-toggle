#!/usr/bin/env bash
# From this folder on x86-64 Linux with GCC, git, make, pkg-config, nasm,
# SDL2, zlib and libpng development files installed.
set -euo pipefail
checkout() {
    git clone --no-checkout "https://github.com/$1.git" "$2"
    git -C "$2" checkout --detach "$3"
}
checkout mupen64plus/mupen64plus-core core b0d68c20f49b8f833afa21450e0e8874c87c13c4
checkout mupen64plus/mupen64plus-rsp-cxd4 rsp 69bbe12e1ebab0e2fadb3a4d640cb3ef880ca641
checkout ata4/angrylion-rdp-plus rdp 9c8b9ed3e7d7f00dff8bc872ccdd3fba1a3673fc
make -C core/projects/unix -j4 all OSD=0 NETPLAY=0 VULKAN=0
make -C rsp/projects/unix -j4 all APIDIR="$PWD/core/src/api" HLEVIDEO=0 SSE=SSE2
cp rdp/src/core/version.h.in rdp/src/core/version.h
gcc -O3 -march=native -fPIC -Irdp/src -c rdp/src/core/n64video.c rdp/src/plugin/mupen64plus/{msg,gfx_m64p}.c
g++ -std=c++17 -O3 -march=native -fPIC -Irdp/src -c rdp/src/core/parallel.cpp
bash build.sh
