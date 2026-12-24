"""Pictures of the design, straight from the parts.   python render.py [dart|inside|rack|print|post|drone <brep>]"""
import sys, cadquery as cq
import parts as p
sys.path.insert(0,str(p.HERE.parent/'gpt61'))
import render_local as rl
rl.COLORS.update(tube=(.70,.82,.90),foam=(.25,.27,.30),plate=(.92,.60,.20))
rl.caption_record=lambda *a,**k:None
OUT=p.HERE/'renders'; OUT.mkdir(exist_ok=True)
what=sys.argv[1] if len(sys.argv)>1 else 'dart'
def lay(s): return s.rotate((0,0,0),(0,1,0),90)
def rows(cells=1,glass=.28): return [(s,c,glass) if n=='tube' else (s,c) for n,s,c,g in p.dart_rows(cells)]
if what=='dart':
    soil=p.box(-60,60,-60,60,-115,0); R=rows()+[(soil,'soil',.35)]
    rl.render(R,OUT/'dart.png','One dart, standing','A clear lamp-guard tube, three printed parts, a common nail and one screw. Sound enters through the foam ring.',az=60,el=12,size=(1000,1500))
if what=='inside':
    order={'nail':-150,'nose':-60,'cell 1':10,'tube':130,'sled':330,'antenna':330,'radio and processor boards':330,'mic board':330,'gasket':330,'foam ring':230,'cap':480,'screw':480}
    R=[]
    for n,s,c,g in p.dart_rows():
        q=s.translate((0,0,order[n]))
        if n=='tube': q=q.translate((0,-75,-60))
        if n=='foam ring': q=q.translate((0,-75,-160))
        R.append((lay(q),c,.35) if n=='tube' else (lay(q),c))
    rl.render(R,OUT/'inside.png','Everything in a dart','Left to right: nail, nose, cell, sled with boards, mic and antenna, cap with fins and hanging eye. Tube and foam ring in front.',az=-60,el=32,size=(1800,850))
if what=='sled':
    k={'sled','antenna','radio and processor boards','mic board','gasket'}
    rl.render([(lay(s),c) for n,s,c,g in p.dart_rows() if n in k],OUT/'sled.png','The sled','USB socket at the open end. The mic board rides on two rails so its sound hole meets the hole in the tube.',az=70,el=35,size=(1600,800))
if what=='rack':
    sh=-11; ang=p.rack_angle(sh)
    R=[(p.hanger(),'body',.55),(p.shuttle(sh),'metal'),(p.horn(ang),'horn')]+[(cq.Workplane('XY').add(s),'servo') for s in p.servo()]
    for y in (-30,30): R.append((cq.Workplane('XY').add(cq.Solid.makeCylinder(4.7,90,cq.Vector(-50,y,-13),cq.Vector(1,0,0))),'carbon'))
    for side,drop in ((-1,0),(1,45)): R+= [(p.hang(s,side,0,drop),c) for n,s,c,g in p.dart_rows() if n in('cap',)]
    R+= [(p.hang(p.cyl(p.TUBE_OD/2,p.SKIRT_Z0-40,p.SKIRT_Z0+5),side,0,drop),'tube') for side,drop in ((-1,0),(1,45))]
    rl.render(R,OUT/'rack.png','The rack: one servo, one bar, two darts','The bar has slid left: the right-hand dart is falling, the left-hand one is still pinned. Slide it the other way to free that one.',az=20,el=8,size=(1500,1100))
if what=='print':
    import trimesh
    x=0; R=[]
    for n in ('nose','sled','cap','hanger','shuttle','bushing','drill_jig','fit_gauge'):
        s=p.on_bed(n,p.PRINTED[n][0]()); b=s.val().BoundingBox(); R.append((s.translate((x+b.xlen/2,0,0)),'body' if n in('nose','sled','cap') else 'pod' if n in('hanger','shuttle') else 'lid')); x+=b.xlen+14
    rl.render(R,OUT/'print.png','Every printed part, as it sits on the bed','Orange: one of each a dart. Dark: two of each a drone. Light: road-post bushing, drill jig, fit gauge.',az=-70,el=38,size=(1800,850))
if what=='post':
    pipe=p.cyl(10.67,-900,-4).cut(p.cyl(p.PIPE_ID/2,-901,0)); soil=p.box(-110,110,-110,110,-900,-600)
    rl.render(rows(3)+[(p.bushing(),'pod'),(pipe,'white'),(soil,'soil',.4)],OUT/'post.png','The road post is the same dart','Three cells instead of one, standing in a length of 1/2 in PVC pipe through one small bushing.',az=60,el=10,size=(900,1500))
if what=='drone':
    OFF=set(range(160,176))|{196}|set(range(202,209))|set(range(224,244)); mast={197,198,199,200}
    R=[]
    for i,a in enumerate(cq.Shape.importBrep(sys.argv[2]).Solids()):
        if i in OFF: continue
        s=cq.Workplane('XY').add(a.rotate(cq.Vector(0,0,0),cq.Vector(1,0,0),90))
        if i in mast: s=s.translate((2,0,7.5))
        R.append((s,'metal' if a.Volume()<450 else 'carbon'))
    for x in (177.1,-177.1):
        for y in (177.1,-177.1): R.append((p.cyl(130,57,60,x,y),'prop',.25))
    H,B=p.hanger(),p.shuttle(0); d=p.dart_rows()
    for f in (True,False):
        R+=[(p.to_drone(H,f),'body'),(p.to_drone(B,f),'metal')]+[(p.to_drone(cq.Workplane('XY').add(s),f),'servo') for s in p.servo()]
        for side in (-1,1): R+=[(p.to_drone(p.hang(s,side),f),c,.45) if n=='tube' else (p.to_drone(p.hang(s,side),f),c) for n,s,c,g in d if n not in('radio and processor boards','mic board','gasket')]
    rl.render(R,OUT/'drone.png','Four darts hanging from an X500','They hang point-down in flight, fold flat when the drone lands, and drop one at a time.',az=-50,el=12,size=(1500,1400))
