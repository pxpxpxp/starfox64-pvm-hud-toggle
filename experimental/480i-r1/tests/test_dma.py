"""Check the relocated table and independently decode every compressed file.

Run with the patched and built sf64 checkout as the sole argument. Compares
the linked R1 renderer before HUD injection to the compressor's output.
"""
from pathlib import Path
import struct, sys, unittest, hashlib, json, re

def mio0(src):
    magic, size, pairs, raw = struct.unpack_from('>4s3I',src)
    if magic != b'MIO0' or not 16 <= pairs <= raw <= len(src) or size > 0x1000000:
        raise ValueError('Bad MIO0 header')
    out = bytearray()
    bit = 0
    while len(out) < size:
        if src[16+bit//8] & (128 >> (bit%8)):
            out.append(src[raw])
            raw += 1
        else:
            n = int.from_bytes(src[pairs:pairs+2], 'big')
            pairs += 2
            for _ in range((n >> 12) + 3):
                out.append(out[-1-(n & 4095)])
        bit += 1
    if len(out) != size:
        raise ValueError('Bad MIO0 length')
    return bytes(out)

class Layout(unittest.TestCase):
    def test_table_and_file_contents(self):
        p = Path(sys.argv[1]) / 'build'
        sym = (p / 'starfox64.us.rev1.map').read_text()
        start = int(re.search(r'(0x[0-9a-f]+)\s+dma_table_ROM_START\s*=',sym)[1],16)
        self.assertEqual(start,0xddd00)
        packed = (p / 'starfox64.us.rev1.z64').read_bytes()
        linked = (p / 'starfox64.us.rev1.uncompressed.z64').read_bytes()
        root = Path(__file__).resolve().parents[1]
        expected = json.loads((root / 'source/expected.json').read_text())
        self.assertEqual(hashlib.sha256(packed).hexdigest(), expected['renderer'])
        previous = virtual = count = 0
        for i in range(64):
            off = start + 16*i
            v,a,b,mode = struct.unpack_from('>4I',packed,off)
            lv,la,lb,lmode = struct.unpack_from('>4I',linked,off)
            self.assertEqual((v,lv,la,lmode,a),(virtual,virtual,virtual,0,previous),i)
            self.assertTrue(a < b <= len(packed) and la < lb <= len(linked),i)
            self.assertIn(mode,(0,1))
            self.assertEqual(mode, int(i not in {0,1,2,3,4,5,15,16,21,22,23,24,48}),i)
            count += mode
            data = mio0(packed[a:b]) if mode else packed[a:b]
            self.assertEqual(len(data),lb-la,i)
            if i == 0: # CIC differs because the table changes
                self.assertTrue(data[:16]+data[24:] == linked[:16]+linked[24:lb])
            elif i == 2: # entries themselves are checked by this loop
                self.assertEqual((v,a,mode),(start,start,0))
                self.assertEqual(data[64*16:],linked[la+64*16:lb])
            else:
                self.assertTrue(data == linked[la:lb],f'payload {i}')
            previous, virtual = b,lb
        self.assertEqual(packed[start+1024:start+1040],bytes(16))
        self.assertEqual((count,virtual,previous),(51,len(linked),0xbecf10))

if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1], verbosity=2)
