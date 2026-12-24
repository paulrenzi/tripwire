"""Pictures of the road post, straight from the parts.   python render.py inside|sled|print|post|dart
The rack and drone views below still call the earlier tube design and need updating before use."""
import sys, cadquery as cq
import parts as p
sys.path.insert(0,str(p.HERE.parent/'gpt61'))
import render_local as rl
rl.COLORS.update(panel=(.10,.14,.34),tube=(.70,.82,.90),foam=(.25,.27,.30),plate=(.92,.60,.20))
rl.caption_record=lambda *a,**k:None
OUT=p.HERE/'renders'; OUT.mkdir(exist_ok=True)
what=sys.argv[1] if len(sys.argv)>1 else 'post'
def lay(s): return s.rotate((0,0,0),(0,1,0),90)
def show(kind,cells=1,glass=None): return [(s,c,glass) if n=='body' and glass else (s,c) for n,s,c,g in p.rows(kind,cells)]
if what=='inside':
    order={'nail':-150,'body':-60,'cell 1':200,'windscreen':20,'sled':330,'antenna':330,'radio and processor boards':330,'gasket':330,'cap':470,'screw':470,'solar panel':520}
    R=[]
    for n,s,c,g in p.rows('post',1):
        q=s.translate((0,0,order[n]))
        if n in('body','nail'): q=q.translate((0,-85,0))
        if n=='windscreen': q=q.translate((0,-85,130))
        if n=='cell 1': q=q.translate((0,0,-70))
        R.append((lay(q),c))
    rl.render(R,OUT/'inside.png','Everything in a road post','Front: nail, printed body, printed windscreen. Behind: cell, sled with boards and antenna, sun cap with its panel.',az=-60,el=32,size=(1800,950))
if what=='sled':
    k={'sled','antenna','radio and processor boards','gasket'}
    rl.render([(lay(s),c) for n,s,c,g in p.rows('post') if n in k],OUT/'sled.png','The sled','The microphone is already on the processor board. The foam ring seals it to its hole in the body.',az=70,el=35,size=(1600,800))
if what=='rack':
    sh=-11; ang=p.rack_angle(sh)
    R=[(p.hanger(),'body',.55),(p.shuttle(sh),'metal'),(p.horn(ang),'horn')]+[(cq.Workplane('XY').add(s),'servo') for s in p.servo()]
    for y in (-30,30): R.append((cq.Workplane('XY').add(cq.Solid.makeCylinder(4.7,90,cq.Vector(-50,y,-13),cq.Vector(1,0,0))),'carbon'))
    for side,drop in ((-1,0),(1,45)): R+= [(p.hang(s,side,0,drop),c) for n,s,c,g in p.dart_rows() if n in('cap',)]
    R+= [(p.hang(p.cyl(p.TUBE_OD/2,p.SKIRT_Z0-40,p.SKIRT_Z0+5),side,0,drop),'tube') for side,drop in ((-1,0),(1,45))]
    rl.render(R,OUT/'rack.png','The rack: one servo, one bar, two darts','The bar has slid left: the right-hand dart is falling, the left-hand one is still pinned. Slide it the other way to free that one.',az=20,el=8,size=(1500,1100))
if what=='print':
    x=0; R=[]
    for n in ('body','sled','sun_cap','windscreen','bushing'):
        s=p.on_bed(n,p.PRINTED[n][0]()); b=s.val().BoundingBox(); R.append((s.translate((x+b.xlen/2,0,0)),'body' if n=='body' else 'plate' if n=='sled' else 'pod')); x+=b.xlen+16
    rl.render(R,OUT/'print.png','Every printed part of a road post, as it sits on the bed','Body, sled, sun cap, windscreen, and the bushing for a post that stands on a pipe. No supports.',az=-70,el=22,size=(1700,1100))
if what=='post':
    soil=p.box(-90,90,-90,90,-115,0)
    rl.render(show('post')+[(soil,'soil',.35)],OUT/'post.png','The road post','One printed body, a sun cap and a nail. The panel tilts 60 degrees to shed snow and face the low winter sun.',az=-55,el=14,size=(1100,1500))
if what=='dart':
    soil=p.box(-90,90,-90,90,-115,0)
    rl.render(show('dart')+[(soil,'soil',.35)],OUT/'dart.png','The dart','The same printed body with a fin cap in place of the sun cap. Dropped from a drone, it lands on its nail.',az=-55,el=14,size=(1100,1500))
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
