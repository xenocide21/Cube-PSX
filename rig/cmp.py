"""render the same poses with two ELFs (fixed view distance, no monsters): instructions per frame and pixel differences.
usage: cmp.py base.elf new.elf"""
import sys, struct, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene import *
POSES = [(3, 84.5, 57.4, 70, 0), (14, 40.5, 59.9, 300, 0), (19, 69.5, 116.1, 2351, 0), (5, 87.5, 19.5, 583, 0), (15, 78.5, 18.5, 0, 0),
         (1, 50.5, 40.5, 1000, 200), (12, 193.5, 174.5, 306, -150), (6, 31.6, 73.5, 3378, 0), (21, 60.5, 60.5, 500, 300), (3, 40.5, 30.5, 2000, -300)]
def run(elf):
    s = Scene(elf); out = []; cur = None
    for mi, cx, cy, yaw, pitch in POSES:
        if mi != cur: s.load_map(mi); s.hold(1); cur = mi
        fl = struct.unpack('<i', s.rd(s.sym['dbg_flags'], 4))[0]
        s.wr(s.sym['dbg_flags'], struct.pack('<i', fl | 8 | 16)); s.wr(s.sym['dbg_far'], struct.pack('<i', 72))
        s.set_pose(cx, cy, yaw, pitch); s.hold(2); f0 = len(s.frame_log)
        if os.environ.get('PROFMAP') == MAPS[mi]: s.prof = {}; s.pblk = {}; s.prof_on = True
        s.hold(2); s.prof_on = False
        if os.environ.get('PROFMAP') == MAPS[mi]:
            print(elf, sorted(s.prof.items(), key=lambda kv: -kv[1])[:8])
            import subprocess
            top = sorted(s.pblk.items(), key=lambda kv: -kv[1])[:8]
            for a, v in top:
                ln = subprocess.run(['mipsel-linux-gnu-addr2line', '-e', elf, '-f', '-i', hex(a)], capture_output=True, text=True).stdout.split()
                print('   %08x %7d %s' % (a, v, ' '.join(ln[:4])))
            s.pblk = None
        cyc = sum(l[5] for l in s.frame_log[f0:]) / 2
        out.append((MAPS[mi], cyc, np.asarray(s.screenshot(None, 1).crop((0, 0, 320, 184)), np.int16)))
    return out
A = run(sys.argv[1]); B = run(sys.argv[2]); ta = tb = 0
for (n, ia, pa), (_, ib, pb) in zip(A, B):
    d = int((np.abs(pa - pb).sum(2) > 0).sum()); ta += ia; tb += ib
    print('%-8s %8d -> %8d  (%+5.1f%%)  pixels differing %d' % (n, ia, ib, 100 * (ib - ia) / ia, d))
    if d:
        from PIL import Image
        Image.fromarray(np.concatenate([pa, pb, (np.abs(pa - pb) * 4).clip(0, 255)], 1).astype(np.uint8)).resize((1920, 368)).save('diff_%s.png' % n)
print('total %+5.1f%%' % (100 * (tb - ta) / ta))
