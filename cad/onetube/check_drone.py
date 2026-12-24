"""Does it all clear the X500? Uses the maker's own frame model.   python check_drone.py <x500v2-frame.brep> front|rear"""
import sys, math, cadquery as cq
import parts as p
raw=cq.Shape.importBrep(sys.argv[1]).Solids(); front=sys.argv[2]=='front'
OFF=set(range(160,176))|set(range(196,209))|set(range(224,244))      # camera platforms front and rear: they come off; the GPS mast moves to the rack
keep=[]
for i,a in enumerate(raw):
    if i in OFF or a.Volume()<40: continue
    s=a.rotate(cq.Vector(0,0,0),cq.Vector(1,0,0),90); keep.append((i,s,s.BoundingBox()))   # maker's +Y is up
for k,(x,y) in enumerate(((177.1,177.1),(-177.1,177.1),(177.1,-177.1),(-177.1,-177.1))):
    s=cq.Solid.makeCylinder(130,4,cq.Vector(x,y,57),cq.Vector(0,0,1)); keep.append((f'rotor {k}',s,s.BoundingBox()))
w=lambda *a:p.cyl(*a)
fins=p.fin_cap()
pieces=[fins]+[w(p.BODY_OD/2,z,z+50) for z in range(3,203,50)]+[w(p.SCREEN_OD/2,p.MIC_Z-p.SCREEN_L/2,p.MIC_Z+p.SCREEN_L/2),w(p.FLANGE_D/2,0,3),w(2.86,-50,0),w(2.86,p.TIP_Z,-50)]
bad=0
def hits(shape):
    B=shape.BoundingBox(); out=[]
    for i,s,b in keep:
        if B.xmax<b.xmin or b.xmax<B.xmin or B.ymax<b.ymin or b.ymax<B.ymin or B.zmax<b.zmin or b.zmax<B.zmin: continue
        v=shape.intersect(s).Volume()
        if v>.5: out.append((i,round(v,1)))
    return out
def test(name,shapes):
    global bad; h=[x for s in shapes for x in hits(s)]; bad+=bool(h); print(('FAIL ' if h else 'PASS ')+name,h or '',flush=True)
ground=min(b.zmin for i,s,b in keep); reach=p.PIN_Z-p.TIP_Z
fold=math.degrees(math.acos((p.BAR_Z-ground)/reach)); e=sys.argv[2]
print('on the ground a loaded dart lies %.0f degrees from hanging, nail %.0f in out from the drone\'s centre'%(fold,(p.RACK_X+reach*math.sin(math.radians(fold)))/25.4))
D=lambda s:p.to_drone(s,front).val()
test(e+' hanger on its rails',[D(p.hanger())]); test(e+' servo and horn',[D(cq.Workplane('XY').add(x)) for x in p.servo()]+[D(p.horn(0))])
for side in (-1,1):
    for sw in (-4,0,15,30,45,60,round(fold),90): test(f'{e} dart {side:+d}, swung {sw}',[D(p.hang(q,side,sw)) for q in pieces])
    for d in (60,150,300,450): test(f'{e} dart {side:+d}, fallen {d/25.4:.0f} in',[D(p.hang(q,side,0,d)) for q in pieces])
if front:
    A=[p.to_drone(p.hang(q,1,-4),True).val() for q in pieces]; B=[p.to_drone(p.hang(q,1,-4),False).val() for q in pieces]
    print('front and rear darts both swung in to their stops: closest %.1f in'%(min(a.distance(b) for a in A for b in B)/25.4))
print('failures:',bad)
