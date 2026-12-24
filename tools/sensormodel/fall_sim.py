"""2-D fall of the CAD dart: strip-theory cross-flow drag along its length, gravity, steady wind.
Compares releasing it FLAT (today's harness) with releasing it POINT DOWN. Tilt = angle from vertical at impact."""
import csv,sys,numpy as np
rows=[r for r in csv.DictReader(open(sys.argv[1])) if r["assembly"]=="dart"]
m=np.array([float(r["mass_g"]) for r in rows])/1000; x=np.array([float(r["centroid_x_mm"]) for r in rows])/1000
M=m.sum(); cg=(m*x).sum()/M
Lp=np.array([.217 if "body" in r["part"] else .5 if "rod" in r["part"] and "tie" not in r["part"] else .164 if "fin" in r["part"] else .1 if "lid" in r["part"] or "shell" in r["part"] else .065 if "cell" in r["part"] else 0 for r in rows])
I=(m*(x-cg)**2+m*Lp**2/12).sum()
# strips: x from tip (m), side width (m)
s=np.linspace(0,.686,140); ds=s[1]-s[0]; w=np.full_like(s,.006)
w[(s>.07)&(s<.217)]=.037; w[(s>.217)&(s<.28)]=.020; w[(s>.368)&(s<.532)]=.044; w[(s>=.536)&(s<.582)]=.032; w[s>=.584]=.010
CDN=1.2; CDA=.0009   # cross-flow drag; axial drag area (m2): pod face, fins, skin
RHO=1.225
def fall(theta0,h,wind,cg=cg,I=I,M=M,w=w,spin=0.,dt=2e-4):
    """theta: angle of the point below horizontal; 90 deg = point down."""
    th,om,vx,vz,z,t=np.radians(theta0),spin,0.,0.,h,0.
    r=s-cg
    while z>0 and t<6:
        a=np.array([np.cos(th),-np.sin(th)]); n=np.array([np.sin(th),np.cos(th)])  # a points tail->tip
        ux,uz=vx-wind,vz; ua=ux*a[0]+uz*a[1]; un=ux*n[0]+uz*n[1]
        vn=un+om*r                      # tip side is -r along a: r>0 is toward tail
        fn=-.5*RHO*CDN*w*ds*np.abs(vn)*vn; Fn=fn.sum(); Fa=-.5*RHO*CDA*abs(ua)*ua
        T=(fn*r).sum()
        vx+=dt*(Fn*n[0]+Fa*a[0])/M; vz+=dt*((Fn*n[1]+Fa*a[1])/M-9.81); om+=dt*T/I; th-=0
        th+=dt*om; z+=dt*vz; t+=dt
    return np.degrees(th),np.hypot(vx,vz),t
if __name__=="__main__":
    print("mass %.0f g (%.2f oz), CG %.1f mm from tip, I=%.5f kg m2"%(M*1e3,M*1e3/28.35,cg*1e3,I))
    # sign check: a flat dart in still air must swing point-down (theta rises)
    a=fall(0,1.0,0)[0]; print("sign check, flat release after 3.3 ft: point at %.0f deg below horizontal"%a); assert a>0
    H=[16,20,26,33,40,49]
    print("tilt from vertical at impact, degrees (0 = perfect). columns: release height ft",H)
    for lab,t0 in(("FLAT release",0),("POINT-DOWN release",90)):
        for mph in(0,5,10,15):
            out=[fall(t0,h*.3048,mph*.44704) for h in H]
            print("%-19s wind %2d mph "%(lab,mph),*["%6.0f"%(o[0]-90) for o in out],"  speed at 33 ft %.0f mph"%(out[3][1]*2.237))
