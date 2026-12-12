"""Regression checks on captured guest state, native fields and screenshot pairs."""
import csv, hashlib, json, unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'verification'
def read_trace(name):
    with (ROOT/(name+'.csv')).open() as f:
        return {int(r['vi']):r for r in csv.DictReader(f)}

def base(r):
    return int(r['origin'],16) - 1280*(1+int(r['parity']))

def state(r):
    return tuple(r[k] for k in 'state play game level player x y z cs'.split())

def transitions(rows,k):
    return [(i,r[k]) for i,r in rows.items() if i==1 or r[k]!=rows[i-1][k]]

class Run(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old,cls.new,cls.stock=[read_trace(n) for n in ('before','after','reference')]
        cls.matches=json.loads((ROOT/'matched.json').read_text())

    def test_native_fields(self):
        for i in range(2,7001):
            r=self.new[i]
            self.assertEqual((r['status'],r['width'],r['vsync'],r['xscale'],r['yscale']),
                             ('1304e','280','20c','400','2000800'),i)
            self.assertEqual(int(r['parity']),i%2,i)
            self.assertEqual(r['vstart'],'2501ff' if i%2 else '2301fd',i)
            if i>=18:
                self.assertIn(base(r),(0x57f780,0x615780,0x6ab780),i)
            if r['w']!='0':
                self.assertEqual((r['w'],r['h']),('640','480'),i)
            self.assertEqual(self.old[i]['yscale'],'2000200',i)

    def test_guest_timeline(self):
        self.assertEqual(len(self.old),7000)
        self.assertEqual(len(self.new),7000)
        for i,n in self.new.items():
            o=self.old[i]
            self.assertEqual(state(n),state(o),i)
            for k in ('sys','keys','hud','rate','status','width','parity','vsync','vstart','xscale'):
                self.assertEqual(n[k],o[k],(i,k))
        # Counter differences, not host throughput or a hardware FPS estimate.
        for data in (self.old,self.new,self.stock):
            for a,b in ((5500,6300),(6520,7000)):
                self.assertEqual(int(data[b]['game'])-int(data[a]['game']),(b-a)//2)
                self.assertTrue(all(data[i]['rate']=='2' for i in range(a,b+1)))

    def test_toggle_pause_and_resume(self):
        self.assertEqual(transitions(self.new,'hud'),[(1,'0'),(5963,'1'),(6203,'0')])
        self.assertEqual(transitions(self.new,'play')[-2:],[(6343,'100'),(6503,'2')])
        self.assertEqual(len({self.new[i]['game'] for i in range(6345,6491)}),1)
        self.assertGreater(int(self.new[7000]['game']),int(self.new[6503]['game']))

    def test_matching_samples(self):
        for pair in self.matches:
            rows=[]
            for sample in pair['captures']:
                data=read_trace(sample['run'])
                i=sample['vi']
                r=data[i]
                self.assertEqual(state(r),tuple(sample['state']))
                self.assertEqual(int(r['game']),pair['game'])
                self.assertEqual((int(r['w']),int(r['h'])),tuple(sample['size']))
                if sample['run'] in ('flight_hq','flight_r1'):
                    self.assertEqual(base(r),base(data[i-1]))
                    self.assertEqual(r['hud'],'1')
                rows.append(state(r))
            self.assertEqual(len(set(rows)),1,pair['scene'])

    def test_export_integrity(self):
        for pair in self.matches:
            for s in pair['captures']:
                with Image.open(ROOT/s['png']) as image:
                    self.assertEqual(image.size,tuple(s['size']))
                    self.assertEqual(hashlib.sha256(image.convert('RGB').tobytes()).hexdigest(),s['rgb_sha256'])

    @staticmethod
    def landmarks(name):
        with Image.open(ROOT/'images'/(name+'.png')) as im:
            pixels=im.convert('RGB').resize((640,480),Image.Resampling.NEAREST)
        def box(x0,y0,x1,y1,keep):
            pts=[(x,y) for y in range(y0,y1) for x in range(x0,x1) if keep(*pixels.getpixel((x,y)))]
            if not pts:
                return None
            xs,ys=zip(*pts)
            return (min(xs),min(ys),max(xs),max(ys))
        return (
            box(241,106,405,250,lambda r,g,b:g>150 and g>r+28 and g>b+22), # green targeting brackets
            box(516,71,640,100,lambda r,g,b:r>160 and g<100 and b<100),     # red bomb symbols
            box(44,35,170,61,lambda r,g,b:r>210 and g>175 and b<111),       # shield bar, yellow portion
            box(131,359,440,398,lambda r,g,b:min(r,g,b)>205))               # white radio glyphs

    def test_stock_framing(self):
        early=next(s for s in self.matches if s['scene']=='Corneria with gauges')
        by_run={r['run']:Path(r['png']).stem for r in early['captures']}
        stock=self.landmarks(by_run['flight_stock'])
        r1=self.landmarks(by_run['flight_r1'])
        hq=self.landmarks(by_run['flight_hq'])
        for i in range(3):
            self.assertIsNone(hq[i])
            self.assertIsNotNone(r1[i])
            self.assertIsNotNone(stock[i])
            self.assertLessEqual(max(abs(a-b) for a,b in zip(r1[i],stock[i])),2)
        x,y,x2,y2=r1[0]
        self.assertLessEqual(abs((x2-x)-(y2-y)),1)
        self.assertLessEqual(abs(x+x2-640),4)

    def test_visible_gauges_and_radio(self):
        for vi,visible in ((5920,False),(5990,True),(6255,False),(6950,False)):
            sight,bombs,shield,radio=self.landmarks('after-'+str(vi))
            self.assertIsNotNone(sight)
            self.assertEqual(bombs is not None,visible)
            self.assertEqual(shield is not None,visible)
            if vi in (6255,6950):
                self.assertIsNotNone(radio)
                self.assertTrue(360<=radio[1]<radio[3]<=390)
                self.assertTrue(radio[2]-radio[0]>150)

    def test_title_placement_and_size(self):
        # Bound the bright lettering and reject isolated stars via row/column counts.
        def bounds(name):
            im=Image.open(ROOT / 'images' / (name+'-0480.png')).convert('L')
            pixels=im.load()
            hot=[(x,y) for x in range(640) for y in range(480) if pixels[x,y]>190]
            from collections import Counter
            cols,rows=(Counter(pt[i] for pt in hot) for i in (0,1))
            xs=[x for x in cols if cols[x]>=3]
            ys=[y for y in rows if rows[y]>=10]
            return (min(xs)+max(xs))/2,(min(ys)+max(ys))/2,max(xs)-min(xs)+1,max(ys)-min(ys)+1
        x,y,w,h=bounds('after')
        self.assertTrue(300<x<330 and 220<y<250 and 245<w<285 and 20<h<32,(x,y,w,h))
        vx,vy,vw,vh=bounds('vi_only')
        self.assertTrue(140<vx<175 and 100<vy<130 and 120<vw<150 and 9<vh<18,(vx,vy,vw,vh))

if __name__=='__main__':
    unittest.main(verbosity=2)
