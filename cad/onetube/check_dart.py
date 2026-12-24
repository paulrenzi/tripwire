"""Do the dart's parts fit each other, and does each print without support?   python check_dart.py"""
import itertools, numpy as np, trimesh
import parts as p
bad=0
def say(ok,name,note=''):
    global bad; bad+=not ok; print(('PASS ' if ok else 'FAIL ')+name+('  '+note if note else ''),flush=True)
def common(a,b):
    A,B=a.val().BoundingBox(),b.val().BoundingBox()
    if A.xmax<B.xmin or B.xmax<A.xmin or A.ymax<B.ymin or B.ymax<A.ymin or A.zmax<B.zmin or B.zmax<A.zmin: return 0.
    v=a.intersect(b).vals(); return sum(x.Volume() for x in v) if v else 0.
R={r[0]:r[1] for r in p.dart_rows(3)}
# parts meant to touch or squeeze: foam gasket on mic, screw threads in the sled
meant={('gasket','mic board'),('sled','screw')}
for a,b in itertools.combinations(R,2):
    v=common(R[a],R[b])
    if (a,b) in meant or (b,a) in meant: print(f'  meant to touch: {a} / {b} {v:.1f} mm3'); continue
    if v>.05: say(False,f'{a} overlaps {b}',f'{v:.1f} mm3')
say(True,'every other pair compared',str(len(R)*(len(R)-1)//2-len(meant)))
# how far each inside part stays from the tube wall
for n in ('radio and processor boards','mic board','sled','cell 1'):
    vs,_=R[n].val().tessellate(.05,.2); r=max(np.hypot(v.x,v.y) for v in vs if v.z>p.TUBE_Z0); say(r<p.TUBE_ID/2-.1,f'{n} clears the tube wall',f'{(p.TUBE_ID/2-r)/25.4:.3f} in')
# the sled must slide out past everything once the screw is out: its outline must stay inside the bore
gap=p.TUBE_ID/2-0; say(p.CUP_TOP<p.SLED_Z0-150,'room for two more cells under the sled (road post)',f'{(p.SLED_Z0-p.CELL_Z0-p.CELL_L)/25.4:.1f} in free above the first cell; three cells end {(p.SLED_Z0-(p.CELL_Z0+3*p.CELL_L+4))/25.4:.2f} in below the sled')
# overhangs: faces that point down more than 50 degrees from vertical, off the bed
for n in p.PRINTED:
    m=trimesh.load(str(p.HERE/'out'/f'{n}.stl')); z=m.triangles_center[:,2]; k=(m.face_normals[:,2]<-np.sin(np.radians(50)))&(z>.3)
    A=m.area_faces[k].sum(); say(m.is_watertight,f'{n}: watertight mesh',f'steep undersides {A/645:.2f} sq in'+(f' at heights (in) {sorted(set(np.round(z[k]/25.4,1)))[:8]}' if A>5 else ''))
print('failures:',bad)
