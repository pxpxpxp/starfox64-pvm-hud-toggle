set -e
gcc -fPIC -Irdp/src -c headless.c
g++ -shared -o video.so headless.o gfx_m64p.o msg.o parallel.o n64video.o -pthread -lm
gcc -O2 -Icore/src/api -shared -fPIC input.c -o input.so
gcc -O2 -Icore/src/api -Irdp/src -rdynamic run.c -Lcore/projects/unix -l:libmupen64plus.so.2 -Wl,-rpath,'$ORIGIN/core/projects/unix' -ldl -o run
