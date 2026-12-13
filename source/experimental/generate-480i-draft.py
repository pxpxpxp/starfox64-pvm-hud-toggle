#!/usr/bin/env python3
"""Generate an uncompiled 480i candidate from the published 240p patch."""
import re, sys
from pathlib import Path
def generate(p,h):
    sections=re.split(r'(?=^diff --git )',p,flags=re.M)
    result=[]
    for s in sections:
        if not s: continue
        f=s.splitlines()[0].split()[2][2:]
        if f.startswith('yamls/'):
            s=next(x for x in re.split(r'(?=^diff --git )',h,flags=re.M) if x.startswith('diff --git a/yamls/'))
        elif f in ('include/gfx.h','include/macros.h'):
            s=s.replace('+#define FRAMEBUFFER_WIDTH 640','+#define FRAMEBUFFER_WIDTH 640\n+#define FRAMEBUFFER_HEIGHT 480')
            s=s.replace('+    u16 data[SCREEN_HEIGHT * FRAMEBUFFER_WIDTH]', '+    u16 data[FRAMEBUFFER_HEIGHT * FRAMEBUFFER_WIDTH]').replace('+    u16 array[SCREEN_HEIGHT][FRAMEBUFFER_WIDTH]', '+    u16 array[FRAMEBUFFER_HEIGHT][FRAMEBUFFER_WIDTH]').replace('0x4B000','0x96000')
        elif f in ('src/engine/fox_std_lib.c','src/engine/fox_hud.c','src/engine/fox_message.c'):
            def scale(m):
                l=m[0]
                return l.replace('4.0f','8.0f').replace('1024.0f','512.0f').replace('(32 * 32)','(16 * 32)').replace('ypos << 2','2 * (ypos << 2)').replace('(ypos + 13) << 2','2 * ((ypos + 13) << 2)').replace('512, 1024','512, 512').replace('2 * ulx, uly, 2 * lrx, lry','2 * ulx, 2 * uly, 2 * lrx, 2 * lry')
            s=re.sub(r'^\+[^+].*$',scale,s,flags=re.M)
        elif f=='src/engine/fox_bg.c':
            s=s.replace('2 * vx, vy, 2 * vx + 1, vy','2 * vx, 2 * vy, 2 * vx + 1, 2 * vy + 1')
        elif f in ('src/engine/fox_game.c','src/engine/fox_reset.c'):
            s=re.sub(r'^(\+.*vp\.v(?:scale|trans)\[1\].*)$',lambda m:m[0].replace('SCREEN_HEIGHT','FRAMEBUFFER_HEIGHT'),s,flags=re.M)
            s=re.sub(r'^ (.*vp\\.v(?:scale|trans)\\[1\\].*SCREEN_HEIGHT.*) and fill bounds, retaining cycle-specific endpoints.
            def bounds(m):
                call=m[0]
                lines=call.splitlines()
                flat=' '.join(l[1:].strip() for l in lines)
                args=flat[flat.index('(')+1:flat.rindex(')')].split(',')
                offset=2 if 'gDPSetScissor' in flat else 1
                if len(args)!=offset+4: raise ValueError(flat)
                for j in (offset+1,offset+3):
                    a=args[j].strip()
                    args[j]=' 2 * ('+a+')'
                if 'gDPFillRectangle' in flat and 'SCREEN_HEIGHT - SCREEN_MARGIN - 1' in flat:
                    args[-1]+=' + 1'
                return '+'+flat[:flat.index('(')+1]+','.join(args)+');'
            s=re.sub(r'^\+[^\n]*gDP(?:SetScissor|FillRectangle)\([^;]*?;(?=\n)',bounds,s,flags=re.M)
            if f=='src/engine/fox_game.c':
                # Replace standby hunk body with the HQ per-buffer clear.
                start=s.index(' void Game_InitStandbyDL')
                end=s.index(' void Game_InitFullViewport',start)
                hq=h[h.index(' void Game_InitStandbyDL'):h.index('diff --git a/src/sys/sys_main.c')]
                hq=re.sub(r'^\+.*
            s=s.replace('     gFaultMgr.height = SCREEN_HEIGHT;', '-    gFaultMgr.height = SCREEN_HEIGHT;\n+    gFaultMgr.height = FRAMEBUFFER_HEIGHT;')
        elif f=='src/sys/sys_main.c':
            s=s.replace('+            sNativeViMode = osViModeNtscLan1;\n+            sNativeViMode.comRegs.width = FRAMEBUFFER_WIDTH;\n+            sNativeViMode.comRegs.xScale = 0x400;\n+            sNativeViMode.fldRegs[0].origin = FRAMEBUFFER_WIDTH * 2;\n+            sNativeViMode.fldRegs[1].origin = FRAMEBUFFER_WIDTH * 2;', '+            sNativeViMode = osViModeNtscHaf1;')
        # Recount unified diff hunks; remove stale target blob IDs.
        s=re.sub(r'^index .*\n','',s,flags=re.M)
        chunks=re.split(r'(?=^@@ )',s,flags=re.M)
        for i in range(1,len(chunks)):
            lines=chunks[i].splitlines(keepends=True)
            m=re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)',lines[0])
            old=sum(l.startswith((' ','-')) for l in lines[1:])
            new=sum(l.startswith((' ','+')) for l in lines[1:])
            lines[0]=f'@@ -{m[1]},{old} +{m[2]},{new} @@{m[3]}\n'
            chunks[i]=''.join(lines)
        result.append(''.join(chunks))
    return ''.join(result)
if __name__=='__main__':
    p,h,out=map(Path,sys.argv[1:])
    out.write_text(generate(p.read_text(),h.read_text()))
,lambda m:m[0].replace('SCREEN_WIDTH','FRAMEBUFFER_WIDTH').replace('SCREEN_HEIGHT','FRAMEBUFFER_HEIGHT'),hq,flags=re.M)
                s=s[:start]+hq+s[end:]
        elif f=='src/sys/sys_fault.c':
            s=s.replace('     gFaultMgr.height = SCREEN_HEIGHT;', '-    gFaultMgr.height = SCREEN_HEIGHT;\n+    gFaultMgr.height = FRAMEBUFFER_HEIGHT;')
        elif f=='src/sys/sys_main.c':
            s=s.replace('+            sNativeViMode = osViModeNtscLan1;\n+            sNativeViMode.comRegs.width = FRAMEBUFFER_WIDTH;\n+            sNativeViMode.comRegs.xScale = 0x400;\n+            sNativeViMode.fldRegs[0].origin = FRAMEBUFFER_WIDTH * 2;\n+            sNativeViMode.fldRegs[1].origin = FRAMEBUFFER_WIDTH * 2;', '+            sNativeViMode = osViModeNtscHaf1;')
        # Recount unified diff hunks; remove stale target blob IDs.
        s=re.sub(r'^index .*\n','',s,flags=re.M)
        chunks=re.split(r'(?=^@@ )',s,flags=re.M)
        for i in range(1,len(chunks)):
            lines=chunks[i].splitlines(keepends=True)
            m=re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)',lines[0])
            old=sum(l.startswith((' ','-')) for l in lines[1:])
            new=sum(l.startswith((' ','+')) for l in lines[1:])
            lines[0]=f'@@ -{m[1]},{old} +{m[2]},{new} @@{m[3]}\n'
            chunks[i]=''.join(lines)
        result.append(''.join(chunks))
    return ''.join(result)
if __name__=='__main__':
    p,h,out=map(Path,sys.argv[1:])
    out.write_text(generate(p.read_text(),h.read_text()))
,lambda m:'-'+m[1]+'\\n+'+m[1].replace('SCREEN_HEIGHT','FRAMEBUFFER_HEIGHT'),s,flags=re.M)
            # Scale vertical scissor and fill bounds, retaining cycle-specific endpoints.
            def bounds(m):
                call=m[0]
                lines=call.splitlines()
                flat=' '.join(l[1:].strip() for l in lines)
                args=flat[flat.index('(')+1:flat.rindex(')')].split(',')
                offset=2 if 'gDPSetScissor' in flat else 1
                if len(args)!=offset+4: raise ValueError(flat)
                for j in (offset+1,offset+3):
                    a=args[j].strip()
                    args[j]=' 2 * ('+a+')'
                if 'gDPFillRectangle' in flat and 'SCREEN_HEIGHT - SCREEN_MARGIN - 1' in flat:
                    args[-1]+=' + 1'
                return '+'+flat[:flat.index('(')+1]+','.join(args)+');'
            s=re.sub(r'^\+[^\n]*gDP(?:SetScissor|FillRectangle)\([^;]*?;(?=\n)',bounds,s,flags=re.M)
            if f=='src/engine/fox_game.c':
                # Replace standby hunk body with the HQ per-buffer clear.
                start=s.index(' void Game_InitStandbyDL')
                end=s.index(' void Game_InitFullViewport',start)
                hq=h[h.index(' void Game_InitStandbyDL'):h.index('diff --git a/src/sys/sys_main.c')]
                hq=re.sub(r'^\+.*
            s=s.replace('     gFaultMgr.height = SCREEN_HEIGHT;', '-    gFaultMgr.height = SCREEN_HEIGHT;\n+    gFaultMgr.height = FRAMEBUFFER_HEIGHT;')
        elif f=='src/sys/sys_main.c':
            s=s.replace('+            sNativeViMode = osViModeNtscLan1;\n+            sNativeViMode.comRegs.width = FRAMEBUFFER_WIDTH;\n+            sNativeViMode.comRegs.xScale = 0x400;\n+            sNativeViMode.fldRegs[0].origin = FRAMEBUFFER_WIDTH * 2;\n+            sNativeViMode.fldRegs[1].origin = FRAMEBUFFER_WIDTH * 2;', '+            sNativeViMode = osViModeNtscHaf1;')
        # Recount unified diff hunks; remove stale target blob IDs.
        s=re.sub(r'^index .*\n','',s,flags=re.M)
        chunks=re.split(r'(?=^@@ )',s,flags=re.M)
        for i in range(1,len(chunks)):
            lines=chunks[i].splitlines(keepends=True)
            m=re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)',lines[0])
            old=sum(l.startswith((' ','-')) for l in lines[1:])
            new=sum(l.startswith((' ','+')) for l in lines[1:])
            lines[0]=f'@@ -{m[1]},{old} +{m[2]},{new} @@{m[3]}\n'
            chunks[i]=''.join(lines)
        result.append(''.join(chunks))
    return ''.join(result)
if __name__=='__main__':
    p,h,out=map(Path,sys.argv[1:])
    out.write_text(generate(p.read_text(),h.read_text()))
,lambda m:m[0].replace('SCREEN_WIDTH','FRAMEBUFFER_WIDTH').replace('SCREEN_HEIGHT','FRAMEBUFFER_HEIGHT'),hq,flags=re.M)
                s=s[:start]+hq+s[end:]
        elif f=='src/sys/sys_fault.c':
            s=s.replace('     gFaultMgr.height = SCREEN_HEIGHT;', '-    gFaultMgr.height = SCREEN_HEIGHT;\n+    gFaultMgr.height = FRAMEBUFFER_HEIGHT;')
        elif f=='src/sys/sys_main.c':
            s=s.replace('+            sNativeViMode = osViModeNtscLan1;\n+            sNativeViMode.comRegs.width = FRAMEBUFFER_WIDTH;\n+            sNativeViMode.comRegs.xScale = 0x400;\n+            sNativeViMode.fldRegs[0].origin = FRAMEBUFFER_WIDTH * 2;\n+            sNativeViMode.fldRegs[1].origin = FRAMEBUFFER_WIDTH * 2;', '+            sNativeViMode = osViModeNtscHaf1;')
        # Recount unified diff hunks; remove stale target blob IDs.
        s=re.sub(r'^index .*\n','',s,flags=re.M)
        chunks=re.split(r'(?=^@@ )',s,flags=re.M)
        for i in range(1,len(chunks)):
            lines=chunks[i].splitlines(keepends=True)
            m=re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)',lines[0])
            old=sum(l.startswith((' ','-')) for l in lines[1:])
            new=sum(l.startswith((' ','+')) for l in lines[1:])
            lines[0]=f'@@ -{m[1]},{old} +{m[2]},{new} @@{m[3]}\n'
            chunks[i]=''.join(lines)
        result.append(''.join(chunks))
    return ''.join(result)
if __name__=='__main__':
    p,h,out=map(Path,sys.argv[1:])
    out.write_text(generate(p.read_text(),h.read_text()))
