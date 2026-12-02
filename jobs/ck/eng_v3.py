import json,os,urllib.error,urllib.request
from random import Random
DR=(1,1,-1,-1);DF=(-1,1,-1,1)
SP=[];JP=[]
for q in range(32):
 r=q>>2;f=((q&3)<<1)|(r&1);a=[];b=[]
 for d in range(4):
  x=r+DR[d];y=f+DF[d]
  if 0<=x<8 and 0<=y<8:
   a.append(x*4+(y>>1));u=x+DR[d];v=y+DF[d]
   b.append(u*4+(v>>1) if 0<=u<8 and 0<=v<8 else -1)
  else:a.append(-1);b.append(-1)
 SP.append(a);JP.append(b)
SQ=["abcdefgh"[((q&3)<<1)|((q>>2)&1)]+str((q>>2)+1) for q in range(32)]
G=Random(987123)
ZB=[[G.getrandbits(64) for _ in range(32)] for _ in range(4)]
ZS=G.getrandbits(64);ZN=[G.getrandbits(64) for _ in range(41)]
AD=(0,0,2,4,7,11,16,0);PM=[0]*32;PK=[0]*32
for q in range(32):
 r=q>>2;f=((q&3)<<1)|(r&1);v=AD[r]
 if 2<=r<=5 and 2<=f<=5:v+=3
 if f==0 or f==7:v-=1
 if r==0:v+=8 if f in(2,6) else(4 if f==4 else 0)
 PM[q]=v;c=min(f,7-f)+min(r,7-r);PK[q]=4*c-8
MATE=100000;DEEP=100;LIM=20000;MW=4;TP=5
def jp(q,k,ds,oc,th,cm,tk,st,ot,ph):
 a=0
 for d in ds:
  l=JP[q][d]
  if l<0 or(oc>>l)&1:continue
  m=SP[q][d]
  if not(th>>m)&1:continue
  a=1;t=tk|(1<<m);np=ph+[l] if ph is not None else None
  if not k and(cm>>l)&1:
   pk=st|(l<<5)|(1<<10)|(t<<11);ot.append(pk if ph is None else(pk,np))
  else:jp(l,k,ds,oc&~(1<<m),th&~(1<<m),cm,t,st,ot,np)
 if not a and tk:
  pk=st|(q<<5)|(tk<<11);ot.append(pk if ph is None else(pk,ph))
def mv(B,W,K,sd,ph=False):
 us=B if sd==0 else W;th=W if sd==0 else B;oc=B|W
 md=(0,1) if sd==0 else(2,3);cm=0xF0000000 if sd==0 else 15;ot=[]
 u=us
 while u:
  l=u&-u;q=l.bit_length()-1;u^=l;k=(K>>q)&1;ds=(0,1,2,3) if k else md;oc0=oc&~l
  for d in ds:
   l2=JP[q][d]
   if l2<0 or(oc0>>l2)&1:continue
   m=SP[q][d]
   if not(th>>m)&1:continue
   t=1<<m;np=[q,l2] if ph else None
   if not k and(cm>>l2)&1:
    pk=q|(l2<<5)|(1<<10)|(t<<11);ot.append(pk if not ph else(pk,np))
   else:jp(l2,k,ds,oc0&~t,th&~t,cm,t,q,ot,np)
 if ot:return ot
 u=us
 while u:
  l=u&-u;q=l.bit_length()-1;u^=l;k=(K>>q)&1
  for d in((0,1,2,3) if k else md):
   t=SP[q][d]
   if t>=0 and not(oc>>t)&1:
    cr=1 if(not k and(cm>>t)&1)else 0;pk=q|(t<<5)|(cr<<10);ot.append(pk if not ph else(pk,[q,t]))
 return ot
def ev3(B,W,K):
 mm=kk=ps=0;m=B
 while m:
  l=m&-m;q=l.bit_length()-1;m^=l
  if(K>>q)&1:kk+=1;ps+=PK[q]
  else:mm+=100;ps+=PM[q]
 m=W
 while m:
  l=m&-m;q=l.bit_length()-1;m^=l
  if(K>>q)&1:kk-=1;ps-=PK[31-q]
  else:mm-=100;ps-=PM[31-q]
 return mm,kk,ps
def cmb(mm,kk,ps,n):
 kv=160+(24-n)*5;mt=mm+kv*kk;t=mt*(24-n);tr=t//96 if t>=0 else-((-t)//96);return mt+ps+tr
def mob(B,W,K):
 oc=B|W;tt=0
 for us,ds0,sg in((B,(0,1),1),(W,(2,3),-1)):
  u=us;c=0
  while u:
   l=u&-u;q=l.bit_length()-1;u^=l
   for d in((0,1,2,3) if(K>>q)&1 else ds0):
    t=SP[q][d]
    if t>=0 and not(oc>>t)&1:c+=1
  tt+=sg*c
 return tt
def do(B,W,K,sd,m,h,nc,mm=None,kk=None,ps=None):
 if mm is None:mm,kk,ps=ev3(B,W,K)
 fr=m&31;to=(m>>5)&31;cr=(m>>10)&1;cp=m>>11
 fb=1<<fr;tb=1<<to;wk=(K>>fr)&1;pi=sd*2+wk;h^=ZB[pi][fr];sg=1 if sd==0 else-1
 mf=fr if sd==0 else 31-fr;mt=to if sd==0 else 31-to
 if wk:ps-=sg*PK[mf]
 else:ps-=sg*PM[mf]
 oi=(1-sd)*2;os=-sg;c=cp
 while c:
  l=c&-c;q=l.bit_length()-1;c^=l;ck=(K>>q)&1;h^=ZB[oi+ck][q];ms=q if sd==1 else 31-q
  if ck:kk-=os;ps-=os*PK[ms]
  else:mm-=os*100;ps-=os*PM[ms]
 if sd==0:B=(B^fb)|tb;W&=~cp
 else:W=(W^fb)|tb;B&=~cp
 K&=~cp
 if K&fb:
  K=(K^fb)|tb;h^=ZB[pi][to];ps+=sg*PK[mt]
 elif cr:
  K|=tb;h^=ZB[sd*2+1][to];kk+=sg;mm-=sg*100;ps+=sg*PK[mt]
 else:h^=ZB[pi][to];ps+=sg*PM[mt]
 nn=0 if cp else nc+1;h^=ZS^ZN[nc]^ZN[nn]
 return B,W,K,h,nn,mm,kk,ps
def hs(B,W,K,sd,nc):
 h=ZN[nc]
 for mk,bs in((B,0),(W,2)):
  m=mk
  while m:
   l=m&-m;q=l.bit_length()-1;m^=l;h^=ZB[bs+((K>>q)&1)][q]
 if sd==1:h^=ZS
 return h
def prb(B,W,K,sd):
 us=B if sd==0 else W;th=W if sd==0 else B;oc=B|W;md=(0,1) if sd==0 else(2,3);aq=0;u=us
 while u:
  l=u&-u;q=l.bit_length()-1;u^=l;ds=(0,1,2,3) if(K>>q)&1 else md
  for d in ds:
   la=JP[q][d]
   if la>=0 and not(oc>>la)&1 and(th>>SP[q][d])&1:return 2
   t=SP[q][d]
   if t>=0 and not(oc>>t)&1:aq=1
 return 1 if aq else 0
TT={};KL=[];HS=[];ND=0
class AB(Exception):pass
def srch(B,W,K,sd,nc,gp,dp,al,be,pl,h,mm,kk,ps):
 global ND
 ND+=1
 if ND>LIM:raise AB
 if nc>=40:return 0
 if dp<=0 or pl>=DEEP:
  pr=prb(B,W,K,sd)
  if pr==0:return-MATE+pl
  if gp>=400:return 0
  if pr==1 or pl>=DEEP:
   v=cmb(mm,kk,ps,B.bit_count()+W.bit_count())+MW*mob(B,W,K);return(v if sd==0 else-v)+TP
 mg=mv(B,W,K,sd)
 if not mg:return-MATE+pl
 if gp>=400:return 0
 if dp<0:dp=0
 en=TT.get(h);tm=-1
 if en is not None:
  ed,ef,ev,em=en;tm=em
  if ed>=dp:
   s=ev-pl if ev>MATE-DEEP else(ev+pl if ev<-MATE+DEEP else ev)
   if ef==0 or(ef==1 and s>=be)or(ef==2 and s<=al):return s
 kl=KL[pl];sc=[]
 for i,m in enumerate(mg):
  cp=m>>11
  if m==tm:s=1<<40
  elif cp:s=(1<<39)+((cp.bit_count()*4+(cp&K).bit_count())<<8)+((m>>10)&1)
  elif(m>>10)&1:s=1<<38
  elif m==kl[0]:s=1<<37
  elif m==kl[1]:s=(1<<37)-1
  else:s=HS[sd*1024+(m&31)*32+((m>>5)&31)]
  sc.append((-s,i,m))
 sc.sort();a0=al;bs=-MATE-1;bm=sc[0][2]
 for i,(_,_,m) in enumerate(sc):
  B2,W2,K2,h2,n2,m2,k2,p2=do(B,W,K,sd,m,h,nc,mm,kk,ps)
  if i==0:v=-srch(B2,W2,K2,1-sd,n2,gp+1,dp-1,-be,-al,pl+1,h2,m2,k2,p2)
  else:
   v=-srch(B2,W2,K2,1-sd,n2,gp+1,dp-1,-al-1,-al,pl+1,h2,m2,k2,p2)
   if al<v<be:v=-srch(B2,W2,K2,1-sd,n2,gp+1,dp-1,-be,-al,pl+1,h2,m2,k2,p2)
  if v>bs:bs=v;bm=m
  if v>al:al=v
  if al>=be:
   if(m>>11)==0:
    if kl[0]!=m:kl[1]=kl[0];kl[0]=m
    HS[sd*1024+(m&31)*32+((m>>5)&31)]+=dp*dp
   break
 fl=2 if bs<=a0 else(1 if bs>=be else 0)
 sv=bs+pl if bs>MATE-DEEP else(bs-pl if bs<-MATE+DEEP else bs)
 TT[h]=(dp,fl,sv,bm)
 return bs
def pick(B,W,K,sd,nc,gp,lg):
 global ND,KL,HS,LIM
 rm=mv(B,W,K,sd,True);ls=set(lg);cd=[]
 for pk,ph in rm:
  s="".join(SQ[x] for x in ph)
  if s in ls:cd.append((pk,s))
 if not cd:return lg[0]
 if len(cd)==1:return cd[0][1]
 n=len(cd);pc=B.bit_count()+W.bit_count()
 if n<=3 or pc<=8 or any(p>>11 for p,_ in cd):LIM=20000
 elif n>=7:LIM=9000
 else:LIM=14000
 if len(TT)>600000:TT.clear()
 KL=[[0,0] for _ in range(DEEP+2)];HS=[0]*2048
 h=hs(B,W,K,sd,nc);mm,kk,ps=ev3(B,W,K)
 so=dict(cd);od=[p for p,_ in cd];bt=cd[0];dp=1;ND=0;lt=0
 while dp<=40:
  if dp>1 and ND+lt*2.2>LIM:break
  bf=ND
  try:
   al=-MATE-1;be=MATE+1;bp=od[0];vs=[]
   for i,p in enumerate(od):
    B2,W2,K2,h2,n2,m2,k2,p2=do(B,W,K,sd,p,h,nc,mm,kk,ps)
    if i==0:v=-srch(B2,W2,K2,1-sd,n2,gp+1,dp-1,-be,-al,1,h2,m2,k2,p2)
    else:
     v=-srch(B2,W2,K2,1-sd,n2,gp+1,dp-1,-al-1,-al,1,h2,m2,k2,p2)
     if al<v<be:v=-srch(B2,W2,K2,1-sd,n2,gp+1,dp-1,-be,-al,1,h2,m2,k2,p2)
    vs.append((v,p))
    if v>al:al=v;bp=p
   vs.sort(key=lambda t:-t[0]);od=[p for _,p in vs];bt=(bp,so[bp]);lt=ND-bf
  except AB:break
  dp+=1
 return bt[1]
U=os.environ.get("MAKEFUN_ENV_URL","")
OP=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def rq(p,bo):
 try:
  q=urllib.request.Request(U+p,data=json.dumps(bo).encode(),headers={"content-type":"application/json"})
  with OP.open(q,timeout=120) as r:return json.load(r)
 except urllib.error.HTTPError as e:return{"status":"http_error","code":e.code}
 except Exception:return{"status":"http_error","code":0}
def pos(po):
 a=po.split();bd=a[0];B=W=K=0
 for i,ch in enumerate(bd):
  if ch=="b":B|=1<<i
  elif ch=="B":B|=1<<i;K|=1<<i
  elif ch=="w":W|=1<<i
  elif ch=="W":W|=1<<i;K|=1<<i
 sd=0 if a[1]=="b" else 1;nc=int(a[2]);return B,W,K,sd,nc
def run():
 while True:
  g=rq("/game",{})
  if g.get("status")=="done":break
  if g.get("status")=="http_error":break
  while g.get("status")=="your_move":
   B,W,K,sd,nc=pos(g["position"]);mc=pick(B,W,K,sd,nc,g.get("plies",0),g["legal_moves"])
   g2=rq("/move",{"game":g["game"],"move":mc})
   if g2.get("status")=="http_error":
    g2=rq("/move",{"game":g["game"],"move":g["legal_moves"][0]})
    if g2.get("status")=="http_error":break
   g=g2
if __name__=="__main__":run()
