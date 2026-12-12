import subprocess as sp,re,os,sys
from pathlib import Path
rom,out,mp,flag,last=sys.argv[1:]
sym={b:a for a,b in re.findall(r'^\s*(0x[0-9a-f]+)\s+(\w+)\s*$',Path(mp).read_text(),re.M)}
sym['hud']=flag
out=Path(out).resolve()
out.mkdir(exist_ok=False)
os.environ.update(HOME=str(out),XDG_DATA_HOME=str(out),XDG_CONFIG_HOME=str(out),XDG_CACHE_HOME=str(out),SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
sp.run(['./run',str(Path(rom).resolve()),last,str(out),str(Path('core/data').resolve()),*[sym[x] for x in 'gGameState gPlayState gGameFrameCount gSysFrameCount gVIsPerFrame gCurrentLevel gPlayer hud gCsFrameCount'.split()]],check=True)
