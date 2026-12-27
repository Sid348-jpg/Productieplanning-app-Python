# Voorbeeldberekening met verzonnen gegevens. Dag 0 = ma 11-01-2027 (wk 2)
import datetime as dt, copy
D0=dt.date(2027,1,11); NW=8
CAP={'DR004':60,'DR0042':120,'VT003':60,'FR002':60,'WAS001':15}
PLAN={ # verzonnen al geplande uren wk2..wk9
'DR004':[58,54,47,35,26,18,12,6],'DR0042':[112,101,84,70,52,38,24,16],
'VT003':[60,60,57,46,31,24,14,8],'FR002':[60,55,43,37,28,20,12,8],'WAS001':[8,8,7,6,5,4,3,2]}
ORD=[ # artikel, naam, aantal, gewenste dag, materiaal dagen, stappen
('VB-1040','Ingaande as',400,dt.date(2027,2,19),6,[('DR004',38),('VT003',30),('WAS001',3)]),
('VB-2215','Tandwiel Z42',600,dt.date(2027,2,12),6,[('DR0042',44),('VT003',36),('WAS001',4)]),
('VB-3300','Huis links',120,dt.date(2027,2,12),0,[('FR002',34),('WAS001',2)]),
('VB-1077','Uitgaande as',250,dt.date(2027,3,5),6,[('DR004',22),('VT003',18),('WAS001',2)])]
ORD.sort(key=lambda o:o[3])
N=NW*5
free={m:[max(0,(CAP[m]-PLAN[m][d//5])/5) for d in range(N)] for m in CAP}
def maxd(m): return 12 if CAP[m]>=60 else CAP[m]/5
def fwd(fr,m,h,d):
    s=None;u={}
    while h>1e-6:
        t=min(fr[m][d],h,maxd(m))
        if t>.5 or (t>0 and t==h):
            s=d if s is None else s; u[d]=t;h-=t
        d+=1
    return s,d-1,u
def back(fr,m,h,d,lo):
    u={};e=None
    while h>1e-6:
        if d<lo: return None
        t=min(fr[m][d],h,maxd(m))
        if t>.5 or (t>0 and t==h):
            e=d if e is None else e;u[d]=t;h-=t
        d-=1
    return d+1,e,u
def date(d): return D0+dt.timedelta(days=d//5*7+d%5)
fr=copy.deepcopy(free);add={m:[0]*NW for m in CAP};res=[]
for a,n,q,want,mat,steps in ORD:
    d=mat;f=[]
    for m,h in steps:
        s,e,u=fwd(fr,m,h,d);f.append([m,h,s,e,u]);d=e+2  # 1 dag buffer
    direct=[(x[0],x[2],x[3]) for x in f]
    # knelpunt = stap met de langste wachttijd, eindtijd vast, eerdere stappen zo laat mogelijk
    for i in range(len(f)-2,-1,-1):
        r=back(fr,f[i][0],f[i][1],f[i+1][2]-2,mat)
        if r: f[i][2:]=list(r)
    # Eerder klaar dan gewenst: hele keten naar achteren (niet te vroeg starten = minder WIP)
    wd=(want-D0).days; wd=wd//7*5+min(wd%7,4)
    if f[-1][3]+2<wd:
        g=copy.deepcopy(f);ok=True;lim=wd-2
        for i in range(len(g)-1,-1,-1):
            r=back(fr,g[i][0],g[i][1],lim,mat)
            if not r: ok=False;break
            g[i][2:]=list(r);lim=r[0]-2
        if ok:f=g
    for m,h,s,e,u in f:
        for k,t in u.items(): fr[m][k]-=t;add[m][k//5]+=t
    end=f[-1][3]
    lever=end+2  # 1 controle/inboeken + 1 veiligheid
    w0=sum(direct[i+1][1]-direct[i][2]-1 for i in range(len(direct)-1))+direct[0][1]-mat
    w1=sum(f[i+1][2]-f[i][3]-1 for i in range(len(f)-1))
    res.append(dict(art=a,naam=n,q=q,want=want,mat=mat,f=f,direct=direct,lever=lever,rel=f[0][2]-mat,w0=w0,w1=w1))
if __name__=='__main__':
    for r in res:
        print(r['art'],'wens',r['want'],'lever',date(r['lever']),r['lever'],'inkoop',date(r['rel']),'wacht direct',r['w0'],'voorstel',r['w1'])
        for x in r['f']: print('   ',x[0],x[1],date(x[2]),date(x[3]),x[2],x[3])
        print('   direct',r['direct'])
    for m in CAP: print(m,[f"{PLAN[m][i]}+{add[m][i]:.0f}={100*(PLAN[m][i]+add[m][i])/CAP[m]:.0f}%" for i in range(NW)])
