"""Execute the actual ROM routines in isolation (Unicorn MIPS32, big endian).

Usage: python3 tests/test_machine.py /path/to/clean.z64
No game executable is written. This is CPU unit coverage, not a console test.
"""
from pathlib import Path
import sys, struct, unittest, json
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_BIG_ENDIAN, UC_MODE_MIPS32
from unicorn.mips_const import (UC_MIPS_REG_A0, UC_MIPS_REG_RA, UC_MIPS_REG_SP,
                                UC_MIPS_REG_PC)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'source'))
from build_e01 import bundled_patch
from n64mods import read_bps, sha256, cic_checksums
EXPECTED = json.loads((ROOT / 'source/expected.json').read_text())
SY = json.loads((ROOT / 'tests/symbols.json').read_text())
PTR, DL, VP, STOP, SP = 0x80751000, 0x80753000, 0x80770000, 0x807fff00, 0x807fe000

def word(x):
    return struct.pack('>f',x) if type(x) is float else struct.pack('>I',x & 0xffffffff)

def rect(a,b):
    return ((a>>12)&4095,a&4095,(b>>12)&4095,b&4095)

def signed(a):
    return struct.unpack('>hh',word(a))

class Machine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        clean = Path(sys.argv[1]).read_bytes()
        patch = bundled_patch().read_bytes()
        if sha256(clean) != EXPECTED['clean'] or sha256(patch) != EXPECTED['patch']:
            raise ValueError('Source or BPS hash mismatch')
        cls.rom = read_bps(clean,patch)
        if sha256(cls.rom) != EXPECTED['target']:
            raise ValueError('Unexpected patched image')

    def setUp(self):
        self.m = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_BIG_ENDIAN)
        self.m.mem_map(0, 0x800000)
        self.m.mem_write(0x400,self.rom[0x1000:0xddd00])
        self.put(PTR, DL)
        self.put(SY['gViewport'],VP)

    def put(self,addr,value):
        self.m.mem_write(addr & 0x7fffff,word(value))

    def get(self,addr,fmt='I'):
        return struct.unpack('>'+fmt,self.m.mem_read(addr&0x7fffff,struct.calcsize('>'+fmt)))

    def call(self,name,*args,stop=STOP):
        # A block cached under a different stop PC can run past a new breakpoint.
        self.m.ctl_flush_tb()
        for i,x in enumerate(args):
            if i<4:
                self.m.reg_write(UC_MIPS_REG_A0+i,int.from_bytes(word(x),'big'))
            else:
                self.put(SP+4*i,x)
        self.m.reg_write(UC_MIPS_REG_RA,STOP)
        self.m.reg_write(UC_MIPS_REG_SP,SP)
        self.m.emu_start(SY[name] if isinstance(name,str) else name,stop,count=15000)
        self.assertEqual(self.m.reg_read(UC_MIPS_REG_PC),stop)

    def cmds(self,name,*args):
        self.put(PTR,DL)
        self.call(name,PTR,*args)
        end,=self.get(PTR)
        self.assertTrue(DL<=end<DL+4096 and (end-DL)%8==0)
        return [self.get(p,'II') for p in range(DL,end,8)]

    def tex(self, *args, name='E01_TextureRect'):
        cmds=self.cmds(name,*args)
        if not cmds: return None
        (a,b),(_,st),(_,deriv)=cmds[-3:]
        return a>>24,rect(b,a),signed(st),signed(deriv)

    def test_bps_and_cic(self):
        self.assertEqual(len(self.rom),0xc00000)
        self.assertEqual(cic_checksums(self.rom,6102),struct.unpack_from('>II',self.rom,16))
        self.assertEqual(self.rom[16:24].hex(),EXPECTED['cic6102'])

    def test_haf1_mode_before_os_call(self):
        self.put(0x80000300,1)
        self.call('Main_SetVIMode',stop=SY['osViSetMode'])
        m=self.get(self.m.reg_read(UC_MIPS_REG_A0),'20I')
        self.assertEqual(m[0]>>24,11)
        self.assertEqual(m[1:10],(0x305e,640,0x3e52239,524,3093,0xc150c15,0x6c02ec,1024,0))
        self.assertEqual(m[10:15],(1280,0x2000800,0x2301fd,0xe0204,2))
        self.assertEqual(m[15:],(2560,0x2000800,0x2501ff,0xe0204,2))

    def test_full_viewport_and_depth(self):
        self.call('Game_InitFullViewport')
        self.assertEqual(self.get(VP,'8h'),(1280,960,511,0)*2)

    def test_versus_scissors_centers_and_depth(self):
        self.put(SY['gVsViewScale'],1.5)
        for i in range(4):
            self.put(SY['gViewport'],VP)
            c=self.cmds('Game_InitViewport',4,i)
            self.assertEqual(c[0][0]>>24,0xed)
            x,y=i%2,i//2
            self.assertEqual(rect(*c[0]),((320 if x else 16)*4,(240 if y else 16)*4,
                                          (624 if x else 320)*4,(464 if y else 240)*4))
            self.assertEqual(self.get(VP,'8h'),(640,480,511,0,640+x*1280,480+y*960,511,0))

    def test_three_independent_clears(self):
        c=self.cmds('Game_InitStandbyDL')
        self.assertEqual([b for a,b in c if a>>24==0xff],[0x8057f780,0x80615780,0x806ab780])
        self.assertEqual([rect(b,a) for a,b in c if a>>24==0xf6],[(0,0,639*4,479*4)]*3)
        self.assertEqual([rect(a,b) for a,b in c if a>>24==0xed],[(0,0,2560,1920)])

    def test_opaque_and_blended_clears(self):
        self.put(SY['gFrameBuffer'],0x8057f780)
        for alpha,edge in [(255,1),(128,0)]:
            self.m.mem_write(SY['gBlurAlpha']&0x7fffff,bytes([alpha]))
            c=self.cmds('Game_InitMasterDL')
            self.assertEqual([rect(a,b) for a,b in c if a>>24==0xed],[(64,64,2496,1856)])
            self.assertEqual([((a&4095)+1,b) for a,b in c if a>>24==0xff],[(640,0x80401000),(640,0x8057f780)])
            self.assertEqual([rect(b,a) for a,b in c if a>>24==0xf6],
                             [(64,64,2492,1852),(64,64,2496-4*edge,1856-4*edge)])

    def test_glyph_source_and_extent(self):
        self.assertEqual(self.tex(4,40,70,name='Message_DisplayChar'),
                         (0xe4,(320,560,424,664),(64,0),(512,512)))

    def test_normal_mirrored_and_flipped_clipping(self):
        for f in range(8):
            flip=f&1
            ds,dt=(1024,256) if flip else (256,1024)
            w,h=(8,16) if flip else (16,8)
            s,t=0,0
            if f&2:s,ds=512-ds//32,-ds
            if f&4:t,dt=256-dt//32,-dt
            s+=((8 if flip else 16)*ds)//128
            t+=((16 if flip else 8)*dt)//128
            self.assertEqual(self.tex(-2.,-1.,16.,8.,2.,.5,0,0,f),
                             (0xe4+flip,(0,0,16*w-16,4*h-8),(s,t),(ds,dt)))

    def test_fractional_and_bottom_right(self):
        self.assertEqual(self.tex(319.125,239.25,8.,8.,1.,1.,0,0,0),
                         (0xe4,(2553,1914,2560,1920),(0,0),(512,512)))

    def test_empty_offscreen_and_zero_scale(self):
        for x,y,sx,sy in ((320.,0.,1.,1.),(0.,240.,1.,1.),(-20.,0.,1.,1.),(0.,0.,0.,1.),(0.,0.,1.,0.)):
            self.assertIsNone(self.tex(x,y,8.,8.,sx,sy,0,0,0))

    def test_1cycle_fill_and_empty_clip(self):
        for args,expect in [((-5,10,321,246),[(0,80,2560,1920)]),((330,0,340,10),[])]:
            c=self.cmds('Graphics_FillRectangle',*args,12,23,34,255)
            self.assertEqual([rect(b,a) for a,b in c if a>>24==0xf6],expect)

    def test_controller_edge_mask_restore(self):
        # Stop at native entry, inspect masked samples, then simulate a leaf return.
        player=SY['gMainController']
        self.put(player,1)
        hold=SY['gControllerHold']+6
        press=SY['gControllerPress']+6
        hook=int(EXPECTED['sites']['fox_input']['hook'],16)
        flag=int(EXPECTED['hud_visible'],16)
        self.m.mem_write(SY['Play_Update']&0x7fffff,bytes.fromhex('03e0000800000000'))
        for h,p,state in [(0,0,0),(0x2000,0x2000,0),(0x2200,0x0200,1),(0x2200,0,1),
                          (0,0,1),(0xa200,0xa200,0)]:
            self.put(hold,h<<16)
            self.put(press,p<<16)
            self.call(hook,stop=SY['Play_Update'])
            mask=0xddff if h&0x2200==0x2200 else 0xffff
            self.assertEqual(self.get(hold,'H')[0],h&mask)
            self.assertEqual(self.get(press,'H')[0],p&mask)
            self.assertEqual(self.get(flag,'B')[0],state)
            self.m.ctl_flush_tb()
            self.m.emu_start(SY['Play_Update'],STOP,count=100)
            self.assertEqual(self.get(hold,'H')[0],h)
            self.assertEqual(self.get(press,'H')[0],p)

    def test_all_hud_paths_update_and_restore_cursor(self):
        for key,desc in EXPECTED['sites'].items():
            if key=='fox_input':continue
            for show in (0,1):
                dest=int(desc['native'],16)
                self.m.mem_write(dest&0x7fffff,bytes.fromhex('03e0000800000000'))
                self.m.mem_write(int(EXPECTED['hud_visible'],16)&0x7fffff,bytes([show]))
                self.put(SY['gMasterDisp'],DL)
                self.call(int(desc['hook'],16),stop=dest)
                # Model the callee appending 3 commands, then execute its return.
                self.put(SY['gMasterDisp'],DL+24)
                self.m.ctl_flush_tb()
                self.m.emu_start(dest,STOP,count=100)
                self.assertEqual(self.get(SY['gMasterDisp'])[0],DL+24*show)

    def test_projection_args(self):
        # Stop just before the original libultra functions.
        self.put(SY['gFovY'],45.)
        self.put(SY['gProjectNear'],10.)
        self.put(SY['gProjectFar'],12800.)
        self.call('Lib_InitPerspective',PTR,stop=SY['guPerspective'])
        def arg(n):
            return struct.unpack('>f',word(self.m.reg_read(UC_MIPS_REG_A0+n)))[0]
        self.assertAlmostEqual(arg(3),4/3,6)
        self.assertEqual(arg(2),45.)
        self.call('Lib_InitOrtho',PTR,stop=SY['guOrtho'])
        self.assertEqual([arg(i) for i in (1,2,3)],[-160.,160.,-120.])
        self.assertEqual(self.get(self.m.reg_read(UC_MIPS_REG_SP)+16,'f')[0],120.)

    def test_all_rectangle_callers(self):
        names=[k for k in SY if k.startswith('Lib_TextureRect_')]
        self.assertEqual(len(names),17)
        for name in names:
            with self.subTest(name=name):
                # These dummy addresses are packed into GBI commands, never dereferenced.
                tex=[0x06000000]+([0x06001000] if '_CI' in name else [])
                flip='Flip' in name
                sx=-1 if 'MirX' in name else 1
                sy=-1 if 'MirY' in name or 'MirXY' in name else 1
                self.assertEqual(self.tex(*tex,16,8,10.,20.,1.,1.,name=name),
                    (0xe4+flip,(80,160,144 if flip else 208,288 if flip else 224),
                    (496 if sx<0 else 0,240 if sy<0 else 0),(sx*512,sy*512)))
        self.assertEqual(self.tex(0x06000000,0x06001000,16,8,10.,20.,1.,1.,6.,4.,name='TextureRect_CI8_2'),
                         (0xe4,(80,160,128,192),(0,0),(512,512)))

    def test_buffer_rotation(self):
        for frame in range(7):
            self.call('Graphics_InitializeTask',frame)
            self.assertEqual(self.get(SY['gFrameBuffer'])[0],0x8057f780+(frame%3)*0x96000)

    def test_fault_glyph_stride_and_edge(self):
        self.call('Fault_SetFrameBuffer',0x8057f780,640,480)
        self.call('Fault_DisplayChar',314,233,0)
        end=0x8057f780+640*480*2
        self.assertEqual(self.get(end,'I')[0],0)
        for y in range(7):
            a=end-24-1280*(13-2*y)
            row=self.get(a,'12H')
            self.assertEqual(row,self.get(a+1280,'12H'))
            self.assertEqual(row[::2],row[1::2])
            self.assertEqual(set(row),{1,65535})
        self.call('Fault_DisplayChar',315,233,1)
        self.assertEqual(self.get(end,'I')[0],0)

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit(__doc__)
    unittest.main(argv=[sys.argv[0]],verbosity=2)
