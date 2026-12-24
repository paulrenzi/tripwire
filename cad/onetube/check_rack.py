"""Does the rack hold two darts, free one at a time, and let them swing and fall clear?   python check_rack.py"""
import sys, cadquery as cq
import parts as p
bad=0
def say(ok,name,note=''):
    global bad; bad+=not ok; print(('PASS ' if ok else 'FAIL ')+name+('  '+note if note else ''),flush=True)
def common(a,b):
    A,B=a.val().BoundingBox(),b.val().BoundingBox()
    if A.xmax<B.xmin or B.xmax<A.xmin or A.ymax<B.ymin or B.ymax<A.ymin or A.zmax<B.zmin or B.zmax<A.zmin: return 0.
    v=a.intersect(b).vals(); return sum(x.Volume() for x in v) if v else 0.
H=p.hanger(); cap=p.fin_cap(); wrap=lambda L:cq.Workplane('XY').add(cq.Compound.makeCompound(L))
S=[cq.Workplane('XY').add(x) for x in p.servo() if not (39<x.Volume()<41 and x.BoundingBox().xmax<-10)]   # less its two mounting screws
say(sum(common(H,x) for x in S)<.5,'servo sits in its window',f'{sum(common(H,x) for x in S):.2f} mm3')
for sh in (-11,-5.5,0,5.5,11):
    B=p.shuttle(sh); h=p.horn(p.rack_angle(sh)); say(common(H,B)<.05 and common(H,h)<.05 and sum(common(x,B) for x in S)<.05,f'bar at {sh/25.4:+.2f} in: slides clear of hanger and servo',f'{common(H,B):.2f} {common(H,h):.2f} {sum(common(x,B) for x in S):.2f}')
    say(common(B,h)<.6,'   horn and its screw run in the slot',f'{common(B,h):.2f} mm3')
    held=[]
    for side in (-1,1):
        t0=side*p.DART_Y-3; b=B.val().BoundingBox(); inside=min(b.ymax,t0+6)-max(b.ymin,t0); held.append(inside>0)
        if inside<=0: free=(t0-b.ymax if side>0 else b.ymin-(t0+6)); print(f'      {"left" if side<0 else "right"} dart free, bar {free/25.4:.2f} in clear of its eye')
    say(held=={-11:[True,False],11:[False,True]}.get(sh,[True,True]),'   the right darts are held',str(held))
# swing: outboard to lying on the ground, inboard to the stop, for one dart beside a hanging neighbour
D=cap.union(p.cyl(p.BODY_OD/2,p.FLANGE_T,p.SKIRT_Z0)).union(p.cyl(p.SCREEN_OD/2,p.MIC_Z-p.SCREEN_L/2,p.MIC_Z+p.SCREEN_L/2)).union(p.cyl(p.FLANGE_D/2,0,3)).union(p.cyl(p.NAIL_D/2,p.TIP_Z,0)); nb=p.hang(D,-1)
hit=[a for a in range(0,111,10) if common(H,p.hang(D,1,a))>.05]; say(not hit,'swings outboard 0 to 110 degrees',str(hit))
hit=[a for a in range(0,111,10) if common(nb,p.hang(D,1,a))>.05]; say(not hit,'misses the dart beside it',str(hit))
a=0
while a<15 and common(H,p.hang(D,1,-a))<.05: a+=.5
say(2<=a<=7,'inboard swing stops',f'at {a:.1f} degrees')
hit=[d for d in (2,5,10,15,20,30,45,60,90) if common(H,p.hang(D,1,0,d))>.05 or common(p.shuttle(-11),p.hang(D,1,0,d))>.05]; say(not hit,'falls straight out',str(hit))
print('failures:',bad)
