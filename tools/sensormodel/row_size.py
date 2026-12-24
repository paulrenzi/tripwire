"""How many darts a 2.5 mi front row needs as hearing changes, keeping 65 s of warning at 60 mph.
A dart hears a sphere, so a drone at height h is heard only sqrt(R^2-h^2) along the ground."""
import math
ROW=2.5*5280; HOP=980*0.98
print("slant hearing ft | ground reach at 165 ft up | spacing the EAR allows | spacing used (radio cap 960) | darts in row")
for R in (180,200,250,330,400,500,656,980):
    g=math.sqrt(max(R*R-165*165,0)); ear=2*g*.8   # 0.8: neighbours overlap so a pass between them is heard ~1.4 s, not grazed
    sp=min(ear,HOP); print("%6d %10.0f %14.0f %14.0f %8d %s"%(R,g,ear,sp,math.ceil(ROW/sp)+1,"ear sets it" if ear<HOP else "radio sets it"))
