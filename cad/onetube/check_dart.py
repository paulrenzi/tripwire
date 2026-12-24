"""Do the parts fit each other, does the mic meet its hole, does the sled slide out, and does each print without support?
python check_dart.py dart|post|prints"""
import itertools, sys, numpy as np, trimesh, cadquery as cq
import parts as p
bad=0
def say(ok,name,note=''):
    global bad; bad+=not ok; print(('PASS ' if ok else 'FAIL ')+name+('  '+note if note else ''),flush=True)
def common(a,b):
    A,B=a.val().BoundingBox(),b.val().BoundingBox()
    if A.xmax<B.xmin or B.xmax<A.xmin or A.ymax<B.ymin or B.ymax<A.ymin or A.zmax<B.zmin or B.zmax<A.zmin: return 0.
    v=a.intersect(b).vals(); return sum(x.Volume() for x in v) if v else 0.
what=sys.argv[1]
if what in('dart','post'):
    for cells in (1,2):
        R={r[0]:r[1] for r in p.rows(what,cells)}; hit=[]
        for a,b in itertools.combinations(R,2):
            if {a,b} in ({'sled','screw'},{'gasket','radio and processor boards'}): continue      # threads; foam squeezed on the mic
            v=common(R[a],R[b])
            if v>.05: hit.append(f'{a} / {b} {v:.1f} mm3')
        say(not hit,f'{what} with {cells} cell(s): no two parts overlap ({len(R)*(len(R)-1)//2} pairs)','; '.join(hit))
    r=max(np.hypot(v.x,v.y) for v in R['radio and processor boards'].val().tessellate(.05,.2)[0]); say(r<p.BODY_ID/2-.2,'boards clear the body wall',f'{(p.BODY_ID/2-r)/25.4:.3f} in')
    m=[s.BoundingBox() for s in p.boards() if 8<s.Volume()<9.2][0]; dx,dz=abs((m.xmin+m.xmax)/2-p.MIC_X),abs((m.zmin+m.zmax)/2-p.MIC_Z)
    say(m.ymax>p.PCB_Y and max(dx,dz)<.3,"the board's mic faces the wall, centred on its hole",f'off by {dx:.2f}, {dz:.2f} mm; {(np.sqrt((p.BODY_ID/2)**2-p.MIC_X**2)-m.ymax)/25.4:.2f} in for the foam gasket')
    # pull the sled: slide it up past everything that stays
    stay=p.body(); r2=(p.BODY_ID/2)**2; V=np.array([(v.x,v.y,v.z) for v in p.sled(1).val().tessellate(.05,.2)[0]]+[(v.x,v.y,v.z) for s in p.boards() for v in s.tessellate(.05,.2)[0]])
    hit=[d for d in (1,3,10,25,40,60,80) if common(stay,p.sled(1).translate((0,0,d)))>.05 or ((V[:,0]**2+V[:,1]**2>r2)&(V[:,2]+d<p.BODY_H)).any()]
    say(not hit,'sled and boards slide out of the top',str(hit)); say(common(p.sled(1),p.cell(1))>1 and common(p.sled(2),p.cell(1))<.01,'the leg is what blocks a second cell; snapped off, it fits')
    C=p.fin_cap() if what=='dart' else p.sun_cap(); K=[q for n,q,*_ in p.rows(what,1) if n=='antenna' or n=='sled' or n=='solar panel']; hit=[d for d in (1,5,15,40,90,120) if common(C.translate((0,0,d)),stay)>.05 or common(C.translate((0,0,d)),p.antenna())>.05 or common(C.translate((0,0,d)),p.sled(1))>.05]
    say(not hit,'cap lifts straight off',str(hit))
    if what=='post':
        a=p.antenna().val(); say(a.distance(p.panel().val())>6,'antenna stays off the back of the panel',f'{a.distance(p.panel().val())/25.4:.2f} in at the closest')
        say(common(p.bushing(),p.body())<.05 and common(p.bushing(),p.nail())<.05,'body and nail sit on the pipe bushing')
        n=p.roof(p.box(0,1,0,1,0,1)).val(); z=p.roof(p.cyl(1,0,100)).val().Center()-p.roof(p.cyl(1,-100,0)).val().Center(); t=np.degrees(np.arctan2(-z.y,z.z)); say(abs(t-p.TILT)<.1,'panel looks 60 degrees up from flat, away from the mic',f'{t:.1f}')
if what=='prints':
    for n in p.PRINTED:
        m=trimesh.load(str(p.HERE/'out'/f'{n}.stl')); z=m.triangles_center[:,2]; k=(m.face_normals[:,2]<-np.sin(np.radians(50)))&(z>.3)
        A=m.area_faces[k].sum(); at=sorted(set(np.round(z[k]/25.4,1))); say(m.is_watertight,f'{n}: watertight mesh',f'steep undersides {A/645:.2f} sq in'+(f' at heights (in) {at[:10]}' if A>5 else ''))
print('failures:',bad)
