"""Does the dart land upright, and does the printed body survive it? Weights come from cad/onetube/out/sheet.json.
2-D fall: cross-flow drag strip by strip, plus linear lift on the fins. Wind falls off toward the ground.
Uncalibrated: compare the rows, do not quote them as measured.   python dart_sizing.py"""
import json, numpy as np
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
RHO=1.225; SHEET=json.loads((Path(__file__).resolve().parents[2]/'cad/onetube/out/sheet.json').read_text())
NAIL,OD,FIN=.00572,.0282,.028
def kit(name):
    P=SHEET['kits'][name]['parts']; m=np.array([q['grams'] for q in P])/1e3; x=np.array([q['z'] for q in P])/1e3; l=np.array([q['z1']-q['z0'] for q in P])/1e3
    M=m.sum(); cg=(m*x).sum()/M; I=(m*((x-cg)**2+l*l/12)).sum(); z=lambda n,k:[q for q in P if q['name']==n][0][k]/1e3
    tip,top=z('nail','z0'),z('cap','z1'); s=np.linspace(tip,top,120); w=np.where(s<0,NAIL,OD); w=np.where((s>z('windscreen','z0'))&(s<z('windscreen','z1')),.044,w)
    fz1=top-.0256; w=np.where((s>fz1-.05)&(s<fz1),2*FIN*.8,w)
    return dict(M=M,cg=cg,I=I,s=s,w=w,tip=tip,finx=fz1-.025,lin=np.pi/2*(2*FIN)**2,A=np.pi/4*.044**2)
def fall(D,h,mph,drift,tip0=5.,rate=.3,dt=5e-4):
    W=lambda z:mph*.44704*(max(z,.3)/h)**.2
    th=np.radians(90+tip0); om=rate; vx=W(h) if drift else 0.; vz=0.; z=h; r=D['s']-D['cg']; ds=r[1]-r[0]; rf=D['finx']-D['cg']
    while z>0:
        a=np.array([np.cos(th),-np.sin(th)]); n=np.array([np.sin(th),np.cos(th)]); ux=vx-W(z)
        ua=ux*a[0]+vz*a[1]; un=ux*n[0]+vz*n[1]; vn=un+om*r; f=-.5*RHO*.9*D['w']*ds*np.abs(vn)*vn
        vf=un+om*rf; V=np.hypot(ua,vf); fl=-.5*RHO*D['lin']*V*vf*abs(ua)/(V+1e-6)
        Fn=f.sum()+fl; Fa=-.5*RHO*(.9*D['A'])*abs(ua)*ua; T=(f*r).sum()+fl*rf
        vx+=dt*(Fn*n[0]+Fa*a[0])/D['M']; vz+=dt*((Fn*n[1]+Fa*a[1])/D['M']-9.81); om+=dt*T/D['I']; th+=dt*om; z+=dt*vz
    return abs(np.degrees(th)-90),np.hypot(vx,vz)*2.237
H=np.array([23,28,33,40])*.3048
def worst(a): n,mph,dr=a; D=kit(n); return max(fall(D,h,mph,dr,t,.3*np.sign(t))[0] for h in H for t in (-5,5))
if __name__=='__main__':
    print('worst tilt from vertical at impact, degrees, over release heights 23-40 ft and a +/-5 degree tip-off')
    J=[(n,m,d) for n in ('dart','dart, two cells') for d in (False,True) for m in (0,5,10,15,20)]
    with ProcessPoolExecutor(8) as ex: R=list(ex.map(worst,J))
    print(f"{'wind, mph':42s}"+''.join(f'{m:5d}' for m in (0,5,10,15,20)))
    for i in range(0,len(J),5): print(f"{J[i][0]:18s}{'drone drifts with wind' if J[i][2] else 'drone holds still':24s}"+''.join(f'{v:5.0f}' for v in R[i:i+5]))
    print('\nlanding load on the printed body (static, nail stops evenly over the depth given). PETG between layers is taken as 3,600 psi ASSUME')
    ri=12.9e-3; HT=np.arange(.034,.245,.005); RO=lambda z: 14.1e-3+1.4e-3*max(0,(.140-z)/.137)      # wall by height: see FOOT_OD in parts.py
    for n in ('dart','dart, two cells'):
        D=kit(n); v=fall(D,H[2],0,0)[1]/2.237
        for stop,soil in ((.099,'soft soil, nail goes all the way in'),(.03,'hard soil, 1.2 in'),(.01,'frozen or gravel, 0.4 in')):
            g=v*v/2/stop/9.81; th=np.radians(15); s=0
            for z in HT:                                             # push and bend from everything above each height
                up=[(q['grams']/1e3,q['z']/1e3) for q in SHEET['kits'][n]['parts'] if q['z']/1e3>z and not q['name'].startswith('cell')]   # the cells land on the floor, not the wall
                m=sum(a for a,_ in up); ro=RO(z); Z=np.pi/4*(ro**4-ri**4)/ro; A=np.pi*(ro**2-ri**2); cells=[q for q in SHEET['kits'][n]['parts'] if q['name'].startswith('cell')]
                bend=sum(a*(b-z) for a,b in up)+sum(q['grams']/1e3*max(0,q['z']/1e3-z) for q in cells)                                       # but they do lean on it
                t=g*9.81*(m*np.cos(th)/A+bend*np.sin(th)/Z)/6895
                if t>s: s,at=t,z
            print(f'{n:18s}{v*2.237:3.0f} mph, {soil:38s}{g:6.0f} g   at 15 degrees tilt {s:6.0f} psi   {3600/s:4.1f}x margin, weakest {at/.0254:.1f} in up')
