"""Size the one-tube dart: weight, balance point and landing tilt for a few tube and nail choices.
2-D fall: cross-flow drag strip by strip, plus linear lift on the fins. Wind falls off toward the ground.
Uncalibrated: compare the rows, do not quote them as measured.   python dart_sizing.py"""
import numpy as np
RHO=1.225; PC=1200.; OD=.0282; ID=.0269
NAILS={'40d nail':(.127,.00572,.0119),'60d nail':(.1524,.00665,.0135)}   # length, shank, head (m), common wire nails
def build(L,nail,finr,cells=1,embed=.030):
    ln,d,_=NAILS[nail]; mn=np.pi/4*d*d*ln*7850; tube=np.pi/4*(OD**2-ID**2)*L*PC
    ex=ln-embed                                        # nail showing below the soil stop, x=0 at soil stop
    finA=4*.060*(finr-.015)*.75; mf=finA*.0012*1270
    it=[('nail',mn,-ex+ln/2,ln),('nose',.014,.022,.05),('tube',tube,.003+L/2,L),('sled+boards',.017,L-.085,.12),
        ('cap',.011,L-.02,.06),('fins',mf,L-.03,.06),('foam+wire+screws',.007,L-.16,.05)]
    for i in range(cells): it.append(('cell',.048,.066+.068*i,.065))
    m=np.array([a[1] for a in it]); x=np.array([a[2] for a in it]); l=np.array([a[3] for a in it])
    M=m.sum(); cg=(m*x).sum()/M; I=(m*((x-cg)**2+l*l/12)).sum()
    s=np.linspace(-ex,L+.015,120); w=np.where(s<0,d,OD); w=np.where((s>L-.18)&(s<L-.13),.050,w); w=np.where((s>L-.06)&(s<L),2*finr*.8,w)
    return dict(M=M,cg=cg,I=I,s=s,w=w,tip=-ex,total=ex+L+.015,finx=L-.03,lin=np.pi/2*(2*finr)**2,A=np.pi/4*.05**2)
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
if __name__=='__main__':
    print('worst tilt from vertical at impact over release heights 23-40 ft and tip-off of +/-5 deg. DRIFT = drone moving with the wind')
    print('tube  nail      fin   weight  balance from tip | hold still: 0  10  15 mph | drift: 10  15  20 mph | impact')
    H=np.array([23,28,33,40])*.3048
    for L in (.305,.406,.483):
        for nail in NAILS:
            for fr in (.026,.034):
                D=build(L,nail,fr); g=lambda mph,dr:max(fall(D,h,mph,dr,t,.3*np.sign(t))[0] for h in H for t in (-5,5))
                print(f"{L/.0254:4.0f}in {nail} {fr/.0254:4.1f}in {D['M']*35.274:5.2f}oz {(D['cg']-D['tip'])/D['total']:12.0%}      | {g(0,0):12.0f}{g(10,0):4.0f}{g(15,0):4.0f}     | {g(10,1):9.0f}{g(15,1):4.0f}{g(20,1):4.0f}      | {fall(D,H[2],0,0)[1]:.0f} mph",flush=True)
