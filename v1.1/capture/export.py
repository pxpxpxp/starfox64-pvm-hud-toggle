"""Export RGB screenshots directly from the raster dumps and index matched samples.

python3 export.py DIRECTORY_WITH_RUN_FOLDERS NEW_DIRECTORY HQ_VI R1_VI STOCK_VI
"""
from pathlib import Path
import csv, json, sys, hashlib
from PIL import Image

if len(sys.argv)!=6:
    raise SystemExit(__doc__)
folder,out=map(Path,sys.argv[1:3])
indices=list(map(int,sys.argv[3:]))
(out/'images').mkdir(exist_ok=False, parents=True)
traces={}
for name in ['before','after','reference','vi_only','flight_hq','flight_r1','flight_stock']:
    lines=(folder/name/'trace.csv').read_text().splitlines(keepends=True)
    if name=='vi_only':
        lines=lines[:701]
    traces[name]={int(r['vi']):r for r in csv.DictReader(lines)}
    (out/(name+'.csv')).write_text(''.join(lines))
report=[]
def add(scene,runs):
    captures=[]
    for name,vi in runs:
        r=traces[name][vi]
        data=(folder/name/f'{vi:05d}.rgba').read_bytes()
        size=int(r['w']),int(r['h'])
        if len(data)!=size[0]*size[1]*4:
            raise ValueError('Incomplete pixel buffer')
        im=Image.frombytes('RGBA',size,data).convert('RGB')
        png=f'images/{name}-{vi:04d}.png'
        im.save(out/png)
        fields='state play game level player x y z cs'.split()
        sample=dict(run=name,vi=vi,state=[r[k] for k in fields],origin=r['origin'],
                    parity=int(r['parity']),hud=int(r['hud']) if 'stock' not in name else None,
                    size=size,png=png,rgba_sha256=hashlib.sha256(data).hexdigest(),
                    rgb_sha256=hashlib.sha256(im.tobytes()).hexdigest())
        if captures and captures[0]['state']!=sample['state']:
            raise ValueError('State mismatch '+scene+' '+str([captures[0]['state'],sample['state']]))
        captures.append(sample)
    report.append(dict(scene=scene,game=int(r['game']),captures=captures))

for i,label in [(480,'Title'),(700,'Menu animation')]:
    add(label,[(x,i) for x in ('before','vi_only','after')])
add('Corneria with gauges',list(zip(('flight_hq','flight_r1','flight_stock'),indices)))
for i,label in [(5920,'Flight with gauges hidden'),(5990,'Gauges visible'),(6255,'Radio with gauges hidden'),
                (6416,'Paused'),(6950,'Resumed'),(5991,'Gauges visible, second field'),(6417,'Paused, second field')]:
    add(label,[('before',i),('after',i)])
(out/'matched.json').write_text(json.dumps(report,indent=2)+'\n')
